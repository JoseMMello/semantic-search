import math
import re
import unicodedata

from pydantic import BaseModel

from backend.app.catalog.models import EnrichedCatalogDocument
from backend.app.catalog.repository import CatalogRepository
from backend.app.embeddings.provider import EmbeddingProvider
from backend.app.semantic.enrichment_service import SemanticEnrichmentService
from backend.app.vector.store import InMemoryVectorStore, VectorDocument


class ProductSearchResult(BaseModel):
    product: EnrichedCatalogDocument
    score: float
    explanation: str
    suggestedQuantity: "SuggestedQuantity | None" = None


class SuggestedQuantity(BaseModel):
    people: int
    quantity: float
    unit: str
    label: str
    rationale: str


class ProductIndexerService:
    def __init__(
        self,
        catalog_repository: CatalogRepository,
        enrichment_service: SemanticEnrichmentService,
        embedding_provider: EmbeddingProvider,
        vector_store: InMemoryVectorStore[EnrichedCatalogDocument],
    ) -> None:
        self.catalog_repository = catalog_repository
        self.enrichment_service = enrichment_service
        self.embedding_provider = embedding_provider
        self.vector_store = vector_store

    def index_products(self) -> tuple[int, list[EnrichedCatalogDocument]]:
        products = self.catalog_repository.list_products()
        enriched_products = [self.enrichment_service.enrich(product) for product in products]
        documents = [
            VectorDocument(
                id=product.id,
                vector=self.embedding_provider.embed(product.vectorText),
                metadata=product,
            )
            for product in enriched_products
        ]

        self.vector_store.upsert(documents)
        return len(documents), enriched_products


class ProductSearchService:
    def __init__(
        self,
        embedding_provider: EmbeddingProvider,
        vector_store: InMemoryVectorStore[EnrichedCatalogDocument],
    ) -> None:
        self.embedding_provider = embedding_provider
        self.vector_store = vector_store

    def search(self, query: str, limit: int = 6) -> list[ProductSearchResult]:
        query_vector = self.embedding_provider.embed(query)
        results = _trim_contextual_results(
            query,
            _contextual_filter(
                query,
                _rerank_results(query, self.vector_store.search(query_vector, max(limit * 4, 24))),
            ),
        )[:limit]
        protein_positions = _protein_positions_for_churrasco(query, [result.metadata for result in results])

        return [
            ProductSearchResult(
                product=result.metadata,
                score=result.score,
                explanation=_build_explanation(query, result.metadata),
                suggestedQuantity=_build_suggested_quantity(
                    query,
                    result.metadata,
                    protein_positions.get(result.metadata.id),
                ),
            )
            for result in results
        ]


def _rerank_results(query: str, results):
    intent_terms = _intent_terms(query)
    product_only_query = _is_product_only_query(query)
    scored_results = []

    for result in results:
        metadata = result.metadata.metadata
        normalized_name = _normalize(metadata.name)
        normalized_query = _normalize(query)
        semantic_text = _normalize(
            " ".join(
                metadata.preparationMethods
                + metadata.recipeIntents
                + metadata.recommendedFor
                + metadata.tags
                + [metadata.name, metadata.category]
            )
        )
        matches_intent = any(term in semantic_text for term in intent_terms)
        is_main_protein = _is_protein_category(metadata.category)
        boost = 0.0

        if normalized_name in normalized_query or any(token in normalized_name for token in normalized_query.split()):
            boost += 0.7

        if _mentions_chicken(normalized_query) and "frango" in _normalize(metadata.category):
            boost += 0.7
        elif _mentions_chicken(normalized_query) and is_main_protein:
            boost -= 0.45

        if _mentions_beef(normalized_query) and "carne" in _normalize(metadata.category):
            boost += 0.35
        elif _mentions_beef(normalized_query) and "frango" in _normalize(metadata.category):
            boost -= 0.35

        if product_only_query and is_main_protein:
            boost -= 0.8
        elif matches_intent and is_main_protein:
            boost += 0.55
        elif matches_intent:
            boost += 0.18

        if is_main_protein and _query_asks_for_main_protein(query) and not product_only_query:
            boost += 0.12

        scored_results.append((result, result.score + boost, is_main_protein and matches_intent))

    if product_only_query:
        scored_results.sort(key=lambda item: item[1], reverse=True)
        return [item[0] for item in scored_results]

    main_results = [item for item in scored_results if item[2]]
    complement_results = [item for item in scored_results if not item[2]]
    main_results.sort(key=lambda item: item[1], reverse=True)
    complement_results.sort(key=lambda item: item[1], reverse=True)

    ordered = main_results[:3] + complement_results
    return [item[0] for item in ordered]


