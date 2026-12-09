# ꙮ HiveSpace Coworking — Hybrid Semantic Product Search & Web Explorer

An end-to-end **hybrid semantic search engine, cached service API, relevance evaluation suite, and interactive Flask web application** built for **HiveSpace Coworking**. It enables members, guests, and staff to search across desks, soundproof booths, meeting rooms, private offices, event halls, and monthly add-on passes priced in **PKR** using natural-language queries and structured filters.

---

## 🚀 Key Features

- **📦 Validated PKR Product Catalog (`data/products.json`, `src/catalog.py`):** 15 realistic HiveSpace coworking offerings (`HS-001` through `HS-015`) across six categories (`day_pass`, `dedicated_desk`, `meeting_room`, `private_office`, `event_space`, `addon`), enforced with strict schema, type, duplicate-ID, pricing, and capacity validation.
- **🧠 Semantic Embeddings Pipeline (`src/embeddings.py`, `data/embeddings.json`):** Builds clean natural-language product representations (excluding internal IDs and raw numeric prices) and generates L2-normalized `384`-dimensional vectors using `sentence-transformers/all-MiniLM-L6-v2` persisted separately on disk.
- **⚡ Hybrid Retrieval & Metadata Filtering (`src/hybrid_search.py`):** Blends dense semantic cosine similarity with lexical keyword overlap (`hybrid_score = alpha * semantic_score + (1 - alpha) * keyword_score`, default `alpha = 0.65`) and supports filtering by `product_type`, `min_capacity`, and `max_price`.
- **🎯 Relevance Evaluation & Honest Capacity Notices (`src/evaluate.py`, `data/eval_queries.json`):** Benchmarks search accuracy against a 10-query member judgment set (`Hit@1`, `Hit@3`, `MRR`) and transparently notifies users when an exact capacity does not exist (e.g., recommending the 10-person Strategy Boardroom `HS-007` with a plain notice when a 6-person meeting room is requested).
- **🔌 Cached API Service Layer (`src/api.py`, `src/cache.py`):** Exposes `search_spaces()` and `get_space_by_id()` backed by an in-memory `SearchCache` that caches query embeddings and search responses, automatically invalidating stale entries via a SHA-256 `catalog_version` fingerprint whenever `data/products.json` or `data/embeddings.json` changes.
- **🌐 Interactive Flask Web Interface (`app.py`, `templates/index.html`):** Provides a responsive browser UI with a *"What do you need?"* natural-language search bar, quick-try intent chips, live cache-hit status, honest capacity notices, space detail pop-up modals, and a **View Full Catalog** explorer.
- **🛡️ Safe Input Guardrails & Automated Tests (`tests/`):** Raises clear `CatalogValidationError` messages for empty queries, invalid filters, or unknown IDs, backed by `24` automated unit tests covering both main and failure paths.

---

## 🛠️ Tech Stack

- **Language:** Python 3.10+ (tested on Python 3.14)
- **Web Framework:** Flask (`app.py`)
- **Semantic Embeddings:** `sentence-transformers` (`all-MiniLM-L6-v2`, 384-dimensional normalized vectors)
- **Standard Library:** `json`, `math`, `re`, `hashlib`, `pathlib`, `typing`, `unittest`, `tempfile`
- **Data Storage:** Structured UTF-8 JSON (`data/products.json`, `data/embeddings.json`, `data/eval_queries.json`)

---

## ⚙️ Prerequisites

