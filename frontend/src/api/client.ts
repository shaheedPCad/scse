import axios from "axios";
import type { SearchFilters, SearchResponse, TelemetryData, SearchMode } from "../types";

const api = axios.create({
  baseURL: "/api",
  headers: { "Content-Type": "application/json" },
  timeout: 30_000,
});

export async function search(
  query: string,
  filters: SearchFilters,
  page: number,
  pageSize: number,
  mode: SearchMode = "hybrid"
): Promise<SearchResponse> {
  const { data } = await api.post<SearchResponse>("/search", {
    query,
    filters,
    page,
    page_size: pageSize,
    mode,
  });
  return data;
}

export async function getTelemetry(): Promise<TelemetryData> {
  const { data } = await api.get<TelemetryData>("/telemetry");
  return data;
}

export async function getHealth(): Promise<{ status: string; bm25_docs: number; chroma_docs: number }> {
  const { data } = await api.get("/health");
  return data;
}