def _contextual_filter(query: str, results):
    normalized_query = _normalize(query)

    if _is_product_only_query(query):
        filtered = [
            result
            for result in results
            if _query_mentions_specific_product(query, result.metadata.metadata.name)
        ]
        return filtered or results[:1]

    context = _detect_context(normalized_query)

    if context is None:
        return results

    filtered = [
        result
        for result in results
        if _belongs_to_context(context, normalized_query, result.metadata)
    ]

    return filtered or results[:3]


def _trim_contextual_results(query: str, results):
    context = _detect_context(_normalize(query))

    if context is None or _is_product_only_query(query):
        return results

    max_proteins_by_context = {
        "churrasco": 3,
        "bife": 3,
        "sopa": 1,
        "panela": 4,
        "desfiada": 4,
        "strogonoff": 1,
        "hamburguer": 1,
    }
    max_proteins = max_proteins_by_context.get(context, 2)
    selected = []
    protein_count = 0

    for result in results:
        is_protein = _is_protein_category(result.metadata.metadata.category)

        if is_protein:
            if protein_count >= max_proteins:
                continue
            protein_count += 1

        selected.append(result)

    return selected


def _detect_context(normalized_query: str) -> str | None:
    contexts = {
        "churrasco": ["churrasco", "brasa", "grelha", "assar", "barbecue", "bbq", "grill"],
        "bife": ["bife", "acebolado", "frigideira", "steak"],
        "sopa": ["sopa", "caldo", "soup", "broth"],
        "panela": ["panela", "pressao", "cozido"],
        "desfiada": ["desfiada", "desfiar", "desmancha", "recheio", "shred", "shredded", "pulled"],
        "strogonoff": ["strogonoff", "strognoff", "estrogonofe", "stroganoff"],
        "hamburguer": ["hamburguer", "burger", "hamburger"],
    }

    for context, triggers in contexts.items():
        if any(trigger in normalized_query for trigger in triggers):
            return context

    return None


def _belongs_to_context(context: str, normalized_query: str, product: EnrichedCatalogDocument) -> bool:
    metadata = product.metadata
    normalized_name = _normalize(metadata.name)
    normalized_category = _normalize(metadata.category)
    semantic_text = _normalize(
        " ".join(
            metadata.preparationMethods
            + metadata.recipeIntents
            + metadata.recommendedFor
            + metadata.tags
            + [metadata.name, metadata.category]
        )
    )

    context_rules = {
        "churrasco": {
            "protein_terms": ["churrasco", "grelha", "brasa", "barbecue", "bbq", "grill"],
            "complement_names": ["cerveja", "farofa", "pao de alho", "sal grosso"],
        },
        "bife": {
            "protein_terms": ["bife", "acebolado", "frigideira", "steak"],
            "complement_names": ["cebola", "alho"],
        },
        "sopa": {
            "protein_terms": ["sopa", "caldo", "soup", "broth"],
            "complement_names": ["batata inglesa", "cenoura", "tomate", "cebola", "alho"],
        },
        "panela": {
            "protein_terms": ["panela", "pressao", "cozido", "cozimento lento"],
            "complement_names": ["batata inglesa", "cenoura", "tomate", "cebola", "alho"],
        },
        "desfiada": {
            "protein_terms": ["desfiada", "desfiar", "recheio", "pressao"],
            "complement_names": [],
        },
        "strogonoff": {
            "protein_terms": ["strogonoff", "tiras"],
            "complement_names": ["creme de leite", "batata palha", "cebola", "alho"],
        },
        "hamburguer": {
            "protein_terms": ["hamburguer", "burger", "carne moida", "blend"],
            "complement_names": ["pao brioche", "cheddar", "bacon", "picles", "cebola", "tomate"],
        },
    }
    rules = context_rules[context]

    if context == "desfiada" and _query_is_asking_for_protein_to_shred(normalized_query):
        return _is_protein_category(metadata.category) and any(
            _contains_allowed_term(semantic_text, term) for term in rules["protein_terms"]
        )

    if _is_protein_category(metadata.category):
        if context == "strogonoff" and _mentions_chicken(normalized_query):
            return "frango" in normalized_category and any(_contains_allowed_term(semantic_text, term) for term in rules["protein_terms"])

        if context == "strogonoff" and _mentions_beef(normalized_query):
            return "carne" in normalized_category and any(_contains_allowed_term(semantic_text, term) for term in rules["protein_terms"])

        return any(_contains_allowed_term(semantic_text, term) for term in rules["protein_terms"])

    if _matches_allowed_product_name(normalized_name, rules["complement_names"]):
        return True

    if context == "churrasco" and any(term in normalized_query for term in ["vinagrete", "salada"]):
        return "tomate" in normalized_name or "cebola" in normalized_name

    return False


