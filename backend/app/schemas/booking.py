"""Pydantic schemas for vehicle availability calendar, bookings, extensions, and cancellations."""
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BookedSlotOut(BaseModel):
    """Blocked date/time window for a vehicle."""

    source: str  # "booking" | "maintenance"
    start_datetime: datetime
    end_datetime: datetime
    status: str


class VehicleAvailabilityOut(BaseModel):
    """Availability calendar payload for a vehicle."""

    vehicle_id: int
    availability_status: str
    blocked_slots: List[BookedSlotOut]
    blocked_dates: List[str]  # YYYY-MM-DD strings


class BookingCreateRequest(BaseModel):
    """Customer payload to create a vehicle reservation."""

    vehicle_id: int = Field(..., gt=0)
    pickup_location_id: int = Field(..., gt=0)
    return_location_id: int = Field(..., gt=0)
    pickup_datetime: datetime
    return_datetime: datetime

    driver_name: str = Field(..., min_length=2, max_length=120)
    driver_phone: str = Field(..., min_length=10, max_length=20)
    driver_licence_number: str = Field(..., min_length=5, max_length=50)
    driver_licence_doc_url: Optional[str] = Field(default=None, max_length=500)

    insurance_selected: bool = False
    coupon_code: Optional[str] = Field(default=None, max_length=40)
    loyalty_points_to_redeem: int = Field(default=0, ge=0)
    notes: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("driver_name", "driver_phone", "driver_licence_number")
    @classmethod
    def clean_fields(cls, v: str) -> str:
        return v.strip()


class BookingCancelRequest(BaseModel):
    """Cancellation reason submitted by customer or admin."""

    reason: str = Field(..., min_length=3, max_length=500)


class BookingExtendRequest(BaseModel):
    """Rental extension request in hours."""

    additional_hours: int = Field(..., ge=1, le=336)


class AdminBookingStatusUpdateRequest(BaseModel):
    """Admin status transition payload."""

    status: str
    remarks: Optional[str] = Field(default=None, max_length=500)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        allowed = {"Pending", "Confirmed", "Active", "Completed", "Cancelled"}
        if v not in allowed:
            raise ValueError(f"Status must be one of: {', '.join(sorted(allowed))}.")
        return v


class BookingStatusHistoryOut(BaseModel):
    """Status transition audit record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    old_status: Optional[str] = None
    new_status: str
    changed_by_user_id: Optional[int] = None
    remarks: Optional[str] = None
    created_at: datetime


class BookingVehicleBrief(BaseModel):
    """Compact vehicle summary embedded in booking responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    brand: str
    model: str
    manufacturing_year: int
    registration_number: str
    fuel_type: str
    transmission: str
    daily_rate: Decimal
    allows_multi_location_return: bool


class BookingLocationBrief(BaseModel):
    """Compact rental location summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    code: str
    city: str


class BookingOut(BaseModel):
    """Full booking representation returned to customer or admin."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_code: str
    user_id: int
    vehicle_id: int
    pickup_location_id: int
    return_location_id: int
    pickup_datetime: datetime
    return_datetime: datetime
    actual_return_datetime: Optional[datetime] = None

    driver_name: str
    driver_phone: str
    driver_licence_number: str
    driver_licence_doc_url: Optional[str] = None

    insurance_selected: bool
    insurance_amount: Decimal
    base_rental_amount: Decimal
    dynamic_pricing_adjustment: Decimal
    pricing_breakdown_json: Optional[Dict[str, Any]] = None
    discount_amount: Decimal
    loyalty_points_redeemed: int
    loyalty_discount_amount: Decimal
    tax_amount: Decimal
    service_fee: Decimal
    security_deposit: Decimal
    total_amount: Decimal

    status: str
    cancellation_reason: Optional[str] = None
    cancelled_at: Optional[datetime] = None
    refund_status: str
    extension_hours: int
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    vehicle: Optional[BookingVehicleBrief] = None
    pickup_location: Optional[BookingLocationBrief] = None
    return_location: Optional[BookingLocationBrief] = None
    status_history: List[BookingStatusHistoryOut] = []


class CancellationResultOut(BaseModel):
    """Cancellation summary with policy refund percentage."""

    booking: BookingOut
    refund_percentage: int
    estimated_refund_amount: Decimal
