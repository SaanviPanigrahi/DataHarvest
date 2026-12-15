
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.api.v1 import source_routes
from app.db.database import Base
from app.models.source import Source


@pytest.fixture
def client(monkeypatch):
    # Create a separate temporary SQLite database for testing.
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

    # Make the API use the temporary test database.
    monkeypatch.setattr(
        source_routes,
        "SessionLocal",
        TestSessionLocal,
    )

    with TestClient(app) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def sample_source():
    return {
        "name": "Example Website",
        "base_url": "https://example.com",
        "description": "Test website",
        "extraction_rules": {
            "title": "h1",
            "price": ".price",
        },
    }


def test_register_source_successfully(client):
    response = client.post(
        "/api/v1/sources/",
        json=sample_source(),
    )

    assert response.status_code == 201

    data = response.json()

    assert data["source"]["id"] == 1
    assert data["source"]["name"] == "Example Website"
    assert data["source"]["is_active"] is True


def test_list_registered_sources(client):
    client.post(
        "/api/v1/sources/",
        json=sample_source(),
    )

    response = client.get("/api/v1/sources/")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert len(data["sources"]) == 1
    assert data["sources"][0]["name"] == "Example Website"


def test_duplicate_source_is_rejected(client):
    client.post(
        "/api/v1/sources/",
        json=sample_source(),
    )

    response = client.post(
        "/api/v1/sources/",
        json=sample_source(),
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "A source with this name already exists."
    )


def test_invalid_source_data_is_rejected(client):
    invalid_data = sample_source()
    invalid_data["base_url"] = "not-a-valid-url"

    response = client.post(
        "/api/v1/sources/",
        json=invalid_data,
    )

    assert response.status_code == 422


def test_crawl_registered_source_successfully(client, monkeypatch):

    def fake_crawl_page(url, extraction_rules):
        return {
            "url": url,
            "title": "Example Product",
            "headings": [],
            "links": [],
            "custom_fields": {
                "title": ["Example Product"],
                "price": ["999"],
            },
        }

    def fake_save_snapshot(db, source_url, extracted_data):
        return {
            "snapshot_id": 1,
            "source_url": source_url,
            "fingerprint": "a" * 64,
            "changes": {
                "has_changes": True,
                "added": extracted_data,
                "updated": {},
                "removed": {},
                "unchanged": {},
            },
        }

    monkeypatch.setattr(
        source_routes,
        "crawl_page",
        fake_crawl_page,
    )

    monkeypatch.setattr(
        source_routes,
        "save_snapshot",
        fake_save_snapshot,
    )

    client.post(
        "/api/v1/sources/",
        json=sample_source(),
    )

    response = client.post("/api/v1/sources/1/crawl")

    assert response.status_code == 200

    data = response.json()

    assert data["source_id"] == 1
    assert data["source_name"] == "Example Website"
    assert data["data"]["custom_fields"]["price"] == ["999"]

    assert data["snapshot"]["snapshot_id"] == 1
    assert data["snapshot"]["fingerprint"] == "a" * 64
    assert data["snapshot"]["changes"]["has_changes"] is True


def test_crawl_snapshot_database_failure_returns_500(
    client,
    monkeypatch,
):

    def fake_crawl_page(url, extraction_rules):
        return {
            "url": url,
            "title": "Example Product",
            "headings": [],
            "links": [],
            "custom_fields": {},
        }

    def fake_save_snapshot(db, source_url, extracted_data):
        raise RuntimeError("Database unavailable")

    monkeypatch.setattr(
        source_routes,
        "crawl_page",
        fake_crawl_page,
    )

    monkeypatch.setattr(
        source_routes,
        "save_snapshot",
        fake_save_snapshot,
    )

    client.post(
        "/api/v1/sources/",
        json=sample_source(),
    )

    response = client.post("/api/v1/sources/1/crawl")

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Failed to save crawl snapshot."
    )


def test_crawl_unknown_source_returns_404(client):
    response = client.post("/api/v1/sources/999/crawl")

    assert response.status_code == 404
    assert response.json()["detail"] == "Website source not found."


def test_crawl_inactive_source_returns_400(client):
    client.post(
        "/api/v1/sources/",
        json=sample_source(),
    )

    # Update the source directly in the temporary test database.
    db = source_routes.SessionLocal()

    try:
        source = db.query(Source).filter(Source.id == 1).first()
        source.is_active = False
        db.commit()
    finally:
        db.close()

    response = client.post("/api/v1/sources/1/crawl")

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "This website source is inactive."
    )


def test_crawl_blocked_source_returns_403(client, monkeypatch):

    def blocked_crawl(url, extraction_rules):
        raise PermissionError(
            "Crawling is blocked by robots.txt."
        )

    monkeypatch.setattr(
        source_routes,
        "crawl_page",
        blocked_crawl,
    )

    client.post(
        "/api/v1/sources/",
        json=sample_source(),
    )

    response = client.post("/api/v1/sources/1/crawl")

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Crawling is blocked by robots.txt."
    )
