
import pytest

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.api.v1 import backfill_routes
from app.api.v1 import source_routes
from app.db.database import Base
from app.core.security import verify_api_key


# Safe test-only API key. Never use your real production key here.
TEST_API_KEY = "dataharvest-integration-test-key"


@pytest.fixture
def client(monkeypatch):
    """Create a temporary database and authenticated API client."""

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

    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    # Make source routes use the temporary SQLite database.
    monkeypatch.setattr(
        source_routes,
        "SessionLocal",
        TestSessionLocal,
    )

    # Make backfill routes use the same temporary database.
    app.dependency_overrides[backfill_routes.get_db] = override_get_db

    # Override authentication only during automated tests.
    app.dependency_overrides[verify_api_key] = (
        lambda: TEST_API_KEY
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
        "name": "Backfill Test Website",
        "base_url": "https://example.com",
        "description": "Website for backfill integration testing",
        "extraction_rules": {
            "title": "h1",
        },
    }


def register_source(client):
    response = client.post(
        "/api/v1/sources/",
        json=sample_source(),
    )

    assert response.status_code == 201, response.text

    return response.json()["source"]["id"]


def sample_backfill(source_id):
    return {
        "source_id": source_id,
        "start_date": (
            datetime.now(timezone.utc) - timedelta(days=10)
        ).isoformat(),
        "end_date": (
            datetime.now(timezone.utc) - timedelta(days=5)
        ).isoformat(),
    }


def test_create_backfill_through_api(client):
    source_id = register_source(client)

    response = client.post(
        "/api/v1/backfills/",
        json=sample_backfill(source_id),
    )

    assert response.status_code == 201

    data = response.json()

    assert data["source_id"] == source_id
    assert data["status"] == "pending"
    assert data["total_runs"] == 0
    assert data["completed_runs"] == 0


def test_list_backfill_jobs(client):
    source_id = register_source(client)

    client.post(
        "/api/v1/backfills/",
        json=sample_backfill(source_id),
    )

    response = client.get("/api/v1/backfills/")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["source_id"] == source_id
    assert data[0]["status"] == "pending"


def test_get_backfill_job_by_id(client):
    source_id = register_source(client)

    create_response = client.post(
        "/api/v1/backfills/",
        json=sample_backfill(source_id),
    )

    job_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/backfills/{job_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == job_id
    assert response.json()["status"] == "pending"


def test_unknown_backfill_job_returns_404(client):
    response = client.get("/api/v1/backfills/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Backfill job not found."


def test_create_backfill_for_unknown_source_returns_404(client):
    response = client.post(
        "/api/v1/backfills/",
        json=sample_backfill(999),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Website source not found."


def test_create_backfill_with_invalid_dates_returns_422(client):
    source_id = register_source(client)

    invalid_data = {
        "source_id": source_id,
        "start_date": "2026-12-20T00:00:00+00:00",
        "end_date": "2026-12-10T00:00:00+00:00",
    }

    response = client.post(
        "/api/v1/backfills/",
        json=invalid_data,
    )

    assert response.status_code == 422


def test_execute_backfill_through_api(client, monkeypatch):
    source_id = register_source(client)

    create_response = client.post(
        "/api/v1/backfills/",
        json=sample_backfill(source_id),
    )

    job_id = create_response.json()["id"]

    fake_data = {
        "url": "https://example.com",
        "title": "Example Website",
        "headings": [],
        "links": [],
    }

    monkeypatch.setattr(
        "app.services.backfill_service.crawl_page",
        lambda url, extraction_rules, mode="static": fake_data,
    )

    monkeypatch.setattr(
        "app.services.backfill_service.enrich_extracted_data",
        lambda data: data,
    )

    monkeypatch.setattr(
        "app.services.backfill_service.remove_duplicate_records",
        lambda records, unique_fields: {
            "unique_records": records,
            "total_records": len(records),
            "unique_count": len(records),
            "duplicate_count": 0,
        },
    )

    monkeypatch.setattr(
        "app.services.backfill_service.validate_data",
        lambda data, rules: {"valid": True},
    )

    monkeypatch.setattr(
        "app.services.backfill_service.save_snapshot",
        lambda db, source_url, extracted_data: {
            "snapshot_id": 100,
        },
    )

    response = client.post(
        f"/api/v1/backfills/{job_id}/execute"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == job_id
    assert data["status"] == "completed"
    assert data["total_runs"] == 1
    assert data["completed_runs"] == 1
    assert data["finished_at"] is not None


def test_execute_unknown_backfill_returns_404(client):
    response = client.post(
        "/api/v1/backfills/999/execute"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Backfill job not found."
