"""Admin customer management, maintenance scheduling, financial tracking, and analytics service."""
from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import List, Optional

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.booking import Booking
from app.models.maintenance import MaintenanceRecord
from app.models.payment import Payment
from app.models.user import User, UserProfile
from app.models.vehicle import Vehicle
from app.schemas.admin import (
    AdminAnalyticsOut,
    AdminCustomerOut,
    AdminFinanceOut,
    MaintenanceCreateRequest,
    MaintenanceRecordOut,
    MaintenanceUpdateRequest,
    MonthlyRevenuePoint,
    MostRentedVehicleItem,
)
from app.schemas.booking import BookingOut
from app.schemas.payment import PaymentOut
from app.services.user_service import get_or_create_profile


def list_customers(db: Session, search: Optional[str] = None) -> List[AdminCustomerOut]:
    """Return registered customer accounts with profile & booking counts."""
    stmt = (
        select(User)
        .where(User.role == "customer")
        .options(joinedload(User.profile))
        .order_by(User.created_at.desc())
    )
    if search and search.strip():
        term = f"%{search.strip()}%"
        stmt = stmt.where(User.full_name.ilike(term) | User.email.ilike(term))

    users = db.execute(stmt).unique().scalars().all()
    booking_counts = dict(
        db.execute(select(Booking.user_id, func.count(Booking.id)).group_by(Booking.user_id)).all()
    )

    result: List[AdminCustomerOut] = []
    for u in users:
        p = u.profile
        result.append(
            AdminCustomerOut(
                id=u.id,
                full_name=u.full_name,
                email=u.email,
                phone_number=u.phone_number,
                is_active=u.is_active,
                is_email_verified=u.is_email_verified,
                is_profile_completed=u.is_profile_completed,
                driving_licence_number=p.driving_licence_number if p else None,
                driving_licence_expiry=p.driving_licence_expiry if p else None,
                driving_licence_doc_url=p.driving_licence_doc_url if p else None,
                is_licence_verified=p.is_licence_verified if p else False,
                loyalty_tier=p.loyalty_tier if p else "Silver",
                total_loyalty_points=p.total_loyalty_points if p else 0,
                total_bookings=int(booking_counts.get(u.id, 0)),
                created_at=u.created_at,
            )
        )
    return result


def get_customer_booking_history(db: Session, user_id: int) -> List[BookingOut]:
    """Return all bookings for a given customer."""
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Customer not found.")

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


def set_customer_licence_verification(
    db: Session, user_id: int, is_verified: bool
) -> AdminCustomerOut:
    """Verify or revoke verification on a customer's driving licence."""
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Customer not found.")
    profile = get_or_create_profile(db, user)
    if is_verified and not profile.driving_licence_number:
        raise HTTPException(
            status_code=400, detail="Customer has not submitted a driving licence number yet."
        )
    profile.is_licence_verified = is_verified
    db.commit()
    return [c for c in list_customers(db) if c.id == user_id][0]


def set_customer_active_status(db: Session, user_id: int, is_active: bool) -> AdminCustomerOut:
    """Activate or deactivate a customer account."""
    user = db.get(User, user_id)
    if user is None or user.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found.")
    user.is_active = is_active
    db.commit()
    return [c for c in list_customers(db) if c.id == user_id][0]


def list_maintenance_records(db: Session) -> List[MaintenanceRecordOut]:
    """List scheduled, active, and completed maintenance records."""
    rows = (
        db.execute(
            select(MaintenanceRecord)
            .options(joinedload(MaintenanceRecord.vehicle))
            .order_by(MaintenanceRecord.service_date.desc(), MaintenanceRecord.id.desc())
        )
        .scalars()
        .all()
    )
    out: List[MaintenanceRecordOut] = []
    for r in rows:
        label = (
            f"{r.vehicle.brand} {r.vehicle.model} ({r.vehicle.registration_number})"
            if r.vehicle
            else f"Vehicle #{r.vehicle_id}"
        )
        out.append(
            MaintenanceRecordOut(
                id=r.id,
                vehicle_id=r.vehicle_id,
                vehicle_label=label,
                service_type=r.service_type,
                description=r.description,
                odometer_at_service=r.odometer_at_service,
                next_service_km=r.next_service_km,
                service_cost=r.service_cost,
                service_date=r.service_date,
                completion_date=r.completion_date,
                status=r.status,
                performed_by=r.performed_by,
                created_at=r.created_at,
            )
        )
    return out


