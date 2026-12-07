# ꙮ HiveSpace Coworking — Product Data, Embeddings, Hybrid Search, Evaluation & Cached API

A structured product catalog, semantic embedding pipeline, hybrid search engine, relevance evaluation suite, and cached application API developed for **HiveSpace Coworking** (a modern coworking space). Across **Task 1 (Product Data)**, **Task 2 (Embeddings)**, **Task 3 (Hybrid Search)**, **Task 4 (Relevance Evaluation)**, and **Task 5 (API & Caching)**, this repository establishes a realistic, PKR-priced coworking product dataset (`data/products.json`), enforces strict schema and input validation (`src/catalog.py`), generates normalized `384`-dimensional `sentence-transformers` vectors stored in a separate file keyed by product ID (`data/embeddings.json`), combines lexical keyword matching with dense semantic vector retrieval and metadata filters (`src/hybrid_search.py`), evaluates search quality against a 10-query ground truth set with honest non-exact-match notices (`data/eval_queries.json` and `src/evaluate.py`), exposes cached space search and ID lookup endpoints (`src/cache.py` and `src/api.py`), and verifies main and failure paths through automated unit tests (`tests/test_catalog.py`, `tests/test_embeddings.py`, `tests/test_hybrid_search.py`, `tests/test_evaluate.py`, and `tests/test_api.py`).

---

## 🚀 Features

- **Realistic HiveSpace Product Dataset (`data/products.json`):** Contains 15 realistic coworking offerings priced in **PKR** across six operational categories (`day_pass`, `dedicated_desk`, `meeting_room`, `private_office`, `event_space`, and `addon`), enriched with real coworking search language (e.g., *"quiet desk for two hours near a window"*, *"private office for four with parking"*), capacities, billing units, and structured amenity tags.
- **Schema & Value Catalog Validator (`src/catalog.py`):** Validates catalog files for existence, non-empty JSON structure, required fields (`id`, `name`, `type`, `short_description`, `price`, `billing_unit`, `capacity`, `amenities`), strict data types (rejecting boolean-as-int edge cases), duplicate IDs, positive pricing, and valid capacities.
- **Semantic Embedding Builder (`src/embeddings.py`):** Constructs clean semantic text representations from validated coworking items and generates L2-normalized `384`-dimensional vectors using `sentence-transformers` (`all-MiniLM-L6-v2`), saving them separately in `data/embeddings.json` keyed by product ID (`HS-001` through `HS-015`).
- **Hybrid Search Retriever (`src/hybrid_search.py`):** Runs both lexical keyword scoring (`compute_keyword_score`) and cosine semantic similarity (`compute_semantic_score`) over the HiveSpace listings, merges them via weighted linear interpolation (`hybrid_score = alpha * semantic_score + (1 - alpha) * keyword_score`, default `alpha = 0.65`), and supports structured metadata filtering (`product_type`, `min_capacity`, `max_price`).
- **Relevance Evaluation & Honest Fallback Notice (`data/eval_queries.json`, `src/evaluate.py`):** Evaluates search quality over a 10-query ground truth judgment set using `Hit@1`, `Hit@K`, and `MRR`, and surfaces the smallest qualifying hourly meeting room (`HS-007`) with a plain, honest notice when no exact 6-person meeting room exists.
- **Cached API Service Layer (`src/cache.py`, `src/api.py`):** Provides space search (`search_spaces`) with query embedding caching and catalog-versioned search response caching (`compute_catalog_version`), alongside single-space lookup (`get_space_by_id`), automatically invalidating stale search entries whenever `data/products.json` or `data/embeddings.json` changes.
- **Safe Error Handling & Query Guardrails (`CatalogValidationError`):** Catches missing files, empty/malformed JSON, negative prices, unsupported product types, blank embedding inputs, invalid `alpha` weights, missing product vectors, unknown expected product IDs, unknown lookup space IDs, and empty search queries with clear, actionable error messages instead of unhandled crashes.
- **Automated Unit Test Suites (`tests/test_catalog.py`, `tests/test_embeddings.py`, `tests/test_hybrid_search.py`, `tests/test_evaluate.py`, `tests/test_api.py`):** Covers both happy paths and failure paths across all five stages using Python's built-in `unittest` framework.

