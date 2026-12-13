from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .database import Base, engine
from .config import settings
from .routers import (
    auth_router,
    wardrobe_router,
    recommendations_router,
    intelligence_router,
    shopping_router,
    favorites_router,
    evaluation_router
)

# Ensure database tables exist
Base.metadata.create_all(bind=engine)

# Ensure uploads directory exists
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="AI Wardrobe Intelligence & Shopping System",
    description="REST API for Wardrobe Management, Outfit Recommendations, Gap Analysis, and Shopping Decision Support",
    version="2.0.0"
)

# Enable CORS for Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Static file serving for uploaded clothing images
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

# Include Modular Routers
app.include_router(auth_router)
app.include_router(wardrobe_router)
app.include_router(recommendations_router)
app.include_router(intelligence_router)
app.include_router(shopping_router)
app.include_router(favorites_router)
app.include_router(evaluation_router)

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "backend_api",
        "version": "2.0.0",
        "database": "sqlite",
        "ml_service_url": settings.ml_service_url
    }
