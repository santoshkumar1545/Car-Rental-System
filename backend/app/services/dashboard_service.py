"""Customer Dashboard aggregation, baseline preference recommendations, and notifications."""
from typing import List

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.booking import Booking
from app.models.engagement import Favourite, Notification
from app.models.payment import Invoice, Payment
from app.models.user import User, UserProfile
from app.models.vehicle import Vehicle
from app.schemas.auth import UserSummary
from app.schemas.booking import BookingOut
from app.schemas.dashboard import (
    CustomerDashboardOut,
    NotificationOut,
    RecommendedVehicleOut,
)
from app.schemas.payment import InvoiceOut, PaymentOut
from app.schemas.user import UserProfileOut
from app.schemas.vehicle import VehicleListItemOut
from app.services.user_service import get_or_create_profile


def _build_personalized_recommendations(
    db: Session,
    profile: UserProfile,
    past_bookings: List[Booking],
    limit: int = 4,
) -> List[RecommendedVehicleOut]:
    """Score available vehicles against customer profile preferences and past bookings."""
    candidates = (
        db.execute(
            select(Vehicle)
            .where(Vehicle.availability_status == "Available")
            .options(
                joinedload(Vehicle.category),
                joinedload(Vehicle.location),
                joinedload(Vehicle.images),
            )
        )
        .unique()
        .scalars()
        .all()
    )

    past_category_ids = {
        b.vehicle.category_id for b in past_bookings if b.vehicle is not None
    }

    scored: List[RecommendedVehicleOut] = []
    for car in candidates:
        score = 0
        reasons: List[str] = []

        if (
            profile.preferred_vehicle_category
            and car.category
            and car.category.name.lower() == profile.preferred_vehicle_category.lower()
        ):
            score += 35
            reasons.append(f"Matches preferred {car.category.name} category")

        if (
            profile.preferred_fuel_type
            and car.fuel_type.lower() == profile.preferred_fuel_type.lower()
        ):
            score += 20
            reasons.append(f"Matches preferred {car.fuel_type} fuel")

        if (
            profile.preferred_transmission
            and car.transmission.lower() == profile.preferred_transmission.lower()
        ):
            score += 15
            reasons.append(f"{car.transmission} transmission")

        if (
            profile.preferred_rental_budget is not None
            and car.daily_rate <= profile.preferred_rental_budget
        ):
            score += 20
            reasons.append(f"Within your ₹{int(profile.preferred_rental_budget):,}/day budget")

        if car.category_id in past_category_ids:
            score += 10
            reasons.append("Similar to your past rentals")

        if float(car.average_rating or 0) >= 4.5:
            score += 10
            reasons.append(f"Highly rated ({car.average_rating}★)")

        if not reasons:
            reasons.append("Popular available choice in fleet")

        scored.append(
            RecommendedVehicleOut(
                vehicle=VehicleListItemOut.model_validate(car),
                match_score=score,
                match_reasons=reasons,
            )
        )

    scored.sort(
        key=lambda item: (item.match_score, float(item.vehicle.average_rating or 0)),
        reverse=True,
    )
    return scored[:limit]


def get_customer_dashboard(db: Session, user: User) -> CustomerDashboardOut:
    """Aggregate bookings, favourites, payments, notifications, available cars, and picks."""
    profile = get_or_create_profile(db, user)

    bookings = (
        db.execute(
            select(Booking)
            .where(Booking.user_id == user.id)
            .options(
                joinedload(Booking.vehicle),
                joinedload(Booking.pickup_location),
                joinedload(Booking.return_location),
                joinedload(Booking.status_history),
            )
            .order_by(Booking.pickup_datetime.desc())
        )
        .unique()
        .scalars()
        .all()
    )

    current_bookings = [BookingOut.model_validate(b) for b in bookings if b.status == "Active"]
    upcoming_reservations = [
        BookingOut.model_validate(b) for b in bookings if b.status in ("Pending", "Confirmed")
    ]
    previous_rentals = [
        BookingOut.model_validate(b) for b in bookings if b.status in ("Completed", "Cancelled")
    ]

    fav_vehicles = (
        db.execute(
            select(Vehicle)
            .join(Favourite, Favourite.vehicle_id == Vehicle.id)
            .where(Favourite.user_id == user.id)
            .options(
                joinedload(Vehicle.category),
                joinedload(Vehicle.location),
                joinedload(Vehicle.images),
            )
            .order_by(Favourite.created_at.desc())
        )
        .unique()
        .scalars()
        .all()
    )

    available_cars = (
        db.execute(
            select(Vehicle)
            .where(Vehicle.availability_status == "Available")
            .options(
                joinedload(Vehicle.category),
                joinedload(Vehicle.location),
                joinedload(Vehicle.images),
            )
            .order_by(Vehicle.id.desc())
            .limit(6)
        )
        .unique()
        .scalars()
        .all()
    )

    payments = (
        db.execute(
            select(Payment)
            .where(Payment.user_id == user.id)
            .order_by(Payment.created_at.desc())
            .limit(20)
        )
        .scalars()
        .all()
    )

    invoices = (
        db.execute(
            select(Invoice)
            .join(Booking, Booking.id == Invoice.booking_id)
            .where(Booking.user_id == user.id)
            .order_by(Invoice.issued_at.desc())
            .limit(20)
        )
        .scalars()
        .all()
    )

    notifications = (
        db.execute(
            select(Notification)
            .where(Notification.user_id == user.id)
            .order_by(Notification.created_at.desc())
            .limit(20)
        )
        .scalars()
        .all()
    )
    unread_count = sum(1 for n in notifications if not n.is_read)

    recommendations = _build_personalized_recommendations(db, profile, bookings, limit=4)

    return CustomerDashboardOut(
        user=UserSummary.model_validate(user),
        profile=UserProfileOut.model_validate(profile),
        available_cars=[VehicleListItemOut.model_validate(v) for v in available_cars],
        current_bookings=current_bookings,
        upcoming_reservations=upcoming_reservations,
        previous_rentals=previous_rentals,
        favourite_vehicles=[VehicleListItemOut.model_validate(v) for v in fav_vehicles],
        payment_history=[PaymentOut.model_validate(p) for p in payments],
        invoices=[InvoiceOut.model_validate(i) for i in invoices],
        notifications=[NotificationOut.model_validate(n) for n in notifications],
        unread_notifications_count=unread_count,
        recommended_vehicles=recommendations,
    )


def mark_notification_read(
    db: Session, user_id: int, notification_id: int
) -> NotificationOut:
    """Mark a single notification as read for its owner."""
    notif = db.get(Notification, notification_id)
    if notif is None or notif.user_id != user_id:
        raise HTTPException(status_code=404, detail="Notification not found.")
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return NotificationOut.model_validate(notif)


def mark_all_notifications_read(db: Session, user_id: int) -> int:
    """Mark all notifications as read for a customer; returns count updated."""
    rows = (
        db.execute(
            select(Notification).where(
                Notification.user_id == user_id, Notification.is_read.is_(False)
            )
        )
        .scalars()
        .all()
    )
    for n in rows:
        n.is_read = True
    db.commit()
    return len(rows)
