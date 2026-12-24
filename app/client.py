from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx2
from fastapi import Request

from generated.sdk import Client


@asynccontextmanager
async def api_client(request: Request) -> AsyncIterator[Client]:
    base = "http://calendar"
    transport = httpx2.ASGITransport(app=request.app, raise_app_exceptions=False)
    async with httpx2.AsyncClient(transport=transport, base_url=base) as http:
        yield Client(base_url=base).set_async_httpx_client(http)
