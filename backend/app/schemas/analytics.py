from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class ChannelPerformance(BaseModel):
    link_id: str
    short_code: str
    short_url: str
    channel_tag: str
    title: Optional[str] = None
    clicks: int
    unique_clicks: int
    share_percentage: float
    is_active: bool


class TimeSeriesPoint(BaseModel):
    timestamp: str  # e.g., "2026-09-24 14:00" or "2026-09-24"
    clicks: int
    unique_clicks: int


class BreakdownItem(BaseModel):
    name: str
    count: int
    percentage: float


class CampaignAnalyticsResponse(BaseModel):
    campaign_id: str
    campaign_name: str
    destination_url: str
    is_active: bool
    total_clicks: int
    unique_clicks: int
    channels: List[ChannelPerformance]
    timeline: List[TimeSeriesPoint]
    devices: List[BreakdownItem]
    browsers: List[BreakdownItem]
    operating_systems: List[BreakdownItem]
    top_referrers: List[BreakdownItem]
    top_countries: List[BreakdownItem]


class LinkAnalyticsResponse(BaseModel):
    link_id: str
    short_code: str
    short_url: str
    channel_tag: str
    title: Optional[str] = None
    destination_url: str
    is_active: bool
    total_clicks: int
    unique_clicks: int
    timeline: List[TimeSeriesPoint]
    devices: List[BreakdownItem]
    browsers: List[BreakdownItem]
    operating_systems: List[BreakdownItem]
    top_referrers: List[BreakdownItem]
    top_countries: List[BreakdownItem]
