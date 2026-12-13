
from sqlalchemy.orm import Session

from app.models.crawl_snapshot import CrawlSnapshot
from app.processing.change_detector import (
    generate_fingerprint,
    detect_changes,
)


def save_snapshot(
    db: Session,
    source_url: str,
    extracted_data: dict,
) -> dict:
    """
    Save a crawl snapshot and compare it with the previous snapshot.
    """

    previous_snapshot = (
        db.query(CrawlSnapshot)
        .filter(CrawlSnapshot.source_url == source_url)
        .order_by(CrawlSnapshot.crawled_at.desc(), CrawlSnapshot.id.desc())
        .first()
    )

    new_fingerprint = generate_fingerprint(extracted_data)

    if previous_snapshot is None:
        changes = {
            "has_changes": True,
            "added": extracted_data,
            "updated": {},
            "removed": {},
            "unchanged": {},
        }
    else:
        changes = detect_changes(
            previous_snapshot.extracted_data,
            extracted_data,
        )

    snapshot = CrawlSnapshot(
        source_url=source_url,
        extracted_data=extracted_data,
        fingerprint=new_fingerprint,
    )

    db.add(snapshot)
    db.commit()
    db.refresh(snapshot)

    return {
        "snapshot_id": snapshot.id,
        "source_url": source_url,
        "fingerprint": new_fingerprint,
        "changes": changes,
    }
