"""Inspections, loyalty tiers, smart reminders, reviews, emergencies, maintenance prediction & weather."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import List
import uuid

from fastapi import HTTPException, UploadFile, status
import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.config.settings import Settings
from app.models.booking import Booking
from app.models.emergency import EmergencyRequest
from app.models.engagement import LoyaltyPoint, Notification, Review
from app.models.inspection import Inspection, InspectionImage
from app.models.user import User, UserProfile
from app.models.vehicle import Vehicle
from app.schemas.advanced import (
    EmergencyCreateRequest,
    EmergencyOut,
    EmergencyUpdateRequest,
    InspectionCreateRequest,
    InspectionImageOut,
    InspectionOut,
    LoyaltySummaryOut,
    LoyaltyTransactionOut,
    MaintenancePredictionOut,
    ReminderDispatchOut,
    ReviewCreateRequest,
    ReviewOut,
    WeatherSuggestionOut,
)
from app.services.email_service import send_email
from app.services.pdf_service import build_inspection_pdf_bytes
from app.services.user_service import get_or_create_profile
from app.utils.sanitize import validate_file_magic_bytes

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _compute_tier_for_points(points: int) -> tuple[str, int, str | None, int]:
    if points >= 2500:
        return "Platinum", 10, None, 0
    if points >= 1000:
        return "Gold", 5, "Platinum", 2500 - points
    return "Silver", 0, "Gold", 1000 - points


# ============================================================================
# 1. Digital Vehicle Inspections
# ============================================================================
def create_inspection(
    db: Session,
    actor: User,
    payload: InspectionCreateRequest,
    settings: Settings,
) -> InspectionOut:
    """Create a pickup or return digital vehicle inspection and save its PDF report."""
    booking = (
        db.execute(
            select(Booking)
            .where(Booking.id == payload.booking_id)
            .options(joinedload(Booking.vehicle))
        )
        .unique()
        .scalar_one_or_none()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found.")
    if actor.role != "admin" and booking.user_id != actor.id:
        raise HTTPException(status_code=403, detail="Unauthorized to inspect this booking.")

    inspection = Inspection(
        booking_id=booking.id,
        vehicle_id=booking.vehicle_id,
        inspector_user_id=actor.id,
        inspection_type=payload.inspection_type,
        odometer_reading=payload.odometer_reading,
        fuel_level_percent=payload.fuel_level_percent,
        exterior_condition=payload.exterior_condition.strip(),
        interior_condition=payload.interior_condition.strip(),
        scratches_damages_notes=payload.scratches_damages_notes,
        checklist_json=payload.checklist_json,
    )
    db.add(inspection)

    if booking.vehicle and payload.odometer_reading > booking.vehicle.odometer_km:
        booking.vehicle.odometer_km = payload.odometer_reading

    db.flush()

    target_dir = Path(settings.INVOICE_DIR) / "inspections"
    target_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = target_dir / f"inspection_{inspection.id}.pdf"
    pdf_path.write_bytes(build_inspection_pdf_bytes(booking, inspection))
    inspection.report_pdf_path = str(pdf_path)

    db.commit()
    db.refresh(inspection)
    return InspectionOut.model_validate(inspection)


def list_booking_inspections(
    db: Session, booking_id: int, actor: User
) -> List[InspectionOut]:
    """List pickup and return inspections for a booking."""
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found.")
    if actor.role != "admin" and booking.user_id != actor.id:
        raise HTTPException(status_code=403, detail="Unauthorized.")

    rows = (
        db.execute(
            select(Inspection)
            .where(Inspection.booking_id == booking_id)
            .options(joinedload(Inspection.images))
            .order_by(Inspection.inspected_at.asc())
        )
        .unique()
        .scalars()
        .all()
    )
    return [InspectionOut.model_validate(r) for r in rows]


async def upload_inspection_image(
    db: Session,
    inspection_id: int,
    actor: User,
    file: UploadFile,
    caption: str | None,
    settings: Settings,
) -> InspectionImageOut:
    """Upload a vehicle condition photograph for an inspection."""
    inspection = db.get(Inspection, inspection_id)
    if inspection is None:
        raise HTTPException(status_code=404, detail="Inspection not found.")
    booking = db.get(Booking, inspection.booking_id)
    if actor.role != "admin" and (booking is None or booking.user_id != actor.id):
        raise HTTPException(status_code=403, detail="Unauthorized.")

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS or file.content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Allowed image formats: JPG, PNG, WEBP.")

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) == 0 or len(content) > max_bytes:
        raise HTTPException(status_code=400, detail="Invalid file size.")
    if not validate_file_magic_bytes(content, ext):
        raise HTTPException(status_code=400, detail="File header does not match declared image format.")

    target_dir = Path(settings.UPLOAD_DIR) / "inspections"
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"insp_{inspection_id}_{uuid.uuid4().hex}{ext}"
    (target_dir / safe_name).write_bytes(content)

    img = InspectionImage(
        inspection_id=inspection_id,
        image_url=f"/uploads/inspections/{safe_name}",
        caption=caption,
    )
    db.add(img)
    db.commit()
    db.refresh(img)
    return InspectionImageOut.model_validate(img)


def get_inspection_pdf_bytes(db: Session, inspection_id: int, actor: User) -> bytes:
    """Return PDF bytes for a digital inspection report."""
    inspection = (
        db.execute(
            select(Inspection)
            .where(Inspection.id == inspection_id)
            .options(joinedload(Inspection.booking).joinedload(Booking.vehicle))
        )
        .unique()
        .scalar_one_or_none()
    )
    if inspection is None:
        raise HTTPException(status_code=404, detail="Inspection not found.")
    if actor.role != "admin" and inspection.booking.user_id != actor.id:
        raise HTTPException(status_code=403, detail="Unauthorized.")
    return build_inspection_pdf_bytes(inspection.booking, inspection)


# ============================================================================
# 2. Loyalty & Referral Rewards
# ============================================================================
def award_loyalty_points_for_completed_booking(db: Session, booking: Booking) -> int:
    """Award 1 point per ₹100 spent on completed booking + referral bonus on first completion."""
    already_awarded = db.execute(
        select(LoyaltyPoint.id).where(
            LoyaltyPoint.booking_id == booking.id,
            LoyaltyPoint.transaction_type == "earned",
        )
    ).scalar_one_or_none()
    if already_awarded is not None:
        return 0

    user = db.get(User, booking.user_id)
    if user is None:
        return 0

    profile = get_or_create_profile(db, user)
    earned = max(10, int(Decimal(booking.total_amount) // Decimal("100")))
    profile.total_loyalty_points += earned

    earned_total = int(
        db.execute(
            select(func.coalesce(func.sum(LoyaltyPoint.points_change), 0)).where(
                LoyaltyPoint.user_id == user.id,
                LoyaltyPoint.points_change > 0,
            )
        ).scalar_one()
    ) + earned
    tier, _disc, _next, _needed = _compute_tier_for_points(max(profile.total_loyalty_points, earned_total))
    profile.loyalty_tier = tier

    db.add(
        LoyaltyPoint(
            user_id=user.id,
            booking_id=booking.id,
            points_change=earned,
            transaction_type="earned",
            description=f"Earned from completed rental {booking.booking_code}",
        )
    )

    # Award referral bonus to referrer on customer's first completed trip
    if user.referred_by_user_id:
        completed_count = int(
            db.execute(
                select(func.count(Booking.id)).where(
                    Booking.user_id == user.id,
                    Booking.status == "Completed",
                    Booking.id != booking.id,
                )
            ).scalar_one()
        )
        if completed_count == 0:
            referrer = db.get(User, user.referred_by_user_id)
            if referrer:
                ref_profile = get_or_create_profile(db, referrer)
                ref_profile.total_loyalty_points += 250
                ref_tier, _, _, _ = _compute_tier_for_points(ref_profile.total_loyalty_points)
                ref_profile.loyalty_tier = ref_tier
                db.add(
                    LoyaltyPoint(
                        user_id=referrer.id,
                        booking_id=booking.id,
                        points_change=250,
                        transaction_type="referral_bonus",
                        description=f"Referral reward for {user.full_name}'s first trip",
                    )
                )

    return earned


def get_loyalty_summary(db: Session, user: User) -> LoyaltySummaryOut:
    """Return customer's loyalty tier, benefits, points balance, and transaction ledger."""
    profile = get_or_create_profile(db, user)
    tier, discount_pct, next_tier, points_needed = _compute_tier_for_points(
        profile.total_loyalty_points
    )
    if profile.loyalty_tier != tier:
        profile.loyalty_tier = tier
        db.commit()

    txns = (
        db.execute(
            select(LoyaltyPoint)
            .where(LoyaltyPoint.user_id == user.id)
            .order_by(LoyaltyPoint.created_at.desc())
            .limit(30)
        )
        .scalars()
        .all()
    )
    return LoyaltySummaryOut(
        loyalty_tier=tier,
        total_loyalty_points=profile.total_loyalty_points,
        tier_discount_percent=discount_pct,
        next_tier=next_tier,
        points_to_next_tier=points_needed,
        referral_code=user.referral_code,
        transactions=[LoyaltyTransactionOut.model_validate(t) for t in txns],
    )


