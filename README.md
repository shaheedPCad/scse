# Semantic Communication Search Engine

Most search is keyword matching. You type "heart attack" and get back articles that contain those exact words — nothing about "cardiac arrest" or "myocardial infarction", even though they mean the same thing. This project is an attempt to do better.

SCSE is a hybrid search engine built on top of 120,000 AG News articles. It combines two fundamentally different ways of finding relevant documents and merges them into a single ranked list. The result is a search experience that understands meaning, not just words.

---

## How the search works

When you submit a query, three things happen roughly in parallel.

The first is a BM25 pass — the same algorithm that powers Elasticsearch under the hood. It's fast, deterministic, and great at exact or near-exact matches. It scores every document in the corpus based on term frequency and how rare each word is.

The second is a vector search. Your query is sent to OpenAI's `text-embedding-3-small` model, which converts it into a 1536-dimensional vector that captures semantic meaning. ChromaDB finds the documents whose embeddings are closest to that vector in cosine space. This is what lets a query like "heart problems" surface articles about "cardiac events."

Both searches return a ranked list of candidates. The third step fuses them using Reciprocal Rank Fusion — a technique that doesn't care about the raw scores, only about where each document ranked in each list. A document that appears at rank 3 in BM25 and rank 7 in vector search will score higher than one that only appears in one of them. After fusion, the top candidates get one final cosine reranking pass against the query embedding to clean up the order.

The whole pipeline runs in under 500ms for most queries.

---

## The "Why this result?" panel

Every result card has a toggle that breaks down exactly why it was returned — a bar showing its raw BM25 score, its vector similarity score, and its final fused score. It also shows which terms from your query matched most strongly in the BM25 index. This came from wanting the system to be auditable, not just a black box that returns results.

---

## Architecture

The system has three layers.

The **frontend** is a React app served by Vite. It talks to the backend over a proxied `/api` route and stores nothing on a server — saved searches live in `localStorage` via Zustand's persistence middleware.

The **backend** is a FastAPI server. On startup, it fetches the full corpus from ChromaDB in batches and builds a BM25 index in memory. Every incoming search request runs the hybrid pipeline, logs latency and query data to an in-memory deque (capped at 10,000 entries), and returns paginated results with facet counts for the sidebar filters. The telemetry endpoint aggregates this data into per-minute buckets for the dashboard charts.

**ChromaDB** runs in Docker and holds the 120K articles with their embeddings and metadata (category, date, source). The ingestion script loads the dataset from HuggingFace, generates embeddings in batches of 100, and upserts everything into ChromaDB. It's resumable — running it twice won't create duplicates.

---

## Tech stack

**Backend:** Python, FastAPI, rank-bm25, OpenAI API, ChromaDB, NumPy, Pydantic v2

**Frontend:** React, TypeScript, Tailwind CSS, Zustand, Recharts, react-highlight-words, Axios

**Infrastructure:** Docker (ChromaDB), Vite (dev server + proxy)

**Dataset:** [fancyzhx/ag_news](https://huggingface.co/datasets/fancyzhx/ag_news) via HuggingFace Datasets — 120K news articles across World, Sports, Business, and Sci/Tech

---

## Getting started

You'll need Docker, Python 3.11+, Node 20+, and an OpenAI API key.

```bash
git clone https://github.com/your-username/scse.git
cd scse
cp .env.example .env
# set OPENAI_API_KEY in .env
```

Start ChromaDB:

```bash
docker compose up -d
```

Index the data — this is the only step that costs money (about $0.50 for 50K articles):

```bash
cd ingestion
pip install -r requirements.txt
python ingest.py --limit 50000   # drop --limit for the full 120K
```

Start the backend:

```bash
cd ../backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Start the frontend:

```bash
cd ../frontend
npm install
npm run dev
# → http://localhost:5173
```

The backend will log when the BM25 index is ready. After that, searches should work. The telemetry page at `/telemetry` will populate after you've run a handful of queries.

---

## Evaluating result quality

```bash
cd ingestion
python evaluate.py
```

This runs 200 test queries (50 per category) against both BM25-only and hybrid mode and computes NDCG@10 for each. Results are written to `evaluation_results.json`. Category match is used as binary relevance — it's a rough proxy, but it's honest about what it's measuring.

---

## API

`POST /search` — accepts `query`, optional `filters` (category, date range), `page`, `page_size`, and `mode` (`hybrid`, `bm25_only`, or `vector_only`). Returns results with per-document BM25, vector, and RRF scores.

`GET /telemetry` — returns p50/p95/p99 latency, query volume per minute, top queries, and zero-result rate.

`GET /health` — returns the BM25 doc count and ChromaDB doc count. Useful for confirming the index built correctly on startup.
