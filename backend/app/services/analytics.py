from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from sqlalchemy import desc, distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.campaign import Campaign
from app.models.click import Click
from app.models.link import Link
from app.schemas.analytics import (
    BreakdownItem,
    CampaignAnalyticsResponse,
    ChannelPerformance,
    LinkAnalyticsResponse,
    TimeSeriesPoint,
)


def _compute_breakdown(items: list[tuple[str, int]], total: int) -> List[BreakdownItem]:
    if not items or total == 0:
        return []
    result = []
    for name, count in items:
        label = name if name and name.strip() else "Direct / Unknown"
        pct = round((count / total) * 100, 1)
        result.append(BreakdownItem(name=label, count=count, percentage=pct))
    return result


async def get_campaign_analytics(
    session: AsyncSession,
    campaign: Campaign,
    days: int = 30
) -> CampaignAnalyticsResponse:
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)

    # 1. Total & Unique clicks in timeframe
    total_query = select(
        func.count(Click.id).label("total_clicks"),
        func.count(distinct(Click.ip_hash)).label("unique_clicks")
    ).where(Click.campaign_id == campaign.id, Click.clicked_at >= cutoff_date)
    
    total_res = (await session.execute(total_query)).one()
    total_clicks = total_res.total_clicks or 0
    unique_clicks = total_res.unique_clicks or 0

    # 2. Channel Performance for all links in campaign
    links_query = select(Link).where(Link.campaign_id == campaign.id).order_by(desc(Link.created_at))
    links_res = (await session.execute(links_query)).scalars().all()

    # Get click counts per link
    link_clicks_query = select(
        Click.link_id,
        func.count(Click.id).label("clicks"),
        func.count(distinct(Click.ip_hash)).label("unique_clicks")
    ).where(
        Click.campaign_id == campaign.id,
        Click.clicked_at >= cutoff_date
    ).group_by(Click.link_id)
    
    link_click_map = {
        row.link_id: (row.clicks, row.unique_clicks)
        for row in (await session.execute(link_clicks_query)).all()
    }

    channels: List[ChannelPerformance] = []
    for link in links_res:
        l_clicks, l_unique = link_click_map.get(link.id, (0, 0))
        pct = round((l_clicks / total_clicks * 100), 1) if total_clicks > 0 else 0.0
        channels.append(
            ChannelPerformance(
                link_id=link.id,
                short_code=link.short_code,
                short_url=f"{settings.BASE_URL}/{link.short_code}",
                channel_tag=link.channel_tag,
                title=link.title,
                clicks=l_clicks,
                unique_clicks=l_unique,
                share_percentage=pct,
                is_active=link.is_active
            )
        )

    channels.sort(key=lambda c: c.clicks, reverse=True)

    # 3. Timeline (daily aggregation)
    clicks_timeline_query = select(
        Click.clicked_at,
        Click.ip_hash
    ).where(
        Click.campaign_id == campaign.id,
        Click.clicked_at >= cutoff_date
    ).order_by(Click.clicked_at.asc())
    
    click_rows = (await session.execute(clicks_timeline_query)).all()
    
    # Bucket by day (YYYY-MM-DD)
    day_clicks = defaultdict(int)
    day_unique = defaultdict(set)
    for c_at, ip_h in click_rows:
        day_str = c_at.strftime("%Y-%m-%d")
        day_clicks[day_str] += 1
        if ip_h:
            day_unique[day_str].add(ip_h)

    # Fill date range (ensure every day in range has an entry)
    timeline: List[TimeSeriesPoint] = []
    for d in range(days, -1, -1):
        dt = datetime.now(timezone.utc) - timedelta(days=d)
        d_key = dt.strftime("%Y-%m-%d")
        timeline.append(
            TimeSeriesPoint(
                timestamp=d_key,
                clicks=day_clicks.get(d_key, 0),
                unique_clicks=len(day_unique.get(d_key, set()))
            )
        )

    # 4. Device breakdown
    device_query = select(
        Click.device_type,
        func.count(Click.id)
    ).where(Click.campaign_id == campaign.id, Click.clicked_at >= cutoff_date).group_by(Click.device_type)
    device_data = (await session.execute(device_query)).all()
    devices = _compute_breakdown(device_data, total_clicks)

    # 5. Browser breakdown
    browser_query = select(
        Click.browser,
        func.count(Click.id)
    ).where(Click.campaign_id == campaign.id, Click.clicked_at >= cutoff_date).group_by(Click.browser)
    browser_data = (await session.execute(browser_query)).all()
    browsers = _compute_breakdown(browser_data, total_clicks)

    # 6. Operating System breakdown
    os_query = select(
        Click.os,
        func.count(Click.id)
    ).where(Click.campaign_id == campaign.id, Click.clicked_at >= cutoff_date).group_by(Click.os)
    os_data = (await session.execute(os_query)).all()
    operating_systems = _compute_breakdown(os_data, total_clicks)

    # 7. Top Referrers
    ref_query = select(
        Click.referrer,
        func.count(Click.id)
    ).where(Click.campaign_id == campaign.id, Click.clicked_at >= cutoff_date).group_by(Click.referrer).order_by(desc(func.count(Click.id))).limit(10)
    ref_data = (await session.execute(ref_query)).all()
    top_referrers = _compute_breakdown(ref_data, total_clicks)

    # 8. Top Countries
    country_query = select(
        Click.country_code,
        func.count(Click.id)
    ).where(Click.campaign_id == campaign.id, Click.clicked_at >= cutoff_date).group_by(Click.country_code).order_by(desc(func.count(Click.id))).limit(10)
    country_data = (await session.execute(country_query)).all()
    top_countries = _compute_breakdown(country_data, total_clicks)

    return CampaignAnalyticsResponse(
        campaign_id=campaign.id,
        campaign_name=campaign.name,
        destination_url=campaign.destination_url,
        is_active=campaign.is_active,
        total_clicks=total_clicks,
        unique_clicks=unique_clicks,
        channels=channels,
        timeline=timeline,
        devices=devices,
        browsers=browsers,
        operating_systems=operating_systems,
        top_referrers=top_referrers,
        top_countries=top_countries
    )


