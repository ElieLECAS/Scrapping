import { useState, useMemo } from 'react'
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  flexRender,
  createColumnHelper,
  SortingState,
} from '@tanstack/react-table'
import { Star, ExternalLink, Trash2, ArrowUpDown } from 'lucide-react'
import { useToggleFavorite, useSoftDelete } from '../hooks/useResults'
import type { Result } from '../types'

interface ResultsTableProps {
  results: Result[]
  onUpdate: () => void
}

const columnHelper = createColumnHelper<Result>()

export default function ResultsTable({ results, onUpdate }: ResultsTableProps) {
  const [sorting, setSorting] = useState<SortingState>([])
  const toggleFavorite = useToggleFavorite()
  const softDelete = useSoftDelete()

  const columns = useMemo(
    () => [
      columnHelper.display({
        id: 'image',
        header: 'Image',
        cell: (info) => (
          <div className="h-16 w-16 flex-shrink-0">
            {info.row.original.image_url ? (
              <img
                src={info.row.original.image_url}
                alt={info.row.original.title}
                className="h-16 w-16 object-cover rounded"
              />
            ) : (
              <div className="h-16 w-16 bg-gray-200 dark:bg-gray-700 rounded flex items-center justify-center text-gray-400 text-xs">
                Pas d'image
              </div>
            )}
          </div>
        ),
      }),
      columnHelper.accessor('site', {
        header: 'Site',
        cell: (info) => (
          <span className="inline-flex items-center rounded-md bg-blue-50 px-2 py-1 text-xs font-medium text-blue-700 ring-1 ring-inset ring-blue-700/10 dark:bg-blue-900/20 dark:text-blue-300">
            {info.getValue()}
          </span>
        ),
      }),
      columnHelper.accessor('title', {
        header: 'Titre',
        cell: (info) => (
          <div className="max-w-md">
            <div className="font-medium text-gray-900 dark:text-white truncate">
              {info.getValue()}
            </div>
            {info.row.original.description && (
              <div className="text-sm text-gray-500 dark:text-gray-400 truncate">
                {info.row.original.description}
              </div>
            )}
          </div>
        ),
      }),
      columnHelper.accessor('price', {
        header: ({ column }) => (
          <button
            onClick={() => column.toggleSorting()}
            className="flex items-center gap-1"
          >
            Prix
            <ArrowUpDown className="h-3 w-3" />
          </button>
        ),
        cell: (info) => (
          <span className="font-semibold text-gray-900 dark:text-white">
            {info.getValue().toFixed(2)} {info.row.original.currency}
          </span>
        ),
      }),
      columnHelper.accessor('is_validated', {
        header: 'Validé',
        cell: (info) =>
          info.getValue() ? (
            <span className="text-green-600 text-xs">✓ Oui</span>
          ) : (
            <span className="text-gray-400 text-xs">Non</span>
          ),
      }),
      columnHelper.display({
        id: 'actions',
        header: 'Actions',
        cell: (info) => (
          <div className="flex items-center gap-2">
            <button
              onClick={() => {
                toggleFavorite.mutate(info.row.original.id, {
                  onSuccess: onUpdate,
                })
              }}
              className="p-1 hover:bg-gray-100 dark:hover:bg-gray-700 rounded"
            >
              <Star
                className={`h-5 w-5 ${
                  info.row.original.is_favorite
                    ? 'fill-yellow-400 text-yellow-400'
                    : 'text-gray-400'
                }`}
              />
            </button>
            <a
              href={info.row.original.url}
              target="_blank"
              rel="noopener noreferrer"
              className="p-1 hover:bg-gray-100 dark:hover:bg-gray-700 rounded"
            >
              <ExternalLink className="h-5 w-5 text-blue-600" />
            </a>
            <button
              onClick={() => {
                if (confirm('Supprimer ce résultat ?')) {
                  softDelete.mutate(info.row.original.id, {
                    onSuccess: onUpdate,
                  })
                }
              }}
              className="p-1 hover:bg-gray-100 dark:hover:bg-gray-700 rounded"
            >
              <Trash2 className="h-5 w-5 text-red-600" />
            </button>
          </div>
        ),
      }),
    ],
    [toggleFavorite, softDelete, onUpdate]
  )

  const table = useReactTable({
    data: results,
    columns,
    state: {
      sorting,
    },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  })

  if (results.length === 0) {
    return (
      <div className="text-center py-12 text-gray-500 dark:text-gray-400">
        Aucun résultat trouvé
      </div>
    )
  }

  return (
    <div className="overflow-x-auto bg-white dark:bg-gray-800 rounded-lg shadow">
      <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
        <thead className="bg-gray-50 dark:bg-gray-900">
          {table.getHeaderGroups().map((headerGroup) => (
            <tr key={headerGroup.id}>
              {headerGroup.headers.map((header) => (
                <th
                  key={header.id}
                  className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider"
                >
                  {header.isPlaceholder
                    ? null
                    : flexRender(
                        header.column.columnDef.header,
                        header.getContext()
                      )}
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody className="bg-white dark:bg-gray-800 divide-y divide-gray-200 dark:divide-gray-700">
          {table.getRowModel().rows.map((row) => (
            <tr key={row.id} className="hover:bg-gray-50 dark:hover:bg-gray-700">
              {row.getVisibleCells().map((cell) => (
                <td key={cell.id} className="px-6 py-4 whitespace-nowrap">
                  {flexRender(cell.column.columnDef.cell, cell.getContext())}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
