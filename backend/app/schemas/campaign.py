from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class CampaignBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=150, examples=["Summer 2026 Sneaker Drop"])
    destination_url: str = Field(..., max_length=2048, examples=["https://www.nike.com/launch/air-jordan-4"])
    description: Optional[str] = Field(None, max_length=500)


class CampaignCreate(CampaignBase):
    pass


class CampaignUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=150)
    destination_url: Optional[str] = Field(None, max_length=2048)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class CampaignResponse(CampaignBase):
    id: str
    user_id: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    total_links: int = 0
    total_clicks: int = 0

    model_config = ConfigDict(from_attributes=True)
