export type SearchStatus = 'pending' | 'running' | 'completed' | 'failed'

export interface Search {
  id: string
  keywords: string[]
  price_min: number
  price_max: number
  currency: string
  status: SearchStatus
  created_at: string
  completed_at: string | null
  result_count?: number
}

export interface Result {
  id: string
  search_id: string
  site: string
  title: string
  price: number
  currency: string
  url: string
  image_url: string | null
  description: string | null
  is_validated: boolean
  validation_reason: string | null
  is_favorite: boolean
  is_deleted: boolean
  scraped_at: string
}

export interface SearchCreate {
  keywords: string[]
  price_min: number
  price_max: number
  currency?: string
}

export interface WebSocketMessage {
  type: 'status' | 'progress' | 'connected' | 'pong' | 'info'
  status?: string
  message?: string
  keyword?: string
  site?: string
  found?: number
  progress?: number
  total_results?: number
}
