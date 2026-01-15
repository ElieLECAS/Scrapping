import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { resultsApi } from '../lib/api'

export function useResults(searchId: string, filters?: {
  only_favorites?: boolean
  site_filter?: string
  min_price?: number
  max_price?: number
  search_text?: string
}) {
  return useQuery({
    queryKey: ['results', searchId, filters],
    queryFn: () => resultsApi.list({ search_id: searchId, ...filters }),
    enabled: !!searchId,
  })
}

export function useToggleFavorite() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: resultsApi.toggleFavorite,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['results'] })
    },
  })
}

export function useSoftDelete() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: resultsApi.softDelete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['results'] })
    },
  })
}