# ============================================================================
# 3. Verified Customer Reviews
# ============================================================================
def create_review(db: Session, user: User, payload: ReviewCreateRequest) -> ReviewOut:
    """Allow customers to review a vehicle after completing a rental."""
    booking = db.get(Booking, payload.booking_id)
    if booking is None or booking.user_id != user.id:
        raise HTTPException(status_code=404, detail="Booking not found.")
    if booking.status != "Completed":
        raise HTTPException(
            status_code=400, detail="Reviews can only be submitted after rental completion."
        )

    existing = db.execute(
        select(Review).where(Review.booking_id == booking.id)
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=409, detail="You have already reviewed this booking.")

    review = Review(
        user_id=user.id,
        vehicle_id=booking.vehicle_id,
        booking_id=booking.id,
        rating=payload.rating,
        title=payload.title.strip() if payload.title else None,
        comment=payload.comment.strip() if payload.comment else None,
        is_verified_rental=True,
    )
    db.add(review)
    db.flush()

    avg_rating, total_reviews = db.execute(
        select(func.avg(Review.rating), func.count(Review.id)).where(
            Review.vehicle_id == booking.vehicle_id
        )
    ).one()
    vehicle = db.get(Vehicle, booking.vehicle_id)
    if vehicle:
        vehicle.average_rating = Decimal(str(round(float(avg_rating or 0), 2)))
        vehicle.total_reviews = int(total_reviews or 0)

    db.commit()
    db.refresh(review)
    return ReviewOut.model_validate(review)


