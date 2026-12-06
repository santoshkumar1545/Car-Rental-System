"""Pydantic schemas for dynamic pricing rules, live quotes, and trip cost calculator."""
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


VALID_RULE_TYPES = {
    "weekend",
    "holiday",
    "seasonal",
    "high_demand",
    "long_duration",
    "early_bird",
}


class PricingRuleCreateRequest(BaseModel):
    """Admin payload to create a dynamic pricing rule."""

    name: str = Field(..., min_length=2, max_length=100)
    rule_type: str
    category_id: Optional[int] = Field(default=None, gt=0)
    multiplier: Decimal = Field(default=Decimal("1.000"), gt=0, le=Decimal("5.000"))
    flat_adjustment: Decimal = Field(default=Decimal("0.00"))
    min_days: Optional[int] = Field(default=None, ge=1)
    min_advance_days: Optional[int] = Field(default=None, ge=1)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    priority: int = Field(default=10, ge=1, le=1000)
    is_active: bool = True
    description: Optional[str] = None

    @field_validator("rule_type")
    @classmethod
    def check_rule_type(cls, v: str) -> str:
        if v not in VALID_RULE_TYPES:
            raise ValueError(f"Rule type must be one of: {', '.join(sorted(VALID_RULE_TYPES))}.")
        return v


class PricingRuleUpdateRequest(BaseModel):
    """Admin payload to update an existing pricing rule."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    rule_type: Optional[str] = None
    category_id: Optional[int] = Field(default=None, gt=0)
    multiplier: Optional[Decimal] = Field(default=None, gt=0, le=Decimal("5.000"))
    flat_adjustment: Optional[Decimal] = None
    min_days: Optional[int] = Field(default=None, ge=1)
    min_advance_days: Optional[int] = Field(default=None, ge=1)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    priority: Optional[int] = Field(default=None, ge=1, le=1000)
    is_active: Optional[bool] = None
    description: Optional[str] = None

    @field_validator("rule_type")
    @classmethod
    def check_rule_type(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_RULE_TYPES:
            raise ValueError(f"Rule type must be one of: {', '.join(sorted(VALID_RULE_TYPES))}.")
        return v


class PricingRuleOut(BaseModel):
    """Pricing rule representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    rule_type: str
    category_id: Optional[int] = None
    multiplier: Decimal
    flat_adjustment: Decimal
    min_days: Optional[int] = None
    min_advance_days: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    priority: int
    is_active: bool
    description: Optional[str] = None
    created_at: datetime


class AppliedPricingRuleOut(BaseModel):
    """Transparent line item explaining why a dynamic rule adjusted the rental price."""

    rule_name: str
    rule_type: str
    multiplier: Decimal
    impact_amount: Decimal
    explanation: str


class PricingQuoteRequest(BaseModel):
    """Request for transparent dynamic price calculation before booking."""

    vehicle_id: int = Field(..., gt=0)
    pickup_datetime: datetime
    return_datetime: datetime
    insurance_selected: bool = False
    coupon_code: Optional[str] = Field(default=None, max_length=40)
    loyalty_points_to_redeem: int = Field(default=0, ge=0)


class PricingQuoteOut(BaseModel):
    """Transparent itemized dynamic pricing breakdown."""

    vehicle_id: int
    rental_days: int
    weekend_days: int
    advance_days: int
    demand_utilization_percent: float
    base_daily_rate: Decimal
    base_rental_amount: Decimal
    dynamic_pricing_adjustment: Decimal
    adjusted_rental_amount: Decimal
    applied_rules: List[AppliedPricingRuleOut]
    insurance_amount: Decimal
    service_fee: Decimal
    coupon_discount: Decimal
    loyalty_discount: Decimal
    tax_amount: Decimal
    security_deposit: Decimal
    total_payable: Decimal


class TripCostCalculatorRequest(BaseModel):
    """Smart trip cost estimator inputs."""

    vehicle_id: Optional[int] = Field(default=None, gt=0)
    starting_location: str = Field(..., min_length=2, max_length=150)
    destination: str = Field(..., min_length=2, max_length=150)
    starting_location_id: Optional[int] = Field(default=None, gt=0)
    destination_location_id: Optional[int] = Field(default=None, gt=0)
    estimated_distance_km: Optional[Decimal] = Field(default=None, gt=0, le=Decimal("20000"))
    rental_days: int = Field(..., ge=1, le=90)
    fuel_type: str = "Petrol"
    expected_mileage_kmpl: Decimal = Field(..., gt=0, le=Decimal("200"))
    daily_rate: Optional[Decimal] = Field(default=None, gt=0)
    security_deposit: Optional[Decimal] = Field(default=None, ge=0)
    insurance_selected: bool = True
    additional_service_charges: Decimal = Field(default=Decimal("0.00"), ge=0)

    @field_validator("fuel_type")
    @classmethod
    def validate_fuel(cls, v: str) -> str:
        allowed = {"Petrol", "Diesel", "Electric", "Hybrid"}
        if v not in allowed:
            raise ValueError(f"Fuel type must be one of: {', '.join(sorted(allowed))}.")
        return v


class TripCostCalculatorOut(BaseModel):
    """Estimated complete trip cost clearly distinguishing estimates from actual charges."""

    is_estimate: bool = True
    disclaimer: str
    starting_location: str
    destination: str
    estimated_distance_km: Decimal
    distance_source: str  # "geopy_hub_coordinates" | "user_input"
    rental_days: int
    fuel_type: str
    expected_mileage_kmpl: Decimal
    fuel_unit_price: Decimal

    # Actual / fixed rental components
    rental_charges: Decimal
    insurance_charges: Decimal
    platform_service_fee: Decimal
    additional_service_charges: Decimal
    taxes: Decimal
    security_deposit: Decimal

    # Variable trip estimates
    estimated_fuel_units: Decimal
    estimated_fuel_expenses: Decimal

    # Totals
    estimated_trip_cost_excl_deposit: Decimal
    estimated_total_with_deposit: Decimal
