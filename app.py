"""Flask web app for HiveSpace Coworking hybrid semantic search."""

from flask import Flask, jsonify, render_template, request
from sentence_transformers import SentenceTransformer

from src.api import search_spaces
from src.cache import SearchCache
from src.catalog import CatalogValidationError, load_catalog
from src.embeddings import DEFAULT_MODEL_NAME
from src.hybrid_search import load_embeddings_map

app = Flask(__name__)

catalog = load_catalog("data/products.json")
products = catalog["products"]
product_by_id = {p["id"]: p for p in products}
vectors_by_id = load_embeddings_map("data/embeddings.json")
cache = SearchCache()
model = SentenceTransformer(DEFAULT_MODEL_NAME)


@app.route("/")
def index():
    return render_template("index.html", space_name=catalog["space_name"])


@app.route("/api/catalog")
def api_catalog():
    return jsonify({"space_name": catalog["space_name"], "products": products})


@app.route("/api/search")
def api_search():
    query = request.args.get("q", "")
    try:
        result = search_spaces(
            query=query,
            top_k=5,
            products=products,
            vectors_by_id=vectors_by_id,
            cache=cache,
            model=model,
        )
        for hit in result["results"]:
            hit["short_description"] = product_by_id.get(hit["id"], {}).get("short_description", "")
        return jsonify(result)
    except CatalogValidationError as exc:
        return jsonify({"error": str(exc)}), 400


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)