import asyncio
import hashlib
import logging
from typing import Optional
from user_agents import parse as parse_user_agent
from fastapi import Request
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models.click import Click
from app.models.link import Link

logger = logging.getLogger(__name__)


def hash_ip(ip_address: Optional[str]) -> Optional[str]:
    """Hash the visitor IP with a salt so the raw address is not stored."""
    if not ip_address:
        return None
    salt = settings.SECRET_KEY[:16]
    return hashlib.sha256(f"{ip_address}:{salt}".encode("utf-8")).hexdigest()[:32]


def extract_client_ip(request: Request) -> Optional[str]:
    """Extract real client IP considering reverse proxies."""
    cf_ip = request.headers.get("CF-Connecting-IP")
    if cf_ip:
        return cf_ip.strip()
    x_forwarded_for = request.headers.get("X-Forwarded-For")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    if request.client:
        return request.client.host
    return None


def parse_telemetry(user_agent_str: Optional[str]):
    """Parse User-Agent string to extract device, browser, and OS."""
    if not user_agent_str:
        return {
            "device_type": "Unknown",
            "browser": "Unknown",
            "os": "Unknown"
        }
    
    ua = parse_user_agent(user_agent_str)
    
    if ua.is_bot:
        device_type = "Bot"
    elif ua.is_mobile:
        device_type = "Mobile"
    elif ua.is_tablet:
        device_type = "Tablet"
    elif ua.is_pc:
        device_type = "Desktop"
    else:
        device_type = "Other"

    browser = ua.browser.family or "Other"
    os = ua.os.family or "Other"

    return {
        "device_type": device_type,
        "browser": browser,
        "os": os
    }


async def record_click_event(
    link_id: str,
    campaign_id: str,
    referrer: Optional[str],
    user_agent: Optional[str],
    client_ip: Optional[str],
    country_code: Optional[str] = None
) -> None:
    """Asynchronous background worker to ingest click telemetry and update stats."""
    telemetry = parse_telemetry(user_agent)
    ip_hashed = hash_ip(client_ip)

    # Clean referrer to domain if too long
    clean_referrer = None
    if referrer:
        clean_referrer = referrer[:1000]

    # Best-effort telemetry: retry transient write contention (SQLite lock /
    # pool pressure under a redirect burst) instead of dropping the click on
    # the first failure. Still not a durable queue; see README limitations.
    for attempt in range(3):
        async with AsyncSessionLocal() as session:
            try:
                # 1. Create Click Record
                click_record = Click(
                    link_id=link_id,
                    campaign_id=campaign_id,
                    referrer=clean_referrer,
                    user_agent=user_agent[:500] if user_agent else None,
                    ip_hash=ip_hashed,
                    country_code=country_code or "Unknown",
                    device_type=telemetry["device_type"],
                    browser=telemetry["browser"],
                    os=telemetry["os"]
                )
                session.add(click_record)

                # 2. Increment Link click count atomically
                await session.execute(
                    update(Link)
                    .where(Link.id == link_id)
                    .values(click_count=Link.click_count + 1)
                )

                await session.commit()
                return
            except Exception as e:
                await session.rollback()
                if attempt == 2:
                    logger.error(f"Error persisting click telemetry: {e}")
                else:
                    await asyncio.sleep(0.1 * (attempt + 1))
