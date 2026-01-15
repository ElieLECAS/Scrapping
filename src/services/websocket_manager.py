"""Gestionnaire WebSocket pour les notifications temps réel"""
from typing import Dict, List
from fastapi import WebSocket
import json


class ConnectionManager:
    """Gestionnaire de connexions WebSocket"""
    
    def __init__(self):
        # Dictionnaire: search_id -> liste de WebSockets
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, search_id: str):
        """Accepter une nouvelle connexion WebSocket"""
        await websocket.accept()
        if search_id not in self.active_connections:
            self.active_connections[search_id] = []
        self.active_connections[search_id].append(websocket)
        print(f"✅ WebSocket connected for search {search_id}")
    
    def disconnect(self, websocket: WebSocket, search_id: str):
        """Déconnecter un WebSocket"""
        if search_id in self.active_connections:
            if websocket in self.active_connections[search_id]:
                self.active_connections[search_id].remove(websocket)
            if not self.active_connections[search_id]:
                del self.active_connections[search_id]
        print(f"❌ WebSocket disconnected for search {search_id}")
    
    async def send_message(self, search_id: str, message: dict):
        """Envoyer un message à tous les clients connectés pour une recherche"""
        if search_id in self.active_connections:
            dead_connections = []
            for connection in self.active_connections[search_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    print(f"❌ Error sending message: {e}")
                    dead_connections.append(connection)
            
            # Nettoyer les connexions mortes
            for conn in dead_connections:
                self.disconnect(conn, search_id)
    
    async def broadcast(self, message: dict):
        """Diffuser un message à tous les clients connectés"""
        for search_id in list(self.active_connections.keys()):
            await self.send_message(search_id, message)


# Instance globale du gestionnaire
manager = ConnectionManager()
