# ꙮ HiveSpace Coworking — Product Data, Embeddings, Hybrid Search & Evaluation

A structured product catalog, semantic embedding pipeline, hybrid search engine, and relevance evaluation suite developed for **HiveSpace Coworking** (a modern coworking space). Across **Task 1 (Product Data)**, **Task 2 (Embeddings)**, **Task 3 (Hybrid Search)**, and **Task 4 (Relevance Evaluation)**, this repository establishes a realistic, PKR-priced coworking product dataset (`data/products.json`), enforces strict schema and input validation (`src/catalog.py`), generates normalized `384`-dimensional `sentence-transformers` vectors stored in a separate file keyed by product ID (`data/embeddings.json`), combines lexical keyword matching with dense semantic vector retrieval and metadata filters (`src/hybrid_search.py`), evaluates search quality against a 10-query ground truth set with honest non-exact-match notices (`data/eval_queries.json` and `src/evaluate.py`), and verifies main and failure paths through automated unit tests (`tests/test_catalog.py`, `tests/test_embeddings.py`, `tests/test_hybrid_search.py`, and `tests/test_evaluate.py`).

---

## 🚀 Features

- **Realistic HiveSpace Product Dataset (`data/products.json`):** Contains 15 realistic coworking offerings priced in **PKR** across six operational categories (`day_pass`, `dedicated_desk`, `meeting_room`, `private_office`, `event_space`, and `addon`), enriched with real coworking search language (e.g., *"quiet desk for two hours near a window"*, *"private office for four with parking"*), capacities, billing units, and structured amenity tags.
- **Schema & Value Catalog Validator (`src/catalog.py`):** Validates catalog files for existence, non-empty JSON structure, required fields (`id`, `name`, `type`, `short_description`, `price`, `billing_unit`, `capacity`, `amenities`), strict data types (rejecting boolean-as-int edge cases), duplicate IDs, positive pricing, and valid capacities.
- **Semantic Embedding Builder (`src/embeddings.py`):** Constructs clean semantic text representations from validated coworking items and generates L2-normalized `384`-dimensional vectors using `sentence-transformers` (`all-MiniLM-L6-v2`), saving them separately in `data/embeddings.json` keyed by product ID (`HS-001` through `HS-015`).
- **Hybrid Search Retriever (`src/hybrid_search.py`):** Runs both lexical keyword scoring (`compute_keyword_score`) and cosine semantic similarity (`compute_semantic_score`) over the HiveSpace listings, merges them via weighted linear interpolation (`hybrid_score = alpha * semantic_score + (1 - alpha) * keyword_score`, default `alpha = 0.65`), and supports structured metadata filtering (`product_type`, `min_capacity`, `max_price`).
- **Relevance Evaluation & Honest Fallback Notice (`data/eval_queries.json`, `src/evaluate.py`):** Evaluates search quality over a 10-query ground truth judgment set using `Hit@1`, `Hit@K`, and `MRR`, and surfaces the smallest qualifying hourly meeting room (`HS-007`) with a plain, honest notice when no exact 6-person meeting room exists.
- **Safe Error Handling & Query Guardrails (`CatalogValidationError`):** Catches missing files, empty/malformed JSON, negative prices, unsupported product types, blank embedding inputs, invalid `alpha` weights, missing product vectors, unknown expected product IDs, and empty search queries with clear, actionable error messages instead of unhandled crashes.
- **Automated Unit Test Suites (`tests/test_catalog.py`, `tests/test_embeddings.py`, `tests/test_hybrid_search.py`, `tests/test_evaluate.py`):** Covers both happy paths (loading the 15-item HiveSpace catalog, filtering add-ons, building embedding text and 384-dim ID-keyed vectors, hybrid ranking and metadata filtering, evaluation metrics, and honest capacity notices) and failure paths (empty files, negative prices, blank embedding strings, invalid hybrid weights, missing vector entries, and unknown evaluation product IDs) using Python's built-in `unittest` framework.

---

## 🛠️ Tech Stack

- **Language:** Python 3.10+ (tested on Python 3.14)
- **Embedding Model & Library:** `sentence-transformers` (`all-MiniLM-L6-v2`, 384-dimensional normalized embeddings)
- **Standard Library Modules:** `json`, `math`, `re`, `pathlib`, `typing`, `unittest`, `tempfile`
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

## 🧩 Embedding Input, Hybrid Scoring & Evaluation Design

### 1. Embedding Input Construction (`src/embeddings.py`)
Before generating vector embeddings from `data/products.json` (`HS-001` through `HS-015`), each coworking product is converted into a single structured text string representing what a member searches for semantically:

