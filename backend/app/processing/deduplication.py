
import hashlib
import json
import re
import unicodedata
from typing import Any


def normalize_value(value: Any) -> str:
    """
    Convert a value into a standardized format
    for duplicate comparison.
    """

    if value is None:
        return ""

    text = str(value)

    # Normalize Unicode characters
    text = unicodedata.normalize("NFKC", text)

    # Convert to lowercase
    text = text.casefold()

    # Remove unnecessary spaces
    text = re.sub(r"\s+", " ", text).strip()

    return text


def generate_record_fingerprint(record: dict) -> str:
    """
    Generate a SHA-256 fingerprint for a record.

    Dictionary key ordering does not affect the fingerprint.
    """

    normalized_record = {
        str(key): normalize_value(value)
        for key, value in record.items()
    }

    serialized_data = json.dumps(
        normalized_record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(
        serialized_data.encode("utf-8")
    ).hexdigest()


def remove_duplicate_records(
    records: list[dict],
    unique_fields: list[str] | None = None,
) -> dict:
    """
    Identify and remove duplicate records.

    If unique_fields are provided, only those fields
    are used for comparison.

    Otherwise, the complete record is compared.

    The first occurrence is preserved.
    """

    unique_records = []
    duplicates = []
    seen_fingerprints = {}

    for index, record in enumerate(records):

        if not isinstance(record, dict):
            raise ValueError(
                f"Record at index {index} must be a dictionary."
            )

        if unique_fields is not None:
            if not unique_fields:
                raise ValueError(
                    "unique_fields cannot be an empty list."
                )

            comparison_data = {
                field: record.get(field)
                for field in unique_fields
            }

        else:
            comparison_data = record

        fingerprint = generate_record_fingerprint(
            comparison_data
        )

        if fingerprint in seen_fingerprints:
            duplicates.append({
                "record_index": index,
                "duplicate_of": seen_fingerprints[fingerprint],
                "record": record,
            })

        else:
            seen_fingerprints[fingerprint] = index
            unique_records.append(record)

    return {
        "total_records": len(records),
        "unique_count": len(unique_records),
        "duplicate_count": len(duplicates),
        "unique_records": unique_records,
        "duplicates": duplicates,
    }
