"""RentalAgreement ORM model."""
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base
from app.models.mixins import CreatedAtMixin

if TYPE_CHECKING:
    from app.models.booking import Booking


class RentalAgreement(CreatedAtMixin, Base):
    """Downloadable digital rental agreement bound to a booking."""

    __tablename__ = "rental_agreements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    agreement_number: Mapped[str] = mapped_column(
        String(40), unique=True, index=True, nullable=False
    )
    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id", ondelete="RESTRICT"), nullable=False
    )

    terms_version: Mapped[str] = mapped_column(String(20), default="1.0", nullable=False)
    terms_text: Mapped[str] = mapped_column(Text, nullable=False)
    accepted_by_customer: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    pdf_file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    booking: Mapped["Booking"] = relationship(back_populates="agreement")
