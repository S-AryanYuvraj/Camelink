from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from urllib.parse import urlparse

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.campaign import Campaign
from app.models.click import Click
from app.models.link import Link
from app.models.user import User
from app.schemas.campaign import CampaignCreate, CampaignResponse, CampaignUpdate
from app.core.config import settings
from app.services.cache import cache
from app.services.demo import (
    require_demo_create_rate,
    require_demo_destination,
    require_not_demo,
)

router = APIRouter(prefix="/campaigns", tags=["Campaigns"])


def validate_destination_url(url: str) -> str:
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if not parsed.scheme or parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Destination URL must be a valid HTTP or HTTPS address (e.g., https://example.com/product)."
        )
    return cleaned


@router.get("/", response_model=List[CampaignResponse])
async def list_campaigns(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """List all campaigns owned by the current user with total links and clicks."""
    # Query campaigns
    query = (
        select(Campaign)
        .where(Campaign.user_id == current_user.id)
        .order_by(desc(Campaign.created_at))
    )
    campaigns = (await db.execute(query)).scalars().all()

    # Query counts for each campaign
    response: List[CampaignResponse] = []
    for c in campaigns:
        # Total links
        links_count_query = select(func.count(Link.id)).where(Link.campaign_id == c.id)
        total_links = (await db.execute(links_count_query)).scalar() or 0

        # Total clicks
        clicks_count_query = select(func.count(Click.id)).where(Click.campaign_id == c.id)
        total_clicks = (await db.execute(clicks_count_query)).scalar() or 0

        c_dict = {
            "id": c.id,
            "user_id": c.user_id,
            "name": c.name,
            "description": c.description,
            "destination_url": c.destination_url,
            "is_active": c.is_active,
            "created_at": c.created_at,
            "updated_at": c.updated_at,
            "total_links": total_links,
            "total_clicks": total_clicks
        }
        response.append(CampaignResponse(**c_dict))

    return response


@router.post("/", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
async def create_campaign(
    campaign_in: CampaignCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Create a new campaign with a canonical destination URL."""
    clean_url = validate_destination_url(campaign_in.destination_url)
    # Public demo: example.com destinations only, capped and rate limited.
    require_demo_destination(clean_url)
    if settings.PUBLIC_DEMO:
        total = (await db.execute(
            select(func.count(Campaign.id)).where(Campaign.user_id == current_user.id)
        )).scalar() or 0
        if total >= settings.DEMO_MAX_CAMPAIGNS:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Demo cap reached ({settings.DEMO_MAX_CAMPAIGNS} campaigns). "
                    "Sample data resets when the demo server restarts."
                ),
            )
        await require_demo_create_rate(request, "campaign")

    campaign = Campaign(
        user_id=current_user.id,
        name=campaign_in.name.strip(),
        description=campaign_in.description.strip() if campaign_in.description else None,
        destination_url=clean_url,
        is_active=True
    )
    db.add(campaign)
    await db.commit()
    await db.refresh(campaign)

    return CampaignResponse(
        id=campaign.id,
        user_id=campaign.user_id,
        name=campaign.name,
        description=campaign.description,
        destination_url=campaign.destination_url,
        is_active=campaign.is_active,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at,
        total_links=0,
        total_clicks=0
    )


@router.get("/{campaign_id}", response_model=CampaignResponse)
async def get_campaign(
    campaign_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Get single campaign details by ID."""
    query = select(Campaign).where(
        Campaign.id == campaign_id,
        Campaign.user_id == current_user.id
    )
    campaign = (await db.execute(query)).scalar_one_or_none()
    if not campaign:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found"
        )

    links_count = (await db.execute(select(func.count(Link.id)).where(Link.campaign_id == campaign.id))).scalar() or 0
    clicks_count = (await db.execute(select(func.count(Click.id)).where(Click.campaign_id == campaign.id))).scalar() or 0

    return CampaignResponse(
        id=campaign.id,
        user_id=campaign.user_id,
        name=campaign.name,
        description=campaign.description,
        destination_url=campaign.destination_url,
        is_active=campaign.is_active,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at,
        total_links=links_count,
        total_clicks=clicks_count
    )


@router.put("/{campaign_id}", response_model=CampaignResponse)
async def update_campaign(
    campaign_id: str,
    campaign_in: CampaignUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Update campaign information and invalidate cache for child links if URL or status changes."""
    require_not_demo("Editing campaigns")
    query = select(Campaign).where(
        Campaign.id == campaign_id,
        Campaign.user_id == current_user.id
    )
    campaign = (await db.execute(query)).scalar_one_or_none()
    if not campaign:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found"
        )

    url_changed = False
    if campaign_in.destination_url is not None:
        clean_url = validate_destination_url(campaign_in.destination_url)
        if clean_url != campaign.destination_url:
            campaign.destination_url = clean_url
            url_changed = True

    if campaign_in.name is not None:
        campaign.name = campaign_in.name.strip()
    if campaign_in.description is not None:
        campaign.description = campaign_in.description.strip()
    if campaign_in.is_active is not None:
        campaign.is_active = campaign_in.is_active
        url_changed = True

    await db.commit()
    await db.refresh(campaign)

    # Invalidate cache for all links of this campaign if destination or status changed
    if url_changed:
        links_query = select(Link.short_code).where(Link.campaign_id == campaign.id)
        codes = (await db.execute(links_query)).scalars().all()
        for code in codes:
            await cache.delete(f"link:{code}")

    links_count = (await db.execute(select(func.count(Link.id)).where(Link.campaign_id == campaign.id))).scalar() or 0
    clicks_count = (await db.execute(select(func.count(Click.id)).where(Click.campaign_id == campaign.id))).scalar() or 0

    return CampaignResponse(
        id=campaign.id,
        user_id=campaign.user_id,
        name=campaign.name,
        description=campaign.description,
        destination_url=campaign.destination_url,
        is_active=campaign.is_active,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at,
        total_links=links_count,
        total_clicks=clicks_count
    )


@router.delete("/{campaign_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_campaign(
    campaign_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> None:
    """Delete a campaign and purge cached links."""
    require_not_demo("Deleting campaigns")
    query = select(Campaign).where(
        Campaign.id == campaign_id,
        Campaign.user_id == current_user.id
    )
    campaign = (await db.execute(query)).scalar_one_or_none()
    if not campaign:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found"
        )

    # Invalidate cache for links
    links_query = select(Link.short_code).where(Link.campaign_id == campaign.id)
    codes = (await db.execute(links_query)).scalars().all()
    for code in codes:
        await cache.delete(f"link:{code}")

    await db.delete(campaign)
    await db.commit()
    return None
