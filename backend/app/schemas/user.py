"""Pydantic schemas for user profile completion, updates, and user summaries."""
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.auth import UserSummary, normalize_phone


class UserProfileUpdateRequest(BaseModel):
    """Profile completion and update payload."""

    full_name: str = Field(..., min_length=2, max_length=120)
    phone_number: str = Field(..., min_length=10, max_length=20)
    residential_address: str = Field(..., min_length=5, max_length=500)
    city: Optional[str] = Field(default=None, max_length=100)
    state: Optional[str] = Field(default=None, max_length=100)
    postal_code: Optional[str] = Field(default=None, max_length=20)

    driving_licence_number: str = Field(..., min_length=5, max_length=50)
    driving_licence_expiry: date

    preferred_vehicle_category: str = Field(..., min_length=2, max_length=50)
    preferred_fuel_type: str = Field(..., min_length=2, max_length=30)
    preferred_rental_budget: Decimal = Field(..., gt=0, le=Decimal("100000.00"))
    preferred_transmission: str = Field(..., min_length=2, max_length=30)

    @field_validator("full_name", "residential_address")
    @classmethod
    def strip_text(cls, v: str) -> str:
        return v.strip()

    @field_validator("phone_number")
    @classmethod
    def check_phone(cls, v: str) -> str:
        return normalize_phone(v)

    @field_validator("driving_licence_number")
    @classmethod
    def normalize_licence(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("driving_licence_expiry")
    @classmethod
    def ensure_future_expiry(cls, v: date) -> date:
        if v <= date.today():
            raise ValueError("Driving licence expiry date must be in the future.")
        return v

    @field_validator("preferred_vehicle_category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        allowed = {"SUV", "Sedan", "Hatchback", "Luxury", "Electric"}
        if v not in allowed:
            raise ValueError(f"Preferred category must be one of: {', '.join(sorted(allowed))}.")
        return v

    @field_validator("preferred_fuel_type")
    @classmethod
    def validate_fuel(cls, v: str) -> str:
        allowed = {"Petrol", "Diesel", "Electric", "Hybrid"}
        if v not in allowed:
            raise ValueError(f"Preferred fuel type must be one of: {', '.join(sorted(allowed))}.")
        return v

    @field_validator("preferred_transmission")
    @classmethod
    def validate_transmission(cls, v: str) -> str:
        allowed = {"Automatic", "Manual"}
        if v not in allowed:
            raise ValueError("Preferred transmission must be Automatic or Manual.")
        return v


class UserProfileOut(BaseModel):
    """Profile details returned to authenticated user."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    residential_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    driving_licence_number: Optional[str] = None
    driving_licence_expiry: Optional[date] = None
    driving_licence_doc_url: Optional[str] = None
    is_licence_verified: bool
    preferred_vehicle_category: Optional[str] = None
    preferred_fuel_type: Optional[str] = None
    preferred_rental_budget: Optional[Decimal] = None
    preferred_transmission: Optional[str] = None
    loyalty_tier: str
    total_loyalty_points: int
    updated_at: datetime


class UserWithProfileOut(BaseModel):
    """Combined user identity and profile preferences."""

    user: UserSummary
    profile: UserProfileOut
