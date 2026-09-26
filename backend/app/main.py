from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.redirect import redirect_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.auth import router as auth_router
from app.api.v1.campaigns import router as campaigns_router
from app.api.v1.links import router as links_router
from app.core.config import settings
from app.core.database import init_db
from app.services.cache import cache


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize Database and Cache
    await init_db()
    await cache.init()
    yield
    # Shutdown: Close Cache Connections
    await cache.close()


app = FastAPI(
    title="Camelink API",
    description="Multi-channel URL Shortener & Attribution Analytics Platform",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# System Health Check (used by Monit and Docker)
@app.get("/health", tags=["System"])
async def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": "1.0.0"
    }

# API v1 Routers
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(campaigns_router, prefix=settings.API_V1_STR)
app.include_router(links_router, prefix=settings.API_V1_STR)
app.include_router(analytics_router, prefix=settings.API_V1_STR)

# Public URL Redirect Route (Must be mounted last so it doesn't shadow API routes)
app.include_router(redirect_router)
