
from app.processing.data_enrichment import (
    clean_text,
    normalize_url,
    remove_duplicate_links,
    enrich_extracted_data,
)


def test_clean_text():
    assert clean_text("  Learn   Python   ") == "Learn Python"


def test_normalize_url():
    url = "HTTPS://EXAMPLE.COM:443/products#details"

    result = normalize_url(url)

    assert result == "https://example.com/products"


def test_normalize_url_preserves_query():
    url = "https://example.com/products?page=2#section"

    result = normalize_url(url)

    assert result == "https://example.com/products?page=2"


def test_remove_duplicate_links():
    links = [
        {"text": " Product ", "url": "https://example.com/item#details"},
        {"text": "Product", "url": "https://example.com/item"},
        {"text": "About", "url": "https://example.com/about"},
    ]

    result = remove_duplicate_links(links)

    assert len(result) == 2
    assert result[0]["url"] == "https://example.com/item"
    assert result[1]["url"] == "https://example.com/about"


def test_remove_invalid_link_entries():
    links = [
        {"text": "Home", "url": "https://example.com"},
        "invalid entry",
        {"text": "Missing URL"},
    ]

    result = remove_duplicate_links(links)

    assert len(result) == 1


def test_enrich_extracted_data():
    data = {
        "url": "HTTPS://EXAMPLE.COM:443/page#top",
        "title": "  Example   Website ",
        "headings": ["  Welcome  ", "", " About Us "],
        "text": "  This   is   sample text. ",
        "links": [
            {"text": " Home ", "url": "https://example.com/home"},
            {"text": "Home", "url": "https://example.com/home#top"},
        ],
        "custom_fields": {
            "price": [" 100 ", " 200 "],
        },
    }

    result = enrich_extracted_data(data)

    assert result["url"] == "https://example.com/page"
    assert result["title"] == "Example Website"
    assert result["headings"] == ["Welcome", "About Us"]
    assert result["text"] == "This is sample text."
    assert len(result["links"]) == 1
    assert result["links"][0]["text"] == "Home"
    assert result["custom_fields"]["price"] == ["100", "200"]


def test_original_data_is_not_modified():
    data = {
        "title": "  Original   Title ",
        "headings": ["  Heading  "],
    }

    original_data = {
        "title": "  Original   Title ",
        "headings": ["  Heading  "],
    }

    enrich_extracted_data(data)

    assert data == original_data


def test_normalize_invalid_url_returns_original():
    url = "not a valid URL"

    assert normalize_url(url) == url
