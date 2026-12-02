"""Relevance evaluation suite for HiveSpace Coworking hybrid search."""

import json
import re
from pathlib import Path
from typing import Any

from src.catalog import CatalogValidationError, load_catalog
from src.embeddings import DEFAULT_MODEL_NAME
from src.hybrid_search import hybrid_search, load_embeddings_map

NUMBER_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "twenty": 20,
    "thirty": 30,
}


def extract_requested_capacity(query: str) -> int | None:
    """Extract requested group size if the query specifies a room/office capacity."""
    lower = query.lower()
    if "hour" in lower and not any(
        term in lower for term in ("meeting room", "boardroom", "office", "workshop", "people", "person")
    ):
        return None

    digit_match = re.search(r"\b(\d+)\s*(?:people|person|seats|seat)?\b", lower)
    if digit_match and "hour" not in lower[digit_match.start() : digit_match.end() + 6]:
        return int(digit_match.group(1))

    for word, val in NUMBER_WORDS.items():
        if re.search(rf"\b{word}\b", lower) and not re.search(rf"\b{word}\s+hours?\b", lower):
            return val

    return None


def search_with_honest_notice(
    query: str,
    products: list[dict[str, Any]],
    vectors_by_id: dict[str, list[float]],
    top_k: int = 3,
    alpha: float = 0.65,
    model: Any = None,
    model_name: str = DEFAULT_MODEL_NAME,
) -> dict[str, Any]:
    """Run hybrid search and attach an honest notice when no exact capacity match exists."""
    hits = hybrid_search(
        query=query,
        products=products,
        vectors_by_id=vectors_by_id,
        top_k=max(top_k, 5),
        alpha=alpha,
        model=model,
        model_name=model_name,
    )

    lower = query.lower()
    requested_cap = extract_requested_capacity(query)
    wants_meeting_room = "meeting room" in lower or "boardroom" in lower
    wants_whiteboard = "whiteboard" in lower

    notice: str | None = None
    if wants_meeting_room and requested_cap is not None:
        exact_rooms = [
            p
            for p in products
            if p["type"] == "meeting_room"
            and p["capacity"] == requested_cap
            and (not wants_whiteboard or "whiteboard" in p.get("amenities", []))
        ]
        if not exact_rooms:
            qualifying_rooms = sorted(
                [
                    p
                    for p in products
                    if p["type"] == "meeting_room"
                    and p["capacity"] >= requested_cap
                    and (not wants_whiteboard or "whiteboard" in p.get("amenities", []))
                ],
                key=lambda p: p["capacity"],
            )
            if qualifying_rooms:
                best = qualifying_rooms[0]
                scored_by_id = {h["id"]: h for h in hits}
                best_hit = scored_by_id.get(best["id"])
                if best_hit is not None:
                    remaining = [h for h in hits if h["id"] != best["id"]]
                    hits = [best_hit] + remaining

                feature_text = " with a whiteboard" if wants_whiteboard else ""
                notice = (
                    f"No {requested_cap}-person meeting room exists at HiveSpace. "
                    f"{best['name']} ({best['id']}, PKR {best['price']:,.0f}/{best['billing_unit'].replace('per_', '')}) "
                    f"is the smallest hourly meeting room that fits {requested_cap}{feature_text}; "
                    f"smaller meeting rooms or monthly private offices are listed as alternatives."
                )

    return {
        "query": query,
        "notice": notice,
        "results": hits[:top_k],
    }


def load_eval_queries(eval_path: str | Path = "data/eval_queries.json") -> list[dict[str, Any]]:
    """Load and validate the ground truth relevance judgment set."""
    path = Path(eval_path)
    if not path.exists():
        raise CatalogValidationError(f"Evaluation file not found: {path}")

    raw_text = path.read_text(encoding="utf-8").strip()
    if not raw_text:
        raise CatalogValidationError(f"Evaluation file is empty: {path}")

    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise CatalogValidationError(f"Invalid JSON in evaluation file: {exc.msg}") from exc

    if not isinstance(payload, dict) or not isinstance(payload.get("queries"), list):
        raise CatalogValidationError("Evaluation JSON must contain a 'queries' list.")

    queries = payload["queries"]
    if len(queries) == 0:
        raise CatalogValidationError("Evaluation queries list cannot be empty.")

    validated: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for idx, item in enumerate(queries):
        if not isinstance(item, dict):
            raise CatalogValidationError(f"Evaluation entry at index {idx} must be an object.")

        qid = item.get("id")
        query_text = item.get("query")
        expected_top_id = item.get("expected_top_id")
        relevant_ids = item.get("relevant_ids")

        if not isinstance(qid, str) or not qid.strip():
            raise CatalogValidationError(f"Evaluation entry at index {idx} has an invalid 'id'.")
        if qid in seen_ids:
            raise CatalogValidationError(f"Duplicate evaluation query ID: '{qid}'.")
        seen_ids.add(qid)

        if not isinstance(query_text, str) or not query_text.strip():
            raise CatalogValidationError(f"Evaluation query '{qid}' cannot be empty.")
        if not isinstance(expected_top_id, str) or not expected_top_id.strip():
            raise CatalogValidationError(f"Evaluation query '{qid}' must have 'expected_top_id'.")
        if (
            not isinstance(relevant_ids, list)
            or len(relevant_ids) == 0
            or not all(isinstance(r, str) and r.strip() for r in relevant_ids)
        ):
            raise CatalogValidationError(
                f"Evaluation query '{qid}' must have a non-empty list of string 'relevant_ids'."
            )

        validated.append(item)

    return validated