def _query_is_asking_for_protein_to_shred(normalized_query: str) -> bool:
    protein_only_triggers = ["algo para desfiar", "carne para desfiar", "que desfia", "que desmancha", "something to shred", "meat to shred"]
    recipe_triggers = ["receita", "molho", "recheio", "marmita", "sanduiche", "recipe", "sauce", "filling", "sandwich"]

    return any(trigger in normalized_query for trigger in protein_only_triggers) and not any(
        trigger in normalized_query for trigger in recipe_triggers
    )


def _matches_allowed_product_name(normalized_name: str, allowed_names: list[str]) -> bool:
    return any(
        normalized_name == allowed_name or normalized_name.startswith(f"{allowed_name} ")
        for allowed_name in allowed_names
    )


def _contains_allowed_term(text: str, term: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text) is not None


def _intent_terms(query: str) -> set[str]:
    normalized_query = _normalize(query)
    terms: set[str] = set()

    intent_map = {
        ("churrasco", "brasa", "grelha", "assar", "barbecue", "bbq", "grill"): {"churrasco", "grelha", "brasa", "assar", "assado"},
        ("bife", "acebolado", "frigideira", "steak"): {"bife", "acebolado", "frigideira", "preparo rapido"},
        ("sopa", "caldo", "soup", "broth"): {"sopa", "caldo", "legume"},
        ("panela", "pressao", "cozido"): {"panela", "pressao", "cozido", "cozimento lento", "molho"},
        ("desfiada", "desfiar", "desmancha", "recheio", "shred", "shredded", "pulled"): {"desfiada", "desfiar", "recheio", "cozimento lento"},
        ("strogonoff", "strognoff", "estrogonofe", "stroganoff"): {"strogonoff", "tiras", "molho cremoso", "cremoso"},
        ("hamburguer", "burger", "hamburger"): {"hamburguer", "burger", "carne moida", "blend"},
    }

    for triggers, mapped_terms in intent_map.items():
        if any(trigger in normalized_query for trigger in triggers):
            terms.update(mapped_terms)

    return terms or set(normalized_query.split())


def _query_asks_for_main_protein(query: str) -> bool:
    normalized_query = _normalize(query)
    return any(term in normalized_query for term in ["carne", "beef", "meat", "bife", "steak", "churrasco", "barbecue", "bbq", "sopa", "soup", "panela", "strogonoff", "stroganoff", "hamburguer", "burger"])


def _is_product_only_query(query: str) -> bool:
    normalized_query = _normalize(query)
    recipe_terms = [
        "fazer",
        "preparar",
        "make",
        "cook",
        "prepare",
        "receita",
        "recipe",
        "churrasco",
        "barbecue",
        "bbq",
        "bife",
        "steak",
        "sopa",
        "soup",
        "panela",
        "strogonoff",
        "stroganoff",
        "strognoff",
        "hamburguer",
        "desfiada",
        "desfiar",
        "shred",
        "shredded",
    ]
    direct_purchase_terms = ["comprar", "buy", "only", "somente", "so", "apenas", "quero", "want"]
    ingredient_terms = [
        "cebola",
        "alho",
        "batata",
        "cenoura",
        "tomate",
        "sal grosso",
        "farofa",
        "cerveja",
        "beer",
        "pao de alho",
        "creme de leite",
        "batata palha",
    ]

    mentions_ingredient = any(term in normalized_query for term in ingredient_terms)
    mentions_direct_purchase = any(term in normalized_query for term in direct_purchase_terms)
    mentions_recipe = any(term in normalized_query for term in recipe_terms)
    mentions_people_count = _extract_people_count(query) is not None

    return mentions_ingredient and (mentions_direct_purchase or mentions_people_count) and not mentions_recipe


