import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional
from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.campaign import Campaign
    from app.models.link import Link


class Click(Base):
    __tablename__ = "clicks"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    link_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("links.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )
    campaign_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("campaigns.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )
    clicked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
        nullable=False
    )
    referrer: Mapped[Optional[str]] = mapped_column(
        String(1024),
        nullable=True
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        String(512),
        nullable=True
    )
    ip_hash: Mapped[Optional[str]] = mapped_column(
        String(64),
        index=True,
        nullable=True
    )
    country_code: Mapped[Optional[str]] = mapped_column(
        String(8),
        nullable=True
    )
    city: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )
    device_type: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True
    )
    browser: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    os: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )

    # Relationships
    link: Mapped["Link"] = relationship("Link", back_populates="clicks")
    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="clicks")

    __table_args__ = (
        Index("ix_clicks_campaign_clicked_at", "campaign_id", "clicked_at"),
        Index("ix_clicks_link_clicked_at", "link_id", "clicked_at"),
    )
