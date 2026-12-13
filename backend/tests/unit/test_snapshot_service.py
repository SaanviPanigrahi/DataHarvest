
from app.db.database import SessionLocal
from app.models.crawl_snapshot import CrawlSnapshot
from app.processing.snapshot_service import save_snapshot


def test_save_snapshot_and_detect_changes():
    db = SessionLocal()

    try:
        # Use a unique URL so this test does not affect other data.
        source_url = "https://snapshot-test.example/test"

        first_data = {
            "title": "DataHarvest",
            "version": "1.0",
        }

        second_data = {
            "title": "DataHarvest",
            "version": "2.0",
        }

        first_result = save_snapshot(
            db,
            source_url,
            first_data,
        )

        second_result = save_snapshot(
            db,
            source_url,
            second_data,
        )

        assert first_result["snapshot_id"] is not None
        assert second_result["snapshot_id"] is not None

        assert first_result["fingerprint"] != second_result["fingerprint"]

        assert second_result["changes"]["has_changes"] is True

        assert second_result["changes"]["updated"]["version"] == {
            "old": "1.0",
            "new": "2.0",
        }

    finally:
        db.query(CrawlSnapshot).filter(
            CrawlSnapshot.source_url == source_url
        ).delete()
        db.commit()
        db.close()

def test_first_snapshot_marks_all_fields_as_added():
    db = SessionLocal()
    source_url = "https://snapshot-test.example/first"

    try:
        data = {"title": "DataHarvest", "version": "1.0"}

        result = save_snapshot(db, source_url, data)

        assert result["changes"]["has_changes"] is True
        assert result["changes"]["added"] == data
        assert result["changes"]["updated"] == {}
        assert result["changes"]["removed"] == {}

    finally:
        db.query(CrawlSnapshot).filter(
            CrawlSnapshot.source_url == source_url
        ).delete()
        db.commit()
        db.close()


def test_identical_snapshot_detects_no_changes():
    db = SessionLocal()
    source_url = "https://snapshot-test.example/identical"

    try:
        data = {"title": "DataHarvest", "version": "1.0"}

        save_snapshot(db, source_url, data)
        result = save_snapshot(db, source_url, data)

        assert result["changes"]["has_changes"] is False
        assert result["changes"]["unchanged"] == data

    finally:
        db.query(CrawlSnapshot).filter(
            CrawlSnapshot.source_url == source_url
        ).delete()
        db.commit()
        db.close()


def test_removed_fields_are_detected():
    db = SessionLocal()
    source_url = "https://snapshot-test.example/removed"

    try:
        old_data = {
            "title": "DataHarvest",
            "version": "1.0",
            "description": "Old description",
        }

        new_data = {
            "title": "DataHarvest",
            "version": "1.0",
        }

        save_snapshot(db, source_url, old_data)
        result = save_snapshot(db, source_url, new_data)

        assert result["changes"]["has_changes"] is True
        assert result["changes"]["removed"] == {
            "description": "Old description"
        }

    finally:
        db.query(CrawlSnapshot).filter(
            CrawlSnapshot.source_url == source_url
        ).delete()
        db.commit()
        db.close()
