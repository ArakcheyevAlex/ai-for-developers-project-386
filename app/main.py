from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates

app = FastAPI(title="Календарь звонков")
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/meetings", response_class=HTMLResponse, include_in_schema=False)
async def meetings(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="meetings.html")


@app.get("/status", response_class=PlainTextResponse, include_in_schema=False)
async def status() -> str:
    return "Сервер доступен"
