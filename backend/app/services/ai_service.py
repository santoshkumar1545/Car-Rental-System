"""Content-based AI recommendation engine and database-grounded Rental Assistant."""
from collections import Counter
from datetime import datetime
from decimal import Decimal
import re
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.booking import Booking
from app.models.location import RentalLocation
from app.models.user import User, UserProfile
from app.models.vehicle import Vehicle
from app.schemas.ai import (
    AssistantParsedConstraints,
    AssistantQueryOut,
    AssistantQueryRequest,
    RecommendationRequest,
    RecommendationResponseOut,
)
from app.schemas.dashboard import RecommendedVehicleOut
from app.schemas.vehicle import VehicleListItemOut
from app.services.booking_guard import BLOCKING_BOOKING_STATUSES

PURPOSE_CATEGORY_AFFINITY: Dict[str, Dict[str, int]] = {
    "family_trip": {"SUV": 30, "Sedan": 10, "Electric": 10},
    "business": {"Sedan": 25, "Luxury": 30, "Electric": 15},
    "city_commute": {"Hatchback": 30, "Electric": 25, "Sedan": 15},
    "highway_tour": {"SUV": 25, "Sedan": 25, "Luxury": 15},
    "eco_drive": {"Electric": 35, "Hybrid": 25},
    "luxury_event": {"Luxury": 35, "SUV": 15},
}

WORD_NUMBERS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


def _fetch_available_vehicles(
    db: Session,
    location_id: Optional[int] = None,
    location_ids: Optional[List[int]] = None,
    pickup_datetime: Optional[datetime] = None,
    return_datetime: Optional[datetime] = None,
) -> List[Vehicle]:
    stmt = (
        select(Vehicle)
        .where(Vehicle.availability_status == "Available")
        .options(
            joinedload(Vehicle.category),
            joinedload(Vehicle.location),
            joinedload(Vehicle.images),
        )
    )
    if location_ids:
        stmt = stmt.where(Vehicle.location_id.in_(location_ids))
    elif location_id is not None:
        stmt = stmt.where(Vehicle.location_id == location_id)

    if pickup_datetime is not None and return_datetime is not None and return_datetime > pickup_datetime:
        conflicting_ids = select(Booking.vehicle_id).where(
            Booking.status.in_(BLOCKING_BOOKING_STATUSES),
            Booking.pickup_datetime < return_datetime,
            Booking.return_datetime > pickup_datetime,
        )
        stmt = stmt.where(~Vehicle.id.in_(conflicting_ids))

    return db.execute(stmt).unique().scalars().all()


def _extract_user_history_signals(
    db: Session, user: Optional[User]
) -> Tuple[Optional[UserProfile], Counter, Counter, Optional[Decimal]]:
    if user is None:
        return None, Counter(), Counter(), None

    profile = db.execute(
        select(UserProfile).where(UserProfile.user_id == user.id)
    ).scalar_one_or_none()

    past_bookings = (
        db.execute(
            select(Booking)
            .where(Booking.user_id == user.id, Booking.status != "Cancelled")
            .options(joinedload(Booking.vehicle).joinedload(Vehicle.category))
        )
        .unique()
        .scalars()
        .all()
    )

    cat_counts: Counter = Counter()
    fuel_counts: Counter = Counter()
    rates: List[Decimal] = []

    for b in past_bookings:
        if b.vehicle:
            if b.vehicle.category:
                cat_counts[b.vehicle.category.name] += 1
            fuel_counts[b.vehicle.fuel_type] += 1
            rates.append(Decimal(b.vehicle.daily_rate))

    avg_hist_rate = (sum(rates) / len(rates)) if rates else None
    return profile, cat_counts, fuel_counts, avg_hist_rate


