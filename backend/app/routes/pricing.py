"""Dynamic pricing rules, live quotes, and trip cost calculator routes."""
from typing import List

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.middleware.auth import require_admin
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.common import ApiResponse
from app.schemas.pricing import (
    PricingQuoteOut,
    PricingQuoteRequest,
    PricingRuleCreateRequest,
    PricingRuleOut,
    PricingRuleUpdateRequest,
    TripCostCalculatorOut,
    TripCostCalculatorRequest,
)
from app.services import pricing_service

router = APIRouter(prefix="/pricing", tags=["Dynamic Pricing & Trip Calculator"])


@router.get(
    "/rules",
    response_model=ApiResponse[List[PricingRuleOut]],
    summary="List dynamic pricing rules",
)
def list_rules(
    active_only: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> ApiResponse[List[PricingRuleOut]]:
    rules = pricing_service.list_pricing_rules(db, active_only=active_only)
    return ApiResponse[List[PricingRuleOut]](
        success=True, message="Pricing rules retrieved.", data=rules
    )


@router.post(
    "/rules",
    response_model=ApiResponse[PricingRuleOut],
    status_code=status.HTTP_201_CREATED,
    summary="Admin: Create a dynamic pricing rule",
)
def create_rule(
    payload: PricingRuleCreateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[PricingRuleOut]:
    rule = pricing_service.create_pricing_rule(db, payload)
    return ApiResponse[PricingRuleOut](
        success=True, message="Pricing rule created.", data=rule
    )


@router.put(
    "/rules/{rule_id}",
    response_model=ApiResponse[PricingRuleOut],
    summary="Admin: Update a dynamic pricing rule",
)
def update_rule(
    rule_id: int,
    payload: PricingRuleUpdateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[PricingRuleOut]:
    rule = pricing_service.update_pricing_rule(db, rule_id, payload)
    return ApiResponse[PricingRuleOut](
        success=True, message="Pricing rule updated.", data=rule
    )


@router.patch(
    "/rules/{rule_id}/toggle",
    response_model=ApiResponse[PricingRuleOut],
    summary="Admin: Toggle pricing rule active state",
)
def toggle_rule(
    rule_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[PricingRuleOut]:
    rule = pricing_service.toggle_pricing_rule(db, rule_id)
    return ApiResponse[PricingRuleOut](
        success=True, message="Pricing rule toggled.", data=rule
    )


@router.delete(
    "/rules/{rule_id}",
    response_model=ApiResponse[None],
    summary="Admin: Delete a dynamic pricing rule",
)
def delete_rule(
    rule_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[None]:
    pricing_service.delete_pricing_rule(db, rule_id)
    return ApiResponse[None](success=True, message="Pricing rule deleted.", data=None)


@router.post(
    "/quote",
    response_model=ApiResponse[PricingQuoteOut],
    summary="Calculate transparent dynamic rental price breakdown",
)
def get_dynamic_quote(
    payload: PricingQuoteRequest,
    db: Session = Depends(get_db),
) -> ApiResponse[PricingQuoteOut]:
    from fastapi import HTTPException

    vehicle = db.get(Vehicle, payload.vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found.")
    quote, _coupon, _pts = pricing_service.calculate_dynamic_quote(
        db=db,
        vehicle=vehicle,
        pickup_datetime=payload.pickup_datetime,
        return_datetime=payload.return_datetime,
        insurance_selected=payload.insurance_selected,
        coupon_code=payload.coupon_code,
        loyalty_points_to_redeem=payload.loyalty_points_to_redeem,
    )
    return ApiResponse[PricingQuoteOut](
        success=True, message="Dynamic pricing quote generated.", data=quote
    )


@router.post(
    "/trip-calculator",
    response_model=ApiResponse[TripCostCalculatorOut],
    summary="Estimate complete trip cost including fuel expenses",
)
def calculate_trip_cost(
    payload: TripCostCalculatorRequest,
    db: Session = Depends(get_db),
) -> ApiResponse[TripCostCalculatorOut]:
    estimate = pricing_service.calculate_trip_cost(db, payload)
    return ApiResponse[TripCostCalculatorOut](
        success=True, message="Trip cost estimate generated.", data=estimate
    )
