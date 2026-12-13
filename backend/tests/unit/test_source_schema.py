
import pytest
from pydantic import ValidationError

from app.schemas.source_schema import SourceCreate


def test_valid_source_creation():
    source = SourceCreate(
        name="Example Website",
        base_url="https://example.com",
        description="Test website",
        extraction_rules={
            "title": "h1",
            "price": ".price",
        },
    )

    assert source.name == "Example Website"
    assert str(source.base_url) == "https://example.com/"
    assert source.extraction_rules["title"] == "h1"


def test_source_name_cannot_be_too_short():
    with pytest.raises(ValidationError):
        SourceCreate(
            name="A",
            base_url="https://example.com",
            extraction_rules={"title": "h1"},
        )


def test_invalid_url_is_rejected():
    with pytest.raises(ValidationError):
        SourceCreate(
            name="Example Website",
            base_url="not-a-valid-url",
            extraction_rules={"title": "h1"},
        )


def test_empty_extraction_rules_are_rejected():
    with pytest.raises(ValidationError):
        SourceCreate(
            name="Example Website",
            base_url="https://example.com",
            extraction_rules={},
        )


def test_empty_css_selector_is_rejected():
    with pytest.raises(ValidationError):
        SourceCreate(
            name="Example Website",
            base_url="https://example.com",
            extraction_rules={"title": ""},
        )


def test_source_name_is_trimmed():
    source = SourceCreate(
        name="  Example Website  ",
        base_url="https://example.com",
        extraction_rules={"title": "h1"},
    )

    assert source.name == "Example Website"
