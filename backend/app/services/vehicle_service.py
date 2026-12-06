"""Vehicle management, discovery, filtering, comparison, uploads, and favourites service."""
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional
import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session, joinedload

from app.config.settings import Settings
from app.models.booking import Booking
from app.models.engagement import Favourite, Review
from app.models.location import RentalLocation
from app.models.user import User
from app.models.vehicle import Vehicle, VehicleCategory, VehicleImage
from app.schemas.vehicle import (
    RentalLocationOut,
    VehicleCategoryOut,
    VehicleComparisonOut,
    VehicleCreateRequest,
    VehicleDetailOut,
    VehicleFilterMetaOut,
    VehicleImageOut,
    VehicleImageUrlRequest,
    VehicleListItemOut,
    VehicleListPageOut,
    VehicleReviewOut,
    VehicleUpdateRequest,
)
from app.services.booking_guard import BLOCKING_BOOKING_STATUSES
from app.utils.sanitize import validate_file_magic_bytes

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
VALID_COMPARE_PRIORITIES = {
    "lowest_price",
    "best_mileage",
    "highest_rating",
    "most_spacious",
    "balanced",
}


def list_categories(db: Session) -> List[VehicleCategoryOut]:
    """Return all vehicle categories ordered by id."""
    rows = db.execute(select(VehicleCategory).order_by(VehicleCategory.id.asc())).scalars().all()
    return [VehicleCategoryOut.model_validate(r) for r in rows]


def list_locations(db: Session, active_only: bool = True) -> List[RentalLocationOut]:
    """Return rental locations."""
    stmt = select(RentalLocation).order_by(RentalLocation.city.asc(), RentalLocation.name.asc())
    if active_only:
        stmt = stmt.where(RentalLocation.is_active.is_(True))
    rows = db.execute(stmt).scalars().all()
    return [RentalLocationOut.model_validate(r) for r in rows]


def get_filter_metadata(db: Session) -> VehicleFilterMetaOut:
    """Return distinct brands, seat counts, and daily rate range for UI filters."""
    brands = [
        b
        for b in db.execute(select(Vehicle.brand).distinct().order_by(Vehicle.brand.asc())).scalars()
        if b
    ]
    seats = [
        s
        for s in db.execute(
            select(Vehicle.seating_capacity).distinct().order_by(Vehicle.seating_capacity.asc())
        ).scalars()
        if s
    ]
    min_rate, max_rate = db.execute(
        select(func.min(Vehicle.daily_rate), func.max(Vehicle.daily_rate))
    ).one()

    return VehicleFilterMetaOut(
        brands=brands,
        seat_options=seats,
        min_daily_rate=min_rate or Decimal("0.00"),
        max_daily_rate=max_rate or Decimal("10000.00"),
        fuel_types=["Petrol", "Diesel", "Electric", "Hybrid"],
        transmissions=["Automatic", "Manual"],
    )


