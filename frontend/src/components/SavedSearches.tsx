import { useSearchStore } from "../store/searchStore";

interface SavedSearchesProps {
  onApply: () => void;
}

export function SavedSearches({ onApply }: SavedSearchesProps) {
  const { savedSearches, removeSavedSearch, applySavedSearch, query, filters, saveSearch } =
    useSearchStore();

  const handleSave = () => {
    if (query.trim()) {
      saveSearch(query.trim(), filters);
    }
  };

  const handleApply = (saved: (typeof savedSearches)[0]) => {
    applySavedSearch(saved);
    onApply();
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-gray-700 uppercase tracking-wide">
          Saved Searches
        </h2>
        <span className="text-xs text-gray-400">{savedSearches.length}/20</span>
      </div>

      {query.trim() && (
        <button
          onClick={handleSave}
          className="w-full text-sm px-3 py-2 border border-dashed border-blue-300 rounded-lg
                     text-blue-600 hover:bg-blue-50 transition-colors"
        >
          + Save "{query.slice(0, 25)}{query.length > 25 ? "..." : ""}"
        </button>
      )}

      {savedSearches.length === 0 ? (
        <p className="text-xs text-gray-400 text-center py-4">
          No saved searches yet.
          <br />
          Run a search and click "Save" above.
        </p>
      ) : (
        <div className="space-y-1.5">
          {[...savedSearches].reverse().map((saved) => (
            <div
              key={saved.id}
              className="group flex items-center gap-2 p-2 rounded-lg border border-gray-200
                         hover:border-blue-200 hover:bg-blue-50 transition-colors"
            >
              <button
                onClick={() => handleApply(saved)}
                className="flex-1 text-left min-w-0"
              >
                <p className="text-sm font-medium text-gray-800 truncate">{saved.query}</p>
                {saved.filters.category && (
                  <p className="text-xs text-gray-400">{saved.filters.category}</p>
                )}
                <p className="text-xs text-gray-300">
                  {new Date(saved.savedAt).toLocaleDateString()}
                </p>
              </button>
              <button
                onClick={() => removeSavedSearch(saved.id)}
                className="opacity-0 group-hover:opacity-100 text-gray-400 hover:text-red-500
                           text-xs transition-opacity shrink-0"
                title="Remove"
              >
                ✕
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
