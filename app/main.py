import sqlite3
from pathlib import Path

import httpx2
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates

from generated.sdk import Client
from generated.sdk.api.default import list_meeting_types
from generated.sdk.models.meeting_type import MeetingType

from .storage import database

app = FastAPI(title="Календарь звонков")
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/api/meeting-types")
def catalog() -> JSONResponse:
    try:
        with database() as connection:
            rows = connection.execute(
                "SELECT id, name, description, duration_minutes "
                "FROM meeting_types ORDER BY sequence"
            )
            return JSONResponse([dict(row) for row in rows])
    except sqlite3.Error:
        return JSONResponse(
            {"code": "service_unavailable", "message": "Хранилище недоступно"},
            status_code=503,
        )


async def load_catalog() -> list[MeetingType] | None:
    base = "http://calendar"
    transport = httpx2.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx2.AsyncClient(transport=transport, base_url=base) as http:
        client = Client(base_url=base).set_async_httpx_client(http)
        try:
            result = await list_meeting_types.asyncio_detailed(client=client)
        except httpx2.HTTPError, ValueError, KeyError, TypeError, AttributeError:
            return None
        # SDK принимает пустой объект за пустой список при переборе JSON.
        if (
            result.status_code == 200
            and result.content.lstrip().startswith(b"[")
            and isinstance(result.parsed, list)
        ):
            return result.parsed
        return None


@app.get("/meetings", response_class=HTMLResponse, include_in_schema=False)
async def meetings(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request, name="meetings.html", context={"items": await load_catalog()}
    )


@app.get("/status", response_class=PlainTextResponse, include_in_schema=False)
async def status() -> str:
    return "Сервер доступен"
