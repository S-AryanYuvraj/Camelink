import secrets
import string

BASE62_ALPHABET = string.digits + string.ascii_letters  # 62 characters

RESERVED_CODES = {
    "api",
    "docs",
    "redoc",
    "openapi.json",
    "health",
    "metrics",
    "login",
    "register",
    "admin",
    "dashboard",
    "static",
    "assets",
    "favicon.ico",
    "robots.txt",
    "sitemap.xml",
}


def generate_short_code(length: int = 6) -> str:
    """Generate a cryptographically secure random base62 short code."""
    while True:
        code = "".join(secrets.choice(BASE62_ALPHABET) for _ in range(length))
        if code.lower() not in RESERVED_CODES:
            return code


def is_valid_custom_code(code: str) -> bool:
    """Validate whether a custom alias is allowed."""
    if not code or len(code) < 3 or len(code) > 32:
        return False
    if code.lower() in RESERVED_CODES:
        return False
    # Only alphanumeric, dashes, and underscores
    allowed = set(string.ascii_letters + string.digits + "-_")
    return all(c in allowed for c in code)
