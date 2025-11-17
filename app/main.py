import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, Any
from .exchanges import ExchangeClient
from .cache import TTLCache
from .schemas import TickerResponse, HistoryResponse, SubscribeRequest
from .utils import retry_async

app = FastAPI(title='MCP Server - Omkar')
cache = TTLCache(default_ttl=5)  # seconds
exchange_client = ExchangeClient()

@app.get('/health')
async def health():
    return {'status': 'ok'}

@app.get('/ticker', response_model=TickerResponse)
async def get_ticker(exchange: str = Query(...), symbol: str = Query(...)):
    key = f"ticker:{exchange}:{symbol}"
    cached = cache.get(key)
    if cached:
        return cached
    try:
        data = await retry_async(exchange_client.fetch_ticker, exchange, symbol)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))
    cache.set(key, data)
    return data

@app.get('/history', response_model=HistoryResponse)
async def get_history(exchange: str = Query(...), symbol: str = Query(...), since: int = Query(None), limit: int = Query(100)):
    key = f"history:{exchange}:{symbol}:{since}:{limit}"
    cached = cache.get(key)
    if cached:
        return cached
    try:
        data = await retry_async(exchange_client.fetch_ohlcv, exchange, symbol, since, limit)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))
    cache.set(key, data, ttl=30)
    return data

class ConnectionManager:
    def __init__(self):
        self.active: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active[client_id] = websocket

    def disconnect(self, client_id: str):
        self.active.pop(client_id, None)

    async def send(self, client_id: str, message: str):
        ws = self.active.get(client_id)
        if ws:
            await ws.send_text(message)

manager = ConnectionManager()

@app.websocket('/ws/ticker')
async def ws_ticker(websocket: WebSocket):
    # client must send a JSON payload with {"exchange":"binance","symbol":"BTC/USDT","interval":2}
    await websocket.accept()
    client_id = str(id(websocket))
    try:
        while True:
            text = await websocket.receive_text()
            try:
                req = SubscribeRequest.parse_raw(text)
            except Exception:
                await websocket.send_text('invalid subscribe payload')
                continue
            # simple polling loop per-client
            try:
                while True:
                    data = await exchange_client.fetch_ticker(req.exchange, req.symbol)
                    await websocket.send_text(TickerResponse(**data).json())
                    await asyncio.sleep(req.interval or 2)
            except WebSocketDisconnect:
                break
    except WebSocketDisconnect:
        return
