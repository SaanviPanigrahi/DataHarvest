from app.crawler.extractors.html_extractor import extract_html_data
def test_extract_custom_fields_using_css_selectors():
    html = """
    <html>
        <body>
            <h1>Example Product</h1>
            <p class="price">999</p>
            <p class="description">Product description</p>
        </body>
    </html>
    """

    rules = {
        "product_name": "h1",
        "price": ".price",
        "description": ".description",
    }

    result = extract_html_data(
        html,
        "https://example.com",
        rules,
    )

    assert result["custom_fields"]["product_name"] == ["Example Product"]
    assert result["custom_fields"]["price"] == ["999"]
    assert result["custom_fields"]["description"] == [
        "Product description"
    ]


def test_custom_field_returns_empty_list_when_no_match():
    html = """
    <html>
        <body>
            <h1>Example Product</h1>
        </body>
    </html>
    """

    result = extract_html_data(
        html,
        "https://example.com",
        {"price": ".price"},
    )

    assert result["custom_fields"]["price"] == []


def test_extractor_without_custom_rules():
    html = """
    <html>
        <body>
            <h1>Example Website</h1>
        </body>
    </html>
    """

    result = extract_html_data(
        html,
        "https://example.com",
    )

    assert result["title"] == ""
    assert result["headings"] == ["Example Website"]
    assert result["custom_fields"] == {}
