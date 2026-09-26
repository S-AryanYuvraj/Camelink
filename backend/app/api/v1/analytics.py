import csv
import io
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.campaign import Campaign
from app.models.click import Click
from app.models.link import Link
from app.models.user import User
from app.schemas.analytics import CampaignAnalyticsResponse, LinkAnalyticsResponse
from app.services.analytics import get_campaign_analytics, get_link_analytics

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/campaigns/{campaign_id}", response_model=CampaignAnalyticsResponse)
async def fetch_campaign_analytics(
    campaign_id: str,
    days: int = Query(30, ge=1, le=365, description="Lookback window in days"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Retrieve comprehensive attribution analytics for an entire campaign across all channel links."""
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

    return await get_campaign_analytics(session=db, campaign=campaign, days=days)


@router.get("/links/{link_id}", response_model=LinkAnalyticsResponse)
async def fetch_link_analytics(
    link_id: str,
    days: int = Query(30, ge=1, le=365, description="Lookback window in days"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Retrieve detailed analytics for a single specific channel link."""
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

    return await get_link_analytics(session=db, link=link, destination_url=campaign.destination_url, days=days)


@router.get("/campaigns/{campaign_id}/export")
async def export_campaign_clicks_csv(
    campaign_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Export raw click attribution telemetry to a CSV file."""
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

    clicks_query = (
        select(Click, Link.short_code, Link.channel_tag)
        .join(Link, Click.link_id == Link.id)
        .where(Click.campaign_id == campaign_id)
        .order_by(desc(Click.clicked_at))
    )
    results = (await db.execute(clicks_query)).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Timestamp (UTC)",
        "Short Code",
        "Channel Tag",
        "Referrer",
        "Device Type",
        "Browser",
        "OS",
        "Country",
        "Visitor IP Hash"
    ])

    for click, short_code, channel_tag in results:
        writer.writerow([
            click.clicked_at.isoformat(),
            short_code,
            channel_tag,
            click.referrer or "Direct",
            click.device_type or "Unknown",
            click.browser or "Unknown",
            click.os or "Unknown",
            click.country_code or "Unknown",
            click.ip_hash or "Unknown"
        ])

    output.seek(0)
    filename = f"camelink_{campaign.name.lower().replace(' ', '_')}_clicks.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
