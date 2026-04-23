import os
import uuid
from typing import Generic, TypeVar

from backend.app.catalog.models import EnrichedCatalogDocument
from backend.app.vector.store import VectorDocument, VectorSearchResult


Metadata = TypeVar("Metadata", bound=EnrichedCatalogDocument)


class QdrantVectorStore(Generic[Metadata]):
    def __init__(self) -> None:
        from qdrant_client import QdrantClient

        self.collection_name = os.getenv("QDRANT_COLLECTION", "products")
        self.client = QdrantClient(url=os.getenv("QDRANT_URL", "http://localhost:6333"))

    def upsert(self, documents: list[VectorDocument[Metadata]]) -> None:
        if not documents:
            return

        self._ensure_collection(vector_size=len(documents[0].vector))

        from qdrant_client.models import PointStruct

        points = [
            PointStruct(
                id=_stable_point_id(document.id),
                vector=document.vector,
                payload={
                    "original_id": document.id,
                    "product": document.metadata.model_dump(mode="json"),
                },
            )
            for document in documents
        ]

        self.client.upsert(collection_name=self.collection_name, points=points)

    def search(self, query_vector: list[float], limit: int) -> list[VectorSearchResult[Metadata]]:
        points = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=limit,
            with_payload=True,
        ).points

        results: list[VectorSearchResult[Metadata]] = []
        for point in points:
            payload = point.payload or {}
            product_payload = payload.get("product")

            if not product_payload:
                continue

            product = EnrichedCatalogDocument.model_validate(product_payload)
            results.append(
                VectorSearchResult(
                    id=product.id,
                    vector=[],
                    metadata=product,  # type: ignore[arg-type]
                    score=point.score,
                )
            )

        return results

    def _ensure_collection(self, vector_size: int) -> None:
        from qdrant_client.models import Distance, VectorParams

        if self.client.collection_exists(self.collection_name):
            return

        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )


def _stable_point_id(value: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"meat-semantic-search:{value}"))