def _build_explanation(query: str, product: EnrichedCatalogDocument) -> str:
    metadata = product.metadata
    candidates = metadata.recipeIntents + metadata.preparationMethods + metadata.recommendedFor
    matches = [candidate for candidate in candidates if _has_shared_token(query, candidate)]

    if matches:
        return (
            f"Combina com {', '.join(matches[:2])}. "
            f"Textura esperada: {metadata.textureAfterCooking}."
        )

    return (
        f"Perfil recomendado para {', '.join(metadata.recommendedFor[:2])}. "
        f"Textura esperada: {metadata.textureAfterCooking}."
    )


def _build_suggested_quantity(
    query: str,
    product: EnrichedCatalogDocument,
    churrasco_protein_position: int | None = None,
) -> SuggestedQuantity | None:
    people = _extract_people_count(query)

    if people is None:
        return None

    metadata = product.metadata
    normalized_query = _normalize(query)
    normalized_name = _normalize(metadata.name)
    normalized_category = _normalize(metadata.category)
    is_churrasco = any(term in normalized_query for term in ["churrasco", "brasa", "grelha", "assar", "barbecue", "bbq", "grill"])

    if is_churrasco and _is_protein_category(metadata.category):
        total_kg = _round_to_step(people * 0.5, 0.5)
        specific_product_query = _query_mentions_specific_product(query, metadata.name)
        kg = total_kg if specific_product_query else _allocate_churrasco_meat(total_kg, churrasco_protein_position)
        return SuggestedQuantity(
            people=people,
            quantity=kg,
            unit="kg",
            label=f"{_format_number(kg)} kg",
            rationale=(
                "Estimativa de 500 g de carne por pessoa para este corte."
                if specific_product_query
                else "Cota deste corte dentro da estimativa total de 500 g de carne por pessoa."
            ),
        )

    if is_churrasco and "linguica" in normalized_name:
        kg = _round_to_step(people * 0.25, 0.5)
        return SuggestedQuantity(
            people=people,
            quantity=kg,
            unit="kg",
            label=f"{_format_number(kg)} kg",
            rationale="Estimativa de 250 g de linguiça por pessoa como complemento.",
        )

    if is_churrasco and "pao de alho" in normalized_name:
        packages = math.ceil(people * 0.5)
        return SuggestedQuantity(
            people=people,
            quantity=packages,
            unit="pacotes",
            label=f"{packages} pacotes",
            rationale="Estimativa de meio pacote de pão de alho por pessoa.",
        )

    if "cerveja" in normalized_name and (is_churrasco or _is_product_only_query(query) or any(term in normalized_query for term in ["cerveja", "beer"])):
        units = people * 3
        return SuggestedQuantity(
            people=people,
            quantity=units,
            unit="unidades",
            label=f"{units} unidades",
            rationale="Estimativa de 3 latas por pessoa adulta para harmonização.",
        )

    if is_churrasco and "farofa" in normalized_name:
        packages = _packages_for_weight(people * 50, metadata.weight)
        return SuggestedQuantity(
            people=people,
            quantity=packages,
            unit="pacotes",
            label=f"{packages} pacotes",
            rationale="Estimativa de 50 g de farofa por pessoa.",
        )

    if is_churrasco and "sal grosso" in normalized_name:
        packages = max(1, math.ceil(people / 15))
        return SuggestedQuantity(
            people=people,
            quantity=packages,
            unit="pacotes",
            label=f"{packages} pacote" if packages == 1 else f"{packages} pacotes",
            rationale="Um pacote costuma atender um churrasco pequeno ou médio.",
        )

    if is_churrasco and "tomate" in normalized_name:
        packages = _packages_for_weight(people * 100, metadata.weight)
        return SuggestedQuantity(
            people=people,
            quantity=packages,
            unit="pacotes",
            label=f"{packages} pacotes",
            rationale="Estimativa de 100 g por pessoa para vinagrete ou salada.",
        )

    if any(term in normalized_query for term in ["sopa", "soup", "caldo", "broth", "panela", "strogonoff", "strognoff", "stroganoff", "bife", "steak"]):
        return _suggest_recipe_quantity(people, product)

    return None


def _protein_positions_for_churrasco(
    query: str,
    products: list[EnrichedCatalogDocument],
) -> dict[str, int]:
    normalized_query = _normalize(query)

    if not any(term in normalized_query for term in ["churrasco", "brasa", "grelha", "assar", "barbecue", "bbq", "grill"]):
        return {}

    positions: dict[str, int] = {}
    for product in products:
        metadata = product.metadata
        normalized_category = _normalize(metadata.category)
        semantic_text = _normalize(
            " ".join(metadata.preparationMethods + metadata.recipeIntents + metadata.recommendedFor + metadata.tags)
        )

        if _is_protein_category(metadata.category) and any(term in semantic_text for term in ["churrasco", "grelha", "brasa"]):
            positions[product.id] = len(positions)

    return positions


