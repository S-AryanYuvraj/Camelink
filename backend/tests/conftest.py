import os

# Must be set before app modules import settings. Tests never use a real
# secret or the development database.
os.environ.setdefault("SECRET_KEY", "test-only-secret-key-for-pytest-0123456789")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test_camelink.db")
os.environ.setdefault("REDIS_URL", "redis://localhost:6399/0")
