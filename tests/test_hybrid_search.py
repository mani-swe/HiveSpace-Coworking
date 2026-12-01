"""Unit tests for HiveSpace Coworking hybrid search."""

import json
import tempfile
import unittest
from pathlib import Path

from src.catalog import CatalogValidationError
from src.hybrid_search import (
    compute_keyword_score,
    compute_semantic_score,
    hybrid_search,
    load_embeddings_map,
)


class _DummyModel:
    """Deterministic stub model for fast offline unit tests."""

    def encode(self, texts, normalize_embeddings=True):
        vectors = []
        for text in texts:
            lower = text.lower()
            if "window" in lower or "hot desk" in lower:
                vectors.append([1.0, 0.0, 0.0])
            elif "four" in lower or "parking" in lower:
                vectors.append([0.0, 1.0, 0.0])
            else:
                vectors.append([0.0, 0.0, 1.0])
        return vectors


class HybridSearchTests(unittest.TestCase):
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
                "id": "HS-008",
                "name": "Private Office for Four with Parking",
                "type": "private_office",
                "short_description": "Private office for four with parking.",
                "price": 85000.0,
                "billing_unit": "per_month",
                "capacity": 4,
                "amenities": ["private_room", "parking_access"],
            },
            {
                "id": "HS-009",
                "name": "Growth Team Suite with Parking",
                "type": "private_office",
                "short_description": "Team suite for eight with parking.",
                "price": 160000.0,
                "billing_unit": "per_month",
                "capacity": 8,
                "amenities": ["private_room", "parking_access"],
            },
        ]
        self.vectors_by_id = {
            "HS-001": [1.0, 0.0, 0.0],
            "HS-008": [0.0, 1.0, 0.0],
            "HS-009": [0.0, 0.7, 0.71414284],
        }
        self.model = _DummyModel()

    def test_hybrid_search_ranking_and_score_merge(self):
        results = hybrid_search(
            "private office for four with parking",
            self.products,
            self.vectors_by_id,
            top_k=2,
            alpha=0.65,
            model=self.model,
        )
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["id"], "HS-008")
        self.assertGreater(results[0]["hybrid_score"], results[1]["hybrid_score"])

    def test_filters_by_type_capacity_and_max_price(self):
        results = hybrid_search(
            "parking",
            self.products,
            self.vectors_by_id,
            top_k=5,
            product_type="private_office",
            min_capacity=4,
            max_price=100000.0,
            model=self.model,
        )
        self.assertEqual([item["id"] for item in results], ["HS-008"])

    def test_keyword_and_semantic_score_bounds(self):
        kw = compute_keyword_score("window quiet desk", self.products[0])
        sem = compute_semantic_score([1.0, 0.0, 0.0], [1.0, 0.0, 0.0])
        self.assertGreaterEqual(kw, 0.0)
        self.assertLessEqual(kw, 1.0)
        self.assertEqual(sem, 1.0)

    def test_empty_query_raises_validation_error(self):
        with self.assertRaises(CatalogValidationError):
            hybrid_search("   ", self.products, self.vectors_by_id, model=self.model)

    def test_invalid_alpha_or_missing_embedding_raises_validation_error(self):
        with self.assertRaises(CatalogValidationError):
            hybrid_search(
                "parking",
                self.products,
                self.vectors_by_id,
                alpha=1.5,
                model=self.model,
            )

        incomplete_vecs = {"HS-001": [1.0, 0.0, 0.0]}
        with self.assertRaises(CatalogValidationError):
            hybrid_search("parking", self.products, incomplete_vecs, model=self.model)

    def test_load_embeddings_map_missing_file_raises(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing = Path(tmp_dir) / "missing_embeddings.json"
            with self.assertRaises(CatalogValidationError):
                load_embeddings_map(missing)

    def test_load_embeddings_map_valid_file(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "embeddings.json"
            payload = {
                "model": "all-MiniLM-L6-v2",
                "vectors_by_id": {"HS-001": {"embedding": [0.1, 0.2, 0.3]}},
            }
            path.write_text(json.dumps(payload), encoding="utf-8")
            loaded = load_embeddings_map(path)
            self.assertIn("HS-001", loaded)
            self.assertEqual(len(loaded["HS-001"]), 3)


if __name__ == "__main__":
    unittest.main()