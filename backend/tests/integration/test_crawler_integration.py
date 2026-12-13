
from app.crawler import crawler_service


def test_complete_crawler_workflow(monkeypatch):
    calls = []

    # Mock URL validation.
    def fake_validate_url(url):
        calls.append("validate")

    # Mock robots.txt permission check.
    def fake_robots_check(url):
        calls.append("robots")
        return True

    # Mock HTML fetching.
    def fake_fetch_html(url):
        calls.append("fetch")

        return """
        <html>
            <head>
                <title>DataHarvest Test Store</title>
            </head>
            <body>
                <h1>Wireless Headphones</h1>
                <p class="price">2499</p>
                <p class="description">Bluetooth headphones</p>
            </body>
        </html>
        """

    monkeypatch.setattr(
        crawler_service,
        "validate_url",
        fake_validate_url,
    )

    monkeypatch.setattr(
        crawler_service,
        "check_robots_allowed",
        fake_robots_check,
    )

    monkeypatch.setattr(
        crawler_service,
        "fetch_html",
        fake_fetch_html,
    )

    # Custom CSS extraction rules.
    extraction_rules = {
        "product_name": "h1",
        "price": ".price",
        "description": ".description",
    }

    # Run the complete crawler workflow.
    result = crawler_service.crawl_page(
        "https://test.example.com",
        extraction_rules,
    )

    # Verify standard extraction.
    assert result["title"] == "DataHarvest Test Store"
    assert "Wireless Headphones" in result["headings"]

    # Verify custom extraction.
    assert result["custom_fields"]["product_name"] == [
        "Wireless Headphones"
    ]

    assert result["custom_fields"]["price"] == ["2499"]

    assert result["custom_fields"]["description"] == [
        "Bluetooth headphones"
    ]

    # Verify execution order.
    assert calls == ["validate", "robots", "fetch"]
