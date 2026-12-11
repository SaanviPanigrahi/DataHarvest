from fastapi import FastAPI

app = FastAPI(
    title="DataHarvest API",
    description="Web Data Extraction and Enrichment Platform",
    version="0.1.0",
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
