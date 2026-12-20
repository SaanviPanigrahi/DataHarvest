
from fastapi import FastAPI

from app.api.v1.source_routes import router as source_router
from app.api.v1.schedule_routes import router as schedule_router
from app.api.v1.backfill_routes import router as backfill_router
from app.api.v1.dataset_routes import router as dataset_router

# Import models so SQLAlchemy registers their database tables.
from app.models.crawl_snapshot import CrawlSnapshot
from app.models.source import Source
from app.models.crawl_schedule import CrawlSchedule
from app.models.backfill_job import BackfillJob

from app.db.database import Base, engine


app = FastAPI(
    title="DataHarvest API",
    description="Web Data Extraction and Enrichment Platform",
    version="0.1.0",
)


# Create database tables if they do not already exist.
Base.metadata.create_all(bind=engine)


# Register API routers.
app.include_router(
    source_router,
    prefix="/api/v1",
)

app.include_router(
    schedule_router,
    prefix="/api/v1",
)

app.include_router(
    backfill_router,
    prefix="/api/v1",
)

app.include_router(
    dataset_router,
    prefix="/api/v1",
)


@app.get("/")
def home():
    return {
        "message": "Welcome to DataHarvest API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "DataHarvest",
    }
