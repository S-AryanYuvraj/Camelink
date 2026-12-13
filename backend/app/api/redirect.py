from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.services.demo import demo_client_ip, demo_destination_allowed
from app.models.campaign import Campaign
from app.models.link import Link
from app.services.cache import cache
from app.services.telemetry import extract_client_ip, record_click_event

redirect_router = APIRouter()


@redirect_router.get("/{short_code}", response_class=RedirectResponse, status_code=status.HTTP_302_FOUND)
async def redirect_short_link(
    short_code: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    Redirect with Redis cache-aside lookup and background click telemetry.
    """
    # Public demo: per IP redirect rate limit so the sample links cannot
    # be hammered or used to flood click telemetry.
    if settings.PUBLIC_DEMO:
        allowed = await cache.check_rate_limit(
            f"demo:redirect:{demo_client_ip(request)}",
            limit=settings.DEMO_REDIRECT_RATE_LIMIT,
            window_seconds=60,
        )
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Demo rate limit reached. Wait a minute and try again.",
            )

    cache_key = f"link:{short_code}"
    destination_url: str | None = None
    link_id: str | None = None
    campaign_id: str | None = None

    # 1. Fast Cache Lookup (O(1) in-memory or Redis)
    cached_data = await cache.get(cache_key)
    if cached_data:
        if not cached_data.get("is_active", True):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link is deactivated.")
        destination_url = cached_data.get("destination_url")
        link_id = cached_data.get("link_id")
        campaign_id = cached_data.get("campaign_id")

    # 2. Database Fallback on Cache Miss
    if not destination_url:
        query = (
            select(Link, Campaign)
            .join(Campaign, Link.campaign_id == Campaign.id)
            .where(
                Link.short_code == short_code,
                Link.is_active == True,
                Campaign.is_active == True
            )
        )
        row = (await db.execute(query)).first()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Short link not found or inactive.")
        
        link, campaign = row
        destination_url = campaign.destination_url
        link_id = link.id
        campaign_id = campaign.id

        # Populate Redis cache for future requests
        await cache.set(
            cache_key,
            {
                "link_id": link_id,
                "campaign_id": campaign_id,
                "destination_url": destination_url,
                "is_active": True
            }
        )

    # Public demo defence in depth: never redirect anywhere except
    # example.com, even if a stale cache entry somehow says otherwise.
    if settings.PUBLIC_DEMO and not demo_destination_allowed(destination_url or ""):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This destination is not allowed in the public demo.",
        )

    # 3. Schedule Non-blocking Background Click Telemetry
    client_ip = extract_client_ip(request)
    user_agent = request.headers.get("user-agent")
    referrer = request.headers.get("referer")
    country = request.headers.get("CF-IPCountry") or request.headers.get("X-Country-Code")

    background_tasks.add_task(
        record_click_event,
        link_id=link_id,
        campaign_id=campaign_id,
        referrer=referrer,
        user_agent=user_agent,
        client_ip=client_ip,
        country_code=country
    )

    # 4. Immediate HTTP 302 Redirect to the Destination URL
    return RedirectResponse(
        url=destination_url,
        status_code=status.HTTP_302_FOUND,
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
    )