async def get_link_analytics(
    session: AsyncSession,
    link: Link,
    destination_url: str,
    days: int = 30
) -> LinkAnalyticsResponse:
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)

    # 1. Total & Unique clicks in timeframe
    total_query = select(
        func.count(Click.id).label("total_clicks"),
        func.count(distinct(Click.ip_hash)).label("unique_clicks")
    ).where(Click.link_id == link.id, Click.clicked_at >= cutoff_date)
    
    total_res = (await session.execute(total_query)).one()
    total_clicks = total_res.total_clicks or 0
    unique_clicks = total_res.unique_clicks or 0

    # 2. Timeline
    clicks_timeline_query = select(
        Click.clicked_at,
        Click.ip_hash
    ).where(
        Click.link_id == link.id,
        Click.clicked_at >= cutoff_date
    ).order_by(Click.clicked_at.asc())
    
    click_rows = (await session.execute(clicks_timeline_query)).all()
    day_clicks = defaultdict(int)
    day_unique = defaultdict(set)
    for c_at, ip_h in click_rows:
        day_str = c_at.strftime("%Y-%m-%d")
        day_clicks[day_str] += 1
        if ip_h:
            day_unique[day_str].add(ip_h)

    timeline: List[TimeSeriesPoint] = []
    for d in range(days, -1, -1):
        dt = datetime.now(timezone.utc) - timedelta(days=d)
        d_key = dt.strftime("%Y-%m-%d")
        timeline.append(
            TimeSeriesPoint(
                timestamp=d_key,
                clicks=day_clicks.get(d_key, 0),
                unique_clicks=len(day_unique.get(d_key, set()))
            )
        )

    # 3. Devices
    device_query = select(Click.device_type, func.count(Click.id)).where(Click.link_id == link.id, Click.clicked_at >= cutoff_date).group_by(Click.device_type)
    devices = _compute_breakdown((await session.execute(device_query)).all(), total_clicks)

    # 4. Browsers
    browser_query = select(Click.browser, func.count(Click.id)).where(Click.link_id == link.id, Click.clicked_at >= cutoff_date).group_by(Click.browser)
    browsers = _compute_breakdown((await session.execute(browser_query)).all(), total_clicks)

    # 5. OS
    os_query = select(Click.os, func.count(Click.id)).where(Click.link_id == link.id, Click.clicked_at >= cutoff_date).group_by(Click.os)
    operating_systems = _compute_breakdown((await session.execute(os_query)).all(), total_clicks)

    # 6. Referrers
    ref_query = select(Click.referrer, func.count(Click.id)).where(Click.link_id == link.id, Click.clicked_at >= cutoff_date).group_by(Click.referrer).order_by(desc(func.count(Click.id))).limit(10)
    top_referrers = _compute_breakdown((await session.execute(ref_query)).all(), total_clicks)

    # 7. Countries
    country_query = select(Click.country_code, func.count(Click.id)).where(Click.link_id == link.id, Click.clicked_at >= cutoff_date).group_by(Click.country_code).order_by(desc(func.count(Click.id))).limit(10)
    top_countries = _compute_breakdown((await session.execute(country_query)).all(), total_clicks)

    return LinkAnalyticsResponse(
        link_id=link.id,
        short_code=link.short_code,
        short_url=f"{settings.BASE_URL}/{link.short_code}",
        channel_tag=link.channel_tag,
        title=link.title,
        destination_url=destination_url,
        is_active=link.is_active,
        total_clicks=total_clicks,
        unique_clicks=unique_clicks,
        timeline=timeline,
        devices=devices,
        browsers=browsers,
        operating_systems=operating_systems,
        top_referrers=top_referrers,
        top_countries=top_countries
    )
