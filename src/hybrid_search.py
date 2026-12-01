"""Hybrid search (keyword + semantic embeddings) for HiveSpace Coworking."""

import json
import math
import re
from pathlib import Path
from typing import Any

from src.catalog import ALLOWED_TYPES, CatalogValidationError, load_catalog
from src.embeddings import DEFAULT_MODEL_NAME, embed_texts


def _tokenize(text: str) -> list[str]:
    """Extract lowercase alphanumeric tokens from text."""
    return re.findall(r"[a-z0-9]+", text.lower())


def load_embeddings_map(
    embeddings_path: str | Path = "data/embeddings.json",
) -> dict[str, list[float]]:
    """Load precomputed product embeddings keyed by product ID."""
    path = Path(embeddings_path)
    if not path.exists():
        raise CatalogValidationError(
            f"Embeddings file not found: {path}. Run 'python -m src.embeddings' first."
        )

    raw_text = path.read_text(encoding="utf-8").strip()
    if not raw_text:
        raise CatalogValidationError(f"Embeddings file is empty: {path}")

    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise CatalogValidationError(f"Invalid JSON in embeddings file: {exc.msg}") from exc

    if not isinstance(payload, dict) or not isinstance(payload.get("vectors_by_id"), dict):
        raise CatalogValidationError(
            "Embeddings JSON must be an object containing a 'vectors_by_id' mapping."
        )

    vectors_by_id: dict[str, list[float]] = {}
    expected_dim: int | None = None

    for pid, entry in payload["vectors_by_id"].items():
        if not isinstance(pid, str) or not pid.strip():
            raise CatalogValidationError("Embeddings map contains an empty or invalid product ID.")
        if not isinstance(entry, dict) or not isinstance(entry.get("embedding"), list):
            raise CatalogValidationError(
                f"Embedding entry for '{pid}' is missing a valid 'embedding' list."
            )

        vec = entry["embedding"]
        if len(vec) == 0 or not all(
            isinstance(x, (int, float)) and not isinstance(x, bool) for x in vec
        ):
            raise CatalogValidationError(f"Embedding vector for '{pid}' is empty or non-numeric.")

        if expected_dim is None:
            expected_dim = len(vec)
        elif len(vec) != expected_dim:
            raise CatalogValidationError(
                f"Embedding dimension mismatch for '{pid}': expected {expected_dim}, got {len(vec)}."
            )

        vectors_by_id[pid.strip()] = [float(x) for x in vec]

    return vectors_by_id


def compute_keyword_score(query: str, product: dict[str, Any]) -> float:
    """Compute a normalized [0.0, 1.0] lexical match score for a product."""
    query_tokens = set(_tokenize(query))
    if not query_tokens:
        return 0.0

    searchable_parts = [
        str(product.get("name", "")),
        str(product.get("short_description", "")),
        str(product.get("type", "")).replace("_", " "),
        str(product.get("billing_unit", "")).replace("_", " "),
        " ".join(str(a).replace("_", " ") for a in product.get("amenities", [])),
    ]
    doc_tokens = set(_tokenize(" ".join(searchable_parts)))
    if not doc_tokens:
        return 0.0

    overlap = len(query_tokens.intersection(doc_tokens))
    score = overlap / len(query_tokens)

    phrase = " ".join(_tokenize(query))
    haystack = " ".join(searchable_parts).lower()
    if phrase and phrase in haystack:
        score = min(1.0, score + 0.15)

    return round(min(1.0, max(0.0, score)), 6)


def compute_semantic_score(query_vec: list[float], doc_vec: list[float]) -> float:
    """Compute cosine similarity mapped to [0.0, 1.0] for two non-empty vectors."""
    if len(query_vec) != len(doc_vec) or len(query_vec) == 0:
        raise CatalogValidationError("Query and document embedding vectors must have equal non-zero length.")

    dot = sum(a * b for a, b in zip(query_vec, doc_vec))
    norm_q = math.sqrt(sum(a * a for a in query_vec))
    norm_d = math.sqrt(sum(b * b for b in doc_vec))

    if norm_q == 0.0 or norm_d == 0.0:
        return 0.0

    cosine = max(-1.0, min(1.0, dot / (norm_q * norm_d)))
    return round((cosine + 1.0) / 2.0, 6)


