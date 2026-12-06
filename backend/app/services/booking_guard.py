"""Booking overlap detection and concurrency-safe availability guard."""
from datetime import datetime
from typing import Optional

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.models.booking import Booking

BLOCKING_BOOKING_STATUSES = ("Confirmed", "Active")


class BookingConflictError(ValueError):
    """Raised when a vehicle already has an overlapping confirmed or active booking."""


def has_overlapping_booking(
    db: Session,
    vehicle_id: int,
    pickup_datetime: datetime,
    return_datetime: datetime,
    exclude_booking_id: Optional[int] = None,
) -> bool:
    """Return True if an active or confirmed booking overlaps [pickup_datetime, return_datetime)."""
    if return_datetime <= pickup_datetime:
        raise ValueError("return_datetime must be strictly greater than pickup_datetime.")

    conditions = [
        Booking.vehicle_id == vehicle_id,
        Booking.status.in_(BLOCKING_BOOKING_STATUSES),
        Booking.pickup_datetime < return_datetime,
        Booking.return_datetime > pickup_datetime,
    ]
    if exclude_booking_id is not None:
        conditions.append(Booking.id != exclude_booking_id)

    stmt = select(Booking.id).where(and_(*conditions)).limit(1)
    return db.execute(stmt).scalar_one_or_none() is not None


def assert_no_overlapping_booking(
    db: Session,
    vehicle_id: int,
    pickup_datetime: datetime,
    return_datetime: datetime,
    exclude_booking_id: Optional[int] = None,
) -> None:
    """Raise BookingConflictError if the vehicle is already booked in the requested window."""
    if has_overlapping_booking(
        db=db,
        vehicle_id=vehicle_id,
        pickup_datetime=pickup_datetime,
        return_datetime=return_datetime,
        exclude_booking_id=exclude_booking_id,
    ):
        raise BookingConflictError(
            "Vehicle already has a confirmed or active booking overlapping this time window."
        )
