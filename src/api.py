"""Application service layer for HiveSpace Coworking search and space lookup."""

from typing import Any

from src.cache import SearchCache, compute_catalog_version
from src.catalog import ALLOWED_TYPES, CatalogValidationError, load_catalog
from src.embeddings import DEFAULT_MODEL_NAME
from src.evaluate import search_with_honest_notice
from src.hybrid_search import load_embeddings_map


def get_space_by_id(
    space_id: str,
    products: list[dict[str, Any]] | None = None,
    catalog_path: str = "data/products.json",
) -> dict[str, Any]:
    """Fetch a single HiveSpace coworking listing by its product ID."""
    if not isinstance(space_id, str) or not space_id.strip():
        raise CatalogValidationError("Space ID cannot be empty. Provide a valid ID like 'HS-001'.")

    clean_id = space_id.strip()
    items = products if products is not None else load_catalog(catalog_path)["products"]

    for item in items:
        if item.get("id") == clean_id:
            return dict(item)

    raise CatalogValidationError(f"Space not found for ID '{clean_id}'.")


def search_spaces(
    query: str,
    product_type: str | None = None,
    min_capacity: int | None = None,
    max_price: float | None = None,
    top_k: int = 5,
    alpha: float = 0.65,
    products: list[dict[str, Any]] | None = None,
    vectors_by_id: dict[str, list[float]] | None = None,
    cache: SearchCache | None = None,
    model: Any = None,
    model_name: str = DEFAULT_MODEL_NAME,
    catalog_path: str = "data/products.json",
    embeddings_path: str = "data/embeddings.json",
) -> dict[str, Any]:
    """Search HiveSpace listings with optional filters, honest notices, and caching."""
    if not isinstance(query, str) or not query.strip():
        raise CatalogValidationError("Search query cannot be empty. Please enter a search phrase.")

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

    catalog_items = products if products is not None else load_catalog(catalog_path)["products"]
    vectors = vectors_by_id if vectors_by_id is not None else load_embeddings_map(embeddings_path)
    active_cache = cache if cache is not None else SearchCache()

    version = compute_catalog_version(catalog_items, vectors, model_name=model_name)
    normalized_query = " ".join(query.strip().lower().split())

    _, query_emb_hit = active_cache.get_query_embedding(
        query=query,
        model=model,
        model_name=model_name,
    )

    search_key = (
        version,
        normalized_query,
        product_type,
        min_capacity,
        float(max_price) if max_price is not None else None,
        top_k,
        round(float(alpha), 6),
    )

    cached_response = active_cache.get_search_response(search_key)
    if cached_response is not None:
        cached_response["cache"] = {
            "catalog_version": version,
            "query_embedding_hit": query_emb_hit,
            "search_result_hit": True,
        }
        return cached_response

    honest_out = search_with_honest_notice(
        query=query.strip(),
        products=catalog_items,
        vectors_by_id=vectors,
        top_k=max(top_k, 5),
        alpha=float(alpha),
        model=model,
        model_name=model_name,
    )

    filtered_results: list[dict[str, Any]] = []
    product_map = {p["id"]: p for p in catalog_items}

    for hit in honest_out["results"]:
        prod = product_map.get(hit["id"])
        if prod is None:
            continue
        if product_type is not None and prod["type"] != product_type:
            continue
        if min_capacity is not None and prod["capacity"] < min_capacity:
            continue
        if max_price is not None and prod["price"] > max_price:
            continue
        filtered_results.append(hit)
        if len(filtered_results) >= top_k:
            break

    response = {
        "query": query.strip(),
        "applied_filters": {
            "product_type": product_type,
            "min_capacity": min_capacity,
            "max_price": float(max_price) if max_price is not None else None,
        },
        "cache": {
            "catalog_version": version,
            "query_embedding_hit": query_emb_hit,
            "search_result_hit": False,
        },
        "notice": honest_out["notice"],
        "count": len(filtered_results),
        "results": filtered_results,
    }

    active_cache.set_search_response(search_key, response)
    return response


def main() -> None:
    try:
        shared_cache = SearchCache()
        first = search_spaces("private office for four with parking", cache=shared_cache)
        second = search_spaces("private office for four with parking", cache=shared_cache)
        space = get_space_by_id("HS-008")

        print(f"First call search_result_hit={first['cache']['search_result_hit']}, count={first['count']}")
        print(f"Second call search_result_hit={second['cache']['search_result_hit']}, count={second['count']}")
        print(f"Fetched space by ID: {space['id']} -> {space['name']} (PKR {space['price']:,.0f} {space['billing_unit']})")
    except CatalogValidationError as exc:
        print(f"[ERROR] {exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()