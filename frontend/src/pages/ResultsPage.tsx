import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, Download, Grid3x3, Table as TableIcon } from 'lucide-react'
import { searchesApi, resultsApi } from '../lib/api'
import { useResults } from '../hooks/useResults'
import { useWebSocket } from '../hooks/useWebSocket'
import ResultsTable from '../components/ResultsTable'
import ImageGallery from '../components/ImageGallery'
import RealtimeProgress from '../components/RealtimeProgress'
import ResultFilters from '../components/ResultFilters'

export default function ResultsPage() {
  const { searchId } = useParams<{ searchId: string }>()
  const [viewMode, setViewMode] = useState<'table' | 'gallery'>('table')
  const [filters, setFilters] = useState({
    only_favorites: false,
    site_filter: undefined as string | undefined,
    search_text: '',
  })

  // Récupérer les infos de la recherche
  const { data: search, refetch: refetchSearch } = useQuery({
    queryKey: ['search', searchId],
    queryFn: () => searchesApi.get(searchId!),
    enabled: !!searchId,
  })

  // Récupérer les résultats avec filtres
  const { data: resultsData, isLoading, refetch } = useResults(searchId!, filters)

  // WebSocket pour le temps réel
  const { lastMessage, isConnected } = useWebSocket(searchId || null)

  // Rafraîchir les résultats quand le scraping est terminé
  useEffect(() => {
    if (lastMessage?.type === 'status' && lastMessage.status === 'completed') {
      refetch()
      refetchSearch()
    }
  }, [lastMessage, refetch, refetchSearch])

  const handleExport = async () => {
    try {
      const blob = await resultsApi.exportCsv(searchId!, filters.only_favorites)
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `results_${searchId}.csv`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (error) {
      console.error('Error exporting:', error)
    }
  }

  if (!search) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    )
  }

  const isScrapingInProgress = search.status === 'running' || search.status === 'pending'

  return (
    <div className="px-4 sm:px-6 lg:px-8">
      {/* En-tête */}
      <div className="sm:flex sm:items-center sm:justify-between mb-6">
        <div className="flex items-center">
          <Link
            to="/searches"
            className="mr-4 text-gray-600 hover:text-gray-900 dark:text-gray-400 dark:hover:text-gray-100"
          >
            <ArrowLeft className="h-6 w-6" />
          </Link>
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
              Résultats: {search.keywords.join(', ')}
            </h1>
            <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              {search.price_min} - {search.price_max} {search.currency} • {resultsData?.total || 0} résultats
            </p>
          </div>
        </div>
        <div className="mt-4 sm:mt-0 flex gap-2">
          <button
            onClick={() => setViewMode('table')}
            className={`p-2 rounded-md ${
              viewMode === 'table'
                ? 'bg-blue-600 text-white'
                : 'bg-gray-200 text-gray-700 dark:bg-gray-700 dark:text-gray-300'
            }`}
          >
            <TableIcon className="h-5 w-5" />
          </button>
          <button
            onClick={() => setViewMode('gallery')}
            className={`p-2 rounded-md ${
              viewMode === 'gallery'
                ? 'bg-blue-600 text-white'
                : 'bg-gray-200 text-gray-700 dark:bg-gray-700 dark:text-gray-300'
            }`}
          >
            <Grid3x3 className="h-5 w-5" />
          </button>
          <button
            onClick={handleExport}
            className="flex items-center px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-500"
          >
            <Download className="h-4 w-4 mr-2" />
            Export CSV
          </button>
        </div>
      </div>

      {/* Barre de progression temps réel */}
      {isScrapingInProgress && (
        <RealtimeProgress
          lastMessage={lastMessage}
          isConnected={isConnected}
        />
      )}

      {/* Filtres */}
      <ResultFilters
        filters={filters}
        onFiltersChange={setFilters}
        availableSites={resultsData?.available_sites || []}
      />

      {/* Contenu */}
      <div className="mt-6">
        {isLoading ? (
          <div className="flex justify-center items-center h-64">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
          </div>
        ) : viewMode === 'table' ? (
          <ResultsTable results={resultsData?.results || []} onUpdate={refetch} />
        ) : (
          <ImageGallery results={resultsData?.results || []} onUpdate={refetch} />
        )}
      </div>
    </div>
  )
}
