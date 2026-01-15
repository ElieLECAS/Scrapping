import { Loader2, Wifi, WifiOff } from 'lucide-react'
import type { WebSocketMessage } from '../types'

interface RealtimeProgressProps {
  lastMessage: WebSocketMessage | null
  isConnected: boolean
}

export default function RealtimeProgress({ lastMessage, isConnected }: RealtimeProgressProps) {
  const getProgress = () => {
    if (lastMessage?.type === 'progress' && lastMessage.progress) {
      return lastMessage.progress * 100
    }
    return 0
  }

  const getMessage = () => {
    if (!lastMessage) return 'Connexion au serveur...'
    
    if (lastMessage.type === 'status') {
      return lastMessage.message || 'Scraping en cours...'
    }
    
    if (lastMessage.type === 'info') {
      return lastMessage.message || 'Information...'
    }
    
    if (lastMessage.type === 'progress') {
      const { keyword, site, status, found } = lastMessage
      if (status === 'completed') {
        return `✅ ${site} - "${keyword}": ${found} résultats trouvés`
      }
      if (status === 'started') {
        return `🔍 Scraping ${site} pour "${keyword}"...`
      }
      if (status === 'failed') {
        return `❌ Erreur sur ${site} pour "${keyword}"`
      }
    }
    
    return 'Scraping en cours...'
  }

  return (
    <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg p-4 mb-6">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center">
          <Loader2 className="h-5 w-5 mr-2 animate-spin text-blue-600" />
          <span className="text-sm font-medium text-blue-900 dark:text-blue-100">
            {getMessage()}
          </span>
        </div>
        <div className="flex items-center text-sm text-blue-700 dark:text-blue-300">
          {isConnected ? (
            <>
              <Wifi className="h-4 w-4 mr-1" />
              Connecté
            </>
          ) : (
            <>
              <WifiOff className="h-4 w-4 mr-1" />
              Déconnecté
            </>
          )}
        </div>
      </div>
      <div className="w-full bg-blue-200 dark:bg-blue-800 rounded-full h-2">
        <div
          className="bg-blue-600 h-2 rounded-full transition-all duration-300"
          style={{ width: `${getProgress()}%` }}
        />
      </div>
    </div>
  )
}
