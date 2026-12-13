import secrets as _secrets
from typing import List

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_LOCAL_SQLITE_URL = "sqlite+aiosqlite:///./camelink.db"
# Serverless filesystems are read only apart from /tmp, so the public demo
# keeps its throwaway SQLite file there. Data resets on a cold start.
_DEMO_SQLITE_URL = "sqlite+aiosqlite:////tmp/camelink-demo.db"


class Settings(BaseSettings):
    PROJECT_NAME: str = "Camelink"
    API_V1_STR: str = "/api/v1"

    # Security
    # Required outside the public demo: set SECRET_KEY in backend/.env (see
    # .env.example). There is no known default, so a normal deployment cannot
    # silently run with a public signing key. In PUBLIC_DEMO mode a missing
    # key is generated per process instead; that is only safe because the
    # demo account and its sample data are public anyway. A hosted demo
    # should still set SECRET_KEY in the environment so tokens stay valid
    # across serverless instances.
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Public demo mode. Off by default; normal local and production runs are
    # unchanged. When on: registration is disabled, only the seeded sample
    # account can log in, destinations are limited to example.com, creation
    # is capped and rate limited, and sample data cannot be edited or
    # deleted. See app/services/demo.py.
    PUBLIC_DEMO: bool = False
    DEMO_MAX_CAMPAIGNS: int = 8
    DEMO_MAX_LINKS: int = 20
    DEMO_CREATE_RATE_LIMIT: int = 10  # creates per minute per IP
    DEMO_REDIRECT_RATE_LIMIT: int = 120  # redirects per minute per IP

    # Database (SQLite by default for local dev; use postgresql+asyncpg:// in production)
    DATABASE_URL: str = _LOCAL_SQLITE_URL

    # Redis Cache (Defaults to local Redis; falls back to in-memory cache if
    # unreachable. Set REDIS_URL to an empty string to skip Redis entirely,
    # which is what the hosted demo does; the fallback is then labelled in
    # the health response instead of pretending Redis is attached.)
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

    @model_validator(mode="after")
    def _apply_demo_defaults(self):
        if not self.SECRET_KEY:
            if not self.PUBLIC_DEMO:
                raise ValueError(
                    "SECRET_KEY is required. Set it in backend/.env "
                    "(see .env.example), or set PUBLIC_DEMO=1 for the "
                    "sample-data demo."
                )
            # Demo only generated key. Never used outside PUBLIC_DEMO.
            self.SECRET_KEY = _secrets.token_urlsafe(32)
        if self.PUBLIC_DEMO and self.DATABASE_URL == _LOCAL_SQLITE_URL:
            self.DATABASE_URL = _DEMO_SQLITE_URL
        return self


settings = Settings()
