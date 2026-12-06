"""Booking creation, smart availability calendar, cancellation, extension, and admin status service."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
import math
import secrets
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import and_, select
from sqlalchemy.orm import Session, joinedload

from app.models.booking import Booking, BookingStatusHistory
from app.models.engagement import LoyaltyPoint
from app.models.location import RentalLocation
from app.models.maintenance import MaintenanceRecord
from app.models.pricing import Coupon
from app.models.user import User, UserProfile
from app.models.vehicle import Vehicle
from app.schemas.booking import (
    BookedSlotOut,
    BookingCreateRequest,
    BookingOut,
    CancellationResultOut,
    VehicleAvailabilityOut,
)
from app.services.booking_guard import (
    BLOCKING_BOOKING_STATUSES,
    BookingConflictError,
    assert_no_overlapping_booking,
)
from app.services.advanced_service import award_loyalty_points_for_completed_booking
from app.services.pricing_service import calculate_dynamic_quote

INSURANCE_DAILY_RATE = Decimal("299.00")
PLATFORM_SERVICE_FEE = Decimal("199.00")
GST_RATE = Decimal("0.18")


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _money(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _generate_booking_code() -> str:
    year = datetime.now(timezone.utc).year
    suffix = secrets.token_hex(3).upper()
    return f"DE-{year}-{suffix}"


def _load_booking(db: Session, booking_id: int) -> Booking:
    booking = (
        db.execute(
            select(Booking)
            .where(Booking.id == booking_id)
            .options(
                joinedload(Booking.vehicle),
                joinedload(Booking.pickup_location),
                joinedload(Booking.return_location),
                joinedload(Booking.status_history),
            )
        )
        .unique()
        .scalar_one_or_none()
    )
    if booking is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")
    return booking


def get_vehicle_availability(
    db: Session,
    vehicle_id: int,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> VehicleAvailabilityOut:
    """Return blocked booking & maintenance windows and distinct blocked YYYY-MM-DD dates."""
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found.")

    window_start = (
        datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc)
        if start_date
        else datetime.now(timezone.utc) - timedelta(days=1)
    )
    window_end = (
        datetime.combine(end_date, datetime.max.time(), tzinfo=timezone.utc)
        if end_date
        else window_start + timedelta(days=90)
    )

    bookings = (
        db.execute(
            select(Booking).where(
                Booking.vehicle_id == vehicle_id,
                Booking.status.in_(BLOCKING_BOOKING_STATUSES),
                Booking.pickup_datetime < window_end,
                Booking.return_datetime > window_start,
            )
        )
        .scalars()
        .all()
    )

    maintenance_rows = (
        db.execute(
            select(MaintenanceRecord).where(
                MaintenanceRecord.vehicle_id == vehicle_id,
                MaintenanceRecord.status.in_(["Scheduled", "In Progress"]),
            )
        )
        .scalars()
        .all()
    )

    blocked_slots: List[BookedSlotOut] = []
    blocked_dates_set = set()

    for b in bookings:
        s_dt = _ensure_utc(b.pickup_datetime)
        e_dt = _ensure_utc(b.return_datetime)
        blocked_slots.append(
            BookedSlotOut(
                source="booking",
                start_datetime=s_dt,
                end_datetime=e_dt,
                status=b.status,
            )
        )
        cursor = s_dt.date()
        end_d = e_dt.date()
        while cursor <= end_d:
            blocked_dates_set.add(cursor.isoformat())
            cursor += timedelta(days=1)

    for m in maintenance_rows:
        m_start = datetime.combine(m.service_date, datetime.min.time(), tzinfo=timezone.utc)
        m_end_date = m.completion_date or m.service_date
        m_end = datetime.combine(m_end_date, datetime.max.time(), tzinfo=timezone.utc)
        blocked_slots.append(
            BookedSlotOut(
                source="maintenance",
                start_datetime=m_start,
                end_datetime=m_end,
                status=m.status,
            )
        )
        cursor = m.service_date
        while cursor <= m_end_date:
            blocked_dates_set.add(cursor.isoformat())
            cursor += timedelta(days=1)

    return VehicleAvailabilityOut(
        vehicle_id=vehicle.id,
        availability_status=vehicle.availability_status,
        blocked_slots=blocked_slots,
        blocked_dates=sorted(blocked_dates_set),
    )


def create_booking(db: Session, user: User, payload: BookingCreateRequest) -> BookingOut:
    """Create a validated, conflict-free vehicle reservation in Pending status."""
    pickup_dt = _ensure_utc(payload.pickup_datetime)
    return_dt = _ensure_utc(payload.return_datetime)

    if return_dt <= pickup_dt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Return date and time must be after pickup date and time.",
        )

    vehicle = db.get(Vehicle, payload.vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found.")
    if vehicle.availability_status in ("Maintenance", "Inactive"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Vehicle is currently unavailable ({vehicle.availability_status}).",
        )

    pickup_loc = db.get(RentalLocation, payload.pickup_location_id)
    return_loc = db.get(RentalLocation, payload.return_location_id)
    if pickup_loc is None or return_loc is None:
        raise HTTPException(status_code=404, detail="Selected pickup or return hub was not found.")

    if pickup_loc.id != return_loc.id and not vehicle.allows_multi_location_return:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This vehicle requires returning to the same pickup hub.",
        )

    try:
        assert_no_overlapping_booking(db, vehicle.id, pickup_dt, return_dt)
    except BookingConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    # Check scheduled maintenance overlap
    maint_conflict = db.execute(
        select(MaintenanceRecord.id).where(
            MaintenanceRecord.vehicle_id == vehicle.id,
            MaintenanceRecord.status.in_(["Scheduled", "In Progress"]),
            MaintenanceRecord.service_date <= return_dt.date(),
            func_end_date_coalesce(MaintenanceRecord.completion_date, MaintenanceRecord.service_date)
            >= pickup_dt.date(),
        )
    ).scalar_one_or_none()
    if maint_conflict is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Vehicle has scheduled maintenance overlapping the selected dates.",
        )

    quote, coupon_obj, loyalty_redeemed = calculate_dynamic_quote(
        db=db,
        vehicle=vehicle,
        pickup_datetime=pickup_dt,
        return_datetime=return_dt,
        insurance_selected=payload.insurance_selected,
        coupon_code=payload.coupon_code,
        loyalty_points_to_redeem=payload.loyalty_points_to_redeem,
        user=user,
        increment_coupon_usage=True,
    )

    if loyalty_redeemed > 0:
        profile = db.execute(
            select(UserProfile).where(UserProfile.user_id == user.id)
        ).scalar_one_or_none()
        if profile:
            profile.total_loyalty_points -= loyalty_redeemed

    booking = Booking(
        booking_code=_generate_booking_code(),
        user_id=user.id,
        vehicle_id=vehicle.id,
        pickup_location_id=pickup_loc.id,
        return_location_id=return_loc.id,
        pickup_datetime=pickup_dt,
        return_datetime=return_dt,
        driver_name=payload.driver_name,
        driver_phone=payload.driver_phone,
        driver_licence_number=payload.driver_licence_number.upper(),
        driver_licence_doc_url=payload.driver_licence_doc_url,
        insurance_selected=payload.insurance_selected,
        insurance_amount=quote.insurance_amount,
        base_rental_amount=quote.base_rental_amount,
        dynamic_pricing_adjustment=quote.dynamic_pricing_adjustment,
        pricing_breakdown_json={
            "rental_days": quote.rental_days,
            "weekend_days": quote.weekend_days,
            "advance_days": quote.advance_days,
            "demand_utilization_percent": quote.demand_utilization_percent,
            "daily_rate": float(quote.base_daily_rate),
            "base_rental": float(quote.base_rental_amount),
            "dynamic_adjustment": float(quote.dynamic_pricing_adjustment),
            "applied_rules": [r.model_dump(mode="json") for r in quote.applied_rules],
            "insurance": float(quote.insurance_amount),
            "service_fee": float(quote.service_fee),
            "coupon_discount": float(quote.coupon_discount),
            "loyalty_discount": float(quote.loyalty_discount),
            "tax_amount": float(quote.tax_amount),
            "security_deposit": float(quote.security_deposit),
        },
        coupon_id=coupon_obj.id if coupon_obj else None,
        discount_amount=quote.coupon_discount,
        loyalty_points_redeemed=loyalty_redeemed,
        loyalty_discount_amount=quote.loyalty_discount,
        tax_amount=quote.tax_amount,
        service_fee=quote.service_fee,
        security_deposit=quote.security_deposit,
        total_amount=quote.total_payable,
        status="Pending",
        refund_status="None",
        notes=payload.notes,
    )
    db.add(booking)
    db.flush()

    if loyalty_redeemed > 0:
        db.add(
            LoyaltyPoint(
                user_id=user.id,
                booking_id=booking.id,
                points_change=-loyalty_redeemed,
                transaction_type="redeemed",
                description=f"Redeemed on booking {booking.booking_code}",
            )
        )

    db.add(
        BookingStatusHistory(
            booking_id=booking.id,
            old_status=None,
            new_status="Pending",
            changed_by_user_id=user.id,
            remarks="Booking created; awaiting confirmation/payment.",
        )
    )
    db.commit()
    return BookingOut.model_validate(_load_booking(db, booking.id))


def func_end_date_coalesce(col_a, col_b):
    from sqlalchemy import func

    return func.coalesce(col_a, col_b)


def list_my_bookings(db: Session, user_id: int) -> List[BookingOut]:
    """Return all bookings belonging to the current customer."""
    rows = (
        db.execute(
            select(Booking)
            .where(Booking.user_id == user_id)
            .options(
                joinedload(Booking.vehicle),
                joinedload(Booking.pickup_location),
                joinedload(Booking.return_location),
                joinedload(Booking.status_history),
            )
            .order_by(Booking.created_at.desc())
        )
        .unique()
        .scalars()
        .all()
    )
    return [BookingOut.model_validate(b) for b in rows]


def get_booking_for_user(db: Session, booking_id: int, actor: User) -> BookingOut:
    """Retrieve a single booking ensuring owner or admin authorization."""
    booking = _load_booking(db, booking_id)
    if actor.role != "admin" and booking.user_id != actor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view this booking.",
        )
    return BookingOut.model_validate(booking)


def cancel_booking(
    db: Session, booking_id: int, actor: User, reason: str
) -> CancellationResultOut:
    """Cancel a booking, compute refund percentage per policy, and restore vehicle availability."""
    booking = _load_booking(db, booking_id)
    if actor.role != "admin" and booking.user_id != actor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to cancel this booking.",
        )

    if booking.status in ("Completed", "Cancelled"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel a booking that is already {booking.status}.",
        )
    if booking.status == "Active" and actor.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Active rentals can only be closed or cancelled by an administrator.",
        )

    now = datetime.now(timezone.utc)
    hours_until_pickup = (_ensure_utc(booking.pickup_datetime) - now).total_seconds() / 3600.0
    if hours_until_pickup >= 48:
        refund_pct = 100
    elif hours_until_pickup >= 24:
        refund_pct = 75
    else:
        refund_pct = 50

    old_status = booking.status
    booking.status = "Cancelled"
    booking.cancellation_reason = reason.strip()
    booking.cancelled_at = now
    booking.refund_status = "Pending" if old_status in ("Confirmed", "Active") else "None"

    if booking.loyalty_points_redeemed > 0:
        profile = db.execute(
            select(UserProfile).where(UserProfile.user_id == booking.user_id)
        ).scalar_one_or_none()
        if profile:
            profile.total_loyalty_points += booking.loyalty_points_redeemed
        db.add(
            LoyaltyPoint(
                user_id=booking.user_id,
                booking_id=booking.id,
                points_change=booking.loyalty_points_redeemed,
                transaction_type="adjustment",
                description=f"Refunded redeemed points from cancelled booking {booking.booking_code}",
            )
        )

    if old_status == "Active" and booking.vehicle and booking.vehicle.availability_status == "Rented":
        booking.vehicle.availability_status = "Available"

    db.add(
        BookingStatusHistory(
            booking_id=booking.id,
            old_status=old_status,
            new_status="Cancelled",
            changed_by_user_id=actor.id,
            remarks=f"Cancelled ({refund_pct}% refund policy): {reason.strip()}",
        )
    )
    db.commit()

    estimated_refund = (
        _money(booking.total_amount * Decimal(refund_pct) / Decimal("100"))
        if booking.refund_status == "Pending"
        else Decimal("0.00")
    )
    return CancellationResultOut(
        booking=BookingOut.model_validate(_load_booking(db, booking.id)),
        refund_percentage=refund_pct,
        estimated_refund_amount=estimated_refund,
    )


def extend_booking(
    db: Session, booking_id: int, actor: User, additional_hours: int
) -> BookingOut:
    """Extend an active or confirmed rental subject to vehicle availability."""
    booking = _load_booking(db, booking_id)
    if actor.role != "admin" and booking.user_id != actor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to modify this booking.",
        )

    if booking.status not in ("Confirmed", "Active"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only Confirmed or Active bookings can be extended.",
        )

    new_return_dt = _ensure_utc(booking.return_datetime) + timedelta(hours=additional_hours)
    try:
        assert_no_overlapping_booking(
            db,
            booking.vehicle_id,
            _ensure_utc(booking.pickup_datetime),
            new_return_dt,
            exclude_booking_id=booking.id,
        )
    except BookingConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    vehicle = booking.vehicle
    hourly_rate = (
        vehicle.hourly_extension_rate
        if vehicle and vehicle.hourly_extension_rate
        else _money((vehicle.daily_rate if vehicle else Decimal("2400.00")) / Decimal("24"))
    )
    ext_base = _money(hourly_rate * Decimal(additional_hours))
    ext_tax = _money(ext_base * GST_RATE)

    booking.return_datetime = new_return_dt
    booking.extension_hours += additional_hours
    booking.base_rental_amount = _money(booking.base_rental_amount + ext_base)
    booking.tax_amount = _money(booking.tax_amount + ext_tax)
    booking.total_amount = _money(booking.total_amount + ext_base + ext_tax)

    db.add(
        BookingStatusHistory(
            booking_id=booking.id,
            old_status=booking.status,
            new_status=booking.status,
            changed_by_user_id=actor.id,
            remarks=f"Extended rental by {additional_hours} hours (+₹{ext_base + ext_tax}).",
        )
    )
    db.commit()
    return BookingOut.model_validate(_load_booking(db, booking.id))


def list_all_bookings(
    db: Session,
    status_filter: Optional[str] = None,
    vehicle_id: Optional[int] = None,
    search: Optional[str] = None,
) -> List[BookingOut]:
    """Admin-only listing of all platform bookings."""
    conditions = []
    if status_filter and status_filter.strip():
        conditions.append(Booking.status == status_filter.strip())
    if vehicle_id is not None:
        conditions.append(Booking.vehicle_id == vehicle_id)
    if search and search.strip():
        term = f"%{search.strip()}%"
        conditions.append(Booking.booking_code.ilike(term) | Booking.driver_name.ilike(term))

    stmt = (
        select(Booking)
        .options(
            joinedload(Booking.vehicle),
            joinedload(Booking.pickup_location),
            joinedload(Booking.return_location),
            joinedload(Booking.status_history),
        )
        .order_by(Booking.created_at.desc())
    )
    if conditions:
        stmt = stmt.where(and_(*conditions))

    rows = db.execute(stmt).unique().scalars().all()
    return [BookingOut.model_validate(b) for b in rows]


def admin_update_booking_status(
    db: Session,
    booking_id: int,
    admin_user: User,
    new_status: str,
    remarks: Optional[str] = None,
) -> BookingOut:
    """Admin transition of booking lifecycle status with conflict and fleet state sync."""
    booking = _load_booking(db, booking_id)
    old_status = booking.status
    if old_status == new_status:
        return BookingOut.model_validate(booking)

    if new_status in ("Confirmed", "Active"):
        try:
            assert_no_overlapping_booking(
                db,
                booking.vehicle_id,
                _ensure_utc(booking.pickup_datetime),
                _ensure_utc(booking.return_datetime),
                exclude_booking_id=booking.id,
            )
        except BookingConflictError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    booking.status = new_status
    if new_status == "Active" and booking.vehicle:
        booking.vehicle.availability_status = "Rented"
    elif new_status == "Completed":
        booking.actual_return_datetime = datetime.now(timezone.utc)
        if booking.vehicle:
            if booking.vehicle.availability_status == "Rented":
                booking.vehicle.availability_status = "Available"
            booking.vehicle.total_bookings_count += 1
        award_loyalty_points_for_completed_booking(db, booking)
    elif new_status == "Cancelled":
        booking.cancelled_at = datetime.now(timezone.utc)
        booking.cancellation_reason = remarks or "Cancelled by administrator"
        booking.refund_status = "Pending" if old_status in ("Confirmed", "Active") else "None"
        if booking.vehicle and booking.vehicle.availability_status == "Rented":
            booking.vehicle.availability_status = "Available"

    db.add(
        BookingStatusHistory(
            booking_id=booking.id,
            old_status=old_status,
            new_status=new_status,
            changed_by_user_id=admin_user.id,
            remarks=remarks or f"Status updated from {old_status} to {new_status}.",
        )
    )
    db.commit()
    return BookingOut.model_validate(_load_booking(db, booking.id))
