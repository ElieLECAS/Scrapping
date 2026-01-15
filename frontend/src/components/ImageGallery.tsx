import { useState } from 'react'
import { Star, ExternalLink, Trash2, X } from 'lucide-react'
import { useToggleFavorite, useSoftDelete } from '../hooks/useResults'
import type { Result } from '../types'

interface ImageGalleryProps {
  results: Result[]
  onUpdate: () => void
}

export default function ImageGallery({ results, onUpdate }: ImageGalleryProps) {
  const [selectedResult, setSelectedResult] = useState<Result | null>(null)
  const toggleFavorite = useToggleFavorite()
  const softDelete = useSoftDelete()

  if (results.length === 0) {
    return (
      <div className="text-center py-12 text-gray-500 dark:text-gray-400">
        Aucun résultat trouvé
      </div>
    )
  }

  return (
    <>
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
        {results.map((result) => (
          <div
            key={result.id}
            className="group relative bg-white dark:bg-gray-800 rounded-lg shadow-md overflow-hidden hover:shadow-xl transition-shadow"
          >
            {/* Image */}
            <div
              className="aspect-square bg-gray-200 dark:bg-gray-700 cursor-pointer"
              onClick={() => setSelectedResult(result)}
            >
              {result.image_url ? (
                <img
                  src={result.image_url}
                  alt={result.title}
                  className="w-full h-full object-cover"
                  loading="lazy"
                />
              ) : (
                <div className="w-full h-full flex items-center justify-center text-gray-400">
                  Pas d'image
                </div>
              )}
            </div>

            {/* Badge favori */}
            {result.is_favorite && (
              <div className="absolute top-2 right-2">
                <Star className="h-6 w-6 fill-yellow-400 text-yellow-400" />
              </div>
            )}

            {/* Info */}
            <div className="p-3">
              <div className="text-xs text-gray-500 dark:text-gray-400 mb-1">
                {result.site}
              </div>
              <h3 className="text-sm font-medium text-gray-900 dark:text-white line-clamp-2 mb-2">
                {result.title}
              </h3>
              <div className="text-lg font-bold text-gray-900 dark:text-white">
                {result.price.toFixed(2)} {result.currency}
              </div>

              {/* Actions */}
              <div className="flex gap-2 mt-3">
                <button
                  onClick={() => {
                    toggleFavorite.mutate(result.id, {
                      onSuccess: onUpdate,
                    })
                  }}
                  className="flex-1 p-2 bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 rounded"
                >
                  <Star
                    className={`h-4 w-4 mx-auto ${
                      result.is_favorite
                        ? 'fill-yellow-400 text-yellow-400'
                        : 'text-gray-600 dark:text-gray-400'
                    }`}
                  />
                </button>
                <a
                  href={result.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex-1 p-2 bg-blue-100 dark:bg-blue-900/30 hover:bg-blue-200 dark:hover:bg-blue-900/50 rounded"
                >
                  <ExternalLink className="h-4 w-4 mx-auto text-blue-600 dark:text-blue-400" />
                </a>
                <button
                  onClick={() => {
                    if (confirm('Supprimer ce résultat ?')) {
                      softDelete.mutate(result.id, {
                        onSuccess: onUpdate,
                      })
                    }
                  }}
                  className="flex-1 p-2 bg-red-100 dark:bg-red-900/30 hover:bg-red-200 dark:hover:bg-red-900/50 rounded"
                >
                  <Trash2 className="h-4 w-4 mx-auto text-red-600 dark:text-red-400" />
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Lightbox */}
      {selectedResult && (
        <div
          className="fixed inset-0 bg-black bg-opacity-90 z-50 flex items-center justify-center p-4"
          onClick={() => setSelectedResult(null)}
        >
          <button
            onClick={() => setSelectedResult(null)}
            className="absolute top-4 right-4 text-white hover:text-gray-300"
          >
            <X className="h-8 w-8" />
          </button>
          <div
            className="max-w-4xl w-full bg-white dark:bg-gray-800 rounded-lg overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex flex-col md:flex-row">
              <div className="md:w-1/2">
                {selectedResult.image_url ? (
                  <img
                    src={selectedResult.image_url}
                    alt={selectedResult.title}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <div className="w-full h-64 bg-gray-200 dark:bg-gray-700 flex items-center justify-center">
                    <span className="text-gray-400">Pas d'image</span>
                  </div>
                )}
              </div>
              <div className="md:w-1/2 p-6">
                <div className="text-sm text-blue-600 dark:text-blue-400 mb-2">
                  {selectedResult.site}
                </div>
                <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-4">
                  {selectedResult.title}
                </h2>
                <div className="text-3xl font-bold text-gray-900 dark:text-white mb-4">
                  {selectedResult.price.toFixed(2)} {selectedResult.currency}
                </div>
                {selectedResult.description && (
                  <p className="text-gray-600 dark:text-gray-400 mb-6">
                    {selectedResult.description}
                  </p>
                )}
                {selectedResult.is_validated && (
                  <div className="mb-4 p-3 bg-green-50 dark:bg-green-900/20 rounded">
                    <div className="text-sm font-medium text-green-800 dark:text-green-400">
                      ✓ Validé par IA
                    </div>
                    {selectedResult.validation_reason && (
                      <div className="text-xs text-green-600 dark:text-green-500 mt-1">
                        {selectedResult.validation_reason}
                      </div>
                    )}
                  </div>
                )}
                <a
                  href={selectedResult.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-500"
                >
                  <ExternalLink className="h-4 w-4 mr-2" />
                  Voir sur {selectedResult.site}
                </a>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
