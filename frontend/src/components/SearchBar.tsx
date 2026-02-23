import React, { useState } from "react";
import { useSearchStore } from "../store/searchStore";
import type { SearchMode } from "../types";

interface SearchBarProps {
  onSearch: () => void;
}

export function SearchBar({ onSearch }: SearchBarProps) {
  const { query, setQuery, mode, setMode, isLoading } = useSearchStore();
  const [localQuery, setLocalQuery] = useState(query);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setQuery(localQuery.trim());
    onSearch();
  };

  return (
    <form onSubmit={handleSubmit} className="w-full">
      <div className="flex gap-2 items-center">
        <div className="relative flex-1">
          <input
            type="text"
            value={localQuery}
            onChange={(e) => setLocalQuery(e.target.value)}
            placeholder="Search news articles..."
            className="w-full px-4 py-3 pr-12 text-base border border-gray-300 rounded-lg shadow-sm
                       focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent
                       bg-white text-gray-900 placeholder-gray-400"
            disabled={isLoading}
          />
          {localQuery && (
            <button
              type="button"
              onClick={() => setLocalQuery("")}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
            >
              ✕
            </button>
          )}
        </div>

        <select
          value={mode}
          onChange={(e) => setMode(e.target.value as SearchMode)}
          className="px-3 py-3 border border-gray-300 rounded-lg bg-white text-sm text-gray-700
                     focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="hybrid">Hybrid</option>
          <option value="bm25_only">BM25 only</option>
          <option value="vector_only">Vector only</option>
        </select>

        <button
          type="submit"
          disabled={isLoading || !localQuery.trim()}
          className="px-6 py-3 bg-blue-600 text-white font-medium rounded-lg shadow-sm
                     hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed
                     transition-colors duration-150"
        >
          {isLoading ? "Searching..." : "Search"}
        </button>
      </div>
    </form>
  );
}
