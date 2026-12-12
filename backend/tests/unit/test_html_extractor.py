
from app.crawler.extractors.html_extractor import extract_html_data


def test_extract_html_data():
    html = """
    <html>
        <head>
            <title>DataHarvest Practice</title>
        </head>
        <body>
            <h1>Welcome</h1>
            <h2>About Us</h2>
            <p>This is a practice webpage.</p>
            <a href="/about">About</a>
            <script>alert("test")</script>
        </body>
    </html>
    """

    result = extract_html_data(
        html,
        "https://example.com"
    )

    assert result["title"] == "DataHarvest Practice"
    assert "Welcome" in result["headings"]
    assert result["links"][0]["url"] == "https://example.com/about"
    assert "This is a practice webpage." in result["text"]
    assert "alert" not in result["text"]
