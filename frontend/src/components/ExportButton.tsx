import type { SearchResult } from "../types";

interface ExportButtonProps {
  results: SearchResult[];
  query: string;
}

function toCSV(results: SearchResult[], query: string): string {
  const header = ["rank", "id", "title", "category", "date", "source", "bm25_score", "vector_score", "rrf_score", "snippet"];
  const rows = results.map((r, i) => [
    i + 1,
    r.id,
    `"${r.title.replace(/"/g, '""')}"`,
    r.category,
    r.date,
    r.source,
    r.bm25_score.toFixed(4),
    r.vector_score.toFixed(4),
    r.rrf_score.toFixed(6),
    `"${r.snippet.replace(/"/g, '""').replace(/\n/g, " ")}"`,
  ]);
  const meta = `# Query: ${query}\n# Exported: ${new Date().toISOString()}\n`;
  return meta + [header, ...rows].map((r) => r.join(",")).join("\n");
}

function download(content: string, filename: string, mimeType: string) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function ExportButton({ results, query }: ExportButtonProps) {
  if (results.length === 0) return null;

  const slug = query.replace(/\s+/g, "_").replace(/[^a-zA-Z0-9_]/g, "").slice(0, 30);
  const ts = new Date().toISOString().slice(0, 10);

  const handleCSV = () => {
    download(toCSV(results, query), `scse_${slug}_${ts}.csv`, "text/csv");
  };

  const handleJSON = () => {
    const payload = { query, exported_at: new Date().toISOString(), results };
    download(JSON.stringify(payload, null, 2), `scse_${slug}_${ts}.json`, "application/json");
  };

  return (
    <div className="flex gap-2">
      <button
        onClick={handleCSV}
        className="text-xs px-3 py-1.5 border border-gray-300 rounded-md text-gray-600
                   hover:bg-gray-50 transition-colors"
      >
        Export CSV
      </button>
      <button
        onClick={handleJSON}
        className="text-xs px-3 py-1.5 border border-gray-300 rounded-md text-gray-600
                   hover:bg-gray-50 transition-colors"
      >
        Export JSON
      </button>
    </div>
  );
}
