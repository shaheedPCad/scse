"""Pydantic v2 request/response models."""

from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field


class SearchFilters(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    category: Optional[str] = None
    date_from: Optional[str] = None   # ISO date string "YYYY-MM-DD"
    date_to: Optional[str] = None     # ISO date string "YYYY-MM-DD"
    source: Optional[str] = None


class SearchRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    query: str = Field(..., min_length=1, max_length=1000)
    filters: SearchFilters = Field(default_factory=SearchFilters)
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=50)
    mode: str = Field(default="hybrid", pattern="^(hybrid|bm25_only|vector_only)$")


class SearchResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    snippet: str
    category: str
    source: str
    date: str
    bm25_score: float
    vector_score: float
    rrf_score: float
    top_terms: list[str]


class FacetCount(BaseModel):
    value: str
    count: int


class SearchFacets(BaseModel):
    categories: list[FacetCount] = Field(default_factory=list)
    sources: list[FacetCount] = Field(default_factory=list)


class SearchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    results: list[SearchResult]
    total: int
    page: int
    page_size: int
    query_time_ms: float
    facets: SearchFacets


class LatencyBucket(BaseModel):
    minute: str   # ISO timestamp rounded to minute
    p50_ms: float
    p95_ms: float
    count: int


class TopQuery(BaseModel):
    query: str
    count: int


class TelemetryResponse(BaseModel):
    total_searches: int
    zero_result_rate: float
    p50_ms: float
    p95_ms: float
    p99_ms: float
    latency_over_time: list[LatencyBucket]
    query_volume_per_minute: list[dict[str, Any]]
    top_queries: list[TopQuery]


class HealthResponse(BaseModel):
    status: str
    bm25_docs: int
    chroma_docs: int
