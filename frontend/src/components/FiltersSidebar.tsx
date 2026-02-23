import { useSearchStore } from "../store/searchStore";

interface FiltersSidebarProps {
  onFilter: () => void;
}

const CATEGORIES = ["World", "Sports", "Business", "Sci/Tech"];

export function FiltersSidebar({ onFilter }: FiltersSidebarProps) {
  const { filters, setFilters, facets } = useSearchStore();

  const handleCategory = (cat: string) => {
    setFilters({ ...filters, category: filters.category === cat ? undefined : cat });
    onFilter();
  };

  const handleDateFrom = (val: string) => {
    setFilters({ ...filters, date_from: val || undefined });
  };

  const handleDateTo = (val: string) => {
    setFilters({ ...filters, date_to: val || undefined });
  };

  const handleClear = () => {
    setFilters({});
    onFilter();
  };

  const hasFilters = filters.category || filters.date_from || filters.date_to || filters.source;

  // Merge static categories with facet counts
  const categoryFacets = CATEGORIES.map((cat) => {
    const facet = facets.categories.find((f) => f.value === cat);
    return { value: cat, count: facet?.count ?? 0 };
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-gray-700 uppercase tracking-wide">Filters</h2>
        {hasFilters && (
          <button
            onClick={handleClear}
            className="text-xs text-blue-600 hover:text-blue-800 font-medium"
          >
            Clear all
          </button>
        )}
      </div>

      {/* Category filter */}
      <div>
        <h3 className="text-xs font-medium text-gray-500 uppercase tracking-wide mb-2">Category</h3>
        <div className="space-y-1">
          {categoryFacets.map(({ value, count }) => (
            <button
              key={value}
              onClick={() => handleCategory(value)}
              className={`w-full flex items-center justify-between px-3 py-2 rounded-md text-sm
                         transition-colors duration-100 ${
                           filters.category === value
                             ? "bg-blue-100 text-blue-800 font-medium"
                             : "text-gray-700 hover:bg-gray-100"
                         }`}
            >
              <span>{value}</span>
              {count > 0 && (
                <span className="text-xs text-gray-400 bg-gray-200 rounded-full px-1.5 py-0.5">
                  {count}
                </span>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Date range filter */}
      <div>
        <h3 className="text-xs font-medium text-gray-500 uppercase tracking-wide mb-2">Date Range</h3>
        <div className="space-y-2">
          <div>
            <label className="text-xs text-gray-500 mb-1 block">From</label>
            <input
              type="date"
              value={filters.date_from || ""}
              onChange={(e) => handleDateFrom(e.target.value)}
              min="2020-01-01"
              max="2023-12-31"
              className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded-md
                         focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="text-xs text-gray-500 mb-1 block">To</label>
            <input
              type="date"
              value={filters.date_to || ""}
              onChange={(e) => handleDateTo(e.target.value)}
              min="2020-01-01"
              max="2023-12-31"
              className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded-md
                         focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>
          {(filters.date_from || filters.date_to) && (
            <button
              onClick={onFilter}
              className="w-full text-xs text-center py-1.5 bg-blue-600 text-white rounded-md
                         hover:bg-blue-700 transition-colors"
            >
              Apply dates
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
