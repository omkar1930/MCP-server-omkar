from pydantic import BaseModel
from typing import Any, List, Optional

class TickerResponse(BaseModel):
    symbol: str
    timestamp: Optional[int]
    datetime: Optional[str]
    high: Optional[float]
    low: Optional[float]
    bid: Optional[float]
    ask: Optional[float]
    last: Optional[float]
    info: Optional[Any]

class HistoryResponse(BaseModel):
    symbol: str
    ohlcv: List[List]

class SubscribeRequest(BaseModel):
    exchange: str
    symbol: str
    interval: Optional[int] = 2