- **Included in Embedding Text (Semantic Meaning):**
  - **`name`** — Product title (e.g., *Window Quiet Hot Desk Day Pass*, *Private Office for Four with Parking*).
  - **`short_description`** — Natural-language description of how the space or add-on is used (quiet focus near a window, team meetings with projector, private office with parking, or pantry perks).
  - **`amenities`** — Feature tags formatted cleanly (e.g., `window_seat`, `quiet_zone`, `parking_access`, `projector`, `soundproof`, `unlimited_chai`).
  - **`type` & Contextual Cadence/Capacity** — Category context along with human-readable capacity and billing cadence (e.g., `4 people`, `per_hour` or `per_month`) so queries like *"private office for four"* or *"monthly pass"* align naturally with product intent.
- **Excluded from Embedding Text (Metadata & Non-Semantic Identifiers):**
  - **`id`** (`HS-001`, etc.) — Internal identifier with no semantic meaning for natural-language queries.
  - **Raw `price` (`PKR` numeric value)** — Kept as a structured metadata filter (`max_price`) rather than embedded directly as raw numbers, avoiding noisy vector matches on numeric digits while preserving exact PKR pricing (`800` to `160,000` PKR) for filtering and display.

### 2. Hybrid Score Merging (`src/hybrid_search.py`)
Each candidate listing that satisfies optional metadata filters (`product_type`, `min_capacity`, `max_price`) is scored across two normalized `[0.0, 1.0]` signals:

- **Keyword Score (`compute_keyword_score`):** Computes normalized token overlap across `name`, `short_description`, `type`, `billing_unit`, and `amenities`, plus a `+0.15` exact phrase-match bonus (capped at `1.0`).
- **Semantic Score (`compute_semantic_score`):** Computes cosine similarity between the query vector and precomputed product vector in `data/embeddings.json`, mapped from `[-1.0, 1.0]` to `[0.0, 1.0]`.
- **Combined Hybrid Score:**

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

**Expected Output:**

- Confirms `Loaded 15 valid products for HiveSpace Coworking (PKR).` and prints a formatted summary of `HS-001` through `HS-015` with categories, PKR prices, billing units, and capacities.
- If `data/products.json` is missing, empty, or invalid, prints `[ERROR] <clear reason>` and exits cleanly with status code `1`.

### 2. Generate & Verify Product Embeddings (Task 2)

```bash
python -m src.embeddings
```

**Expected Output:**

- Loads `data/products.json`, encodes all 15 coworking offerings using `all-MiniLM-L6-v2`, writes normalized `384`-dimensional vectors to `data/embeddings.json` under `vectors_by_id`, and prints a sample `embedding_text` and vector preview.
- If input data is missing or empty, prints `[ERROR] <clear reason>` and exits cleanly with status code `1`.

### 3. Run Hybrid Search Demo Queries (Task 3)

```bash
python -m src.hybrid_search
```

**Expected Output:**

- Runs sample coworking queries (`"quiet hot desk near a window"` and `"private office for four with parking"`) across the 15 listings and prints top-ranked matches with `hybrid_score`, `semantic_score`, `keyword_score`, and PKR pricing.

### 4. Run Relevance Evaluation & Check Metrics (Task 4)

```bash
python -m src.evaluate
```

**Expected Output:**

- Loads `data/products.json`, `data/embeddings.json`, and `data/eval_queries.json`, evaluates all 10 ground truth queries (`Hit@1`, `Hit@3`, and `MRR`), prints `PASS`/`MISS` per query, and displays the plain notice for `"meeting room for six with a whiteboard"`.

### 5. Run the Unit Test Suites

Run individual test modules or discover all tests across the repository:

```bash
python -m tests.test_catalog
python -m tests.test_embeddings
python -m tests.test_hybrid_search
python -m tests.test_evaluate
```

*(Or run the full test suite at once:)*

```bash
python -m unittest discover -s tests -v
```

**Expected Output:**

- Executes all unit tests across `test_catalog.py`, `test_embeddings.py`, `test_hybrid_search.py`, and `test_evaluate.py` covering main paths and failure paths, reporting `OK`.

---

## 🧠 Architecture Decisions & Trade-offs

