"""Pydantic schemas for AI-based vehicle recommendations and Rental Assistant."""
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional

from pydantic import BaseModel, Field, field_validator

from app.schemas.dashboard import RecommendedVehicleOut


VALID_PURPOSES = {
    "family_trip",
    "business",
    "city_commute",
    "highway_tour",
    "eco_drive",
    "luxury_event",
}


class RecommendationRequest(BaseModel):
    """Inputs for content-based AI vehicle recommendations."""

    passengers: int = Field(default=1, ge=1, le=12)
    max_budget: Optional[Decimal] = Field(default=None, gt=0)
    preferred_category: Optional[str] = None
    fuel_preference: Optional[str] = None
    transmission: Optional[str] = None
    purpose: Optional[str] = None
    location_id: Optional[int] = Field(default=None, gt=0)
    pickup_datetime: Optional[datetime] = None
    return_datetime: Optional[datetime] = None
    limit: int = Field(default=5, ge=1, le=12)

    @field_validator("purpose")
    @classmethod
    def check_purpose(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_PURPOSES:
            raise ValueError(f"Purpose must be one of: {', '.join(sorted(VALID_PURPOSES))}.")
        return v


class RecommendationResponseOut(BaseModel):
    """Ranked content-based recommendation results."""

    recommendations: List[RecommendedVehicleOut]
    used_profile_preferences: bool
    used_booking_history: bool


class AssistantQueryRequest(BaseModel):
    """Natural-language message sent to the AI Rental Assistant."""

    message: str = Field(..., min_length=2, max_length=600)
    pickup_datetime: Optional[datetime] = None
    return_datetime: Optional[datetime] = None


class AssistantParsedConstraints(BaseModel):
    """Structured rental criteria extracted from user prompt."""

    passengers: Optional[int] = None
    max_budget: Optional[Decimal] = None
    category: Optional[str] = None
    fuel_type: Optional[str] = None
    transmission: Optional[str] = None
    purpose: Optional[str] = None
    city: Optional[str] = None


class AssistantQueryOut(BaseModel):
    """Grounded AI Rental Assistant response backed strictly by live fleet inventory."""

    reply: str
    parsed_constraints: AssistantParsedConstraints
    recommended_vehicles: List[RecommendedVehicleOut]
    exact_match_count: int
    suggested_follow_ups: List[str]
