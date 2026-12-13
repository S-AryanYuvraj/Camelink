"""Public demo mode: seeded sample data plus abuse guards.

An open URL shortener is an abuse magnet, so the public demo never lets a
visitor point a short link at an arbitrary site. In PUBLIC_DEMO mode:

- registration is disabled and only the seeded sample account can log in
  (its password is public on purpose, the account holds sample data only)
- campaign destinations must be on example.com, anything else gets a 403
- campaign and link creation are capped and rate limited per IP
- custom short codes must start with "demo-"
- sample campaigns and links cannot be edited, deactivated or deleted
- redirects are rate limited per IP and re-check the destination host

Normal mode (PUBLIC_DEMO off) is untouched by everything in this module.
"""

import asyncio
import hashlib
import logging
import random
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from fastapi import HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import AsyncSessionLocal, init_db
from app.core.security import get_password_hash
from app.models.campaign import Campaign
from app.models.click import Click
from app.models.link import Link
from app.models.user import User
from app.services.cache import cache

logger = logging.getLogger(__name__)

DEMO_EMAIL = "demo@example.com"
# Public on purpose: this account only ever holds the sample data below,
# and the caps in this module stop it being used as a real shortener.
DEMO_PASSWORD = "demo-password"

DEMO_ALLOWED_HOSTS = {"example.com", "www.example.com"}
DEMO_CODE_PREFIX = "demo-"

_ready = False
_ready_lock = asyncio.Lock()


def demo_destination_allowed(url: str) -> bool:
    """True only for plain http(s) URLs on example.com itself."""
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    if parsed.username or parsed.password:
        return False
    if parsed.port not in (None, 80, 443):
        return False
    return (parsed.hostname or "").lower() in DEMO_ALLOWED_HOSTS


def require_demo_destination(url: str) -> None:
    if settings.PUBLIC_DEMO and not demo_destination_allowed(url):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Public demo links can only point to example.com. "
                "Arbitrary destinations are refused so the demo cannot be "
                "used as an open shortener."
            ),
        )


def require_not_demo(action: str) -> None:
    if settings.PUBLIC_DEMO:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"{action} is disabled in the public demo. The sample data is read only.",
        )


def demo_client_ip(request: Request) -> str:
    """IP used for demo rate limits.

    Prefer headers the hosting platform sets itself. A client supplied
    X-Forwarded-For can be rotated to dodge a per IP limit, so when it is
    the only header present its last entry (the one the platform appended)
    is used rather than the first.
    """
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    if request.client:
        return request.client.host
    return "unknown"


async def require_demo_create_rate(request: Request, kind: str) -> None:
    if not settings.PUBLIC_DEMO:
        return
    allowed = await cache.check_rate_limit(
        f"demo:create:{kind}:{demo_client_ip(request)}",
        limit=settings.DEMO_CREATE_RATE_LIMIT,
        window_seconds=60,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demo rate limit reached. Wait a minute before creating more.",
        )


# Sample campaigns: (name, destination, description, [(channel, code, clicks)])
_SAMPLE_CAMPAIGNS = [
    (
        "Sample product launch",
        "https://example.com/launch",
        "Sample campaign. One destination, one short link per channel.",
        [
            ("instagram", "demo-insta", 64),
            ("email", "demo-email", 41),
            ("qr", "demo-qr", 27),
            ("x", "demo-x", 18),
        ],
    ),
    (
        "Sample pricing page",
        "https://example.com/pricing",
        "Second sample campaign so the dashboard is not a single row.",
        [
            ("blog", "demo-blog", 23),
            ("youtube", "demo-yt", 15),
        ],
    ),
]

_DEVICES = ["Mobile", "Mobile", "Desktop", "Desktop", "Tablet"]
_BROWSERS = ["Chrome Mobile", "Chrome", "Safari", "Mobile Safari", "Firefox"]
_SYSTEMS = ["Android", "iOS", "Windows", "Mac OS X", "Linux"]
_REFERRERS = {
    "instagram": "https://instagram.com/",
    "email": None,
    "qr": None,
    "x": "https://t.co/",
    "blog": "https://example.com/blog",
    "youtube": "https://youtube.com/",
}


async def seed_demo_data(db: AsyncSession) -> User:
    """Create the sample account, campaigns, links and clicks once."""
    existing = (
        await db.execute(select(User).where(User.email == DEMO_EMAIL))
    ).scalar_one_or_none()
    if existing:
        return existing

    user = User(
        email=DEMO_EMAIL,
        hashed_password=get_password_hash(DEMO_PASSWORD),
        is_active=True,
    )
    db.add(user)
    await db.flush()

    # Fixed seed so every cold start shows the same sample numbers.
    rng = random.Random(42)
    now = datetime.now(timezone.utc)
    for name, destination, description, links in _SAMPLE_CAMPAIGNS:
        campaign = Campaign(
            user_id=user.id,
            name=name,
            description=description,
            destination_url=destination,
            is_active=True,
        )
        db.add(campaign)
        await db.flush()
        for channel, code, click_total in links:
            link = Link(
                campaign_id=campaign.id,
                short_code=code,
                channel_tag=channel,
                title=f"Sample {channel} link",
                is_active=True,
                click_count=click_total,
            )
            db.add(link)
            await db.flush()
            unique_pool = max(1, int(click_total * 0.7))
            for i in range(click_total):
                # More clicks in recent days, like a launch picking up.
                days_ago = min(13, int(abs(rng.gauss(4, 3.5))))
                clicked_at = now - timedelta(
                    days=days_ago,
                    hours=rng.randint(0, 23),
                    minutes=rng.randint(0, 59),
                )
                visitor = rng.randrange(unique_pool)
                db.add(
                    Click(
                        link_id=link.id,
                        campaign_id=campaign.id,
                        clicked_at=clicked_at,
                        referrer=_REFERRERS.get(channel),
                        user_agent="Sample visitor (seeded demo data)",
                        ip_hash=hashlib.sha256(
                            f"sample-visitor-{code}-{visitor}".encode("utf-8")
                        ).hexdigest()[:32],
                        country_code="IN",
                        device_type=rng.choice(_DEVICES),
                        browser=rng.choice(_BROWSERS),
                        os=rng.choice(_SYSTEMS),
                    )
                )
    await db.commit()
    await db.refresh(user)
    logger.info("Seeded public demo sample data.")
    return user


async def ensure_demo_ready() -> None:
    """Initialise DB, cache and sample data once per process.

    Serverless platforms do not reliably run ASGI lifespan hooks, so the
    demo middleware calls this before the first request instead of
    depending on startup events alone.
    """
    global _ready
    if _ready:
        return
    async with _ready_lock:
        if _ready:
            return
        await init_db()
        await cache.init()
        async with AsyncSessionLocal() as session:
            await seed_demo_data(session)
        _ready = True
