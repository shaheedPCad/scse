import { useState } from "react";
import Highlighter from "react-highlight-words";
import type { SearchResult } from "../types";
import { WhyThisResult } from "./WhyThisResult";

interface ResultCardProps {
  result: SearchResult;
  query: string;
  rank: number;
}

const CATEGORY_COLORS: Record<string, string> = {
  World: "bg-purple-100 text-purple-800",
  Sports: "bg-green-100 text-green-800",
  Business: "bg-blue-100 text-blue-800",
  "Sci/Tech": "bg-orange-100 text-orange-800",
};

export function ResultCard({ result, query, rank }: ResultCardProps) {
  const [showWhy, setShowWhy] = useState(false);
  const categoryColor = CATEGORY_COLORS[result.category] ?? "bg-gray-100 text-gray-800";

  // Highlight query words + top BM25 terms
  const searchWords = [
    ...query.split(/\s+/).filter(Boolean),
    ...result.top_terms,
  ];

  return (
    <article className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm hover:shadow-md transition-shadow duration-150">
      <div className="flex items-start gap-3">
        {/* Rank badge */}
        <div className="flex-shrink-0 w-7 h-7 rounded-full bg-gray-100 flex items-center justify-center">
          <span className="text-xs font-semibold text-gray-500">{rank}</span>
        </div>

        <div className="flex-1 min-w-0">
          {/* Title */}
          <h3 className="text-base font-semibold text-gray-900 leading-snug mb-1 line-clamp-2">
            <Highlighter
              searchWords={searchWords}
              autoEscape={true}
              textToHighlight={result.title}
              highlightClassName="bg-yellow-200 rounded px-0.5"
            />
          </h3>

          {/* Snippet */}
          <p className="text-sm text-gray-600 leading-relaxed mb-2">
            <Highlighter
              searchWords={searchWords}
              autoEscape={true}
              textToHighlight={result.snippet}
              highlightClassName="bg-yellow-200 rounded px-0.5"
            />
          </p>

          {/* Metadata row */}
          <div className="flex flex-wrap items-center gap-2 text-xs text-gray-500">
            <span className={`px-2 py-0.5 rounded-full font-medium ${categoryColor}`}>
              {result.category}
            </span>
            <span>{result.date}</span>
            {result.source && (
              <>
                <span className="text-gray-300">·</span>
                <span className="truncate max-w-[160px]">{result.source}</span>
              </>
            )}
            <span className="text-gray-300">·</span>
            <button
              onClick={() => setShowWhy(!showWhy)}
              className="text-blue-600 hover:text-blue-800 font-medium transition-colors"
            >
              {showWhy ? "Hide explanation" : "Why this result?"}
            </button>
          </div>

          {/* Why this result panel */}
          {showWhy && <WhyThisResult result={result} />}
        </div>
      </div>
    </article>
  );
}

/* Loading skeleton */
export function ResultCardSkeleton() {
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm animate-pulse">
      <div className="flex items-start gap-3">
        <div className="w-7 h-7 rounded-full bg-gray-200 flex-shrink-0" />
        <div className="flex-1 space-y-2">
          <div className="h-4 bg-gray-200 rounded w-3/4" />
          <div className="h-3 bg-gray-200 rounded w-full" />
          <div className="h-3 bg-gray-200 rounded w-5/6" />
          <div className="h-3 bg-gray-200 rounded w-1/2" />
          <div className="flex gap-2 mt-1">
            <div className="h-4 bg-gray-200 rounded-full w-16" />
            <div className="h-4 bg-gray-200 rounded w-20" />
          </div>
        </div>
      </div>
    </div>
  );
}
