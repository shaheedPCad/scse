import type { SearchResult } from "../types";

interface WhyThisResultProps {
  result: SearchResult;
}

function ScoreBar({ label, score, maxScore, color }: {
  label: string;
  score: number;
  maxScore: number;
  color: string;
}) {
  const pct = maxScore > 0 ? Math.min((score / maxScore) * 100, 100) : 0;
  return (
    <div>
      <div className="flex justify-between text-xs text-gray-600 mb-0.5">
        <span>{label}</span>
        <span className="font-mono">{score.toFixed(4)}</span>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2">
        <div
          className={`${color} h-2 rounded-full transition-all duration-300`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

export function WhyThisResult({ result }: WhyThisResultProps) {
  const maxBm25 = 20;   // rough upper bound for display
  const maxVector = 1;
  const maxRrf = 0.1;

  return (
    <div className="mt-3 p-3 bg-amber-50 border border-amber-200 rounded-lg">
      <p className="text-xs font-semibold text-amber-800 mb-2">Why this result?</p>

      <div className="space-y-2 mb-3">
        <ScoreBar
          label="BM25 (lexical)"
          score={result.bm25_score}
          maxScore={maxBm25}
          color="bg-orange-400"
        />
        <ScoreBar
          label="Vector (semantic)"
          score={result.vector_score}
          maxScore={maxVector}
          color="bg-blue-400"
        />
        <ScoreBar
          label="RRF (fused)"
          score={result.rrf_score}
          maxScore={maxRrf}
          color="bg-green-500"
        />
      </div>

      {result.top_terms.length > 0 && (
        <div>
          <p className="text-xs text-gray-500 mb-1">Top matching terms:</p>
          <div className="flex flex-wrap gap-1">
            {result.top_terms.map((term) => (
              <span
                key={term}
                className="inline-block bg-yellow-100 border border-yellow-300 text-yellow-800
                           text-xs px-1.5 py-0.5 rounded font-mono"
              >
                {term}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
