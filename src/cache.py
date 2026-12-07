"""Embedding and search cache helpers with catalog version invalidation."""

import hashlib
import json
from typing import Any

from src.catalog import CatalogValidationError
from src.embeddings import DEFAULT_MODEL_NAME, embed_texts


def compute_catalog_version(
    products: list[dict[str, Any]],
    vectors_by_id: dict[str, list[float]],
    model_name: str = DEFAULT_MODEL_NAME,
) -> str:
    """Compute a deterministic fingerprint of catalog items and embedding vectors."""
    if not isinstance(products, list) or len(products) == 0:
        raise CatalogValidationError("Cannot compute catalog version from empty products.")
    if not isinstance(vectors_by_id, dict) or len(vectors_by_id) == 0:
        raise CatalogValidationError("Cannot compute catalog version from empty embeddings.")

    canonical_payload = {
        "model_name": model_name,
        "products": products,
        "vectors_by_id": {pid: vectors_by_id[pid] for pid in sorted(vectors_by_id)},
    }
    serialized = json.dumps(canonical_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(serialized).hexdigest()[:16]


class SearchCache:
    """In-memory cache for query embeddings and catalog-versioned search responses."""

    def __init__(self) -> None:
        self._query_embeddings: dict[tuple[str, str], list[float]] = {}
        self._search_results: dict[tuple[Any, ...], dict[str, Any]] = {}

    def get_query_embedding(
        self,
        query: str,
        model: Any = None,
        model_name: str = DEFAULT_MODEL_NAME,
    ) -> tuple[list[float], bool]:
        """Return (vector, cache_hit) for a normalized query string."""
        if not isinstance(query, str) or not query.strip():
            raise CatalogValidationError("Search query cannot be empty.")

        normalized_query = " ".join(query.strip().lower().split())
        key = (model_name, normalized_query)
        if key in self._query_embeddings:
            return list(self._query_embeddings[key]), True

        vector = embed_texts([query.strip()], model=model, model_name=model_name)[0]
        self._query_embeddings[key] = list(vector)
        return vector, False

    def get_search_response(self, cache_key: tuple[Any, ...]) -> dict[str, Any] | None:
        """Return a cached response copy if present, otherwise None."""
        cached = self._search_results.get(cache_key)
        if cached is None:
            return None
        return json.loads(json.dumps(cached))

    def set_search_response(self, cache_key: tuple[Any, ...], response: dict[str, Any]) -> None:
        """Store a deep copy of a search response."""
        self._search_results[cache_key] = json.loads(json.dumps(response))

    def clear(self) -> None:
        """Clear all cached query embeddings and search responses."""
        self._query_embeddings.clear()
        self._search_results.clear()