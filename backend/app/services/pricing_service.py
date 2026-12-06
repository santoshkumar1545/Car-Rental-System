"""Dynamic pricing engine, rule management, and smart trip cost calculator."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
import math
from typing import List, Optional, Tuple

from fastapi import HTTPException, status
from geopy.distance import geodesic
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.booking import Booking
from app.models.location import RentalLocation
from app.models.pricing import Coupon, PricingRule
from app.models.user import User, UserProfile
from app.models.vehicle import Vehicle
from app.schemas.pricing import (
    AppliedPricingRuleOut,
    PricingQuoteOut,
    PricingRuleCreateRequest,
    PricingRuleOut,
    PricingRuleUpdateRequest,
    TripCostCalculatorOut,
    TripCostCalculatorRequest,
)
from app.services.booking_guard import BLOCKING_BOOKING_STATUSES

INSURANCE_DAILY_RATE = Decimal("299.00")
PLATFORM_SERVICE_FEE = Decimal("199.00")
GST_RATE = Decimal("0.18")

REFERENCE_FUEL_PRICES = {
    "Petrol": Decimal("102.00"),
    "Diesel": Decimal("90.00"),
    "Hybrid": Decimal("102.00"),
    "Electric": Decimal("12.00"),
}


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _money(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def list_pricing_rules(db: Session, active_only: bool = False) -> List[PricingRuleOut]:
    """Return configured dynamic pricing rules ordered by priority."""
    stmt = select(PricingRule).order_by(PricingRule.priority.asc(), PricingRule.id.asc())
    if active_only:
        stmt = stmt.where(PricingRule.is_active.is_(True))
    rows = db.execute(stmt).scalars().all()
    return [PricingRuleOut.model_validate(r) for r in rows]


def create_pricing_rule(db: Session, payload: PricingRuleCreateRequest) -> PricingRuleOut:
    """Admin creation of a dynamic pricing rule."""
    rule = PricingRule(**payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return PricingRuleOut.model_validate(rule)


def update_pricing_rule(
    db: Session, rule_id: int, payload: PricingRuleUpdateRequest
) -> PricingRuleOut:
    """Admin update of an existing pricing rule."""
    rule = db.get(PricingRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Pricing rule not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(rule, k, v)
    db.commit()
    db.refresh(rule)
    return PricingRuleOut.model_validate(rule)


def toggle_pricing_rule(db: Session, rule_id: int) -> PricingRuleOut:
    """Enable or disable a pricing rule."""
    rule = db.get(PricingRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Pricing rule not found.")
    rule.is_active = not rule.is_active
    db.commit()
    db.refresh(rule)
    return PricingRuleOut.model_validate(rule)


def delete_pricing_rule(db: Session, rule_id: int) -> None:
    """Delete a pricing rule."""
    rule = db.get(PricingRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Pricing rule not found.")
    db.delete(rule)
    db.commit()


def _count_weekend_days(pickup_dt: datetime, rental_days: int) -> int:
    count = 0
    cursor = pickup_dt.date()
    for _ in range(rental_days):
        if cursor.weekday() in (4, 5, 6):  # Fri, Sat, Sun
            count += 1
        cursor += timedelta(days=1)
    return count


def _compute_category_utilization(
    db: Session, category_id: int, pickup_dt: datetime, return_dt: datetime
) -> float:
    total_in_cat = int(
        db.execute(
            select(func.count(Vehicle.id)).where(
                Vehicle.category_id == category_id,
                Vehicle.availability_status != "Inactive",
            )
        ).scalar_one()
    )
    if total_in_cat <= 0:
        return 0.0

    booked_in_cat = int(
        db.execute(
            select(func.count(func.distinct(Booking.vehicle_id)))
            .join(Vehicle, Vehicle.id == Booking.vehicle_id)
            .where(
                Vehicle.category_id == category_id,
                Booking.status.in_(BLOCKING_BOOKING_STATUSES),
                Booking.pickup_datetime < return_dt,
                Booking.return_datetime > pickup_dt,
            )
        ).scalar_one()
    )
    return round((booked_in_cat / total_in_cat) * 100.0, 2)


def _evaluate_coupon_discount(
    db: Session,
    coupon_code: Optional[str],
    rental_subtotal: Decimal,
    increment_usage: bool = False,
) -> Tuple[Optional[Coupon], Decimal]:
    if not coupon_code or not coupon_code.strip():
        return None, Decimal("0.00")

    code_clean = coupon_code.strip().upper()
    coupon_obj = db.execute(
        select(Coupon).where(Coupon.code == code_clean, Coupon.is_active.is_(True))
    ).scalar_one_or_none()
    if coupon_obj is None:
        raise HTTPException(status_code=400, detail="Invalid or inactive coupon code.")

    now = datetime.now(timezone.utc)
    if _ensure_utc(coupon_obj.valid_from) > now or _ensure_utc(coupon_obj.valid_until) < now:
        raise HTTPException(status_code=400, detail="This coupon has expired.")
    if coupon_obj.usage_limit is not None and coupon_obj.used_count >= coupon_obj.usage_limit:
        raise HTTPException(status_code=400, detail="Coupon usage limit reached.")
    if rental_subtotal < coupon_obj.min_booking_amount:
        raise HTTPException(
            status_code=400,
            detail=f"Minimum rental of ₹{coupon_obj.min_booking_amount} required for this coupon.",
        )

    if coupon_obj.discount_type == "percentage":
        discount = _money(rental_subtotal * (coupon_obj.discount_value / Decimal("100")))
        if coupon_obj.max_discount_amount is not None:
            discount = min(discount, coupon_obj.max_discount_amount)
    else:
        discount = _money(min(coupon_obj.discount_value, rental_subtotal))

    if increment_usage:
        coupon_obj.used_count += 1
    return coupon_obj, discount


def calculate_dynamic_quote(
    db: Session,
    vehicle: Vehicle,
    pickup_datetime: datetime,
    return_datetime: datetime,
    insurance_selected: bool = False,
    coupon_code: Optional[str] = None,
    loyalty_points_to_redeem: int = 0,
    user: Optional[User] = None,
    increment_coupon_usage: bool = False,
) -> Tuple[PricingQuoteOut, Optional[Coupon], int]:
    """Evaluate all active dynamic pricing rules and build an itemized breakdown."""
    pickup_dt = _ensure_utc(pickup_datetime)
    return_dt = _ensure_utc(return_datetime)
    if return_dt <= pickup_dt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Return date and time must be after pickup date and time.",
        )

    duration_hours = (return_dt - pickup_dt).total_seconds() / 3600.0
    rental_days = max(1, math.ceil(duration_hours / 24.0))
    weekend_days = _count_weekend_days(pickup_dt, rental_days)
    advance_days = max(0, (pickup_dt.date() - datetime.now(timezone.utc).date()).days)
    utilization_pct = _compute_category_utilization(db, vehicle.category_id, pickup_dt, return_dt)

    base_daily = _money(vehicle.daily_rate)
    base_rental = _money(base_daily * Decimal(rental_days))

    rules = (
        db.execute(
            select(PricingRule)
            .where(
                PricingRule.is_active.is_(True),
                (PricingRule.category_id.is_(None)) | (PricingRule.category_id == vehicle.category_id),
            )
            .order_by(PricingRule.priority.asc())
        )
        .scalars()
        .all()
    )

    applied_rules: List[AppliedPricingRuleOut] = []
    running_adjustment = Decimal("0.00")

    pickup_d = pickup_dt.date()
    return_d = return_dt.date()

    for rule in rules:
        impact = Decimal("0.00")
        explanation = ""

        if rule.rule_type == "weekend" and weekend_days > 0:
            weekend_base = base_daily * Decimal(weekend_days)
            impact = _money(
                weekend_base * (rule.multiplier - Decimal("1.000"))
                + rule.flat_adjustment * Decimal(weekend_days)
            )
            explanation = f"Applied to {weekend_days} weekend day(s) (Fri–Sun)."

        elif rule.rule_type in ("holiday", "seasonal"):
            if rule.start_date and rule.end_date:
                if rule.start_date <= return_d and rule.end_date >= pickup_d:
                    impact = _money(
                        base_rental * (rule.multiplier - Decimal("1.000")) + rule.flat_adjustment
                    )
                    explanation = f"Window overlaps {rule.start_date} to {rule.end_date}."

        elif rule.rule_type == "high_demand":
            if utilization_pct >= 50.0:
                impact = _money(
                    base_rental * (rule.multiplier - Decimal("1.000")) + rule.flat_adjustment
                )
                explanation = f"Category fleet utilization at {utilization_pct}%."

        elif rule.rule_type == "long_duration":
            if rule.min_days and rental_days >= rule.min_days:
                impact = _money(
                    base_rental * (rule.multiplier - Decimal("1.000")) + rule.flat_adjustment
                )
                explanation = f"Stay of {rental_days} days qualifies (min {rule.min_days} days)."

        elif rule.rule_type == "early_bird":
            if rule.min_advance_days and advance_days >= rule.min_advance_days:
                impact = _money(
                    base_rental * (rule.multiplier - Decimal("1.000")) + rule.flat_adjustment
                )
                explanation = f"Booked {advance_days} days in advance (min {rule.min_advance_days} days)."

        if impact != Decimal("0.00"):
            running_adjustment += impact
            applied_rules.append(
                AppliedPricingRuleOut(
                    rule_name=rule.name,
                    rule_type=rule.rule_type,
                    multiplier=rule.multiplier,
                    impact_amount=impact,
                    explanation=explanation,
                )
            )

    adjusted_rental = max(Decimal("100.00"), _money(base_rental + running_adjustment))
    insurance_amount = (
        _money(INSURANCE_DAILY_RATE * Decimal(rental_days))
        if insurance_selected
        else Decimal("0.00")
    )

    coupon_obj, coupon_discount = _evaluate_coupon_discount(
        db, coupon_code, adjusted_rental, increment_usage=increment_coupon_usage
    )

    loyalty_redeemed = 0
    loyalty_discount = Decimal("0.00")
    if loyalty_points_to_redeem > 0:
        if user is not None:
            profile = db.execute(
                select(UserProfile).where(UserProfile.user_id == user.id)
            ).scalar_one_or_none()
            available_pts = profile.total_loyalty_points if profile else 0
            if loyalty_points_to_redeem > available_pts:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient loyalty points (available: {available_pts}).",
                )
        max_redeemable = int(max(Decimal("0"), adjusted_rental - coupon_discount))
        loyalty_redeemed = min(loyalty_points_to_redeem, max_redeemable)
        loyalty_discount = _money(Decimal(loyalty_redeemed))

    taxable_subtotal = max(
        Decimal("0.00"),
        adjusted_rental + insurance_amount + PLATFORM_SERVICE_FEE - coupon_discount - loyalty_discount,
    )
    tax_amount = _money(taxable_subtotal * GST_RATE)
    security_deposit = _money(vehicle.security_deposit)
    total_payable = _money(taxable_subtotal + tax_amount + security_deposit)

    quote = PricingQuoteOut(
        vehicle_id=vehicle.id,
        rental_days=rental_days,
        weekend_days=weekend_days,
        advance_days=advance_days,
        demand_utilization_percent=utilization_pct,
        base_daily_rate=base_daily,
        base_rental_amount=base_rental,
        dynamic_pricing_adjustment=_money(running_adjustment),
        adjusted_rental_amount=adjusted_rental,
        applied_rules=applied_rules,
        insurance_amount=insurance_amount,
        service_fee=PLATFORM_SERVICE_FEE,
        coupon_discount=coupon_discount,
        loyalty_discount=loyalty_discount,
        tax_amount=tax_amount,
        security_deposit=security_deposit,
        total_payable=total_payable,
    )
    return quote, coupon_obj, loyalty_redeemed


def calculate_trip_cost(
    db: Session, payload: TripCostCalculatorRequest
) -> TripCostCalculatorOut:
    """Estimate complete trip expenses, distinguishing estimates from actual booking charges."""
    daily_rate = payload.daily_rate
    security_deposit = payload.security_deposit
    fuel_type = payload.fuel_type
    mileage = payload.expected_mileage_kmpl

    if payload.vehicle_id is not None:
        vehicle = db.get(Vehicle, payload.vehicle_id)
        if vehicle is None:
            raise HTTPException(status_code=404, detail="Selected vehicle not found.")
        daily_rate = daily_rate or vehicle.daily_rate
        security_deposit = (
            security_deposit if security_deposit is not None else vehicle.security_deposit
        )
        fuel_type = vehicle.fuel_type

    if daily_rate is None:
        daily_rate = Decimal("2500.00")
    if security_deposit is None:
        security_deposit = Decimal("5000.00")

    distance_km = payload.estimated_distance_km
    distance_source = "user_input"

    if distance_km is None:
        if payload.starting_location_id and payload.destination_location_id:
            loc_a = db.get(RentalLocation, payload.starting_location_id)
            loc_b = db.get(RentalLocation, payload.destination_location_id)
            if (
                loc_a is None
                or loc_b is None
                or loc_a.latitude is None
                or loc_a.longitude is None
                or loc_b.latitude is None
                or loc_b.longitude is None
            ):
                raise HTTPException(
                    status_code=400,
                    detail="Hub coordinates unavailable; provide estimated_distance_km manually.",
                )
            straight_km = geodesic(
                (float(loc_a.latitude), float(loc_a.longitude)),
                (float(loc_b.latitude), float(loc_b.longitude)),
            ).km
            # Apply 1.25 road winding factor (minimum 15 km for intra-city)
            distance_km = _money(Decimal(str(max(15.0, straight_km * 1.25))))
            distance_source = "geopy_hub_coordinates"
        else:
            raise HTTPException(
                status_code=400,
                detail="Provide estimated_distance_km or select both starting and destination hubs.",
            )

    rental_charges = _money(daily_rate * Decimal(payload.rental_days))
    insurance_charges = (
        _money(INSURANCE_DAILY_RATE * Decimal(payload.rental_days))
        if payload.insurance_selected
        else Decimal("0.00")
    )
    additional_charges = _money(payload.additional_service_charges)
    taxable = rental_charges + insurance_charges + PLATFORM_SERVICE_FEE + additional_charges
    taxes = _money(taxable * GST_RATE)

    fuel_unit_price = REFERENCE_FUEL_PRICES.get(fuel_type, Decimal("100.00"))
    estimated_fuel_units = _money(distance_km / mileage)
    estimated_fuel_expenses = _money(estimated_fuel_units * fuel_unit_price)

    trip_excl_deposit = _money(taxable + taxes + estimated_fuel_expenses)
    total_with_deposit = _money(trip_excl_deposit + security_deposit)

    return TripCostCalculatorOut(
        is_estimate=True,
        disclaimer=(
            "ESTIMATE ONLY: Fuel expenses depend on driving style, traffic, and live station rates. "
            "Actual rental charges, dynamic surge/discounts, and GST are finalized at booking checkout."
        ),
        starting_location=payload.starting_location.strip(),
        destination=payload.destination.strip(),
        estimated_distance_km=distance_km,
        distance_source=distance_source,
        rental_days=payload.rental_days,
        fuel_type=fuel_type,
        expected_mileage_kmpl=mileage,
        fuel_unit_price=fuel_unit_price,
        rental_charges=rental_charges,
        insurance_charges=insurance_charges,
        platform_service_fee=PLATFORM_SERVICE_FEE,
        additional_service_charges=additional_charges,
        taxes=taxes,
        security_deposit=_money(security_deposit),
        estimated_fuel_units=estimated_fuel_units,
        estimated_fuel_expenses=estimated_fuel_expenses,
        estimated_trip_cost_excl_deposit=trip_excl_deposit,
        estimated_total_with_deposit=total_with_deposit,
    )
