from fastapi.testclient import TestClient

from app.main import app


def test_home_page() -> None:
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "<h1>Календарь звонков</h1>" in response.text