def list_vehicles(
    db: Session,
    search: Optional[str] = None,
    category_slug: Optional[str] = None,
    location_id: Optional[int] = None,
    availability_status: Optional[str] = None,
    fuel_type: Optional[str] = None,
    transmission: Optional[str] = None,
    brand: Optional[str] = None,
    min_price: Optional[Decimal] = None,
    max_price: Optional[Decimal] = None,
    min_seats: Optional[int] = None,
    min_rating: Optional[Decimal] = None,
    pickup_datetime: Optional[datetime] = None,
    return_datetime: Optional[datetime] = None,
    sort_by: str = "newest",
    page: int = 1,
    page_size: int = 12,
) -> VehicleListPageOut:
    """List vehicles with multi-criteria filtering, date availability check, and sorting."""
    conditions = []

    if search and search.strip():
        term = f"%{search.strip()}%"
        conditions.append(Vehicle.brand.ilike(term) | Vehicle.model.ilike(term))

    if category_slug and category_slug.strip():
        slugs = [s.strip().lower() for s in category_slug.split(",") if s.strip()]
        cat_ids = (
            db.execute(select(VehicleCategory.id).where(VehicleCategory.slug.in_(slugs)))
            .scalars()
            .all()
        )
        if not cat_ids:
            return VehicleListPageOut(items=[], total=0, page=page, page_size=page_size)
        conditions.append(Vehicle.category_id.in_(cat_ids))

    if location_id is not None:
        conditions.append(Vehicle.location_id == location_id)

    if availability_status and availability_status.strip():
        conditions.append(Vehicle.availability_status == availability_status.strip())

    if fuel_type and fuel_type.strip():
        fuels = [f.strip() for f in fuel_type.split(",") if f.strip()]
        conditions.append(Vehicle.fuel_type.in_(fuels))

    if transmission and transmission.strip():
        conditions.append(Vehicle.transmission == transmission.strip())

    if brand and brand.strip():
        conditions.append(Vehicle.brand.ilike(brand.strip()))

    if min_price is not None:
        conditions.append(Vehicle.daily_rate >= min_price)

    if max_price is not None:
        conditions.append(Vehicle.daily_rate <= max_price)

    if min_seats is not None:
        conditions.append(Vehicle.seating_capacity >= min_seats)

    if min_rating is not None:
        conditions.append(Vehicle.average_rating >= min_rating)

    if pickup_datetime is not None and return_datetime is not None:
        if return_datetime <= pickup_datetime:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="return_datetime must be after pickup_datetime.",
            )
        conflicting_vehicle_ids = select(Booking.vehicle_id).where(
            Booking.status.in_(BLOCKING_BOOKING_STATUSES),
            Booking.pickup_datetime < return_datetime,
            Booking.return_datetime > pickup_datetime,
        )
        conditions.append(~Vehicle.id.in_(conflicting_vehicle_ids))

    stmt = select(Vehicle).options(
        joinedload(Vehicle.category),
        joinedload(Vehicle.location),
        joinedload(Vehicle.images),
    )
    count_stmt = select(func.count(Vehicle.id))

    if conditions:
        where_clause = and_(*conditions)
        stmt = stmt.where(where_clause)
        count_stmt = count_stmt.where(where_clause)

    order_map = {
        "price_asc": (Vehicle.daily_rate.asc(), Vehicle.id.desc()),
        "price_desc": (Vehicle.daily_rate.desc(), Vehicle.id.desc()),
        "popular": (Vehicle.total_bookings_count.desc(), Vehicle.average_rating.desc()),
        "rating_desc": (Vehicle.average_rating.desc(), Vehicle.total_reviews.desc()),
        "newest": (Vehicle.manufacturing_year.desc(), Vehicle.created_at.desc()),
    }
    order_clauses = order_map.get(sort_by, order_map["newest"])

    total = int(db.execute(count_stmt).scalar_one())
    offset = (page - 1) * page_size
    rows = (
        db.execute(stmt.order_by(*order_clauses).offset(offset).limit(page_size))
        .unique()
        .scalars()
        .all()
    )

    return VehicleListPageOut(
        items=[VehicleListItemOut.model_validate(v) for v in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


def compare_vehicles(
    db: Session, vehicle_ids: List[int], priority: str = "balanced"
) -> VehicleComparisonOut:
    """Compare 2 to 3 vehicles and highlight winners based on user priority."""
    unique_ids: List[int] = []
    for vid in vehicle_ids:
        if vid not in unique_ids:
            unique_ids.append(vid)

    if len(unique_ids) < 2 or len(unique_ids) > 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Select between 2 and 3 distinct vehicles to compare.",
        )

    if priority not in VALID_COMPARE_PRIORITIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Priority must be one of: {', '.join(sorted(VALID_COMPARE_PRIORITIES))}.",
        )

    vehicles = (
        db.execute(
            select(Vehicle)
            .where(Vehicle.id.in_(unique_ids))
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
    by_id = {v.id: v for v in vehicles}
    if len(by_id) != len(unique_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or more selected vehicles could not be found.",
        )

    ordered = [by_id[vid] for vid in unique_ids]

    cheapest = min(ordered, key=lambda v: (float(v.daily_rate), -float(v.average_rating)))
    best_mileage = max(ordered, key=lambda v: (float(v.mileage_kmpl), -float(v.daily_rate)))
    highest_rated = max(ordered, key=lambda v: (float(v.average_rating), v.total_reviews))
    most_spacious = max(
        ordered, key=lambda v: (v.seating_capacity, v.boot_space_liters or 0)
    )

    metric_winners: Dict[str, int] = {
        "lowest_price": cheapest.id,
        "best_mileage": best_mileage.id,
        "highest_rating": highest_rated.id,
        "most_spacious": most_spacious.id,
    }

    if priority == "lowest_price":
        recommended = cheapest
        reason = f"Lowest daily rental rate at ₹{int(cheapest.daily_rate):,}/day."
    elif priority == "best_mileage":
        recommended = best_mileage
        reason = f"Best fuel/energy efficiency at {best_mileage.mileage_kmpl}."
    elif priority == "highest_rating":
        recommended = highest_rated
        reason = f"Top customer rating ({highest_rated.average_rating}/5 across {highest_rated.total_reviews} reviews)."
    elif priority == "most_spacious":
        recommended = most_spacious
        reason = (
            f"Best passenger & cargo room ({most_spacious.seating_capacity} seats, "
            f"{most_spacious.boot_space_liters or 0}L boot)."
        )
    else:
        max_rate = max(float(v.daily_rate) for v in ordered) or 1.0
        max_mileage = max(float(v.mileage_kmpl) for v in ordered) or 1.0
        max_seats = max(v.seating_capacity for v in ordered) or 1

        def balanced_score(v: Vehicle) -> float:
            price_score = 1.0 - (float(v.daily_rate) / max_rate) * 0.6
            mileage_score = float(v.mileage_kmpl) / max_mileage
            rating_score = float(v.average_rating) / 5.0
            space_score = v.seating_capacity / max_seats
            return (price_score * 0.35) + (mileage_score * 0.25) + (rating_score * 0.25) + (space_score * 0.15)

        recommended = max(ordered, key=balanced_score)
        reason = "Best overall balance of daily price, mileage, space, and customer rating."

    return VehicleComparisonOut(
        vehicles=[VehicleListItemOut.model_validate(v) for v in ordered],
        priority=priority,
        recommended_vehicle_id=recommended.id,
        recommendation_reason=reason,
        metric_winners=metric_winners,
    )


def get_vehicle_detail(db: Session, vehicle_id: int) -> VehicleDetailOut:
    """Return full vehicle specifications, images, and customer reviews."""
    vehicle = (
        db.execute(
            select(Vehicle)
            .where(Vehicle.id == vehicle_id)
            .options(
                joinedload(Vehicle.category),
                joinedload(Vehicle.location),
                joinedload(Vehicle.images),
            )
        )
        .unique()
        .scalar_one_or_none()
    )
    if vehicle is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehicle not found.",
        )

    reviews_rows = (
        db.execute(
            select(Review, User.full_name)
            .join(User, User.id == Review.user_id)
            .where(Review.vehicle_id == vehicle_id)
            .order_by(Review.created_at.desc())
        )
        .all()
    )
    reviews = [
        VehicleReviewOut(
            id=rev.id,
            user_name=full_name,
            rating=rev.rating,
            title=rev.title,
            comment=rev.comment,
            is_verified_rental=rev.is_verified_rental,
            created_at=rev.created_at,
        )
        for rev, full_name in reviews_rows
    ]

    base = VehicleListItemOut.model_validate(vehicle).model_dump()
    return VehicleDetailOut(
        **base,
        vin=vehicle.vin,
        hourly_extension_rate=vehicle.hourly_extension_rate,
        odometer_km=vehicle.odometer_km,
        next_service_due_km=vehicle.next_service_due_km,
        description=vehicle.description,
        rental_conditions=vehicle.rental_conditions,
        reviews=reviews,
    )


def create_vehicle(db: Session, payload: VehicleCreateRequest) -> VehicleDetailOut:
    """Admin-only creation of a new vehicle record."""
    if db.get(VehicleCategory, payload.category_id) is None:
        raise HTTPException(status_code=404, detail="Vehicle category not found.")
    if db.get(RentalLocation, payload.location_id) is None:
        raise HTTPException(status_code=404, detail="Rental location not found.")

    dup_reg = db.execute(
        select(Vehicle).where(Vehicle.registration_number == payload.registration_number)
    ).scalar_one_or_none()
    if dup_reg:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A vehicle with this registration number already exists.",
        )

    data = payload.model_dump(exclude={"primary_image_url"})
    vehicle = Vehicle(**data)
    db.add(vehicle)
    db.flush()

    if payload.primary_image_url:
        db.add(
            VehicleImage(
                vehicle_id=vehicle.id,
                image_url=payload.primary_image_url.strip(),
                alt_text=f"{vehicle.brand} {vehicle.model}",
                is_primary=True,
                display_order=0,
            )
        )

    db.commit()
    return get_vehicle_detail(db, vehicle.id)


