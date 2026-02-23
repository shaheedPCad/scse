import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import type { SearchResult, SearchFilters, SearchFacets, SavedSearch, SearchMode } from "../types";

interface SearchState {
  // Current search state
  query: string;
  filters: SearchFilters;
  mode: SearchMode;
  results: SearchResult[];
  total: number;
  page: number;
  pageSize: number;
  queryTimeMs: number | null;
  facets: SearchFacets;
  isLoading: boolean;
  error: string | null;

  // Persisted
  savedSearches: SavedSearch[];

  // Actions
  setQuery: (q: string) => void;
  setFilters: (f: SearchFilters) => void;
  setMode: (m: SearchMode) => void;
  setResults: (data: {
    results: SearchResult[];
    total: number;
    queryTimeMs: number;
    facets: SearchFacets;
  }) => void;
  setPage: (p: number) => void;
  setLoading: (v: boolean) => void;
  setError: (e: string | null) => void;
  saveSearch: (query: string, filters: SearchFilters) => void;
  removeSavedSearch: (id: string) => void;
  applySavedSearch: (saved: SavedSearch) => void;
  reset: () => void;
}

const initialState = {
  query: "",
  filters: {},
  mode: "hybrid" as SearchMode,
  results: [],
  total: 0,
  page: 1,
  pageSize: 10,
  queryTimeMs: null,
  facets: { categories: [], sources: [] },
  isLoading: false,
  error: null,
  savedSearches: [],
};

export const useSearchStore = create<SearchState>()(
  persist(
    (set) => ({
      ...initialState,

      setQuery: (query) => set({ query, page: 1 }),
      setFilters: (filters) => set({ filters, page: 1 }),
      setMode: (mode) => set({ mode }),
      setResults: ({ results, total, queryTimeMs, facets }) =>
        set({ results, total, queryTimeMs, facets }),
      setPage: (page) => set({ page }),
      setLoading: (isLoading) => set({ isLoading }),
      setError: (error) => set({ error }),

      saveSearch: (query, filters) =>
        set((state) => ({
          savedSearches: [
            ...state.savedSearches,
            {
              id: `${Date.now()}`,
              query,
              filters,
              savedAt: new Date().toISOString(),
            },
          ],
        })),

      removeSavedSearch: (id) =>
        set((state) => ({
          savedSearches: state.savedSearches.filter((s) => s.id !== id),
        })),

      applySavedSearch: (saved) =>
        set({ query: saved.query, filters: saved.filters, page: 1 }),

      reset: () => set({ ...initialState }),
    }),
    {
      name: "scse-search-store",
      storage: createJSONStorage(() => localStorage),
      // Only persist savedSearches — do not restore ephemeral search state
      partialize: (state) => ({ savedSearches: state.savedSearches }),
    }
  )
);
