from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.campaign import Campaign
from app.models.link import Link
from app.models.user import User
from app.schemas.link import LinkCreate, LinkResponse, LinkUpdate
from app.services.cache import cache
from app.services.demo import DEMO_CODE_PREFIX, require_demo_create_rate, require_not_demo
from app.services.shortener import generate_short_code, is_valid_custom_code

router = APIRouter(tags=["Channel Links"])


def build_link_response(link: Link) -> LinkResponse:
    return LinkResponse(
        id=link.id,
        campaign_id=link.campaign_id,
        short_code=link.short_code,
        short_url=f"{settings.BASE_URL}/{link.short_code}",
        channel_tag=link.channel_tag,
        title=link.title,
        is_active=link.is_active,
        click_count=link.click_count,
        created_at=link.created_at,
        updated_at=link.updated_at
    )


@router.post(
    "/campaigns/{campaign_id}/links",
    response_model=LinkResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_channel_link(
    campaign_id: str,
    link_in: LinkCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Create a new channel link slot (e.g., insta23, tw23) inside a campaign."""
    # 1. Verify campaign ownership
    campaign_query = select(Campaign).where(
        Campaign.id == campaign_id,
        Campaign.user_id == current_user.id
    )
    campaign = (await db.execute(campaign_query)).scalar_one_or_none()
    if not campaign:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found"
        )

    # Public demo: total link cap, per IP rate limit, demo- codes only.
    if settings.PUBLIC_DEMO:
        total_links = (await db.execute(
            select(func.count(Link.id))
            .join(Campaign, Link.campaign_id == Campaign.id)
            .where(Campaign.user_id == current_user.id)
        )).scalar() or 0
        if total_links >= settings.DEMO_MAX_LINKS:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Demo cap reached ({settings.DEMO_MAX_LINKS} links). "
                    "Sample data resets when the demo server restarts."
                ),
            )
        if link_in.custom_code and not link_in.custom_code.strip().lower().startswith(DEMO_CODE_PREFIX):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Demo custom codes must start with demo- so sample links are easy to spot.",
            )
        await require_demo_create_rate(request, "link")

    # 2. Rate limiting check (e.g., 30 links per minute per user)
    allowed = await cache.check_rate_limit(f"user:{current_user.id}:link_create", limit=30, window_seconds=60)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait a moment before creating more links."
        )

    # 3. Determine short code
    if link_in.custom_code:
        code = link_in.custom_code.strip()
        if not is_valid_custom_code(code):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Custom alias is invalid or reserved. Use 3-32 alphanumeric characters, dashes, or underscores."
            )
        # Check uniqueness
        code_exists = (await db.execute(select(Link).where(Link.short_code == code))).scalar_one_or_none()
        if code_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"The short code '{code}' is already in use. Please choose another."
            )
        short_code = code
    else:
        # Generate random unique code
        while True:
            generated = generate_short_code()
            exists = (await db.execute(select(Link).where(Link.short_code == generated))).scalar_one_or_none()
            if not exists:
                short_code = generated
                break

    # 4. Save link
    link = Link(
        campaign_id=campaign.id,
        short_code=short_code,
        channel_tag=link_in.channel_tag.strip().lower(),
        title=link_in.title.strip() if link_in.title else None,
        is_active=True,
        click_count=0
    )
    db.add(link)
    await db.commit()
    await db.refresh(link)

    # 5. Pre-warm Redis cache
    await cache.set(
        f"link:{short_code}",
        {
            "link_id": link.id,
            "campaign_id": campaign.id,
            "destination_url": campaign.destination_url,
            "is_active": True
        }
    )

    return build_link_response(link)


@router.get(
    "/campaigns/{campaign_id}/links",
    response_model=List[LinkResponse]
)
async def list_campaign_links(
    campaign_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """List all channel links belonging to a specific campaign."""
    campaign = (
        await db.execute(
            select(Campaign).where(Campaign.id == campaign_id, Campaign.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if not campaign:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found"
        )

    links_query = (
        select(Link)
        .where(Link.campaign_id == campaign_id)
        .order_by(desc(Link.created_at))
    )
    links = (await db.execute(links_query)).scalars().all()
    return [build_link_response(link) for link in links]


@router.patch("/links/{link_id}", response_model=LinkResponse)
async def update_link(
    link_id: str,
    link_in: LinkUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Update a channel link's status, channel tag, or title."""
    require_not_demo("Editing links")
    # Find link and ensure user owns the parent campaign
    query = (
        select(Link, Campaign)
        .join(Campaign, Link.campaign_id == Campaign.id)
        .where(Link.id == link_id, Campaign.user_id == current_user.id)
    )
    row = (await db.execute(query)).first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Link not found"
        )
    link, campaign = row

    if link_in.channel_tag is not None:
        link.channel_tag = link_in.channel_tag.strip().lower()
    if link_in.title is not None:
        link.title = link_in.title.strip()
    if link_in.is_active is not None:
        link.is_active = link_in.is_active
        if not link.is_active or not campaign.is_active:
            await cache.delete(f"link:{link.short_code}")
        else:
            await cache.set(
                f"link:{link.short_code}",
                {
                    "link_id": link.id,
                    "campaign_id": campaign.id,
                    "destination_url": campaign.destination_url,
                    "is_active": True
                }
            )

    await db.commit()
    await db.refresh(link)
    return build_link_response(link)


@router.delete("/links/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_link(
    link_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> None:
    """Delete a channel link and purge its cache entry."""
    require_not_demo("Deleting links")
    query = (
        select(Link, Campaign)
        .join(Campaign, Link.campaign_id == Campaign.id)
        .where(Link.id == link_id, Campaign.user_id == current_user.id)
    )
    row = (await db.execute(query)).first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Link not found"
        )
    link, _ = row

    await cache.delete(f"link:{link.short_code}")
    await db.delete(link)
    await db.commit()
    return None
