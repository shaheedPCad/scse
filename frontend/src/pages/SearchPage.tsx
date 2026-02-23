import { useCallback, useRef } from "react";
import { Link } from "react-router-dom";
import { search as apiSearch } from "../api/client";
import { useSearchStore } from "../store/searchStore";
import { SearchBar } from "../components/SearchBar";
import { FiltersSidebar } from "../components/FiltersSidebar";
import { ResultCard, ResultCardSkeleton } from "../components/ResultCard";
import { ExportButton } from "../components/ExportButton";
import { SavedSearches } from "../components/SavedSearches";

export function SearchPage() {
  const store = useSearchStore();
  const abortRef = useRef<AbortController | null>(null);

  const runSearch = useCallback(async () => {
    const { query, filters, page, pageSize, mode } = useSearchStore.getState();
    if (!query.trim()) return;

    // Cancel previous request
    abortRef.current?.abort();
    abortRef.current = new AbortController();

    store.setLoading(true);
    store.setError(null);

    try {
      const resp = await apiSearch(query, filters, page, pageSize, mode);
      store.setResults({
        results: resp.results,
        total: resp.total,
        queryTimeMs: resp.query_time_ms,
        facets: resp.facets,
      });
    } catch (err: unknown) {
      if ((err as { name?: string }).name !== "CanceledError") {
        const msg = err instanceof Error ? err.message : "Search failed";
        store.setError(msg);
      }
    } finally {
      store.setLoading(false);
    }
  }, []); // eslint-disable-line

  const handlePageChange = (newPage: number) => {
    store.setPage(newPage);
    // Trigger search with updated page (read from store after setPage)
    setTimeout(runSearch, 0);
  };

  const { results, total, queryTimeMs, isLoading, error, query, page, pageSize } = store;
  const totalPages = Math.ceil(total / pageSize);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-screen-xl mx-auto px-4 py-4 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 shrink-0">
            <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
              <span className="text-white text-xs font-bold">S</span>
            </div>
            <span className="font-bold text-gray-900 text-lg hidden sm:block">SCSE</span>
          </div>
          <div className="flex-1 max-w-2xl">
            <SearchBar onSearch={runSearch} />
          </div>
          <Link
            to="/telemetry"
            className="shrink-0 text-sm text-gray-500 hover:text-gray-900 font-medium transition-colors"
          >
            Telemetry
          </Link>
        </div>
      </header>

      {/* 3-column layout */}
      <div className="max-w-screen-xl mx-auto px-4 py-6 flex gap-6">
        {/* Left: Filters */}
        <aside className="w-52 shrink-0 hidden lg:block">
          <div className="bg-white border border-gray-200 rounded-xl p-4 sticky top-6">
            <FiltersSidebar onFilter={runSearch} />
          </div>
        </aside>

        {/* Center: Results */}
        <main className="flex-1 min-w-0">
          {/* Results header */}
          {(results.length > 0 || isLoading) && (
            <div className="flex items-center justify-between mb-4">
              <div className="text-sm text-gray-500">
                {isLoading ? (
                  <span>Searching...</span>
                ) : (
                  <span>
                    <span className="font-medium text-gray-900">{total.toLocaleString()}</span> results
                    {queryTimeMs !== null && (
                      <span> in {queryTimeMs.toFixed(0)}ms</span>
                    )}
                  </span>
                )}
              </div>
              {!isLoading && results.length > 0 && (
                <ExportButton results={results} query={query} />
              )}
            </div>
          )}

          {/* Error state */}
          {error && (
            <div className="bg-red-50 border border-red-200 rounded-xl p-4 mb-4">
              <p className="text-sm text-red-800 font-medium">Search error</p>
              <p className="text-sm text-red-600 mt-1">{error}</p>
              <p className="text-xs text-red-500 mt-1">
                Make sure the backend is running: <code>uvicorn app.main:app --port 8000</code>
              </p>
            </div>
          )}

          {/* Loading skeletons */}
          {isLoading && (
            <div className="space-y-3">
              {Array.from({ length: 5 }).map((_, i) => (
                <ResultCardSkeleton key={i} />
              ))}
            </div>
          )}

          {/* Results list */}
          {!isLoading && results.length > 0 && (
            <div className="space-y-3">
              {results.map((result, i) => (
                <ResultCard
                  key={result.id}
                  result={result}
                  query={query}
                  rank={(page - 1) * pageSize + i + 1}
                />
              ))}
            </div>
          )}

          {/* Empty state */}
          {!isLoading && query && results.length === 0 && !error && (
            <div className="text-center py-16">
              <div className="text-4xl mb-3">🔍</div>
              <p className="text-gray-600 font-medium">No results found for "{query}"</p>
              <p className="text-gray-400 text-sm mt-1">Try different keywords or clear the filters.</p>
            </div>
          )}

          {/* Welcome state */}
          {!isLoading && !query && results.length === 0 && !error && (
            <div className="text-center py-16">
              <div className="text-4xl mb-3">📰</div>
              <p className="text-gray-700 font-semibold text-lg">Search AG News</p>
              <p className="text-gray-400 text-sm mt-2 max-w-sm mx-auto">
                Hybrid BM25 + semantic vector search over 120K news articles with
                result highlighting and explainability.
              </p>
              <div className="flex flex-wrap gap-2 justify-center mt-4">
                {["climate change", "machine learning", "stock market crash", "World Cup"].map((q) => (
                  <button
                    key={q}
                    onClick={() => {
                      store.setQuery(q);
                      setTimeout(runSearch, 0);
                    }}
                    className="text-xs px-3 py-1.5 bg-white border border-gray-300 rounded-full
                               text-gray-600 hover:border-blue-400 hover:text-blue-600 transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Pagination */}
          {!isLoading && totalPages > 1 && (
            <div className="flex items-center justify-center gap-2 mt-6">
              <button
                onClick={() => handlePageChange(page - 1)}
                disabled={page <= 1}
                className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg disabled:opacity-40
                           hover:bg-gray-50 transition-colors"
              >
                Previous
              </button>
              <span className="text-sm text-gray-500">
                Page {page} of {totalPages}
              </span>
              <button
                onClick={() => handlePageChange(page + 1)}
                disabled={page >= totalPages}
                className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg disabled:opacity-40
                           hover:bg-gray-50 transition-colors"
              >
                Next
              </button>
            </div>
          )}
        </main>

        {/* Right: Saved searches */}
        <aside className="w-56 shrink-0 hidden xl:block">
          <div className="bg-white border border-gray-200 rounded-xl p-4 sticky top-6">
            <SavedSearches onApply={runSearch} />
          </div>
        </aside>
      </div>
    </div>
  );
}
