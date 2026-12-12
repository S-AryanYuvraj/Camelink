from typing import List, Union
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Camelink"
    API_V1_STR: str = "/api/v1"
    
    # Security
    # Required: set SECRET_KEY in backend/.env (see .env.example). No default,
    # so a deployment cannot silently run with a known signing key.
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Database (Defaults to SQLite for seamless local dev; set to postgresql+asyncpg:// in production)
    DATABASE_URL: str = "sqlite+aiosqlite:///./camelink.db"
    
    # Redis Cache (Defaults to local Redis; falls back to in-memory cache if unreachable)
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_CACHE_TTL_SECONDS: int = 86400  # 24 hours
    
    # Base URL used for building full short links returned to users
    BASE_URL: str = "http://localhost:8000"
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()