def recommend_vehicles(
    db: Session,
    payload: RecommendationRequest,
    user: Optional[User] = None,
    location_ids: Optional[List[int]] = None,
) -> RecommendationResponseOut:
    """Content-based recommendation algorithm weighted by user history, profile, and trip criteria."""
    profile, hist_cats, hist_fuels, avg_hist_rate = _extract_user_history_signals(db, user)
    candidates = _fetch_available_vehicles(
        db,
        location_id=payload.location_id,
        location_ids=location_ids,
        pickup_datetime=payload.pickup_datetime,
        return_datetime=payload.return_datetime,
    )

    eff_category = payload.preferred_category or (
        profile.preferred_vehicle_category if profile else None
    )
    eff_fuel = payload.fuel_preference or (profile.preferred_fuel_type if profile else None)
    eff_trans = payload.transmission or (profile.preferred_transmission if profile else None)
    eff_budget = payload.max_budget or (
        profile.preferred_rental_budget if profile else avg_hist_rate
    )

    scored_pairs: List[Tuple[int, RecommendedVehicleOut]] = []
    for car in candidates:
        if car.seating_capacity < payload.passengers:
            continue

        score = 0
        reasons: List[str] = []
        cat_name = car.category.name if car.category else ""

        if payload.passengers >= 5 and car.seating_capacity >= payload.passengers:
            score += 20
            reasons.append(f"Spacious {car.seating_capacity}-seater fits {payload.passengers} passengers")

        if payload.purpose:
            aff_map = PURPOSE_CATEGORY_AFFINITY.get(payload.purpose, {})
            pts = aff_map.get(cat_name, 0)
            if payload.purpose == "eco_drive" and car.fuel_type in ("Electric", "Hybrid"):
                pts = max(pts, 30)
            if pts > 0:
                score += pts
                reasons.append(f"Great match for {payload.purpose.replace('_', ' ')}")

        if eff_category and cat_name.lower() == eff_category.lower():
            score += 25
            reasons.append(f"Matches {cat_name} preference")

        if eff_fuel and car.fuel_type.lower() == eff_fuel.lower():
            score += 18
            reasons.append(f"Preferred {car.fuel_type} powertrain")

        if eff_trans and car.transmission.lower() == eff_trans.lower():
            score += 12
            reasons.append(f"{car.transmission} transmission")

        if eff_budget is not None:
            if car.daily_rate <= eff_budget:
                score += 22
                reasons.append(f"Within budget (₹{int(car.daily_rate):,}/day)")
            else:
                over_ratio = float((car.daily_rate - eff_budget) / eff_budget)
                score -= min(25, int(over_ratio * 30))

        if hist_cats.get(cat_name, 0) > 0:
            score += 12
            reasons.append("Matches your past rental history")
        if hist_fuels.get(car.fuel_type, 0) > 0:
            score += 6

        if float(car.average_rating or 0) >= 4.5:
            score += 10
            reasons.append(f"Top rated ({car.average_rating}★)")
        if float(car.mileage_kmpl) >= 20:
            score += 5

        if not reasons:
            reasons.append(f"Available {cat_name} at ₹{int(car.daily_rate):,}/day")

        clamped_score = max(1, min(100, score))
        scored_pairs.append(
            (
                score,
                RecommendedVehicleOut(
                    vehicle=VehicleListItemOut.model_validate(car),
                    match_score=clamped_score,
                    match_reasons=reasons,
                ),
            )
        )

    scored_pairs.sort(
        key=lambda item: (
            item[0],
            float(item[1].vehicle.average_rating or 0),
            -float(item[1].vehicle.daily_rate),
        ),
        reverse=True,
    )

    return RecommendationResponseOut(
        recommendations=[item[1] for item in scored_pairs[: payload.limit]],
        used_profile_preferences=profile is not None,
        used_booking_history=len(hist_cats) > 0,
    )


def parse_rental_intent(db: Session, message: str) -> AssistantParsedConstraints:
    """Extract structured constraints (passengers, budget, category, fuel, city, purpose) from text."""
    text = message.lower()

    # Passengers
    passengers: Optional[int] = None
    pax_match = re.search(
        r"(?:with|for|of)\s+(\d+|one|two|three|four|five|six|seven|eight)\s*(?:people|persons|passengers|adults|members|seats|seater)",
        text,
    )
    if not pax_match:
        pax_match = re.search(r"(\d+)\s*(?:-?\s*seater|people|passengers|persons)", text)
    if pax_match:
        raw = pax_match.group(1)
        passengers = WORD_NUMBERS.get(raw, int(raw) if raw.isdigit() else None)

    # Budget
    max_budget: Optional[Decimal] = None
    budget_match = re.search(
        r"(?:under|below|max|within|budget(?:\s+of)?|<=?)\s*(?:₹|rs\.?|inr)?\s*([\d,]+)",
        text,
    )
    if budget_match:
        digits = budget_match.group(1).replace(",", "")
        if digits.isdigit() and int(digits) >= 300:
            max_budget = Decimal(digits)

    # Category
    category: Optional[str] = None
    for cat_kw, cat_val in [
        ("suv", "SUV"),
        ("sedan", "Sedan"),
        ("hatchback", "Hatchback"),
        ("luxury", "Luxury"),
        ("electric", "Electric"),
        ("ev", "Electric"),
    ]:
        if re.search(rf"\b{cat_kw}\b", text):
            category = cat_val
            break

    # Fuel
    fuel_type: Optional[str] = None
    for f_kw, f_val in [
        ("petrol", "Petrol"),
        ("diesel", "Diesel"),
        ("electric", "Electric"),
        ("hybrid", "Hybrid"),
    ]:
        if re.search(rf"\b{f_kw}\b", text):
            fuel_type = f_val
            break

    # Transmission
    transmission: Optional[str] = None
    if re.search(r"\bautomatic\b|\bauto\b", text):
        transmission = "Automatic"
    elif re.search(r"\bmanual\b", text):
        transmission = "Manual"

    # Purpose
    purpose: Optional[str] = None
    if any(k in text for k in ("family", "kids", "parents", "vacation")):
        purpose = "family_trip"
    elif any(k in text for k in ("business", "executive", "client", "meeting")):
        purpose = "business"
    elif any(k in text for k in ("city", "commute", "office", "daily")):
        purpose = "city_commute"
    elif any(k in text for k in ("highway", "road trip", "outstation", "weekend")):
        purpose = "highway_tour"
    elif any(k in text for k in ("eco", "green", "zero emission")):
        purpose = "eco_drive"

    # City lookup against actual DB hubs
    city: Optional[str] = None
    cities = db.execute(select(RentalLocation.city).distinct()).scalars().all()
    for c in cities:
        if c and c.lower() in text:
            city = c
            break

    return AssistantParsedConstraints(
        passengers=passengers,
        max_budget=max_budget,
        category=category,
        fuel_type=fuel_type,
        transmission=transmission,
        purpose=purpose,
        city=city,
    )


