import axios from 'axios'
import type { Search, Result, SearchCreate } from '../types'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Searches API
export const searchesApi = {
  create: async (data: SearchCreate): Promise<Search> => {
    const response = await api.post('/searches', data)
    return response.data
  },
  
  list: async (): Promise<{ searches: Search[]; total: number }> => {
    const response = await api.get('/searches')
    return response.data
  },
  
  get: async (id: string): Promise<Search> => {
    const response = await api.get(`/searches/${id}`)
    return response.data
  },
  
  delete: async (id: string): Promise<void> => {
    await api.delete(`/searches/${id}`)
  },
}

// Results API
export const resultsApi = {
  list: async (params: {
    search_id: string
    only_favorites?: boolean
    exclude_deleted?: boolean
    site_filter?: string
    min_price?: number
    max_price?: number
    search_text?: string
    limit?: number
    offset?: number
  }): Promise<{ results: Result[]; total: number; available_sites: string[] }> => {
    const response = await api.get('/results', { params })
    return response.data
  },
  
  toggleFavorite: async (id: string): Promise<{ id: string; is_favorite: boolean }> => {
    const response = await api.patch(`/results/${id}/favorite`)
    return response.data
  },
  
  softDelete: async (id: string): Promise<{ id: string; is_deleted: boolean }> => {
    const response = await api.patch(`/results/${id}/delete`)
    return response.data
  },
  
  exportCsv: async (searchId: string, onlyFavorites: boolean = false): Promise<Blob> => {
    const response = await api.get('/results/export', {
      params: {
        search_id: searchId,
        only_favorites: onlyFavorites,
      },
      responseType: 'blob',
    })
    return response.data
  },
}
