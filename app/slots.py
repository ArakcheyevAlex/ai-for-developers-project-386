import sqlite3
from datetime import datetime

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from .schedule import MOSCOW, Interval, free_slots
from .storage import database

router = APIRouter()


def calendar_now() -> datetime:
    return datetime.now(MOSCOW)


@router.get("/api/meeting-types/{id}/slots")
def available_slots(id: str) -> JSONResponse:
    try:
        with database() as db:
            meeting = db.execute(
                "SELECT duration_minutes FROM meeting_types WHERE id = ?", (id,)
            ).fetchone()
            if not meeting:
                return JSONResponse(
                    {
                        "code": "meeting_type_not_found",
                        "message": "Тип встречи не найден",
                    },
                    status_code=404,
                )
            booked = [
                Interval(datetime.fromisoformat(start), datetime.fromisoformat(end))
                for start, end in db.execute("SELECT start, end FROM bookings")
            ]
    except sqlite3.Error:
        return JSONResponse(
            {"code": "service_unavailable", "message": "Хранилище недоступно"},
            status_code=503,
        )
    slots = free_slots(meeting["duration_minutes"], calendar_now(), booked)
    return JSONResponse(
        [
            {"start": slot.start.isoformat(), "end": slot.end.isoformat()}
            for slot in slots
        ]
    )
