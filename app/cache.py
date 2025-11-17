import asyncio, time
from typing import Any, Optional

class TTLCache:
    def __init__(self, default_ttl: int = 5):
        self._data = {}
        self._ttl = default_ttl
        self._lock = asyncio.Lock()

    def _expired(self, entry):
        return entry['expires_at'] is not None and entry['expires_at'] < time.time()

    async def _cleanup(self):
        # optional: remove expired entries
        now = time.time()
        to_del = [k for k,v in self._data.items() if v['expires_at'] is not None and v['expires_at'] < now]
        for k in to_del:
            self._data.pop(k, None)

    def get(self, key: str) -> Optional[Any]:
        entry = self._data.get(key)
        if not entry:
            return None
        if self._expired(entry):
            self._data.pop(key, None)
            return None
        return entry['value']

    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        ttl = ttl if ttl is not None else self._ttl
        expires_at = time.time() + ttl if ttl > 0 else None
        self._data[key] = {'value': value, 'expires_at': expires_at}