### Task 1 — Structured JSON Catalog & Separate Add-on Modeling
- **Decision:** Store the product catalog as structured JSON (`data/products.json`) validated in Python (`src/catalog.py`), and model shared refreshments (`HS-015` — *Pantry Pass (Monthly)*) as a standalone `addon` rather than duplicating chai/coffee perks inside every base pass description.
- **Trade-off:** Unlike a flat CSV, JSON supports nested `amenities` lists and rich multi-sentence `short_description` text without delimiter escaping issues, and separating the Pantry Pass prevents semantic overlap across unrelated desk plans during embedding search. The trade-off is that non-technical staff cannot edit JSON directly in a spreadsheet as easily as a CSV and must rely on `src/catalog.py` to catch syntax or schema mistakes.

### Task 2 — Separate Vectors File Keyed by Product ID (`data/embeddings.json`)
- **Decision:** Store generated `sentence-transformers` embeddings in a separate JSON file (`data/embeddings.json`) keyed by product ID (`vectors_by_id["HS-001"]`, etc.) rather than embedding vectors inline inside `data/products.json`.
- **Trade-off:** Keeping `data/products.json` clean and human-readable lets you re-run or swap embedding models and rebuild `data/embeddings.json` without touching product pricing or catalog records. The trade-off is maintaining two linked files and joining them by product `id` during search.

### Task 3 — Weighted Hybrid Score Merging + Metadata Filtering (`src/hybrid_search.py`)
- **Decision:** Combine dense semantic cosine similarity (`alpha = 0.65`) with lexical token/phrase overlap (`1 - alpha = 0.35`) and apply structured metadata filters (`product_type`, `min_capacity`, `max_price`) prior to ranking.
- **Trade-off:** Pure semantic search captures paraphrased intent (e.g., *"quiet focus space"*) but can underweight exact amenities or capacity words, whereas pure keyword search misses synonyms. Blending both signals improves precision on specific coworking requirements (like *"window"* or *"parking"*) while retaining semantic recall. The trade-off is requiring `data/embeddings.json` to be regenerated whenever `data/products.json` text changes, and tuning `alpha` as the catalog grows.

### Task 4 — Returning the Smallest Qualifying Larger Room with a Plain Notice (`src/evaluate.py`)
- **Decision:** When a member asks for a meeting room capacity that does not exist (such as a 6-person meeting room with a whiteboard), surface the smallest hourly meeting room that fits the group with the requested feature (`HS-007` — *Strategy Boardroom with Projector (10 People)*), list smaller rooms or monthly private offices as alternatives, and state plainly that no 6-person meeting room exists rather than pretending an exact match was found or returning nothing.
- **Trade-off:** Returning a larger room rather than nothing avoids leaving a member with an empty screen when they still need a meeting space today and states the mismatch transparently. The trade-off is that returning a larger room risks a member booking more space (and higher hourly cost) than they actually need.

---

## 📋 Project Progress Summary

- **Task 1 (Product Data) — Completed:** Built a 15-item PKR-priced HiveSpace Coworking product dataset (`data/products.json`), strict catalog/query validator (`src/catalog.py`), baseline keyword/type filter, and unit tests (`tests/test_catalog.py`).
- **Task 2 (Embeddings) — Completed:** Built semantic text construction and `all-MiniLM-L6-v2` vector generation (`src/embeddings.py`), persisted `384`-dimensional embeddings keyed by product ID (`data/embeddings.json`), and verified main and failure paths (`tests/test_embeddings.py`).
- **Task 3 (Hybrid Search) — Completed:** Enriched the 15 coworking listings with real search terminology, regenerated embeddings, implemented hybrid lexical + semantic search with metadata filters (`src/hybrid_search.py`), and verified main and failure paths (`tests/test_hybrid_search.py`).
- **Task 4 (Relevance Evaluation) — Completed:** Built a 10-query ground truth judgment set (`data/eval_queries.json`), relevance evaluation and honest non-exact-match notice logic (`src/evaluate.py`), main/failure path tests (`tests/test_evaluate.py`), and documented the decision, trade-off, and run steps in `README.md`.
- **Upcoming Scope:** API & caching (`Task 5`) and final client handover (`Task 6`).

---

## 📁 Project Structure

```text
HiveSpace-Coworking/
├── README.md                  # Project documentation, run steps & design trade-offs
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
│   └── evaluate.py            # Relevance evaluation metrics & honest non-exact-match notice
└── tests/
    ├── __init__.py
    ├── test_catalog.py        # Main-path & failure-path catalog unit tests
    ├── test_embeddings.py     # Main-path & failure-path embedding unit tests
    ├── test_hybrid_search.py  # Main-path & failure-path hybrid search unit tests
    └── test_evaluate.py       # Main-path & failure-path evaluation unit tests
```