- [Python 3.10+](https://www.python.org/downloads/)
- [Git](https://git-scm.com/)

---

## 📥 Installation & Setup Instructions

Run these commands step-by-step from your terminal to set up and run the full system locally:

### 1. Clone the Repository

```bash
git clone https://github.com/mani-swe/HiveSpace-Coworking.git
cd HiveSpace-Coworking
```

### 2. Create & Activate a Virtual Environment

- **Windows (PowerShell):**

  ```powershell
  Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  ```

- **macOS / Linux:**

  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

### 3. Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install sentence-transformers flask
```

*(Note: On first run, `sentence-transformers` downloads `all-MiniLM-L6-v2` from Hugging Face Hub and caches it locally.)*

---

## ▶️ How to Run & Verify End-to-End

### 1. Launch the Interactive Flask Web App

```bash
python app.py
```

Open **`http://127.0.0.1:5000`** in your browser to:
- Search naturally in **"What do you need?"** (e.g., *"quiet hot desk near a window"*, *"private office for four with parking"*, *"meeting room for six with a whiteboard"*).
- Click **"View Full Catalog"** to explore all 15 HiveSpace offerings and inspect amenities in a detail modal.

### 2. Demo Video

Since the project uses heavy transformer models (`sentence-transformers`) that exceed standard free-tier deployment memory limits, a complete walkthrough and live demonstration of the system is available below:

```text
https://drive.google.com/file/d/1MkR0nhAESfWhDiuRjCrWItQdVflxxIdR/view?usp=drive_link
```

### 3. Run the End-to-End Pipeline Smoke Check (Query → Retrieval → Cache → Lookup)

```bash
python -c "from src.api import search_spaces, get_space_by_id; from src.cache import SearchCache; c = SearchCache(); r1 = search_spaces('quiet hot desk near a window', cache=c); r2 = search_spaces('quiet hot desk near a window', cache=c); print('TOP 1:', r1['results'][0]); print('1ST CACHE:', r1['cache']); print('2ND CACHE:', r2['cache']); print('LOOKUP:', get_space_by_id(r1['results'][0]['id'])['name'])"
```

### 4. Run Individual CLI Modules

```bash
python -m src.catalog         # Validate the 15-item PKR product catalog
python -m src.embeddings      # Regenerate 384-dim embeddings in data/embeddings.json
python -m src.hybrid_search   # Run sample hybrid queries with metadata filters
python -m src.evaluate        # Run relevance benchmark (Hit@1, Hit@3, MRR)
python -m src.api             # Run cached search & space ID lookup demo
```

### 5. Run the Full Automated Test Suite

```bash
python -m unittest discover -s tests -v
```

**Expected Output:** Runs all `24` unit tests across `test_catalog.py`, `test_embeddings.py`, `test_hybrid_search.py`, `test_evaluate.py`, and `test_api.py` and reports `OK`.

---

## 📚 Catalog Schema & Product Categories

Every offering in `data/products.json` follows a validated schema designed for lexical + semantic retrieval:

| Field | Type | Description | Example |
| :--- | :--- | :--- | :--- |
| `id` | `str` | Unique product identifier | `"HS-001"` |
| `name` | `str` | Customer-facing offering title | `"Window Quiet Hot Desk Day Pass"` |
| `type` | `str` | Allowed coworking category | `"day_pass"` |
| `short_description` | `str` | Natural-language summary for matching | `"Quiet hot desk near a window with natural daylight..."` |
| `price` | `int \| float` | Positive rate in `PKR` | `1500.0` |
| `billing_unit` | `str` | Pricing cadence (`per_hour`, `per_day`, `per_month`, `per_pack`) | `"per_day"` |
| `capacity` | `int` | Seating/user capacity (`>= 1`) | `1` |
| `amenities` | `list[str]` | Structured feature tags | `["window_seat", "quiet_zone", "fiber_wifi"]` |

### Included Offerings (`ALLOWED_TYPES`)

1. **`day_pass`** — Window Quiet Hot Desk Day Pass, Deep Focus Library Zone Day Pass
2. **`dedicated_desk`** — Dedicated Desk Monthly, Window Dual-Monitor Creator Desk
3. **`meeting_room`** — Soundproof Acoustic Call Booth, Glass Huddle Room (4 People), Strategy Boardroom with Projector (10 People)
4. **`private_office`** — Private Office for Four with Parking, Growth Team Suite with Parking (8 People), Quiet Window Corner Office (6 People)
5. **`event_space`** — Workshop & Seminar Hall (30 People)
6. **`addon`** — Smart Gear Locker Monthly, High-Speed Print & Scan Pack (250 Pages), Virtual Office & Reserved Parking Bundle, Pantry Pass (Monthly)

---

## 🔌 API Specification (`src/api.py` & `app.py`)

### 1. Search Spaces (`search_spaces` / `GET /api/search?q=...`)

- **Parameters:** `query` (`str`, required), `product_type` (`str | None`), `min_capacity` (`int | None`), `max_price` (`float | None`), `top_k` (`int`, default `5`), `alpha` (`float`, default `0.65`).
- **Response Shape:**

  ```json
  {
    "query": "private office for four with parking",
    "applied_filters": {
      "product_type": null,
      "min_capacity": null,
      "max_price": null
    },
    "cache": {
      "catalog_version": "9be0140ff1471bdf",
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

### 2. Fetch Single Space (`get_space_by_id` / `GET /api/catalog`)

- `get_space_by_id(space_id)` returns the complete validated listing dictionary or raises `CatalogValidationError` on empty/unknown IDs.
- `GET /api/catalog` returns the full 15-item HiveSpace catalog for the web explorer.

---

## 📊 How Results Were Measured

Search quality is benchmarked deterministically with `python -m src.evaluate` against `data/eval_queries.json`:

- **Hit@1 (`100.00%`):** The single expected HiveSpace offering ranks at position `#1`.
- **Hit@3 (`100.00%`):** The expected offering appears within the top 3 returned results.
- **Mean Reciprocal Rank / MRR (`1.0000`):** Measures how high the first relevant match ranks across benchmark queries ($\text{MRR} = \frac{1}{|Q|}\sum_{i=1}^{|Q|}\frac{1}{\text{rank}_i}$).
- **Automated Test Coverage:** `24` unit tests verifying schema validation, failure paths, vector generation, hybrid score bounds, metadata filters, honest capacity notices, and cache invalidation.

---

## 🧠 Key Architecture Decisions & Trade-Offs

| Area | Decision Made | Trade-Off & Rationale |
| :--- | :--- | :--- |
| **Catalog & Add-on Modeling** | Structured JSON (`data/products.json`) with standalone Pantry Pass (`HS-015`) | Keeps nested amenities clean and prevents shared refreshments from polluting semantic similarity across unrelated desk plans. Non-technical editors must validate edits via `src/catalog.py`. |
| **Decoupled Embeddings File** | Precomputed 384-dim vectors stored in `data/embeddings.json` keyed by product ID | Allows swapping or regenerating embedding models without altering pricing/catalog records; requires regenerating `data/embeddings.json` when descriptions change. |
| **Weighted Hybrid Scoring** | Linear blend of semantic cosine similarity (`alpha = 0.65`) and keyword overlap (`0.35`) + metadata filters | Captures both paraphrases (e.g., *"calm spot to focus"*) and exact terms (e.g., *"projector"*, *"parking"*). Requires maintaining a balanced `alpha` weight. |
| **Honest Capacity Fallback** | Surface smallest qualifying larger hourly room (`HS-007`) with a plain notice when no 6-person meeting room exists | Avoids dead-end zero-result screens while transparently informing the member about the capacity difference instead of silently overselling space. |
| **Catalog-Versioned Cache** | Cache query embeddings and search responses keyed by a SHA-256 `catalog_version` hash | Eliminates redundant transformer encoding on repeat queries and auto-invalidates stale results on catalog updates. In-memory cache resets on process restart. |
| **Thin Flask Web Layer** | `app.py` + `templates/index.html` delegating directly to `src.api` and `SearchCache` | Guarantees identical ranking, filtering, caching, and honest notices across CLI scripts, unit tests, and the browser UI without duplicating logic. |

---

## 📝 Handover Summary (Done, Left Out & Next Steps)

- **✅ What Was Done:** Delivered an integrated hybrid semantic product search engine and Flask web explorer for HiveSpace Coworking—including a validated 15-item PKR catalog, `all-MiniLM-L6-v2` embeddings, hybrid semantic + keyword retrieval with filters, `Hit@1`/`Hit@3`/`MRR` evaluation with honest capacity notices, catalog-versioned caching, `24` passing unit tests, and an interactive browser interface (`app.py` + `templates/index.html`).
- **⏸️ What Was Left Out:** Persistent Redis/SQLite caching across server restarts, user authentication/booking payments, and multi-branch city filtering were intentionally excluded so HiveSpace can run the entire stack locally with zero external infrastructure.
- **🔜 What to Do Next:** Add a persistent cache store (SQLite or Redis), expose interactive filter dropdowns (capacity, max PKR price, space type) in the Flask UI, and log anonymized zero-hit queries to expand `data/eval_queries.json`.

---

## 📁 Project Structure

```text
HiveSpace-Coworking/
├── README.md                  # Complete system guide, API spec, metrics & handover notes
├── app.py                     # Flask web server connecting browser UI to src.api & SearchCache
├── templates/
│   └── index.html             # Interactive frontend ("What do you need?" + Full Catalog)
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