def answer_rental_assistant(
    db: Session,
    payload: AssistantQueryRequest,
    user: Optional[User] = None,
) -> AssistantQueryOut:
    """Answer user rental query strictly using live available DB vehicles."""
    constraints = parse_rental_intent(db, payload.message)

    city_location_ids: List[int] = []
    if constraints.city:
        city_location_ids = list(
            db.execute(
                select(RentalLocation.id).where(RentalLocation.city == constraints.city)
            ).scalars().all()
        )

    candidates = _fetch_available_vehicles(
        db,
        location_ids=city_location_ids or None,
        pickup_datetime=payload.pickup_datetime,
        return_datetime=payload.return_datetime,
    )

    # Strict filter for exact matches
    exact_matches: List[Vehicle] = []
    for car in candidates:
        if constraints.passengers and car.seating_capacity < constraints.passengers:
            continue
        if constraints.max_budget and car.daily_rate > constraints.max_budget:
            continue
        if constraints.category and car.category and car.category.name.lower() != constraints.category.lower():
            continue
        if constraints.fuel_type and car.fuel_type.lower() != constraints.fuel_type.lower():
            continue
        if constraints.transmission and car.transmission.lower() != constraints.transmission.lower():
            continue
        exact_matches.append(car)

    # Score exact matches (or fallback to best recommendation if 0 exact matches)
    rec_req = RecommendationRequest(
        passengers=constraints.passengers or 1,
        max_budget=constraints.max_budget,
        preferred_category=constraints.category,
        fuel_preference=constraints.fuel_type,
        transmission=constraints.transmission,
        purpose=constraints.purpose,
        pickup_datetime=payload.pickup_datetime,
        return_datetime=payload.return_datetime,
        limit=3,
    )
    ranked_response = recommend_vehicles(
        db, rec_req, user=user, location_ids=city_location_ids or None
    )

    if exact_matches:
        exact_ids = {c.id for c in exact_matches}
        final_recs = [r for r in ranked_response.recommendations if r.vehicle.id in exact_ids][:3]
        if not final_recs:
            final_recs = [
                RecommendedVehicleOut(
                    vehicle=VehicleListItemOut.model_validate(c),
                    match_score=90,
                    match_reasons=["Matches all requested criteria"],
                )
                for c in exact_matches[:3]
            ]
        car_lines = ", ".join(
            f"{r.vehicle.brand} {r.vehicle.model} (₹{int(r.vehicle.daily_rate):,}/day, {r.vehicle.seating_capacity} seats)"
            for r in final_recs
        )
        reply = (
            f"Based on your requirements, I found {len(exact_matches)} available vehicle(s) in our live fleet. "
            f"Top options: {car_lines}."
        )
    else:
        final_recs = ranked_response.recommendations[:3]
        if final_recs:
            alt_lines = ", ".join(
                f"{r.vehicle.brand} {r.vehicle.model} (₹{int(r.vehicle.daily_rate):,}/day, {r.vehicle.seating_capacity} seats)"
                for r in final_recs
            )
            reply = (
                "No available vehicle matched every strict filter simultaneously. "
                f"Here are the closest real options currently available: {alt_lines}."
            )
        else:
            reply = (
                "Currently no available vehicles match that passenger capacity and schedule. "
                "Try adjusting your dates or passenger count."
            )

    follow_ups = [
        "Compare these top vehicles",
        "Estimate total trip cost for 3 days",
        "Show automatic SUVs under ₹4,000/day",
    ]

    return AssistantQueryOut(
        reply=reply,
        parsed_constraints=constraints,
        recommended_vehicles=final_recs,
        exact_match_count=len(exact_matches),
        suggested_follow_ups=follow_ups,
    )
