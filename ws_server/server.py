from __future__ import annotations
import json
from typing import Any, Dict

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, HTTPException
from fastapi.responses import JSONResponse

from .manager import ConnectionManager

app = FastAPI(title="Centro Control WebSocket", version="1.0.0")
manager = ConnectionManager()

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/ingest")
async def ingest_alert(request: Request):
    """
    Recibe una alerta procesada (JSON) y la difunde a todos los websockets.
    Espera el cuerpo ya en formato:
    {
      "alerta": "...",
      "nivel": "verde|amarillo|rojo",
      "mensaje": "...",
      "timestamp": "...",
      "sensor_id": "...",
      "tipo": "...",
      "valor": ...
    }
    """
    try:
        raw = await request.body()
        data = json.loads(raw.decode("utf-8"))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"JSON inválido: {e}")

    # Validación mínima
    required = ["alerta", "nivel", "mensaje", "timestamp", "sensor_id", "tipo", "valor"]
    missing = [r for r in required if r not in data]
    if missing:
        raise HTTPException(status_code=422, detail=f"Campos faltantes: {missing}")

    # Broadcast como string JSON original (podrías enriquecer)
    await manager.broadcast_text(json.dumps(data))
    return JSONResponse({"status": "broadcasted", "connections": len(manager.active)})

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        # Enviar mensaje de bienvenida
        await ws.send_text(json.dumps({"system": "connected", "connections": len(manager.active)}))
        # Mantener la conexión viva (el cliente no envía nada, pero podemos escuchar pings)
        while True:
            # Esperamos algún mensaje del cliente (opcional), con timeout ligero
            try:
                msg = await ws.receive_text()
                # Podrías usar esto para comandos desde el cliente (no requerido en la práctica)
                if msg.strip().lower() == "ping":
                    await ws.send_text(json.dumps({"system": "pong"}))
            except Exception:
                # Si hay problema en recepción, simplemente sigue; la conexión se cerrará si se rompe
                await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(ws)