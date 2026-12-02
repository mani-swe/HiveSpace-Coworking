"""Unit tests for HiveSpace Coworking relevance evaluation."""

import json
import tempfile
import unittest
from pathlib import Path

from src.catalog import CatalogValidationError
from src.evaluate import evaluate_search, load_eval_queries, search_with_honest_notice


class _StubModel:
    """Deterministic stub encoder for offline evaluation tests."""

    def encode(self, texts, normalize_embeddings=True):
        vectors = []
        for text in texts:
            lower = text.lower()
            if "window" in lower or "quiet" in lower:
                vectors.append([1.0, 0.0, 0.0])
            elif "meeting" in lower or "boardroom" in lower or "whiteboard" in lower:
                vectors.append([0.0, 1.0, 0.0])
            else:
                vectors.append([0.0, 0.0, 1.0])
        return vectors


class EvaluateSearchTests(unittest.TestCase):
    def setUp(self):
        self.products = [
            {
                "id": "HS-001",
                "name": "Window Quiet Hot Desk Day Pass",
                "type": "day_pass",
                "short_description": "Quiet hot desk near a window.",
                "price": 1500.0,
                "billing_unit": "per_day",
                "capacity": 1,
                "amenities": ["window_seat", "quiet_zone"],
            },
            {
                "id": "HS-006",
                "name": "Glass Huddle Room (4 People)",
                "type": "meeting_room",
                "short_description": "Meeting room for 4 people with whiteboard.",
                "price": 2500.0,
                "billing_unit": "per_hour",
                "capacity": 4,
                "amenities": ["whiteboard", "4k_display"],
            },
            {
                "id": "HS-007",
                "name": "Strategy Boardroom with Projector (10 People)",
                "type": "meeting_room",
                "short_description": "Conference room seating 10 people with projector and whiteboard.",
                "price": 5000.0,
                "billing_unit": "per_hour",
                "capacity": 10,
                "amenities": ["projector", "whiteboard"],
            },
        ]
        self.vectors_by_id = {
            "HS-001": [1.0, 0.0, 0.0],
            "HS-006": [0.0, 0.9, 0.43588989],
            "HS-007": [0.0, 0.95, 0.3122499],
        }
        self.model = _StubModel()

    def test_honest_notice_for_six_person_meeting_room(self):
        outcome = search_with_honest_notice(
            query="meeting room for six with a whiteboard",
            products=self.products,
            vectors_by_id=self.vectors_by_id,
            top_k=3,
            model=self.model,
        )
        self.assertEqual(outcome["results"][0]["id"], "HS-007")
        self.assertIsNotNone(outcome["notice"])
        self.assertIn("No 6-person meeting room exists", outcome["notice"])
        self.assertIn("smallest hourly meeting room that fits 6", outcome["notice"])

    def test_evaluate_search_metrics_main_path(self):
        queries = [
            {
                "id": "Q-01",
                "query": "quiet desk near a window",
                "expected_top_id": "HS-001",
                "relevant_ids": ["HS-001"],
            },
            {
                "id": "Q-08",
                "query": "meeting room for six with a whiteboard",
                "expected_top_id": "HS-007",
                "relevant_ids": ["HS-007", "HS-006"],
            },
        ]
        report = evaluate_search(
            eval_queries=queries,
            products=self.products,
            vectors_by_id=self.vectors_by_id,
            top_k=3,
            model=self.model,
        )
        self.assertEqual(report["total_queries"], 2)
        self.assertEqual(report["hit_at_1"], 1.0)
        self.assertEqual(report["mrr"], 1.0)

    def test_missing_or_empty_eval_file_raises_validation_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing = Path(tmp_dir) / "missing.json"
            with self.assertRaises(CatalogValidationError):
                load_eval_queries(missing)

            empty = Path(tmp_dir) / "empty.json"
            empty.write_text("", encoding="utf-8")
            with self.assertRaises(CatalogValidationError):
                load_eval_queries(empty)

    def test_unknown_expected_product_id_raises_validation_error(self):
        bad_queries = [
            {
                "id": "Q-BAD",
                "query": "quiet desk",
                "expected_top_id": "HS-999",
                "relevant_ids": ["HS-999"],
            }
        ]
        with self.assertRaises(CatalogValidationError):
            evaluate_search(
                eval_queries=bad_queries,
                products=self.products,
                vectors_by_id=self.vectors_by_id,
                model=self.model,
            )

    def test_load_real_eval_queries_json(self):
        path = Path("data/eval_queries.json")
        if path.exists():
            queries = load_eval_queries(path)
            self.assertEqual(len(queries), 10)
            json.dumps(queries)


if __name__ == "__main__":
    unittest.main()