---

## 🛠️ Tech Stack

- **Language:** Python 3.10+ (tested on Python 3.14)
- **Embedding Model & Library:** `sentence-transformers` (`all-MiniLM-L6-v2`, 384-dimensional normalized embeddings)
- **Standard Library Modules:** `json`, `math`, `re`, `hashlib`, `pathlib`, `typing`, `unittest`, `tempfile`
- **Data Storage Format:** Structured UTF-8 JSON (`data/products.json`, `data/embeddings.json`, and `data/eval_queries.json`)

---

## ⚙️ Prerequisites

Before you begin, ensure you have the following installed on your system:

- [Python 3.10+](https://www.python.org/downloads/)
- [Git](https://git-scm.com/)

---

## 📥 Installation & Setup Instructions

Follow these instructions and run these commands step-by-step in your VS Code terminal to get the project running locally:

### 1. Clone the Repository

```bash
git clone https://github.com/mani-swe/HiveSpace-Coworking.git
cd HiveSpace-Coworking
```

### 2. Setup a Virtual Environment

- **On Windows (PowerShell):**

  ```powershell
  python -m venv .venv
  .venv\Scripts\Activate.ps1
  ```

- **On macOS/Linux:**

  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

### 3. Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install sentence-transformers
```

---

## 📚 Catalog Schema & Product Categories

Every item in `data/products.json` follows a strict schema tailored for downstream lexical and semantic retrieval:

| Field | Type | Description | Example |
| :--- | :--- | :--- | :--- |
| `id` | `str` | Unique product identifier | `"HS-001"` |
| `name` | `str` | Customer-facing offering title | `"Window Quiet Hot Desk Day Pass"` |
| `type` | `str` | Allowed coworking category | `"day_pass"` |
| `short_description` | `str` | Natural-language summary for keyword & semantic matching | `"Quiet hot desk near a window with natural daylight..."` |
| `price` | `int \| float` | Positive rate in `PKR` | `1500.0` |
| `billing_unit` | `str` | Pricing cadence (`per_hour`, `per_day`, `per_month`, `per_pack`) | `"per_day"` |
| `capacity` | `int` | Seating/user capacity (`>= 1`) | `1` |
| `amenities` | `list[str]` | Structured feature tags | `["window_seat", "quiet_zone", "fiber_wifi"]` |

### Included Categories (`ALLOWED_TYPES`)

1. **`day_pass`** — Window Quiet Hot Desk Day Pass, Deep Focus Library Zone Day Pass
2. **`dedicated_desk`** — Dedicated Desk Monthly, Window Dual-Monitor Creator Desk
3. **`meeting_room`** — Soundproof Acoustic Call Booth, Glass Huddle Room (4 People), Strategy Boardroom with Projector (10 People)
4. **`private_office`** — Private Office for Four with Parking, Growth Team Suite with Parking (8 People), Quiet Window Corner Office (6 People)
5. **`event_space`** — Workshop & Seminar Hall (30 People)
6. **`addon`** — Smart Gear Locker Monthly, High-Speed Print & Scan Pack (250 Pages), Virtual Office & Reserved Parking Bundle, Pantry Pass (Monthly)

---

## 🔌 API Endpoints Specification (`src/api.py` & `src/cache.py`)

### 1. Search Spaces (`search_spaces` / `GET /spaces/search`)

- **Input:**
  - `query` (`str`, required): Non-empty search phrase (e.g., `"quiet hot desk near a window"`).
  - `product_type` (`str | None`, optional): Filter by category in `ALLOWED_TYPES`.
  - `min_capacity` (`int | None`, optional): Minimum required seating/user capacity (`>= 1`).
  - `max_price` (`float | None`, optional): Maximum rate in `PKR` (`> 0`).
  - `top_k` (`int`, optional, default `5`): Maximum results to return (`>= 1`).
  - `alpha` (`float`, optional, default `0.65`): Semantic-vs-keyword blend weight (`0.0` to `1.0`).
  - *(Note: `city` is not included as a filter because all 15 HiveSpace PKR listings represent a single HiveSpace coworking catalog without a `city` attribute.)*
- **Output Shape:**

  ```json
  {
    "query": "private office for four with parking",
    "applied_filters": {
      "product_type": null,
      "min_capacity": null,
      "max_price": null
    },
    "cache": {
      "catalog_version": "a1b2c3d4e5f60718",
      "query_embedding_hit": false,
      "search_result_hit": false
    },
    "notice": null,
    "count": 5,
    "results": [
      {
        "id": "HS-008",
        "name": "Private Office for Four with Parking",
        "type": "private_office",
        "price": 85000.0,
        "billing_unit": "per_month",
        "capacity": 4,
        "keyword_score": 1.0,
        "semantic_score": 0.8887,
        "hybrid_score": 0.9276
      }
    ]
  }
  ```

- **Bad Input Handling:** Empty/whitespace `query`, out-of-range `alpha` or `top_k`, unknown `product_type`, `min_capacity < 1`, or `max_price <= 0` raises `CatalogValidationError` with a clear message without crashing.

### 2. Fetch Single Space by ID (`get_space_by_id` / `GET /spaces/{space_id}`)

- **Input:** `space_id` (`str`, required, e.g., `"HS-008"`).
- **Output Shape:** Full validated listing dictionary (`id`, `name`, `type`, `short_description`, `price`, `billing_unit`, `capacity`, `amenities`).
- **Bad Input Handling:** Empty/whitespace `space_id` or unknown ID (e.g., `"HS-999"`) raises `CatalogValidationError` with a clear message without crashing.

---

## 🧩 Embedding Input, Hybrid Scoring & Evaluation Design

### 1. Embedding Input Construction (`src/embeddings.py`)
- **Included in Embedding Text:** `name`, `short_description`, `amenities`, `type`, and human-readable capacity/billing cadence (`4 people`, `per_hour`, `per_month`).
- **Excluded from Embedding Text:** Internal `id` (`HS-001`, etc.) and raw numeric `price` (`PKR` values are filtered via `max_price` metadata instead).

### 2. Hybrid Score Merging (`src/hybrid_search.py`)

$$\text{hybrid\_score} = \alpha \cdot \text{semantic\_score} + (1 - \alpha) \cdot \text{keyword\_score} \quad (\text{default } \alpha = 0.65)$$

### 3. Ground Truth & Honest Non-Exact-Match Behavior (`data/eval_queries.json`, `src/evaluate.py`)
- Measured against a 10-query HiveSpace member judgment set (`Hit@1`, `Hit@3`, and `MRR`).
- For queries like `"meeting room for six with a whiteboard"` where no exact 6-person meeting room exists, the system surfaces the smallest hourly meeting room that fits 6 with a whiteboard (`HS-007` — *Strategy Boardroom with Projector (10 People)*, PKR 5,000/hour), lists smaller rooms or monthly private offices as alternatives, and tells the member plainly that no 6-person meeting room exists.

---

## 🚀 How to Run & Check

Run all commands from the project root directory (`HiveSpace-Coworking/`) with your virtual environment active:

### 1. Load & Validate the Product Catalog (Task 1)

```bash
python -m src.catalog
```

### 2. Generate & Verify Product Embeddings (Task 2)

```bash
python -m src.embeddings
```

### 3. Run Hybrid Search Demo Queries (Task 3)

```bash
python -m src.hybrid_search
```

### 4. Run Relevance Evaluation & Check Metrics (Task 4)

```bash
python -m src.evaluate
```

### 5. Run Cached API & Lookup Demo (Task 5)

```bash
python -m src.api
```

**Expected Output:**

- Executes two consecutive calls for `"private office for four with parking"` using a shared `SearchCache`—showing `search_result_hit=False` on the first call and `search_result_hit=True` on the second call—followed by `get_space_by_id("HS-008")` returning `Private Office for Four with Parking (PKR 85,000 per_month)`.
- If invalid or empty inputs are passed, prints `[ERROR] <clear reason>` and exits cleanly with status code `1`.

### 6. Run the Unit Test Suites

Run individual test modules or discover all tests across the repository:

```bash
python -m tests.test_catalog
python -m tests.test_embeddings
python -m tests.test_hybrid_search
python -m tests.test_evaluate
python -m tests.test_api
```

*(Or run the full test suite at once:)*

```bash
python -m unittest discover -s tests -v
```

**Expected Output:**

- Executes all unit tests across `test_catalog.py`, `test_embeddings.py`, `test_hybrid_search.py`, `test_evaluate.py`, and `test_api.py` covering main paths and failure paths, reporting `OK`.

---

## 🧠 Architecture Decisions & Trade-offs

### Task 1 — Structured JSON Catalog & Separate Add-on Modeling
- **Decision:** Store the product catalog as structured JSON (`data/products.json`) validated in Python (`src/catalog.py`), and model shared refreshments (`HS-015` — *Pantry Pass (Monthly)*) as a standalone `addon` rather than duplicating chai/coffee perks inside every base pass description.
- **Trade-off:** JSON supports nested `amenities` lists and rich multi-sentence `short_description` text without delimiter escaping issues, and separating the Pantry Pass prevents semantic overlap across unrelated desk plans. The trade-off is that non-technical staff cannot edit JSON directly in a spreadsheet as easily as a CSV and must rely on `src/catalog.py` to catch schema mistakes.

### Task 2 — Separate Vectors File Keyed by Product ID (`data/embeddings.json`)
- **Decision:** Store generated `sentence-transformers` embeddings in a separate JSON file (`data/embeddings.json`) keyed by product ID (`vectors_by_id["HS-001"]`, etc.) rather than embedding vectors inline inside `data/products.json`.
- **Trade-off:** Keeping `data/products.json` clean and human-readable lets you re-run or swap embedding models and rebuild `data/embeddings.json` without touching product pricing or catalog records. The trade-off is maintaining two linked files and joining them by product `id` during search.

### Task 3 — Weighted Hybrid Score Merging + Metadata Filtering (`src/hybrid_search.py`)
- **Decision:** Combine dense semantic cosine similarity (`alpha = 0.65`) with lexical token/phrase overlap (`1 - alpha = 0.35`) and apply structured metadata filters (`product_type`, `min_capacity`, `max_price`) prior to ranking.
- **Trade-off:** Blending both signals improves precision on specific coworking requirements (like *"window"* or *"parking"*) while retaining semantic recall on paraphrases. The trade-off is requiring `data/embeddings.json` to be regenerated whenever `data/products.json` text changes, and tuning `alpha` as the catalog grows.

### Task 4 — Returning the Smallest Qualifying Larger Room with a Plain Notice (`src/evaluate.py`)
- **Decision:** When a member asks for a meeting room capacity that does not exist (such as a 6-person meeting room with a whiteboard), surface the smallest hourly meeting room that fits the group with the requested feature (`HS-007` — *Strategy Boardroom with Projector (10 People)*), list smaller rooms or monthly private offices as alternatives, and state plainly that no 6-person meeting room exists rather than pretending an exact match was found or returning nothing.
- **Trade-off:** Returning a larger room rather than nothing avoids leaving a member with an empty screen when they still need a meeting space today and states the mismatch transparently. The trade-off is that returning a larger room risks a member booking more space (and higher hourly cost) than they actually need.

### Task 5 — Caching Query Embeddings & Catalog-Versioned Search Results (`src/cache.py`, `src/api.py`)
- **Decision:** Cache query embedding vectors (`(model_name, normalized_query)`) alongside catalog-versioned search responses keyed by a SHA-256 fingerprint (`compute_catalog_version`) of `data/products.json` and `data/embeddings.json`, rather than caching raw model outputs indefinitely without data-change checks.
- **Trade-off:** Repeated member queries avoid redundant transformer encoding and scoring overhead while any edit to listing prices, descriptions, or regenerated embeddings automatically changes the catalog version fingerprint and invalidates stale search entries. The trade-off is computing a deterministic hash over the catalog and storing an in-memory cache that resets across separate process restarts unless backed by a persistent store like Redis.

---

## 📋 Project Progress Summary

- **Task 1 (Product Data) — Completed:** Built a 15-item PKR-priced HiveSpace Coworking product dataset (`data/products.json`), strict catalog/query validator (`src/catalog.py`), baseline keyword/type filter, and unit tests (`tests/test_catalog.py`).
- **Task 2 (Embeddings) — Completed:** Built semantic text construction and `all-MiniLM-L6-v2` vector generation (`src/embeddings.py`), persisted `384`-dimensional embeddings keyed by product ID (`data/embeddings.json`), and verified main and failure paths (`tests/test_embeddings.py`).
- **Task 3 (Hybrid Search) — Completed:** Enriched the 15 coworking listings with real search terminology, regenerated embeddings, implemented hybrid lexical + semantic search with metadata filters (`src/hybrid_search.py`), and verified main and failure paths (`tests/test_hybrid_search.py`).
- **Task 4 (Relevance Evaluation) — Completed:** Built a 10-query ground truth judgment set (`data/eval_queries.json`), relevance evaluation and honest non-exact-match notice logic (`src/evaluate.py`), main/failure path tests (`tests/test_evaluate.py`), and documented the decision, trade-off, and run steps in `README.md`.
- **Task 5 (API & Caching) — Completed:** Built query-embedding and catalog-versioned search caching (`src/cache.py`), space search and ID lookup endpoints (`src/api.py`), main/failure/invalidation unit tests (`tests/test_api.py`), and updated `README.md` with the API spec, run steps, and caching trade-off.
- **Upcoming Scope:** Final client handover (`Task 6`).

---

## 📁 Project Structure

```text
HiveSpace-Coworking/
├── README.md                  # Project documentation, API spec, run steps & design trade-offs
├── .gitignore                 # Excludes __pycache__, .venv, and local IDE artifacts
├── data/
│   ├── products.json          # 15 realistic HiveSpace Coworking offerings (PKR)
│   ├── embeddings.json        # 384-dim normalized vectors keyed by product ID
│   └── eval_queries.json      # 10-query ground truth relevance judgment set
├── src/
│   ├── __init__.py
│   ├── catalog.py             # Catalog loader, schema validator & baseline filter
│   ├── embeddings.py          # Embedding text builder & sentence-transformers encoder
│   ├── hybrid_search.py       # Hybrid retriever (keyword + semantic score merge & filters)
│   ├── evaluate.py            # Relevance evaluation metrics & honest non-exact-match notice
│   ├── cache.py               # Query embedding & catalog-versioned search response cache
│   └── api.py                 # Space search & single-space lookup service endpoints
└── tests/
    ├── __init__.py
    ├── test_catalog.py        # Main-path & failure-path catalog unit tests
    ├── test_embeddings.py     # Main-path & failure-path embedding unit tests
    ├── test_hybrid_search.py  # Main-path & failure-path hybrid search unit tests
    ├── test_evaluate.py       # Main-path & failure-path evaluation unit tests
    └── test_api.py            # Main-path, failure-path & cache invalidation unit tests
```