"""Routes WebSocket pour les notifications temps réel"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from uuid import UUID

from src.services.websocket_manager import manager

router = APIRouter()


@router.websocket("/ws/scraping/{search_id}")
async def websocket_endpoint(websocket: WebSocket, search_id: str):
    """
    WebSocket pour recevoir les notifications de progression du scraping
    
    Messages envoyés au client:
    - {"type": "status", "status": "started|running|completed|failed", "message": "..."}
    - {"type": "progress", "keyword": "...", "site": "...", "status": "...", "found": N, "progress": 0.0-1.0}
    """
    await manager.connect(websocket, search_id)
    
    try:
        # Envoyer un message de bienvenue
        await websocket.send_json({
            "type": "connected",
            "message": f"Connected to scraping updates for search {search_id}"
        })
        
        # Garder la connexion ouverte
        while True:
            # Recevoir des messages du client (si nécessaire)
            data = await websocket.receive_text()
            
            # On peut traiter des commandes du client ici si besoin
            # Pour l'instant, on envoie juste un ping/pong
            await websocket.send_json({
                "type": "pong",
                "received": data
            })
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, search_id)
        print(f"Client disconnected from search {search_id}")
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket, search_id)
