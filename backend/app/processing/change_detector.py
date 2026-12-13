
import hashlib
import json


def generate_fingerprint(data: dict) -> str:
    """
    Generate a consistent SHA-256 fingerprint for extracted data.

    Dictionary key ordering does not affect the fingerprint.
    """

    serialized_data = json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(
        serialized_data.encode("utf-8")
    ).hexdigest()


def detect_changes(old_data: dict, new_data: dict) -> dict:
    """
    Compare previously extracted data with newly extracted data.

    Returns added, updated, removed and unchanged fields.
    """

    added = {}
    updated = {}
    removed = {}
    unchanged = {}

    for key, new_value in new_data.items():

        if key not in old_data:
            added[key] = new_value

        elif old_data[key] != new_value:
            updated[key] = {
                "old": old_data[key],
                "new": new_value,
            }

        else:
            unchanged[key] = new_value

    for key, old_value in old_data.items():

        if key not in new_data:
            removed[key] = old_value

    return {
        "has_changes": bool(added or updated or removed),
        "added": added,
        "updated": updated,
        "removed": removed,
        "unchanged": unchanged,
    }
