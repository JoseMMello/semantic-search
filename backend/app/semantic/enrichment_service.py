from backend.app.catalog.models import CatalogDocument, EnrichedCatalogDocument, ProductMetadata


class SemanticEnrichmentService:
    def enrich(self, product: CatalogDocument) -> EnrichedCatalogDocument:
        return EnrichedCatalogDocument(
            id=product.id,
            document=product.document,
            metadata=product.metadata,
            vectorText=self.build_vector_text(product.metadata),
            semanticSource="metadata",
        )

    def build_vector_text(self, metadata: ProductMetadata) -> str:
        return "\n".join(
            [
                f"Produto: {metadata.name}",
                f"Categoria: {metadata.category}",
                f"Marca: {metadata.brand}",
                f"Peso: {metadata.weight}",
                f"Tags: {', '.join(metadata.tags)}",
                f"Metodos de preparo: {', '.join(metadata.preparationMethods)}",
                f"Intencoes culinarias: {', '.join(metadata.recipeIntents)}",
                f"Textura esperada apos preparo: {metadata.textureAfterCooking}",
                f"Recomendado para: {', '.join(metadata.recommendedFor)}",
                f"Nao recomendado para: {', '.join(metadata.notRecommendedFor)}",
            ]
        )
