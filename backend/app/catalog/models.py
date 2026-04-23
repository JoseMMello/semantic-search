from typing import Literal

from pydantic import BaseModel


class ProductMetadata(BaseModel):
    externalId: str
    name: str
    category: str
    brand: str
    weight: str
    price: float
    availability: bool
    preparationMethods: list[str]
    recipeIntents: list[str]
    textureAfterCooking: str
    recommendedFor: list[str]
    notRecommendedFor: list[str]
    tags: list[str]


class CatalogDocument(BaseModel):
    id: str
    document: str
    metadata: ProductMetadata


class EnrichedCatalogDocument(CatalogDocument):
    vectorText: str
    semanticSource: Literal["metadata", "document"]