# ============================================================================
# 4. Emergency Roadside Assistance
# ============================================================================
def create_emergency_request(
    db: Session, user: User, payload: EmergencyCreateRequest
) -> EmergencyOut:
    """Submit an emergency roadside assistance request during an active rental."""
    booking = db.get(Booking, payload.booking_id)
    if booking is None or booking.user_id != user.id:
        raise HTTPException(status_code=404, detail="Booking not found.")
    if booking.status != "Active":
        raise HTTPException(
            status_code=400,
            detail="Roadside emergency requests are available during Active rentals.",
        )

    req = EmergencyRequest(
        booking_id=booking.id,
        user_id=user.id,
        vehicle_id=booking.vehicle_id,
        issue_type=payload.issue_type,
        description=payload.description.strip(),
        location_text=payload.location_text.strip(),
        latitude=Decimal(str(payload.latitude)) if payload.latitude is not None else None,
        longitude=Decimal(str(payload.longitude)) if payload.longitude is not None else None,
        status="Open",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return EmergencyOut.model_validate(req)


def list_my_emergencies(db: Session, user_id: int) -> List[EmergencyOut]:
    rows = (
        db.execute(
            select(EmergencyRequest)
            .where(EmergencyRequest.user_id == user_id)
            .order_by(EmergencyRequest.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [EmergencyOut.model_validate(r) for r in rows]


def list_all_emergencies(db: Session) -> List[EmergencyOut]:
    rows = (
        db.execute(select(EmergencyRequest).order_by(EmergencyRequest.created_at.desc()))
        .scalars()
        .all()
    )
    return [EmergencyOut.model_validate(r) for r in rows]


def update_emergency_request(
    db: Session, request_id: int, payload: EmergencyUpdateRequest
) -> EmergencyOut:
    req = db.get(EmergencyRequest, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Emergency request not found.")
    req.status = payload.status
    if payload.assigned_responder is not None:
        req.assigned_responder = payload.assigned_responder.strip()
    if payload.status == "Resolved":
        req.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(req)
    return EmergencyOut.model_validate(req)


# ============================================================================
# 5. Maintenance Prediction
# ============================================================================
def predict_maintenance_needs(db: Session) -> List[MaintenancePredictionOut]:
    """Identify vehicles approaching or past their scheduled service mileage."""
    vehicles = db.execute(select(Vehicle).order_by(Vehicle.id.asc())).scalars().all()
    predictions: List[MaintenancePredictionOut] = []

    for v in vehicles:
        remaining = v.next_service_due_km - v.odometer_km
        if remaining <= 0:
            urgency = "Overdue"
            action = f"Immediate servicing required ({abs(remaining)} km overdue)."
        elif remaining <= 1500:
            urgency = "Due Soon"
            action = f"Schedule preventive inspection within {remaining} km."
        else:
            urgency = "Healthy"
            action = f"Next service scheduled in {remaining} km."

        predictions.append(
            MaintenancePredictionOut(
                vehicle_id=v.id,
                vehicle_name=f"{v.brand} {v.model}",
                registration_number=v.registration_number,
                odometer_km=v.odometer_km,
                next_service_due_km=v.next_service_due_km,
                km_remaining=remaining,
                urgency=urgency,
                recommended_action=action,
            )
        )

    urgency_rank = {"Overdue": 0, "Due Soon": 1, "Healthy": 2}
    predictions.sort(key=lambda p: (urgency_rank[p.urgency], p.km_remaining))
    return predictions


# ============================================================================
# 6. Smart Return, Pickup, Payment & Licence Expiry Reminders
# ============================================================================
def _create_reminder_if_absent(
    db: Session,
    user: User,
    title: str,
    message: str,
    notification_type: str,
    settings: Settings,
) -> bool:
    existing = db.execute(
        select(Notification.id).where(
            Notification.user_id == user.id,
            Notification.notification_type == notification_type,
            Notification.title == title,
        )
    ).scalar_one_or_none()
    if existing is not None:
        return False

    email_res = send_email(
        to_email=user.email,
        subject=f"DriveEase Reminder: {title}",
        html_body=f"<p>Hi {user.full_name},</p><p>{message}</p>",
        text_body=f"Hi {user.full_name},\n\n{message}\n",
        settings=settings,
    )
    db.add(
        Notification(
            user_id=user.id,
            title=title,
            message=message,
            notification_type=notification_type,
            is_read=False,
            email_sent=bool(email_res.get("sent")),
            sent_at=datetime.now(timezone.utc),
        )
    )
    return True


def dispatch_smart_reminders(db: Session, settings: Settings) -> ReminderDispatchOut:
    """Scan upcoming pickups, imminent returns, pending payments, and expiring licences."""
    now = datetime.now(timezone.utc)
    today = date.today()

    pickup_count = 0
    return_count = 0
    payment_count = 0
    licence_count = 0

    bookings = (
        db.execute(
            select(Booking)
            .where(Booking.status.in_(["Pending", "Confirmed", "Active"]))
            .options(joinedload(Booking.user), joinedload(Booking.vehicle))
        )
        .unique()
        .scalars()
        .all()
    )

    for b in bookings:
        if not b.user:
            continue
        p_dt = _ensure_utc(b.pickup_datetime)
        r_dt = _ensure_utc(b.return_datetime)
        car_name = f"{b.vehicle.brand} {b.vehicle.model}" if b.vehicle else "your vehicle"

        if b.status == "Confirmed" and now <= p_dt <= now + timedelta(hours=24):
            if _create_reminder_if_absent(
                db,
                b.user,
                f"Pickup Reminder: {b.booking_code}",
                f"Your pickup for {car_name} is scheduled at {p_dt.strftime('%Y-%m-%d %H:%M UTC')}.",
                "pickup_reminder",
                settings,
            ):
                pickup_count += 1

        if b.status == "Active" and now <= r_dt <= now + timedelta(hours=12):
            if _create_reminder_if_absent(
                db,
                b.user,
                f"Return Deadline: {b.booking_code}",
                f"Please return {car_name} by {r_dt.strftime('%Y-%m-%d %H:%M UTC')} to avoid overtime fees.",
                "return_reminder",
                settings,
            ):
                return_count += 1

        if b.status == "Pending" and now <= p_dt <= now + timedelta(hours=48):
            if _create_reminder_if_absent(
                db,
                b.user,
                f"Payment Due: {b.booking_code}",
                f"Complete payment of ₹{b.total_amount} to confirm reservation {b.booking_code}.",
                "payment_due",
                settings,
            ):
                payment_count += 1

    profiles = (
        db.execute(
            select(UserProfile)
            .where(UserProfile.driving_licence_expiry.is_not(None))
            .options(joinedload(UserProfile.user))
        )
        .scalars()
        .all()
    )
    for prof in profiles:
        if not prof.user or not prof.driving_licence_expiry:
            continue
        if prof.driving_licence_expiry <= today + timedelta(days=30):
            if _create_reminder_if_absent(
                db,
                prof.user,
                f"Driving Licence Expiry: {prof.driving_licence_expiry.isoformat()}",
                f"Your driving licence ({prof.driving_licence_number}) expires on {prof.driving_licence_expiry}. Please renew and update your profile.",
                "licence_expiry",
                settings,
            ):
                licence_count += 1

    db.commit()
    return ReminderDispatchOut(
        pickup_reminders=pickup_count,
        return_reminders=return_count,
        payment_reminders=payment_count,
        licence_expiry_reminders=licence_count,
        total_created=pickup_count + return_count + payment_count + licence_count,
    )


# ============================================================================
# 7. Weather-Aware Trip Suggestions
# ============================================================================
def get_weather_suggestions(city: str, settings: Settings) -> WeatherSuggestionOut:
    """Provide weather-aware travel advice when OpenWeather API is configured."""
    clean_city = city.strip() or "Bengaluru"
    if not settings.OPENWEATHER_API_KEY:
        return WeatherSuggestionOut(
            city=clean_city,
            configured=False,
            advisory=(
                "Live weather API (OPENWEATHER_API_KEY) is not configured. "
                "General tip: check tyre tread, headlights, and wiper fluid before highway trips."
            ),
            recommended_categories=["SUV", "Sedan", "Hatchback"],
        )

    try:
        res = httpx.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={
                "q": clean_city,
                "appid": settings.OPENWEATHER_API_KEY,
                "units": "metric",
            },
            timeout=8.0,
        )
        if res.status_code != 200:
            raise HTTPException(status_code=502, detail="Weather provider returned an error.")
        payload = res.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Unable to reach weather service.") from exc

    condition = str(payload.get("weather", [{}])[0].get("main", "Clear"))
    temp_c = float(payload.get("main", {}).get("temp", 25.0))
    humidity = int(payload.get("main", {}).get("humidity", 50))

    cond_lower = condition.lower()
    if any(k in cond_lower for k in ("rain", "drizzle", "thunderstorm")):
        advisory = (
            f"Wet/rainy conditions ({temp_c}°C) in {clean_city}. "
            "Recommend higher ground-clearance SUVs, reduced highway speeds, and extra braking distance."
        )
        cats = ["SUV", "Electric"]
    elif temp_c >= 35.0:
        advisory = (
            f"High heat ({temp_c}°C) in {clean_city}. "
            "Prefer vehicles with dual-zone AC or ventilated seats and verify cabin cooling."
        )
        cats = ["Sedan", "Luxury", "Electric"]
    elif "fog" in cond_lower or "mist" in cond_lower:
        advisory = (
            f"Low visibility ({condition}, {temp_c}°C) in {clean_city}. "
            "Use fog lamps and select vehicles with ADAS or 360-degree camera support."
        )
        cats = ["SUV", "Luxury"]
    else:
        advisory = (
            f"Pleasant driving weather ({condition}, {temp_c}°C) in {clean_city}. "
            "Ideal conditions for sedans, convertibles, hybrids, and scenic highway tours."
        )
        cats = ["Sedan", "Hatchback", "Hybrid", "Electric"]

    return WeatherSuggestionOut(
        city=clean_city,
        configured=True,
        condition=condition,
        temperature_c=temp_c,
        humidity_percent=humidity,
        advisory=advisory,
        recommended_categories=cats,
    )