def hybrid_search(
    query: str,
    products: list[dict[str, Any]],
    vectors_by_id: dict[str, list[float]],
    top_k: int = 5,
    alpha: float = 0.65,
    product_type: str | None = None,
    min_capacity: int | None = None,
    max_price: float | None = None,
    model: Any = None,
    model_name: str = DEFAULT_MODEL_NAME,
) -> list[dict[str, Any]]:
    """Rank coworking listings using combined semantic embedding and keyword scores."""
    if not isinstance(query, str) or not query.strip():
        raise CatalogValidationError("Search query cannot be empty. Please enter a search phrase.")

    if not isinstance(products, list) or len(products) == 0:
        raise CatalogValidationError("Products list cannot be empty for hybrid search.")

    if not isinstance(vectors_by_id, dict) or len(vectors_by_id) == 0:
        raise CatalogValidationError("Embeddings map cannot be empty for hybrid search.")

    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) or not (0.0 <= float(alpha) <= 1.0):
        raise CatalogValidationError("Weight 'alpha' must be a number between 0.0 and 1.0.")

    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise CatalogValidationError("'top_k' must be an integer >= 1.")

    if product_type is not None and product_type not in ALLOWED_TYPES:
        raise CatalogValidationError(
            f"Invalid product_type '{product_type}'. Allowed: {', '.join(sorted(ALLOWED_TYPES))}."
        )

    if min_capacity is not None:
        if isinstance(min_capacity, bool) or not isinstance(min_capacity, int) or min_capacity < 1:
            raise CatalogValidationError("'min_capacity' must be an integer >= 1.")

    if max_price is not None:
        if isinstance(max_price, bool) or not isinstance(max_price, (int, float)) or max_price <= 0:
            raise CatalogValidationError("'max_price' must be a positive number.")

    query_vec = embed_texts([query.strip()], model=model, model_name=model_name)[0]
    alpha_val = float(alpha)

    ranked: list[dict[str, Any]] = []
    for product in products:
        pid = product["id"]
        if pid not in vectors_by_id:
            raise CatalogValidationError(
                f"Missing embedding for product '{pid}'. Re-run 'python -m src.embeddings'."
            )

        if product_type is not None and product["type"] != product_type:
            continue
        if min_capacity is not None and product["capacity"] < min_capacity:
            continue
        if max_price is not None and product["price"] > max_price:
            continue

        kw_score = compute_keyword_score(query, product)
        sem_score = compute_semantic_score(query_vec, vectors_by_id[pid])
        combined_score = round(alpha_val * sem_score + (1.0 - alpha_val) * kw_score, 6)

        ranked.append(
            {
                "id": pid,
                "name": product["name"],
                "type": product["type"],
                "price": product["price"],
                "billing_unit": product["billing_unit"],
                "capacity": product["capacity"],
                "keyword_score": kw_score,
                "semantic_score": sem_score,
                "hybrid_score": combined_score,
            }
        )

    ranked.sort(key=lambda item: item["hybrid_score"], reverse=True)
    return ranked[:top_k]


def main() -> None:
    sample_queries = [
        "quiet hot desk near a window",
        "private office for four with parking",
    ]
    try:
        catalog = load_catalog("data/products.json")
        vectors_by_id = load_embeddings_map("data/embeddings.json")
        for q in sample_queries:
            print(f"\nQuery: '{q}'")
            hits = hybrid_search(q, catalog["products"], vectors_by_id, top_k=3)
            for rank, hit in enumerate(hits, start=1):
                print(
                    f"  {rank}. {hit['id']} | {hit['name']} "
                    f"(hybrid={hit['hybrid_score']:.4f}, sem={hit['semantic_score']:.4f}, kw={hit['keyword_score']:.4f}) "
                    f"- PKR {hit['price']:,.0f} {hit['billing_unit']}"
                )
    except CatalogValidationError as exc:
        print(f"[ERROR] {exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()