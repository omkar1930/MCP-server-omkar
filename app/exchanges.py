import asyncio
from typing import Any, List, Dict, Optional
import ccxt.async_support as ccxt_async
import ccxt

class ExchangeError(Exception):
    pass

class ExchangeClient:
    """Simple wrapper around CCXT (async). Methods are public-market only.
    For tests and environments without network, tests can monkeypatch this class.
    """
    def __init__(self):
        self._instances = {}

    async def _get_exchange(self, id: str):
        if id in self._instances:
            return self._instances[id]
        try:
            ex = getattr(ccxt_async, id)() if hasattr(ccxt_async, id) else getattr(ccxt, id)()
            self._instances[id] = ex
            return ex
        except Exception as e:
            raise ExchangeError(f"exchange init failed: {id} -> {e}")

    async def fetch_ticker(self, exchange_id: str, symbol: str) -> Dict[str, Any]:
        ex = await self._get_exchange(exchange_id)
        try:
            ticker = await ex.fetch_ticker(symbol)
            # normalize minimal fields
            return {
                'symbol': ticker.get('symbol') or symbol,
                'timestamp': ticker.get('timestamp'),
                'datetime': ticker.get('datetime'),
                'high': ticker.get('high'),
                'low': ticker.get('low'),
                'bid': ticker.get('bid'),
                'ask': ticker.get('ask'),
                'last': ticker.get('last'),
                'info': ticker.get('info')
            }
        except Exception as e:
            raise ExchangeError(str(e))

    async def fetch_ohlcv(self, exchange_id: str, symbol: str, since: Optional[int]=None, limit: int=100) -> Dict[str, Any]:
        ex = await self._get_exchange(exchange_id)
        try:
            ohlcv = await ex.fetch_ohlcv(symbol, timeframe='1m', since=since, limit=limit)
            # return a simple structure
            return {'symbol': symbol, 'ohlcv': ohlcv}
        except Exception as e:
            raise ExchangeError(str(e))

    async def close(self):
        # close async exchange instances
        for ex in list(self._instances.values()):
            try:
                if hasattr(ex, 'close'):
                    await ex.close()
            except Exception:
                pass
        self._instances = {}
