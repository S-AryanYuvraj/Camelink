from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class LinkBase(BaseModel):
    channel_tag: str = Field(..., min_length=1, max_length=64, examples=["instagram"])
    title: Optional[str] = Field(None, max_length=100, examples=["Instagram Bio Link"])


class LinkCreate(LinkBase):
    custom_code: Optional[str] = Field(
        None,
        min_length=3,
        max_length=32,
        pattern="^[a-zA-Z0-9_-]+$",
        examples=["insta23"]
    )


class LinkUpdate(BaseModel):
    channel_tag: Optional[str] = Field(None, min_length=1, max_length=64)
    title: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None


class LinkResponse(LinkBase):
    id: str
    campaign_id: str
    short_code: str
    short_url: str
    is_active: bool
    click_count: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
