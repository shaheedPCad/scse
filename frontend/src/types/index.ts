export interface SearchFilters {
  category?: string;
  date_from?: string;
  date_to?: string;
  source?: string;
}

export interface SearchResult {
  id: string;
  title: string;
  snippet: string;
  category: string;
  source: string;
  date: string;
  bm25_score: number;
  vector_score: number;
  rrf_score: number;
  top_terms: string[];
}

export interface FacetCount {
  value: string;
  count: number;
}

export interface SearchFacets {
  categories: FacetCount[];
  sources: FacetCount[];
}

export interface SearchResponse {
  results: SearchResult[];
  total: number;
  page: number;
  page_size: number;
  query_time_ms: number;
  facets: SearchFacets;
}

export interface LatencyBucket {
  minute: string;
  p50_ms: number;
  p95_ms: number;
  count: number;
}

export interface TopQuery {
  query: string;
  count: number;
}

export interface TelemetryData {
  total_searches: number;
  zero_result_rate: number;
  p50_ms: number;
  p95_ms: number;
  p99_ms: number;
  latency_over_time: LatencyBucket[];
  query_volume_per_minute: { minute: string; count: number }[];
  top_queries: TopQuery[];
}

export interface SavedSearch {
  id: string;
  query: string;
  filters: SearchFilters;
  savedAt: string;
}

export type SearchMode = "hybrid" | "bm25_only" | "vector_only";
