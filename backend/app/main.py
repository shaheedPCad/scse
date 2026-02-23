"""FastAPI application — CORS, lifespan, routes, telemetry logging."""

import logging
import os
import time
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

from .bm25_index import bm25_index
from .chroma_client import get_collection
from .models import HealthResponse, SearchRequest, SearchResponse, TelemetryResponse
from .search import hybrid_search
from .startup import build_bm25_index
from .telemetry import (
    get_latency_over_time,
    get_percentiles,
    get_query_volume_per_minute,
    get_top_queries,
    get_total_searches,
    get_zero_result_rate,
    record_search,
)

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "info").upper(),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: build BM25 index from ChromaDB corpus."""
    logger.info("Starting SCSE backend...")
    try:
        n = build_bm25_index()
        logger.info(f"Ready. BM25 index has {n:,} documents.")
    except Exception as e:
        logger.error(f"Failed to build BM25 index: {e}")
        logger.warning("Backend will start but search may be degraded.")
    yield
    logger.info("Shutting down.")


app = FastAPI(
    title="Semantic Communication Search Engine",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    try:
        collection = get_collection()
        chroma_count = collection.count()
    except Exception:
        chroma_count = -1
    return HealthResponse(
        status="ok",
        bm25_docs=bm25_index.doc_count,
        chroma_docs=chroma_count,
    )


@app.post("/search", response_model=SearchResponse)
async def search(
    request: SearchRequest,
    background_tasks: BackgroundTasks,
) -> SearchResponse:
    t0 = time.perf_counter()

    try:
        results, total, facets = await hybrid_search(
            query=request.query,
            filters=request.filters,
            page=request.page,
            page_size=request.page_size,
            mode=request.mode,
        )
    except Exception as e:
        logger.exception(f"Search error for query '{request.query}': {e}")
        raise HTTPException(status_code=500, detail=str(e))

    elapsed_ms = (time.perf_counter() - t0) * 1000

    # Log telemetry in background (non-blocking)
    background_tasks.add_task(
        record_search,
        query=request.query,
        latency_ms=elapsed_ms,
        result_count=total,
    )

    return SearchResponse(
        results=results,
        total=total,
        page=request.page,
        page_size=request.page_size,
        query_time_ms=round(elapsed_ms, 2),
        facets=facets,
    )


@app.get("/telemetry", response_model=TelemetryResponse)
async def telemetry() -> TelemetryResponse:
    percentiles = get_percentiles()
    return TelemetryResponse(
        total_searches=get_total_searches(),
        zero_result_rate=get_zero_result_rate(),
        p50_ms=percentiles["p50"],
        p95_ms=percentiles["p95"],
        p99_ms=percentiles["p99"],
        latency_over_time=get_latency_over_time(),
        query_volume_per_minute=get_query_volume_per_minute(),
        top_queries=get_top_queries(),
    )
