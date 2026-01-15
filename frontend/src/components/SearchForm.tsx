import { useState } from 'react'
import { Plus, X, Loader2 } from 'lucide-react'
import type { SearchCreate } from '../types'

interface SearchFormProps {
  onSubmit: (data: SearchCreate) => void
  onCancel: () => void
  isLoading?: boolean
}

export default function SearchForm({ onSubmit, onCancel, isLoading }: SearchFormProps) {
  const [keywords, setKeywords] = useState<string[]>([''])
  const [priceMin, setPriceMin] = useState<number>(0)
  const [priceMax, setPriceMax] = useState<number>(500)
  const [currency, setCurrency] = useState<string>('EUR')

  const addKeyword = () => {
    setKeywords([...keywords, ''])
  }

  const removeKeyword = (index: number) => {
    setKeywords(keywords.filter((_, i) => i !== index))
  }

  const updateKeyword = (index: number, value: string) => {
    const newKeywords = [...keywords]
    newKeywords[index] = value
    setKeywords(newKeywords)
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const validKeywords = keywords.filter((k) => k.trim() !== '')
    
    if (validKeywords.length === 0) {
      alert('Veuillez ajouter au moins un mot-clé')
      return
    }

    onSubmit({
      keywords: validKeywords,
      price_min: priceMin,
      price_max: priceMax,
      currency,
    })
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
          Mots-clés de recherche
        </label>
        {keywords.map((keyword, index) => (
          <div key={index} className="flex gap-2 mb-2">
            <input
              type="text"
              value={keyword}
              onChange={(e) => updateKeyword(index, e.target.value)}
              placeholder="Ex: Tortues ninja"
              className="flex-1 rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
            />
            {keywords.length > 1 && (
              <button
                type="button"
                onClick={() => removeKeyword(index)}
                className="p-2 text-red-600 hover:text-red-800"
              >
                <X className="h-5 w-5" />
              </button>
            )}
          </div>
        ))}
        <button
          type="button"
          onClick={addKeyword}
          className="mt-2 flex items-center text-sm text-blue-600 hover:text-blue-800"
        >
          <Plus className="h-4 w-4 mr-1" />
          Ajouter un mot-clé
        </button>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Prix min
          </label>
          <input
            type="number"
            value={priceMin}
            onChange={(e) => setPriceMin(Number(e.target.value))}
            min="0"
            className="w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Prix max
          </label>
          <input
            type="number"
            value={priceMax}
            onChange={(e) => setPriceMax(Number(e.target.value))}
            min="0"
            step="10"
            className="w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Devise
          </label>
          <select
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
            className="w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
          >
            <option value="EUR">EUR</option>
            <option value="USD">USD</option>
            <option value="GBP">GBP</option>
          </select>
        </div>
      </div>

      <div className="flex justify-end gap-3">
        <button
          type="button"
          onClick={onCancel}
          disabled={isLoading}
          className="rounded-md border border-gray-300 bg-white px-4 py-2 text-sm font-medium text-gray-700 shadow-sm hover:bg-gray-50 dark:bg-gray-700 dark:border-gray-600 dark:text-gray-300 dark:hover:bg-gray-600"
        >
          Annuler
        </button>
        <button
          type="submit"
          disabled={isLoading}
          className="flex items-center rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-blue-500 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:opacity-50"
        >
          {isLoading && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
          Lancer la recherche
        </button>
      </div>
    </form>
  )
}
