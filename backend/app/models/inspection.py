"""Inspection and InspectionImage ORM models."""
from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base
from app.models.mixins import CreatedAtMixin, utc_now

if TYPE_CHECKING:
    from app.models.booking import Booking


class Inspection(CreatedAtMixin, Base):
    """Digital pickup and return vehicle inspection records."""

    __tablename__ = "inspections"
    __table_args__ = (
        CheckConstraint("inspection_type IN ('pickup', 'return')", name="ck_inspections_type"),
        CheckConstraint(
            "fuel_level_percent >= 0 AND fuel_level_percent <= 100",
            name="ck_inspections_fuel_range",
        ),
        CheckConstraint("odometer_reading >= 0", name="ck_inspections_odometer_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id", ondelete="CASCADE"), index=True, nullable=False
    )
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id", ondelete="RESTRICT"), nullable=False
    )
    inspector_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    inspection_type: Mapped[str] = mapped_column(String(20), nullable=False)
    odometer_reading: Mapped[int] = mapped_column(Integer, nullable=False)
    fuel_level_percent: Mapped[int] = mapped_column(Integer, nullable=False)
    exterior_condition: Mapped[str] = mapped_column(String(30), default="Good", nullable=False)
    interior_condition: Mapped[str] = mapped_column(String(30), default="Good", nullable=False)
    scratches_damages_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    checklist_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    report_pdf_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    inspected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    booking: Mapped["Booking"] = relationship(back_populates="inspections")
    images: Mapped[List["InspectionImage"]] = relationship(
        back_populates="inspection", cascade="all, delete-orphan"
    )


class InspectionImage(CreatedAtMixin, Base):
    """Photographs attached to a pickup or return vehicle inspection."""

    __tablename__ = "inspection_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    inspection_id: Mapped[int] = mapped_column(
        ForeignKey("inspections.id", ondelete="CASCADE"), index=True, nullable=False
    )
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    caption: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)

    inspection: Mapped["Inspection"] = relationship(back_populates="images")
