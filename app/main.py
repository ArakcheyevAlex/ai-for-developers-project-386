import sqlite3
from datetime import date
from pathlib import Path

import httpx2
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import (
    HTMLResponse,
    JSONResponse,
    PlainTextResponse,
    RedirectResponse,
    Response,
)
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from generated.sdk.api.default import (
    create_meeting_type,
    list_meeting_types,
    list_slots,
)
from generated.sdk.models import MeetingTypeExists, ServiceUnavailable, ValidationError
from generated.sdk.models.meeting_type import MeetingType
from generated.sdk.models.slot import Slot

from . import meeting_types
from .client import api_client
from .slots import router as slots_router
from .storage import database

app = FastAPI(title="Календарь звонков")
app.include_router(meeting_types.router)
app.include_router(slots_router)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"))
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


@app.exception_handler(RequestValidationError)
async def invalid_request(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = []
    for error in exc.errors():
        location = error["loc"]
        field = str(location[1]) if len(location) > 1 else "body"
        message = "Неверное значение"
        if error["type"] == "missing":
            message = "Обязательное поле"
        errors.append({"field": field, "message": message})
    return JSONResponse(
        {"code": "validation_error", "message": "Проверьте поля", "errors": errors},
        status_code=422,
    )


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


async def load_catalog(request: Request) -> list[MeetingType] | None:
    async with api_client(request) as client:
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
        request=request,
        name="meetings.html",
        context={"items": await load_catalog(request)},
    )


@app.api_route("/admin/meetings", methods=["GET", "POST"], include_in_schema=False)
async def admin_meetings(request: Request) -> Response:
    values: dict[str, str] = {}
    errors: dict[str, str] = {}
    message = ""
    if request.method == "POST":
        async with request.form() as form:
            keys = ("id", "name", "description", "duration_minutes")
            values = {key: str(form.get(key, "")) for key in keys}
        duration = values["duration_minutes"].strip().lstrip("0")
        item = MeetingType(
            id=values["id"],
            name=values["name"],
            description=values["description"],
            duration_minutes=(
                int(duration) if duration.isdecimal() and len(duration) <= 4 else 0
            ),
        )
        message = "Не удалось создать тип встречи"
        try:
            async with api_client(request) as client:
                result = await create_meeting_type.asyncio_detailed(
                    client=client, body=item
                )
        except httpx2.HTTPError, ValueError, KeyError, TypeError, AttributeError:
            pass
        else:
            body = result.parsed
            if isinstance(body, MeetingType):
                return RedirectResponse("/admin/meetings", status_code=303)
            if isinstance(
                body, (MeetingTypeExists, ServiceUnavailable, ValidationError)
            ):
                message = body.message
            if isinstance(body, ValidationError):
                errors = {e.field: e.message for e in body.errors}
    return templates.TemplateResponse(
        request=request,
        name="admin_meetings.html",
        context={
            "items": await load_catalog(request),
            "values": values,
            "message": message,
            "errors": errors,
        },
    )


@app.get("/meetings/{id}/slots", response_class=HTMLResponse, include_in_schema=False)
async def slots(request: Request, id: str, start: str | None = None) -> HTMLResponse:
    items = await load_catalog(request)
    meeting = next((item for item in items or [] if item.id == id), None)
    available = None
    if meeting:
        async with api_client(request) as client:
            try:
                result = await list_slots.asyncio_detailed(id, client=client)
                if result.status_code == 200 and isinstance(result.parsed, list):
                    available = result.parsed
            except httpx2.HTTPError, ValueError, KeyError, TypeError:
                pass
    chosen = next((s for s in available or [] if s.start.isoformat() == start), None)
    days: dict[date, list[Slot]] = {}
    for slot in available or []:
        days.setdefault(slot.start.date(), []).append(slot)
    return templates.TemplateResponse(
        request=request,
        name="slots.html",
        context={
            "meeting": meeting,
            "available": available,
            "days": days,
            "chosen": chosen,
            "requested": start,
            "missing": items is not None and meeting is None,
        },
    )


@app.get("/status", response_class=PlainTextResponse, include_in_schema=False)
async def status() -> str:
    return "Сервер доступен"
