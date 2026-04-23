import math
from dataclasses import dataclass
from typing import Generic, TypeVar


Metadata = TypeVar("Metadata")


@dataclass(frozen=True)
class VectorDocument(Generic[Metadata]):
    id: str
    vector: list[float]
    metadata: Metadata


@dataclass(frozen=True)
class VectorSearchResult(Generic[Metadata]):
    id: str
    vector: list[float]
    metadata: Metadata
    score: float


class InMemoryVectorStore(Generic[Metadata]):
    def __init__(self) -> None:
        self._documents: dict[str, VectorDocument[Metadata]] = {}

    def upsert(self, documents: list[VectorDocument[Metadata]]) -> None:
        for document in documents:
            self._documents[document.id] = document

    def search(self, query_vector: list[float], limit: int) -> list[VectorSearchResult[Metadata]]:
        results = [
            VectorSearchResult(
                id=document.id,
                vector=document.vector,
                metadata=document.metadata,
                score=_cosine_similarity(query_vector, document.vector),
            )
            for document in self._documents.values()
        ]
        return sorted(results, key=lambda result: result.score, reverse=True)[:limit]


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    length = min(len(left), len(right))
    dot = sum(left[index] * right[index] for index in range(length))
    left_magnitude = math.sqrt(sum(left[index] * left[index] for index in range(length)))
    right_magnitude = math.sqrt(sum(right[index] * right[index] for index in range(length)))

    if left_magnitude == 0 or right_magnitude == 0:
        return 0.0

    return dot / (left_magnitude * right_magnitude)
