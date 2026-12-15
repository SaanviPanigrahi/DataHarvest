
import pytest

from app.processing.deduplication import (
    normalize_value,
    generate_record_fingerprint,
    remove_duplicate_records,
)


def test_normalize_value():
    assert normalize_value("  APPLE   Laptop ") == "apple laptop"


def test_identical_records_generate_same_fingerprint():
    record1 = {"title": "Apple Laptop", "price": 45000}
    record2 = {"price": 45000, "title": "Apple Laptop"}

    assert generate_record_fingerprint(record1) == generate_record_fingerprint(record2)


def test_remove_exact_duplicate_records():
    records = [
        {"title": "Apple Laptop", "price": 45000},
        {"title": "Apple Laptop", "price": 45000},
        {"title": "Samsung Phone", "price": 20000},
    ]

    result = remove_duplicate_records(records)

    assert result["total_records"] == 3
    assert result["unique_count"] == 2
    assert result["duplicate_count"] == 1


def test_remove_duplicates_with_different_capitalization():
    records = [
        {"title": "Apple Laptop"},
        {"title": "apple laptop"},
        {"title": "APPLE LAPTOP"},
    ]

    result = remove_duplicate_records(records)

    assert result["unique_count"] == 1
    assert result["duplicate_count"] == 2


def test_remove_duplicates_using_selected_fields():
    records = [
        {"title": "Apple Laptop", "price": 45000},
        {"title": "Apple Laptop", "price": 47000},
        {"title": "Samsung Phone", "price": 20000},
    ]

    result = remove_duplicate_records(
        records,
        unique_fields=["title"],
    )

    assert result["unique_count"] == 2
    assert result["duplicate_count"] == 1


def test_first_occurrence_is_preserved():
    records = [
        {"title": "Apple Laptop", "price": 45000},
        {"title": "apple laptop", "price": 47000},
    ]

    result = remove_duplicate_records(
        records,
        unique_fields=["title"],
    )

    assert result["unique_records"][0]["price"] == 45000


def test_duplicate_indexes_are_reported():
    records = [
        {"title": "Apple Laptop"},
        {"title": "Samsung Phone"},
        {"title": "apple laptop"},
    ]

    result = remove_duplicate_records(records)

    assert result["duplicates"][0]["record_index"] == 2
    assert result["duplicates"][0]["duplicate_of"] == 0


def test_original_records_are_not_modified():
    records = [
        {"title": "  Apple Laptop  "},
        {"title": "apple laptop"},
    ]

    original = [
        {"title": "  Apple Laptop  "},
        {"title": "apple laptop"},
    ]

    remove_duplicate_records(records)

    assert records == original


def test_empty_records_list():
    result = remove_duplicate_records([])

    assert result["total_records"] == 0
    assert result["unique_count"] == 0
    assert result["duplicate_count"] == 0


def test_empty_unique_fields_are_rejected():
    records = [{"title": "Apple Laptop"}]

    with pytest.raises(ValueError):
        remove_duplicate_records(records, unique_fields=[])


def test_invalid_record_is_rejected():
    records = [
        {"title": "Apple Laptop"},
        "invalid record",
    ]

    with pytest.raises(ValueError):
        remove_duplicate_records(records)
