from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.storage import database

from .contract import assert_contract
from .test_app import link_to

ROUTE = "/api/meeting-types/{id}/slots"


def test_guest_selects_free_time() -> None:
    with database() as db, db:
        db.execute(
            "INSERT INTO meeting_types (id, name, description, duration_minutes) "
            "VALUES ('intro', 'Знакомство', 'О проекте', 45)"
        )
    with TestClient(app) as client:
        response = client.get(ROUTE.format(id="intro"))
        assert_contract(response, ROUTE, 200)
        first = response.json()[0]
        assert first["start"].endswith("+03:00")
        catalog = client.get("/meetings")
        page = client.get(link_to(catalog.text, "Выбрать время"))
        assert "Время московское (UTC+3)" in page.text
        chosen = client.get(link_to(page.text, first["start"][11:16]))
        assert "Знакомство" in chosen.text
        day = datetime.fromisoformat(first["start"]).strftime("%d.%m.%Y")
        assert day in chosen.text
        assert first["start"][11:16] + "–" + first["end"][11:16] in chosen.text
        assert first in client.get(ROUTE.format(id="intro")).json()


def test_other_meeting_blocks_time_but_not_adjacent_slot() -> None:
    with database() as db, db:
        db.executemany(
            "INSERT INTO meeting_types (id, name, description, duration_minutes) "
            "VALUES (?, 'Встреча', 'Описание', ?)",
            [("hour", 60), ("short", 30), ("long", 541)],
        )
    with TestClient(app) as client:
        url = ROUTE.format(id="short")
        slots = client.get(url).json()
        start = next(
            s["start"]
            for s in slots
            if "T10:00" in s["start"] and s["start"][:10] != slots[0]["start"][:10]
        )
        end = start.replace("T10:", "T11:")
        with database() as db, db:
            db.execute(
                "INSERT INTO bookings VALUES ('hour', ?, ?, 'Гость', 'a@example.org')",
                (start, end),
            )
        response = client.get(url)
        assert_contract(response, ROUTE, 200)
        times = [s["start"] for s in response.json()]
        assert times == sorted(times)
        assert start not in times
        assert start.replace("10:00", "10:30") not in times
        assert end in times
        empty = client.get(ROUTE.format(id="long"))
        assert_contract(empty, ROUTE, 200)
        assert empty.json() == []


def test_slot_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with TestClient(app) as client:
        url = ROUTE.format(id="unknown")
        missing = client.get(url)
        assert_contract(missing, ROUTE, 404)
        assert missing.json()["code"] == "meeting_type_not_found"
        monkeypatch.setenv("CALENDAR_DB", str(tmp_path))
        failure = client.get(url)
        assert_contract(failure, ROUTE, 503)
        assert failure.json()["code"] == "service_unavailable"
