import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.app.catalog.models import EnrichedCatalogDocument
from backend.app.catalog.repository import CatalogRepository
from backend.app.embeddings.mock_provider import MockEmbeddingProvider
from backend.app.embeddings.openai_provider import OpenAIEmbeddingProvider
from backend.app.search.service import (
    ProductIndexerService,
    ProductSearchResult,
    ProductSearchService,
)
from backend.app.semantic.enrichment_service import SemanticEnrichmentService
from backend.app.vector.qdrant_store import QdrantVectorStore
from backend.app.vector.store import InMemoryVectorStore


class SearchRequest(BaseModel):
    query: str = Field(min_length=2)
    limit: int = Field(default=6, ge=1, le=20)


class SearchResponse(BaseModel):
    query: str
    results: list[ProductSearchResult]


class IndexResponse(BaseModel):
    indexed: int
    products: list[EnrichedCatalogDocument]


catalog_repository = CatalogRepository()
enrichment_service = SemanticEnrichmentService()
embedding_provider = (
    OpenAIEmbeddingProvider()
    if os.getenv("EMBEDDING_PROVIDER", "mock").lower() == "openai"
    else MockEmbeddingProvider()
)
vector_store = (
    QdrantVectorStore[EnrichedCatalogDocument]()
    if os.getenv("VECTOR_STORE", "memory").lower() == "qdrant"
    else InMemoryVectorStore[EnrichedCatalogDocument]()
)
indexer_service = ProductIndexerService(
    catalog_repository=catalog_repository,
    enrichment_service=enrichment_service,
    embedding_provider=embedding_provider,
    vector_store=vector_store,
)
search_service = ProductSearchService(
    embedding_provider=embedding_provider,
    vector_store=vector_store,
)

app = FastAPI(
    title="POC Busca Semantica de Carnes",
    description="API semantica para recomendar cortes por intencao culinaria.",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_indexed = False


@app.get("/health")
def health() -> dict[str, bool | str]:
    return {
        "status": "ok",
        "indexed": _indexed,
        "embeddingProvider": type(embedding_provider).__name__,
        "vectorStore": type(vector_store).__name__,
    }


@app.get("/products")
def get_products() -> dict[str, list]:
    return {"products": catalog_repository.list_products()}


@app.post("/index-products", response_model=IndexResponse)
def index_products() -> IndexResponse:
    global _indexed
    indexed, products = indexer_service.index_products()
    _indexed = True
    return IndexResponse(indexed=indexed, products=products)


@app.post("/search", response_model=SearchResponse)
def search_products(payload: SearchRequest) -> SearchResponse:
    global _indexed
    if not _indexed:
        indexer_service.index_products()
        _indexed = True

    results = search_service.search(payload.query, payload.limit)
    return SearchResponse(query=payload.query, results=results)