def update_vehicle(db: Session, vehicle_id: int, payload: VehicleUpdateRequest) -> VehicleDetailOut:
    """Admin-only partial or full update of vehicle details."""
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found.")

    updates = payload.model_dump(exclude_unset=True)
    if "category_id" in updates and db.get(VehicleCategory, updates["category_id"]) is None:
        raise HTTPException(status_code=404, detail="Vehicle category not found.")
    if "location_id" in updates and db.get(RentalLocation, updates["location_id"]) is None:
        raise HTTPException(status_code=404, detail="Rental location not found.")

    for key, val in updates.items():
        setattr(vehicle, key, val)

    db.commit()
    return get_vehicle_detail(db, vehicle_id)


def update_vehicle_availability(
    db: Session, vehicle_id: int, availability_status: str
) -> VehicleDetailOut:
    """Admin-only availability status update."""
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found.")
    vehicle.availability_status = availability_status
    db.commit()
    return get_vehicle_detail(db, vehicle_id)


def delete_vehicle(db: Session, vehicle_id: int) -> None:
    """Admin-only vehicle removal (blocked if bookings reference the vehicle)."""
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found.")

    has_booking = db.execute(
        select(Booking.id).where(Booking.vehicle_id == vehicle_id).limit(1)
    ).scalar_one_or_none()
    if has_booking is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete vehicle with existing bookings. Set availability to Inactive instead.",
        )

    db.delete(vehicle)
    db.commit()


