"""MaintenanceRecord ORM model."""
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.vehicle import Vehicle


class MaintenanceRecord(TimestampMixin, Base):
    """Scheduled and historical vehicle servicing records."""

    __tablename__ = "maintenance_records"
    __table_args__ = (
        CheckConstraint(
            "status IN ('Scheduled', 'In Progress', 'Completed')",
            name="ck_maintenance_status",
        ),
        CheckConstraint("odometer_at_service >= 0", name="ck_maintenance_odometer_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    service_type: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    odometer_at_service: Mapped[int] = mapped_column(Integer, nullable=False)
    next_service_km: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    service_cost: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    service_date: Mapped[date] = mapped_column(Date, nullable=False)
    completion_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="Scheduled", nullable=False)
    performed_by: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    vehicle: Mapped["Vehicle"] = relationship(back_populates="maintenance_records")
