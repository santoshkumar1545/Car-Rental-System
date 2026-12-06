"""Pydantic schemas for vehicle categories, locations, fleet CRUD, discovery, and comparison."""
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class VehicleCategoryOut(BaseModel):
    """Vehicle category summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: Optional[str] = None
    base_deposit_amount: Decimal
    icon_name: Optional[str] = None


class RentalLocationOut(BaseModel):
    """Pickup / return hub location summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    code: str
    address: str
    city: str
    state: str
    postal_code: Optional[str] = None
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    contact_phone: Optional[str] = None
    opening_hours: str
    is_active: bool


class VehicleImageOut(BaseModel):
    """Gallery image attached to a vehicle."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    vehicle_id: int
    image_url: str
    alt_text: Optional[str] = None
    is_primary: bool
    display_order: int


class VehicleReviewOut(BaseModel):
    """Public review displayed on the vehicle details page."""

    id: int
    user_name: str
    rating: int
    title: Optional[str] = None
    comment: Optional[str] = None
    is_verified_rental: bool
    created_at: datetime


class VehicleCreateRequest(BaseModel):
    """Admin payload to create a new fleet vehicle."""

    category_id: int = Field(..., gt=0)
    location_id: int = Field(..., gt=0)
    brand: str = Field(..., min_length=2, max_length=80)
    model: str = Field(..., min_length=1, max_length=100)
    manufacturing_year: int = Field(..., ge=2005, le=2030)
    registration_number: str = Field(..., min_length=4, max_length=30)
    vin: Optional[str] = Field(default=None, max_length=30)
    color: Optional[str] = Field(default=None, max_length=40)
    fuel_type: str
    transmission: str
    seating_capacity: int = Field(..., ge=2, le=12)
    mileage_kmpl: Decimal = Field(..., gt=0, le=Decimal("200.00"))
    boot_space_liters: Optional[int] = Field(default=None, ge=0, le=2000)
    daily_rate: Decimal = Field(..., gt=0, le=Decimal("100000.00"))
    hourly_extension_rate: Optional[Decimal] = Field(default=None, gt=0)
    security_deposit: Decimal = Field(default=Decimal("5000.00"), ge=0)
    odometer_km: int = Field(default=0, ge=0)
    next_service_due_km: int = Field(default=10000, ge=1000)
    allows_multi_location_return: bool = False
    availability_status: str = "Available"
    features_json: Optional[Dict[str, Any]] = None
    description: Optional[str] = None
    rental_conditions: Optional[str] = None
    primary_image_url: Optional[str] = Field(default=None, max_length=500)

    @field_validator("brand", "model", "registration_number")
    @classmethod
    def clean_strings(cls, v: str) -> str:
        return v.strip()

    @field_validator("registration_number")
    @classmethod
    def upper_reg(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("fuel_type")
    @classmethod
    def check_fuel(cls, v: str) -> str:
        allowed = {"Petrol", "Diesel", "Electric", "Hybrid"}
        if v not in allowed:
            raise ValueError(f"Fuel type must be one of: {', '.join(sorted(allowed))}.")
        return v

    @field_validator("transmission")
    @classmethod
    def check_transmission(cls, v: str) -> str:
        allowed = {"Automatic", "Manual"}
        if v not in allowed:
            raise ValueError("Transmission must be Automatic or Manual.")
        return v

    @field_validator("availability_status")
    @classmethod
    def check_status(cls, v: str) -> str:
        allowed = {"Available", "Rented", "Maintenance", "Inactive"}
        if v not in allowed:
            raise ValueError(f"Availability status must be one of: {', '.join(sorted(allowed))}.")
        return v


class VehicleUpdateRequest(BaseModel):
    """Admin payload to update an existing fleet vehicle."""

    category_id: Optional[int] = Field(default=None, gt=0)
    location_id: Optional[int] = Field(default=None, gt=0)
    brand: Optional[str] = Field(default=None, min_length=2, max_length=80)
    model: Optional[str] = Field(default=None, min_length=1, max_length=100)
    manufacturing_year: Optional[int] = Field(default=None, ge=2005, le=2030)
    color: Optional[str] = Field(default=None, max_length=40)
    fuel_type: Optional[str] = None
    transmission: Optional[str] = None
    seating_capacity: Optional[int] = Field(default=None, ge=2, le=12)
    mileage_kmpl: Optional[Decimal] = Field(default=None, gt=0)
    boot_space_liters: Optional[int] = Field(default=None, ge=0)
    daily_rate: Optional[Decimal] = Field(default=None, gt=0)
    hourly_extension_rate: Optional[Decimal] = Field(default=None, gt=0)
    security_deposit: Optional[Decimal] = Field(default=None, ge=0)
    odometer_km: Optional[int] = Field(default=None, ge=0)
    next_service_due_km: Optional[int] = Field(default=None, ge=1000)
    allows_multi_location_return: Optional[bool] = None
    availability_status: Optional[str] = None
    features_json: Optional[Dict[str, Any]] = None
    description: Optional[str] = None
    rental_conditions: Optional[str] = None

    @field_validator("fuel_type")
    @classmethod
    def check_fuel(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in {"Petrol", "Diesel", "Electric", "Hybrid"}:
            raise ValueError("Invalid fuel type.")
        return v

    @field_validator("transmission")
    @classmethod
    def check_transmission(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in {"Automatic", "Manual"}:
            raise ValueError("Invalid transmission.")
        return v

    @field_validator("availability_status")
    @classmethod
    def check_status(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in {"Available", "Rented", "Maintenance", "Inactive"}:
            raise ValueError("Invalid availability status.")
        return v


class VehicleAvailabilityUpdateRequest(BaseModel):
    """Quick availability update payload."""

    availability_status: str

    @field_validator("availability_status")
    @classmethod
    def check_status(cls, v: str) -> str:
        allowed = {"Available", "Rented", "Maintenance", "Inactive"}
        if v not in allowed:
            raise ValueError(f"Status must be one of: {', '.join(sorted(allowed))}.")
        return v


class VehicleImageUrlRequest(BaseModel):
    """Add an external or static image URL to a vehicle."""

    image_url: str = Field(..., min_length=5, max_length=500)
    alt_text: Optional[str] = Field(default=None, max_length=150)
    is_primary: bool = False


class VehicleListItemOut(BaseModel):
    """Vehicle card projection returned by discovery endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    brand: str
    model: str
    manufacturing_year: int
    registration_number: str
    color: Optional[str] = None
    fuel_type: str
    transmission: str
    seating_capacity: int
    mileage_kmpl: Decimal
    boot_space_liters: Optional[int] = None
    daily_rate: Decimal
    security_deposit: Decimal
    availability_status: str
    allows_multi_location_return: bool
    average_rating: Decimal
    total_reviews: int
    total_bookings_count: int
    features_json: Optional[Dict[str, Any]] = None
    category: VehicleCategoryOut
    location: RentalLocationOut
    images: List[VehicleImageOut] = []


class VehicleDetailOut(VehicleListItemOut):
    """Full vehicle details including rental conditions and customer reviews."""

    vin: Optional[str] = None
    hourly_extension_rate: Optional[Decimal] = None
    odometer_km: int
    next_service_due_km: int
    description: Optional[str] = None
    rental_conditions: Optional[str] = None
    reviews: List[VehicleReviewOut] = []


class VehicleListPageOut(BaseModel):
    """Paginated vehicle listing payload."""

    items: List[VehicleListItemOut]
    total: int
    page: int
    page_size: int


class VehicleFilterMetaOut(BaseModel):
    """Dynamic filter facet options derived from current fleet."""

    brands: List[str]
    seat_options: List[int]
    min_daily_rate: Decimal
    max_daily_rate: Decimal
    fuel_types: List[str]
    transmissions: List[str]


class VehicleComparisonOut(BaseModel):
    """Side-by-side comparison of up to 3 vehicles with priority-based recommendation."""

    vehicles: List[VehicleListItemOut]
    priority: str
    recommended_vehicle_id: int
    recommendation_reason: str
    metric_winners: Dict[str, int]
