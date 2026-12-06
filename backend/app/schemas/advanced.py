"""Pydantic schemas for digital inspections, reminders, loyalty, reviews, emergencies, predictions & weather."""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class InspectionCreateRequest(BaseModel):
    """Record a pickup or return digital vehicle inspection."""

    booking_id: int = Field(..., gt=0)
    inspection_type: str
    odometer_reading: int = Field(..., ge=0)
    fuel_level_percent: int = Field(..., ge=0, le=100)
    exterior_condition: str = Field(default="Good", max_length=30)
    interior_condition: str = Field(default="Good", max_length=30)
    scratches_damages_notes: Optional[str] = Field(default=None, max_length=2000)
    checklist_json: Optional[Dict[str, Any]] = None

    @field_validator("inspection_type")
    @classmethod
    def check_type(cls, v: str) -> str:
        if v not in {"pickup", "return"}:
            raise ValueError("inspection_type must be 'pickup' or 'return'.")
        return v


class InspectionImageOut(BaseModel):
    """Inspection photo metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    inspection_id: int
    image_url: str
    caption: Optional[str] = None
    created_at: datetime


class InspectionOut(BaseModel):
    """Digital vehicle inspection report metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_id: int
    vehicle_id: int
    inspector_user_id: Optional[int] = None
    inspection_type: str
    odometer_reading: int
    fuel_level_percent: int
    exterior_condition: str
    interior_condition: str
    scratches_damages_notes: Optional[str] = None
    checklist_json: Optional[Dict[str, Any]] = None
    report_pdf_path: Optional[str] = None
    inspected_at: datetime
    images: List[InspectionImageOut] = []


class LoyaltyTransactionOut(BaseModel):
    """Loyalty points ledger item."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_id: Optional[int] = None
    points_change: int
    transaction_type: str
    description: Optional[str] = None
    created_at: datetime


class LoyaltySummaryOut(BaseModel):
    """Customer loyalty tier, points balance, benefits, and ledger."""

    loyalty_tier: str
    total_loyalty_points: int
    tier_discount_percent: int
    next_tier: Optional[str] = None
    points_to_next_tier: int
    referral_code: Optional[str] = None
    transactions: List[LoyaltyTransactionOut]


class ReviewCreateRequest(BaseModel):
    """Customer review submitted for a completed rental."""

    booking_id: int = Field(..., gt=0)
    rating: int = Field(..., ge=1, le=5)
    title: Optional[str] = Field(default=None, max_length=120)
    comment: Optional[str] = Field(default=None, max_length=1500)


class ReviewOut(BaseModel):
    """Created review details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    vehicle_id: int
    booking_id: int
    rating: int
    title: Optional[str] = None
    comment: Optional[str] = None
    is_verified_rental: bool
    created_at: datetime


class EmergencyCreateRequest(BaseModel):
    """Roadside emergency assistance request during an active rental."""

    booking_id: int = Field(..., gt=0)
    issue_type: str
    description: str = Field(..., min_length=5, max_length=1500)
    location_text: str = Field(..., min_length=3, max_length=255)
    latitude: Optional[float] = None
    longitude: Optional[float] = None

    @field_validator("issue_type")
    @classmethod
    def check_issue(cls, v: str) -> str:
        allowed = {"breakdown", "accident", "flat_tire", "battery", "fuel", "other"}
        if v not in allowed:
            raise ValueError(f"issue_type must be one of: {', '.join(sorted(allowed))}.")
        return v


class EmergencyUpdateRequest(BaseModel):
    """Admin dispatch/resolution update for an emergency request."""

    status: str
    assigned_responder: Optional[str] = Field(default=None, max_length=120)

    @field_validator("status")
    @classmethod
    def check_status(cls, v: str) -> str:
        if v not in {"Open", "Dispatched", "Resolved", "Cancelled"}:
            raise ValueError("Invalid emergency status.")
        return v


class EmergencyOut(BaseModel):
    """Emergency request payload."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_id: int
    user_id: int
    vehicle_id: int
    issue_type: str
    description: str
    location_text: str
    status: str
    assigned_responder: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime


class MaintenancePredictionOut(BaseModel):
    """Predicted vehicle servicing urgency derived from odometer & maintenance history."""

    vehicle_id: int
    vehicle_name: str
    registration_number: str
    odometer_km: int
    next_service_due_km: int
    km_remaining: int
    urgency: str  # "Overdue" | "Due Soon" | "Healthy"
    recommended_action: str


class ReminderDispatchOut(BaseModel):
    """Summary of smart reminder notifications generated."""

    pickup_reminders: int
    return_reminders: int
    payment_reminders: int
    licence_expiry_reminders: int
    total_created: int


class WeatherSuggestionOut(BaseModel):
    """Weather-aware trip advice for a target city."""

    city: str
    configured: bool
    condition: Optional[str] = None
    temperature_c: Optional[float] = None
    humidity_percent: Optional[int] = None
    advisory: str
    recommended_categories: List[str]