def _allocate_churrasco_meat(total_kg: float, position: int | None) -> float:
    if position is None:
        return total_kg

    shares = [0.4, 0.35, 0.25]

    if position < len(shares):
        return _round_to_step(total_kg * shares[position], 0.5)

    return 0.5


def _query_mentions_specific_product(query: str, product_name: str) -> bool:
    normalized_query = _normalize(query)
    name_tokens = [
        token
        for token in _normalize(product_name).split()
        if len(token) > 3 and token not in {"bovina", "bovino", "carne", "tiras", "bifes"}
    ]
    return any(token in normalized_query for token in name_tokens)


def _mentions_chicken(normalized_query: str) -> bool:
    return any(term in normalized_query for term in ["frango", "chicken"])


def _mentions_beef(normalized_query: str) -> bool:
    return any(term in normalized_query for term in ["carne", "bovina", "bovino", "beef"])


def _suggest_recipe_quantity(people: int, product: EnrichedCatalogDocument) -> SuggestedQuantity | None:
    metadata = product.metadata
    normalized_name = _normalize(metadata.name)
    normalized_category = _normalize(metadata.category)

    if _is_protein_category(metadata.category):
        kg = _round_to_step(people * 0.2, 0.5)
        return SuggestedQuantity(
            people=people,
            quantity=kg,
            unit="kg",
            label=f"{_format_number(kg)} kg",
            rationale="Estimativa de 200 g de carne por pessoa em receita com acompanhamentos.",
        )

    per_person_grams = {
        "cebola": 40,
        "alho": 10,
        "batata": 120,
        "cenoura": 80,
        "tomate": 80,
        "creme de leite": 50,
        "batata palha": 25,
    }

    for term, grams in per_person_grams.items():
        if term in normalized_name:
            packages = _packages_for_weight(people * grams, metadata.weight)
            return SuggestedQuantity(
                people=people,
                quantity=packages,
                unit="pacotes",
                label=f"{packages} pacote" if packages == 1 else f"{packages} pacotes",
                rationale=f"Estimativa de {grams} g por pessoa para compor a receita.",
            )

    return None


def _extract_people_count(query: str) -> int | None:
    normalized_query = _normalize(query)
    match = re.search(r"(\d+)\s*(pessoas|pessoa|convidados|convidado|adultos|adulto|people|person|guests|guest|adults|adult)", normalized_query)

    if not match:
        return None

    people = int(match.group(1))
    return people if people > 0 else None


def _is_protein_category(category: str) -> bool:
    normalized_category = _normalize(category)
    return any(term in normalized_category for term in ["carne", "frango", "suino", "linguica"])


def _packages_for_weight(total_grams: float, package_weight: str) -> int:
    grams = _parse_weight_to_grams(package_weight)

    if grams is None or grams <= 0:
        return max(1, math.ceil(total_grams / 500))

    return max(1, math.ceil(total_grams / grams))


def _parse_weight_to_grams(weight: str) -> float | None:
    normalized_weight = _normalize(weight).replace(",", ".")
    match = re.search(r"(\d+(?:\.\d+)?)\s*(kg|g|ml|l)", normalized_weight)

    if not match:
        return None

    value = float(match.group(1))
    unit = match.group(2)

    if unit == "kg" or unit == "l":
        return value * 1000

    return value


def _round_to_step(value: float, step: float) -> float:
    return math.ceil(value / step) * step


def _format_number(value: float) -> str:
    if value.is_integer():
        return str(int(value))

    return str(value).replace(".", ",")


def _has_shared_token(left: str, right: str) -> bool:
    ignored = {"para", "quero", "fazer", "uma", "algo", "carne", "boa", "bom", "com"}
    left_tokens = {
        token
        for token in _normalize(left).split()
        if len(token) > 2 and token not in ignored
    }
    right_tokens = {
        token
        for token in _normalize(right).split()
        if len(token) > 2 and token not in ignored
    }
    return bool(left_tokens.intersection(right_tokens))


def _normalize(text: str) -> str:
    ascii_text = unicodedata.normalize("NFD", text.lower())
    without_accents = "".join(char for char in ascii_text if unicodedata.category(char) != "Mn")
    return without_accents.replace(",", " ")