def create_maintenance_record(
    db: Session, payload: MaintenanceCreateRequest
) -> MaintenanceRecordOut:
    """Schedule or start vehicle maintenance and sync vehicle status."""
    vehicle = db.get(Vehicle, payload.vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found.")

    record = MaintenanceRecord(**payload.model_dump())
    db.add(record)

    if payload.status == "In Progress":
        vehicle.availability_status = "Maintenance"
    elif payload.status == "Completed":
        if payload.next_service_km:
            vehicle.next_service_due_km = payload.next_service_km
        if vehicle.availability_status == "Maintenance":
            vehicle.availability_status = "Available"

    db.commit()
    db.refresh(record)
    return [m for m in list_maintenance_records(db) if m.id == record.id][0]


def update_maintenance_record(
    db: Session, record_id: int, payload: MaintenanceUpdateRequest
) -> MaintenanceRecordOut:
    """Update or complete maintenance and restore vehicle availability."""
    record = db.get(MaintenanceRecord, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Maintenance record not found.")

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(record, k, v)

    vehicle = db.get(Vehicle, record.vehicle_id)
    if vehicle is not None:
        if record.status == "In Progress":
            vehicle.availability_status = "Maintenance"
        elif record.status == "Completed":
            if record.completion_date is None:
                record.completion_date = date.today()
            if record.next_service_km:
                vehicle.next_service_due_km = record.next_service_km
            if vehicle.availability_status == "Maintenance":
                vehicle.availability_status = "Available"

    db.commit()
    return [m for m in list_maintenance_records(db) if m.id == record.id][0]


def get_financial_overview(db: Session) -> AdminFinanceOut:
    """Summarize revenue, refunds, outstanding pending bookings, and payments."""
    payments = db.execute(select(Payment).order_by(Payment.created_at.desc())).scalars().all()

    gross_revenue = Decimal("0.00")
    total_refunds = Decimal("0.00")
    for p in payments:
        if p.status in ("Success", "Refunded", "Partially Refunded"):
            gross_revenue += Decimal(p.amount)
        total_refunds += Decimal(p.refund_amount or 0)

    outstanding_bookings = (
        db.execute(
            select(Booking)
            .where(Booking.status == "Pending")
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
    outstanding_amount = sum(
        (Decimal(b.total_amount) for b in outstanding_bookings), Decimal("0.00")
    )

    return AdminFinanceOut(
        total_gross_revenue=gross_revenue,
        total_refunds=total_refunds,
        net_revenue=max(Decimal("0.00"), gross_revenue - total_refunds),
        outstanding_amount=outstanding_amount,
        outstanding_bookings=[BookingOut.model_validate(b) for b in outstanding_bookings],
        recent_payments=[PaymentOut.model_validate(p) for p in payments[:30]],
    )


def get_admin_analytics(db: Session) -> AdminAnalyticsOut:
    """Compute fleet utilization, revenue series, top vehicles, and operational counts."""
    total_users = int(
        db.execute(select(func.count(User.id)).where(User.role == "customer")).scalar_one()
    )
    vehicles = db.execute(select(Vehicle)).scalars().all()
    total_vehicles = len(vehicles)
    available_vehicles = sum(1 for v in vehicles if v.availability_status == "Available")
    rented_vehicles = sum(1 for v in vehicles if v.availability_status == "Rented")
    maintenance_vehicles = sum(1 for v in vehicles if v.availability_status == "Maintenance")

    bookings = db.execute(select(Booking)).scalars().all()
    active_rentals = sum(1 for b in bookings if b.status == "Active")
    completed_rentals = sum(1 for b in bookings if b.status == "Completed")
    pending_bookings = sum(1 for b in bookings if b.status == "Pending")

    payments = db.execute(select(Payment)).scalars().all()
    total_revenue = Decimal("0.00")
    total_refunds = Decimal("0.00")
    for p in payments:
        if p.status in ("Success", "Refunded", "Partially Refunded"):
            total_revenue += Decimal(p.amount)
        total_refunds += Decimal(p.refund_amount or 0)

    # Monthly revenue grouped by YYYY-MM from Confirmed/Active/Completed bookings
    monthly_map = defaultdict(lambda: {"revenue": Decimal("0.00"), "count": 0})
    vehicle_stats = defaultdict(lambda: {"count": 0, "revenue": Decimal("0.00")})

    for b in bookings:
        if b.status in ("Confirmed", "Active", "Completed"):
            dt = b.pickup_datetime
            month_key = dt.strftime("%Y-%m")
            monthly_map[month_key]["revenue"] += Decimal(b.total_amount)
            monthly_map[month_key]["count"] += 1
            vehicle_stats[b.vehicle_id]["count"] += 1
            vehicle_stats[b.vehicle_id]["revenue"] += Decimal(b.total_amount)

    monthly_revenue = [
        MonthlyRevenuePoint(
            month=m,
            revenue=vals["revenue"],
            bookings_count=vals["count"],
        )
        for m, vals in sorted(monthly_map.items())
    ]

    vehicle_by_id = {v.id: v for v in vehicles}
    most_rented: List[MostRentedVehicleItem] = []
    for vid, stats in sorted(
        vehicle_stats.items(),
        key=lambda kv: (kv[1]["count"], kv[1]["revenue"]),
        reverse=True,
    )[:5]:
        v = vehicle_by_id.get(vid)
        if v:
            most_rented.append(
                MostRentedVehicleItem(
                    vehicle_id=vid,
                    vehicle_name=f"{v.brand} {v.model}",
                    registration_number=v.registration_number,
                    bookings_count=stats["count"],
                    revenue=stats["revenue"],
                )
            )

    # Fleet utilization % based on active/confirmed rented vehicles or rented count vs total
    active_vehicle_ids = {
        b.vehicle_id for b in bookings if b.status in ("Active", "Confirmed")
    } | {v.id for v in vehicles if v.availability_status == "Rented"}
    utilization_pct = (
        round((len(active_vehicle_ids) / total_vehicles) * 100.0, 1)
        if total_vehicles > 0
        else 0.0
    )

    return AdminAnalyticsOut(
        total_registered_users=total_users,
        total_vehicles=total_vehicles,
        available_vehicles=available_vehicles,
        rented_vehicles=rented_vehicles,
        maintenance_vehicles=maintenance_vehicles,
        active_rentals=active_rentals,
        completed_rentals=completed_rentals,
        pending_bookings=pending_bookings,
        total_revenue=total_revenue,
        total_refunds=total_refunds,
        net_revenue=max(Decimal("0.00"), total_revenue - total_refunds),
        vehicle_utilization_percent=utilization_pct,
        most_rented_vehicles=most_rented,
        monthly_revenue=monthly_revenue,
    )
