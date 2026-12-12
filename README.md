# DataHarvest

**Web Data Extraction and Enrichment Platform**

DataHarvest is a Python-based web data extraction and enrichment platform designed to collect, process, validate, and deliver structured information from permitted public websites.

## Project Overview

The platform aims to provide configurable web crawling, dynamic content extraction, change detection, data quality validation, and API-based data delivery.

## Implemented Features

### 1. Secure Web Crawling Foundation
- HTTP and HTTPS URL validation.
- Public IP address verification.
- Blocking of private and non-public IP addresses.
- Localhost and URL credential restrictions.
- Standard web port restrictions (HTTP 80 and HTTPS 443).
- DNS resolution and IP-pinned network connections.
- HTTPS certificate hostname verification.
- Maximum response size limit of 5 MB.
- Connection error handling.

### 2. Robots.txt Compliance
- Retrieves robots.txt before crawling.
- Checks whether the requested page is permitted.
- Blocks crawling when access is disallowed.
- Handles missing robots.txt responses (404 and 410).
- Blocks crawling when robots.txt cannot be safely retrieved or processed.

### 3. HTML Extraction
- Extracts webpage titles.
- Extracts H1, H2, and H3 headings.
- Extracts hyperlinks and resolves relative URLs.
- Extracts readable page text.
- Uses BeautifulSoup for HTML parsing.

### 4. HTTP Fetching
- Uses a controlled network request layer.
- Rejects HTTP redirects.
- Rejects unsuccessful HTTP responses.
- Handles connection failures.

## Technology Stack

**Currently implemented**
- Python
- FastAPI
- BeautifulSoup
- Python standard networking libraries
- Pytest

**Planned technologies**
- Scrapy
- Playwright
- PostgreSQL
- Redis
- Celery
- React

## Project Structure

```text
DataHarvest/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── crawler/
│   │   │   ├── extractors/
│   │   │   ├── spiders/
│   │   │   ├── fetcher.py
│   │   │   ├── safe_request.py
│   │   │   ├── robots_checker.py
│   │   │   ├── url_validator.py
│   │   │   └── crawler_service.py
│   │   ├── processing/
│   │   ├── scheduler/
│   │   └── workers/
│   │
│   └── tests/
│       ├── unit/
│       ├── integration/
│       └── fixtures/
│
├── frontend/
├── docs/
├── scripts/
├── sample_data/
├── .env.example
├── .gitignore
└── README.md
```

## Testing

The backend currently has **48 passing unit tests**.

Run the unit tests using:

```powershell
$env:PYTHONPATH = "backend"
pytest backend/tests/unit -v
```

The tests cover:
- Crawler service
- HTTP fetching
- HTML extraction
- Robots.txt checking
- Safe network requests
- URL validation

## Planned Features

- Configurable multi-source crawling.
- Dynamic webpage extraction using Playwright.
- Crawl scheduling and retry policies.
- Historical crawl storage.
- Change detection and field-level comparisons.
- Data validation and enrichment.
- Duplicate detection.
- PostgreSQL integration.
- FastAPI data delivery and export endpoints.
- React-based monitoring dashboard.
- Redis and Celery-based background processing.

## Responsible Crawling

DataHarvest is designed to respect:
- Website robots.txt rules.
- Website terms of service.
- Applicable access restrictions.
- Responsible request rates and resource limits.

The platform is intended for permitted public web data collection. It does not aim to bypass authentication, CAPTCHAs, paywalls, or other access controls.

## Project Status

**Development in progress.**

The secure crawling foundation, HTML extraction, robots.txt checking, and initial unit testing have been implemented. Additional platform components are under development.