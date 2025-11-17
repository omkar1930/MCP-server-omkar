import pytest, asyncio, json
from httpx import AsyncClient
from fastapi import FastAPI
import app.main as mainmod

@pytest.fixture
def anyio_backend():
    return 'asyncio'

class MockExchangeClient:
    async def fetch_ticker(self, exchange, symbol):
        return {'symbol': symbol, 'timestamp': 123, 'datetime': '2020-01-01T00:00:00Z', 'last': 50000}

    async def fetch_ohlcv(self, exchange, symbol, since, limit):
        # return two sample candles
        return {'symbol': symbol, 'ohlcv': [[1234567890000, 48000, 49000, 47000, 48500, 10], [1234567950000, 48500, 49500, 48000, 49000, 12]]}

@pytest.fixture(autouse=True)
def patch_exchange(monkeypatch):
    monkeypatch.setattr(mainmod, 'exchange_client', MockExchangeClient())

@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(app=mainmod.app, base_url='http://test') as ac:
        r = await ac.get('/health')
        assert r.status_code == 200
        assert r.json() == {'status': 'ok'}

@pytest.mark.asyncio
async def test_ticker_and_cache():
    async with AsyncClient(app=mainmod.app, base_url='http://test') as ac:
        r = await ac.get('/ticker', params={'exchange':'binance','symbol':'BTC/USDT'})
        assert r.status_code == 200
        data = r.json()
        assert data['symbol'] == 'BTC/USDT'
        # second call should hit cache (same response)
        r2 = await ac.get('/ticker', params={'exchange':'binance','symbol':'BTC/USDT'})
        assert r2.status_code == 200
        assert r2.json() == data

@pytest.mark.asyncio
async def test_history():
    async with AsyncClient(app=mainmod.app, base_url='http://test') as ac:
        r = await ac.get('/history', params={'exchange':'binance','symbol':'BTC/USDT','limit':2})
        assert r.status_code == 200
        data = r.json()
        assert 'ohlcv' in data
