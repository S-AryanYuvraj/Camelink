from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

from app.api.redirect import redirect_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.auth import router as auth_router
from app.api.v1.campaigns import router as campaigns_router
from app.api.v1.links import router as links_router
from app.core.config import settings
from app.core.database import init_db
from app.demo_page import DEMO_PAGE
from app.services.cache import cache
from app.services.demo import DEMO_EMAIL, DEMO_PASSWORD, ensure_demo_ready


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize Database and Cache
    await init_db()
    await cache.init()
    if settings.PUBLIC_DEMO:
        await ensure_demo_ready()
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


@app.middleware("http")
async def demo_seed_middleware(request: Request, call_next):
    # Serverless hosts do not reliably run lifespan hooks, so in demo mode
    # the sample data is seeded lazily before the first request instead.
    if settings.PUBLIC_DEMO:
        await ensure_demo_ready()
    return await call_next(request)


@app.get("/", include_in_schema=False)
async def root():
    if settings.PUBLIC_DEMO:
        return HTMLResponse(DEMO_PAGE)
    return JSONResponse({
        "service": settings.PROJECT_NAME,
        "docs": "/docs",
        "health": "/health",
    })


# Health check (used by Docker)
@app.get("/health", tags=["System"])
async def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": "1.0.0",
        "public_demo": settings.PUBLIC_DEMO,
        # Honest label: "redis" only when Redis really answered a ping.
        "cache_backend": cache.backend_name(),
    }


@app.get(f"{settings.API_V1_STR}/demo", tags=["System"])
async def demo_info():
    """Public demo account and limits, so the rules are checkable."""
    if not settings.PUBLIC_DEMO:
        return JSONResponse({"public_demo": False}, status_code=404)
    return {
        "public_demo": True,
        "demo_email": DEMO_EMAIL,
        "demo_password": DEMO_PASSWORD,
        "allowed_destination_hosts": ["example.com", "www.example.com"],
        "max_campaigns": settings.DEMO_MAX_CAMPAIGNS,
        "max_links": settings.DEMO_MAX_LINKS,
        "create_rate_limit_per_minute": settings.DEMO_CREATE_RATE_LIMIT,
        "redirect_rate_limit_per_minute": settings.DEMO_REDIRECT_RATE_LIMIT,
        "registration": "disabled",
        "cache_backend": cache.backend_name(),
        "data": "sample data in SQLite, resets when the server restarts",
    }


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return JSONResponse({}, status_code=204)


# API v1 Routers
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(campaigns_router, prefix=settings.API_V1_STR)
app.include_router(links_router, prefix=settings.API_V1_STR)
app.include_router(analytics_router, prefix=settings.API_V1_STR)

# Public URL Redirect Route (Must be mounted last so it doesn't shadow API routes)
app.include_router(redirect_router)