def evaluate_search(
    eval_queries: list[dict[str, Any]],
    products: list[dict[str, Any]],
    vectors_by_id: dict[str, list[float]],
    top_k: int = 3,
    alpha: float = 0.65,
    model: Any = None,
    model_name: str = DEFAULT_MODEL_NAME,
) -> dict[str, Any]:
    """Evaluate hybrid search across all ground truth queries and compute Hit@1, Hit@K, and MRR."""
    if not isinstance(eval_queries, list) or len(eval_queries) == 0:
        raise CatalogValidationError("Evaluation queries list cannot be empty.")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise CatalogValidationError("'top_k' must be an integer >= 1.")

    valid_product_ids = {p["id"] for p in products}
    total = len(eval_queries)
    hit_at_1 = 0
    hit_at_k = 0
    reciprocal_ranks: list[float] = []
    per_query: list[dict[str, Any]] = []

    for item in eval_queries:
        expected_top = item["expected_top_id"]
        if expected_top not in valid_product_ids:
            raise CatalogValidationError(
                f"Evaluation query '{item['id']}' references unknown product ID '{expected_top}'."
            )

        outcome = search_with_honest_notice(
            query=item["query"],
            products=products,
            vectors_by_id=vectors_by_id,
            top_k=top_k,
            alpha=alpha,
            model=model,
            model_name=model_name,
        )
        returned_ids = [r["id"] for r in outcome["results"]]
        relevant_set = set(item["relevant_ids"])

        top1_match = len(returned_ids) > 0 and returned_ids[0] == expected_top
        topk_match = any(rid in relevant_set for rid in returned_ids)

        if top1_match:
            hit_at_1 += 1
        if topk_match:
            hit_at_k += 1

        rr = 0.0
        for rank_idx, rid in enumerate(returned_ids, start=1):
            if rid == expected_top:
                rr = 1.0 / rank_idx
                break
        reciprocal_ranks.append(rr)

        per_query.append(
            {
                "id": item["id"],
                "query": item["query"],
                "expected_top_id": expected_top,
                "actual_top_id": returned_ids[0] if returned_ids else None,
                "returned_ids": returned_ids,
                "top1_hit": top1_match,
                "topk_hit": topk_match,
                "reciprocal_rank": round(rr, 4),
                "notice": outcome["notice"],
            }
        )

    return {
        "total_queries": total,
        "top_k": top_k,
        "alpha": alpha,
        "hit_at_1": round(hit_at_1 / total, 4),
        "hit_at_k": round(hit_at_k / total, 4),
        "mrr": round(sum(reciprocal_ranks) / total, 4),
        "details": per_query,
    }


def main() -> None:
    try:
        catalog = load_catalog("data/products.json")
        vectors_by_id = load_embeddings_map("data/embeddings.json")
        queries = load_eval_queries("data/eval_queries.json")

        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(DEFAULT_MODEL_NAME)
        report = evaluate_search(
            eval_queries=queries,
            products=catalog["products"],
            vectors_by_id=vectors_by_id,
            top_k=3,
            alpha=0.65,
            model=model,
        )

        print(
            f"Evaluated {report['total_queries']} queries "
            f"(Hit@1={report['hit_at_1']:.2%}, Hit@{report['top_k']}={report['hit_at_k']:.2%}, MRR={report['mrr']:.4f}):"
        )
        for row in report["details"]:
            status = "PASS" if row["top1_hit"] else "MISS"
            print(
                f"  [{status}] {row['id']} | '{row['query']}' -> "
                f"expected={row['expected_top_id']}, got={row['actual_top_id']} (top3={row['returned_ids']})"
            )
            if row["notice"]:
                print(f"         Notice: {row['notice']}")
    except CatalogValidationError as exc:
        print(f"[ERROR] {exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()