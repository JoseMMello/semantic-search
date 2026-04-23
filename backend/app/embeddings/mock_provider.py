import math
import re
import unicodedata


DIMENSIONS = [
    ["panela", "pressao", "ensopado", "cozido", "molho", "caseiro", "stew", "pressure cooker", "sauce", "homemade"],
    ["cozimento lento", "cozimento prolongado", "longo", "prolongado", "colageno", "slow cooking", "braised", "long cook"],
    ["churrasco", "grelha", "grelhar", "brasa", "assado rapido", "barbecue", "bbq", "grill", "grilled"],
    ["bife", "frigideira", "milanesa", "preparo rapido", "rapido", "steak", "pan fry", "quick meal"],
    ["sopa", "caldo", "legumes", "inverno", "soup", "broth", "vegetables"],
    ["desfiar", "desfiada", "recheio", "fibrosa", "shred", "shredded", "pulled", "filling"],
    ["macia", "macio", "suculenta", "saborosa", "tender", "soft", "juicy"],
    ["magra", "magro", "carne moida", "moido", "lean", "ground beef", "minced"],
    ["cebola", "alho", "acebolado", "refogado", "tempero", "base aromatica", "onion", "garlic", "seasoning", "sauteed"],
    ["batata", "cenoura", "tomate", "legume", "hortifruti", "vinagrete", "potato", "carrot", "tomato", "vegetable", "vinaigrette"],
    ["sal grosso", "carvao", "pao de alho", "farofa", "cerveja", "harmonizacao", "coarse salt", "charcoal", "garlic bread", "beer"],
    ["strogonoff", "stroganoff", "creme de leite", "batata palha", "cremoso", "carne em tiras", "cream", "potato sticks", "creamy", "beef strips"],
    ["hamburguer", "burger", "pao brioche", "cheddar", "bacon", "picles", "hamburger", "brioche bun", "pickles"],
    ["frango", "peito de frango", "file de frango", "frango em cubos", "carne branca", "chicken", "chicken breast", "chicken cubes", "white meat"],
]

SYNONYMS = {
    "carne de panela": "panela pressao cozido molho cozimento lento preparo longo",
    "beef stew": "panela pressao cozido molho cozimento lento preparo longo stew sauce",
    "stew meat": "panela pressao cozido molho cozimento lento stew meat",
    "cozinhar na panela": "panela pressao ensopado cozido",
    "bife acebolado": "bife cebola alho acebolado frigideira refogado preparo rapido",
    "onion steak": "bife cebola alho acebolado frigideira steak onion garlic",
    "steak with onions": "bife cebola alho acebolado frigideira steak onion garlic",
    "bife com cebola": "bife cebola alho acebolado frigideira",
    "carne boa para churrasco": "churrasco grelha brasa suculenta sal grosso carvao pao de alho farofa cerveja",
    "para churrasco": "churrasco grelha brasa sal grosso carvao pao de alho farofa cerveja",
    "fazer churrasco": "churrasco grelha brasa sal grosso carvao pao de alho farofa cerveja",
    "barbecue": "churrasco grelha brasa sal grosso carvao pao de alho farofa cerveja bbq grill beer",
    "bbq": "churrasco grelha brasa sal grosso carvao pao de alho farofa cerveja bbq grill beer",
    "meat for barbecue": "churrasco grelha brasa carne suculenta bbq grill",
    "algo para desfiar": "desfiar desfiada recheio cozimento lento",
    "carne para desfiar": "desfiar desfiada recheio cozimento lento",
    "something to shred": "desfiar desfiada recheio cozimento lento shredded pulled",
    "meat to shred": "desfiar desfiada recheio cozimento lento shredded pulled",
    "carne macia para bife": "bife macia preparo rapido",
    "tender steak": "bife macia preparo rapido tender steak",
    "fazer sopa": "sopa caldo legumes panela batata cenoura tomate cebola alho",
    "carne para sopa": "sopa caldo legumes panela batata cenoura tomate cebola alho",
    "sopa de carne": "sopa caldo legumes musculo batata cenoura tomate cebola alho",
    "make soup": "sopa caldo legumes panela batata cenoura tomate cebola alho soup broth vegetables",
    "beef soup": "sopa caldo legumes musculo batata cenoura tomate cebola alho beef soup",
    "fazer strogonoff": "strogonoff carne em tiras frango em cubos creme de leite batata palha cremoso",
    "fazer strognoff": "strogonoff carne em tiras frango em cubos creme de leite batata palha cremoso",
    "strogonoff de carne": "strogonoff carne bovina carne em tiras creme de leite batata palha cremoso",
    "strognoff de carne": "strogonoff carne bovina carne em tiras creme de leite batata palha cremoso",
    "carne para strogonoff": "strogonoff carne bovina carne em tiras creme de leite batata palha cremoso",
    "carne para strognoff": "strogonoff carne bovina carne em tiras creme de leite batata palha cremoso",
    "strogonoff de frango": "strogonoff frango peito de frango frango em cubos carne branca creme de leite batata palha cremoso",
    "strognoff de frango": "strogonoff frango peito de frango frango em cubos carne branca creme de leite batata palha cremoso",
    "frango para strogonoff": "strogonoff frango peito de frango frango em cubos creme de leite batata palha cremoso",
    "frango para strognoff": "strogonoff frango peito de frango frango em cubos creme de leite batata palha cremoso",
    "beef stroganoff": "strogonoff carne bovina carne em tiras creme de leite batata palha cremoso beef strips",
    "chicken stroganoff": "strogonoff frango peito de frango frango em cubos creme de leite batata palha cremoso chicken",
    "beer for": "cerveja beer harmonizacao churrasco",
    "beer to serve": "cerveja beer harmonizacao churrasco",
    "fazer hamburguer": "hamburguer burger carne moida pao brioche cheddar bacon picles",
    "hamburguer artesanal": "hamburguer burger carne moida pao brioche cheddar bacon picles",
}


class MockEmbeddingProvider:
    def embed(self, text: str) -> list[float]:
        normalized_text = _expand_synonyms(text)
        vector = [
            sum(_count_occurrences(normalized_text, _normalize(term)) for term in terms)
            for terms in DIMENSIONS
        ]
        fallback = _hash_text_to_small_vector(normalized_text, len(DIMENSIONS))
        return _normalize_vector([value + fallback[index] * 0.05 for index, value in enumerate(vector)])


def _expand_synonyms(text: str) -> str:
    normalized_text = _normalize(text)
    expansions = [expansion for phrase, expansion in SYNONYMS.items() if _normalize(phrase) in normalized_text]
    return _normalize(f"{text} {' '.join(expansions)}")


def _normalize(text: str) -> str:
    ascii_text = unicodedata.normalize("NFD", text.lower())
    without_accents = "".join(char for char in ascii_text if unicodedata.category(char) != "Mn")
    return re.sub(r"\s+", " ", without_accents)


def _count_occurrences(text: str, term: str) -> int:
    return text.count(term)


def _hash_text_to_small_vector(text: str, size: int) -> list[float]:
    vector = [0.0] * size
    if not text:
        return vector

    for char in text:
        vector[ord(char) % size] += 1 / len(text)

    return vector


def _normalize_vector(vector: list[float]) -> list[float]:
    magnitude = math.sqrt(sum(value * value for value in vector))
    if magnitude == 0:
        return vector

    return [value / magnitude for value in vector]