def _clear_primary_if_needed(db: Session, vehicle_id: int, is_primary: bool) -> None:
    if not is_primary:
        return
    existing = db.execute(
        select(VehicleImage).where(
            VehicleImage.vehicle_id == vehicle_id, VehicleImage.is_primary.is_(True)
        )
    ).scalars().all()
    for img in existing:
        img.is_primary = False


def add_vehicle_image_url(
    db: Session, vehicle_id: int, payload: VehicleImageUrlRequest
) -> VehicleImageOut:
    """Attach an image URL to a vehicle gallery."""
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found.")

    _clear_primary_if_needed(db, vehicle_id, payload.is_primary)
    order = db.execute(
        select(func.count(VehicleImage.id)).where(VehicleImage.vehicle_id == vehicle_id)
    ).scalar_one()

    img = VehicleImage(
        vehicle_id=vehicle_id,
        image_url=payload.image_url.strip(),
        alt_text=payload.alt_text or f"{vehicle.brand} {vehicle.model}",
        is_primary=payload.is_primary or order == 0,
        display_order=int(order),
    )
    db.add(img)
    db.commit()
    db.refresh(img)
    return VehicleImageOut.model_validate(img)


async def upload_vehicle_image(
    db: Session,
    vehicle_id: int,
    file: UploadFile,
    is_primary: bool,
    settings: Settings,
) -> VehicleImageOut:
    """Securely upload and store a vehicle photograph on disk."""
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found.")

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS or file.content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported image format. Allowed: JPG, PNG, WEBP.",
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) == 0 or len(content) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"Image must be non-empty and under {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )
    if not validate_file_magic_bytes(content, ext):
        raise HTTPException(
            status_code=400,
            detail="Uploaded file bytes do not match the declared image format.",
        )

    target_dir = Path(settings.UPLOAD_DIR) / "vehicles"
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"vehicle_{vehicle_id}_{uuid.uuid4().hex}{ext}"
    (target_dir / safe_name).write_bytes(content)

    _clear_primary_if_needed(db, vehicle_id, is_primary)
    order = db.execute(
        select(func.count(VehicleImage.id)).where(VehicleImage.vehicle_id == vehicle_id)
    ).scalar_one()

    img = VehicleImage(
        vehicle_id=vehicle_id,
        image_url=f"/uploads/vehicles/{safe_name}",
        alt_text=f"{vehicle.brand} {vehicle.model}",
        is_primary=is_primary or order == 0,
        display_order=int(order),
    )
    db.add(img)
    db.commit()
    db.refresh(img)
    return VehicleImageOut.model_validate(img)


def delete_vehicle_image(db: Session, vehicle_id: int, image_id: int) -> None:
    """Delete an image belonging to a vehicle."""
    img = db.execute(
        select(VehicleImage).where(
            VehicleImage.id == image_id, VehicleImage.vehicle_id == vehicle_id
        )
    ).scalar_one_or_none()
    if img is None:
        raise HTTPException(status_code=404, detail="Vehicle image not found.")
    db.delete(img)
    db.commit()


def toggle_favourite(db: Session, user_id: int, vehicle_id: int) -> bool:
    """Toggle favourite status for a user and vehicle; returns True if now favourited."""
    if db.get(Vehicle, vehicle_id) is None:
        raise HTTPException(status_code=404, detail="Vehicle not found.")

    existing = db.execute(
        select(Favourite).where(
            Favourite.user_id == user_id, Favourite.vehicle_id == vehicle_id
        )
    ).scalar_one_or_none()
    if existing is not None:
        db.delete(existing)
        db.commit()
        return False

    db.add(Favourite(user_id=user_id, vehicle_id=vehicle_id))
    db.commit()
    return True


def list_user_favourite_ids(db: Session, user_id: int) -> List[int]:
    """Return list of vehicle IDs favourited by the current user."""
    rows = db.execute(
        select(Favourite.vehicle_id).where(Favourite.user_id == user_id)
    ).scalars().all()
    return list(rows)
