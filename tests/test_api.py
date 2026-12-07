"""Unit tests for HiveSpace Coworking API service layer and caching."""

import unittest

from src.cache import SearchCache, compute_catalog_version
from src.catalog import CatalogValidationError
from src.api import get_space_by_id, search_spaces


class _StubEncoder:
    """Deterministic stub encoder for offline API and cache tests."""

    def encode(self, texts, normalize_embeddings=True):
        vectors = []
        for text in texts:
            lower = text.lower()
            if "parking" in lower or "office" in lower:
                vectors.append([0.0, 1.0, 0.0])
            elif "window" in lower or "quiet" in lower:
                vectors.append([1.0, 0.0, 0.0])
            else:
                vectors.append([0.0, 0.0, 1.0])
        return vectors


class ApiServiceTests(unittest.TestCase):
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
        ]
        self.vectors = {
            "HS-001": [1.0, 0.0, 0.0],
            "HS-008": [0.0, 1.0, 0.0],
        }
        self.model = _StubEncoder()
        self.cache = SearchCache()

    def test_search_spaces_cache_hit_and_filters(self):
        first = search_spaces(
            query="private office with parking",
            product_type="private_office",
            min_capacity=4,
            max_price=100000.0,
            top_k=3,
            products=self.products,
            vectors_by_id=self.vectors,
            cache=self.cache,
            model=self.model,
        )
        self.assertFalse(first["cache"]["search_result_hit"])
        self.assertEqual(first["count"], 1)
        self.assertEqual(first["results"][0]["id"], "HS-008")

        second = search_spaces(
            query="private office with parking",
            product_type="private_office",
            min_capacity=4,
            max_price=100000.0,
            top_k=3,
            products=self.products,
            vectors_by_id=self.vectors,
            cache=self.cache,
            model=self.model,
        )
        self.assertTrue(second["cache"]["search_result_hit"])
        self.assertTrue(second["cache"]["query_embedding_hit"])

    def test_catalog_update_invalidates_stale_search_cache(self):
        v1 = compute_catalog_version(self.products, self.vectors)
        first = search_spaces(
            query="private office with parking",
            products=self.products,
            vectors_by_id=self.vectors,
            cache=self.cache,
            model=self.model,
        )
        self.assertEqual(first["cache"]["catalog_version"], v1)

        updated_products = [dict(p) for p in self.products]
        updated_products[1]["price"] = 90000.0
        v2 = compute_catalog_version(updated_products, self.vectors)
        self.assertNotEqual(v1, v2)

        after_change = search_spaces(
            query="private office with parking",
            products=updated_products,
            vectors_by_id=self.vectors,
            cache=self.cache,
            model=self.model,
        )
        self.assertFalse(after_change["cache"]["search_result_hit"])
        self.assertEqual(after_change["cache"]["catalog_version"], v2)

    def test_get_space_by_id_valid_and_invalid(self):
        space = get_space_by_id("HS-008", products=self.products)
        self.assertEqual(space["id"], "HS-008")

        with self.assertRaises(CatalogValidationError):
            get_space_by_id("HS-999", products=self.products)

        with self.assertRaises(CatalogValidationError):
            get_space_by_id("   ", products=self.products)

    def test_search_spaces_bad_inputs_raise_validation_error(self):
        with self.assertRaises(CatalogValidationError):
            search_spaces(
                query="",
                products=self.products,
                vectors_by_id=self.vectors,
                cache=self.cache,
                model=self.model,
            )

        with self.assertRaises(CatalogValidationError):
            search_spaces(
                query="desk",
                alpha=1.5,
                products=self.products,
                vectors_by_id=self.vectors,
                cache=self.cache,
                model=self.model,
            )

        with self.assertRaises(CatalogValidationError):
            search_spaces(
                query="desk",
                product_type="invalid_type",
                products=self.products,
                vectors_by_id=self.vectors,
                cache=self.cache,
                model=self.model,
            )


if __name__ == "__main__":
    unittest.main()