import { Search, Star, X } from 'lucide-react'

interface ResultFiltersProps {
  filters: {
    only_favorites: boolean
    site_filter?: string
    search_text: string
  }
  onFiltersChange: (filters: any) => void
  availableSites: string[]
}

export default function ResultFilters({
  filters,
  onFiltersChange,
  availableSites,
}: ResultFiltersProps) {
  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Recherche texte */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
          <input
            type="text"
            placeholder="Rechercher dans les résultats..."
            value={filters.search_text}
            onChange={(e) =>
              onFiltersChange({ ...filters, search_text: e.target.value })
            }
            className="w-full pl-10 pr-10 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
          />
          {filters.search_text && (
            <button
              onClick={() => onFiltersChange({ ...filters, search_text: '' })}
              className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-gray-600"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        {/* Filtre par site */}
        <div>
          <select
            value={filters.site_filter || ''}
            onChange={(e) =>
              onFiltersChange({
                ...filters,
                site_filter: e.target.value || undefined,
              })
            }
            className="w-full py-2 px-3 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
          >
            <option value="">Tous les sites</option>
            {availableSites.map((site) => (
              <option key={site} value={site}>
                {site}
              </option>
            ))}
          </select>
        </div>

        {/* Filtre favoris */}
        <div>
          <button
            onClick={() =>
              onFiltersChange({
                ...filters,
                only_favorites: !filters.only_favorites,
              })
            }
            className={`w-full flex items-center justify-center px-4 py-2 rounded-md ${
              filters.only_favorites
                ? 'bg-yellow-100 text-yellow-800 border border-yellow-300'
                : 'bg-gray-100 text-gray-700 border border-gray-300 dark:bg-gray-700 dark:text-gray-300 dark:border-gray-600'
            }`}
          >
            <Star
              className={`h-4 w-4 mr-2 ${
                filters.only_favorites ? 'fill-yellow-400' : ''
              }`}
            />
            {filters.only_favorites ? 'Favoris uniquement' : 'Tous les résultats'}
          </button>
        </div>
      </div>
    </div>
  )
}
