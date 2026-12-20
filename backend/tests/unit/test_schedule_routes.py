
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.api.v1 import source_routes
from app.core.security import verify_api_key
from app.db.database import Base, get_db


@pytest.fixture
def client(monkeypatch):
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
    )

    Base.metadata.create_all(bind=test_engine)

    monkeypatch.setattr(
        source_routes,
        "SessionLocal",
        TestSessionLocal,
    )

    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[verify_api_key] = (
        lambda: "dataharvest-test-key"
    )

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


def sample_source():
    return {
        "name": "Example Website",
        "base_url": "https://example.com",
        "description": "Test website",
        "extraction_rules": {
            "title": "h1",
            "headings": "h2",
            "links": "a",
        },
    }


def create_test_source(client):
    response = client.post(
        "/api/v1/sources/",
        json=sample_source(),
    )

    assert response.status_code == 201


def test_create_schedule_successfully(client):
    create_test_source(client)

    response = client.post(
        "/api/v1/schedules/",
        json={
            "source_id": 1,
            "interval_minutes": 30,
            "mode": "static",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] == 1
    assert data["source_id"] == 1
    assert data["interval_minutes"] == 30
    assert data["mode"] == "static"
    assert data["is_active"] is True


def test_get_all_schedules(client):
    create_test_source(client)

    client.post(
        "/api/v1/schedules/",
        json={
            "source_id": 1,
            "interval_minutes": 30,
            "mode": "static",
        },
    )

    response = client.get("/api/v1/schedules/")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["source_id"] == 1


def test_get_schedule_successfully(client):
    create_test_source(client)

    client.post(
        "/api/v1/schedules/",
        json={
            "source_id": 1,
            "interval_minutes": 30,
            "mode": "static",
        },
    )

    response = client.get("/api/v1/schedules/1")

    assert response.status_code == 200
    assert response.json()["id"] == 1


def test_update_schedule_successfully(client):
    create_test_source(client)

    client.post(
        "/api/v1/schedules/",
        json={
            "source_id": 1,
            "interval_minutes": 30,
            "mode": "static",
        },
    )

    response = client.put(
        "/api/v1/schedules/1",
        json={
            "interval_minutes": 60,
            "mode": "dynamic",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["interval_minutes"] == 60
    assert data["mode"] == "dynamic"


def test_pause_schedule_successfully(client):
    create_test_source(client)

    client.post(
        "/api/v1/schedules/",
        json={
            "source_id": 1,
            "interval_minutes": 30,
            "mode": "static",
        },
    )

    response = client.patch(
        "/api/v1/schedules/1/pause"
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_resume_schedule_successfully(client):
    create_test_source(client)

    client.post(
        "/api/v1/schedules/",
        json={
            "source_id": 1,
            "interval_minutes": 30,
            "mode": "static",
        },
    )

    client.patch("/api/v1/schedules/1/pause")

    response = client.patch(
        "/api/v1/schedules/1/resume"
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is True


def test_delete_schedule_successfully(client):
    create_test_source(client)

    client.post(
        "/api/v1/schedules/",
        json={
            "source_id": 1,
            "interval_minutes": 30,
            "mode": "static",
        },
    )

    response = client.delete("/api/v1/schedules/1")

    assert response.status_code == 200

    get_response = client.get("/api/v1/schedules/1")

    assert get_response.status_code == 404


def test_invalid_schedule_interval_is_rejected(client):
    create_test_source(client)

    response = client.post(
        "/api/v1/schedules/",
        json={
            "source_id": 1,
            "interval_minutes": 0,
            "mode": "static",
        },
    )

    assert response.status_code == 422


def test_duplicate_schedule_is_rejected(client):
    create_test_source(client)

    schedule_data = {
        "source_id": 1,
        "interval_minutes": 30,
        "mode": "static",
    }

    first_response = client.post(
        "/api/v1/schedules/",
        json=schedule_data,
    )

    second_response = client.post(
        "/api/v1/schedules/",
        json=schedule_data,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 400


def test_unknown_schedule_returns_404(client):
    response = client.get("/api/v1/schedules/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Schedule not found."
