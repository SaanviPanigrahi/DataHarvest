
from fastapi import FastAPI

from app.api.v1.source_routes import router as source_router

app = FastAPI(
    title="DataHarvest API",
    description="Web Data Extraction and Enrichment Platform",
    version="0.1.0",
)

# Register API routers.
app.include_router(
    source_router,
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
