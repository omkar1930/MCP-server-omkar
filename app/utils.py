import asyncio
from functools import wraps

async def retry_async(fn, *args, retries: int = 2, delay: float = 0.5, **kwargs):
    last = None
    for i in range(retries + 1):
        try:
            return await fn(*args, **kwargs)
        except Exception as e:
            last = e
            await asyncio.sleep(delay * (2 ** i))
    raise last
