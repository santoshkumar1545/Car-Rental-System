"""Pydantic schemas for Admin Dashboard, Customer Management, Finance, Maintenance, and Analytics."""
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.booking import BookingOut
from app.schemas.payment import PaymentOut


class AdminCustomerOut(BaseModel):
    """Customer directory item with profile & licence verification state."""

    id: int
    full_name: str
    email: str
    phone_number: Optional[str] = None
    is_active: bool
    is_email_verified: bool
    is_profile_completed: bool
    driving_licence_number: Optional[str] = None
    driving_licence_expiry: Optional[date] = None
    driving_licence_doc_url: Optional[str] = None
    is_licence_verified: bool = False
    loyalty_tier: str = "Silver"
    total_loyalty_points: int = 0
    total_bookings: int = 0
    created_at: datetime


class LicenceVerifyRequest(BaseModel):
    """Admin toggle for customer driving licence verification."""

    is_verified: bool


class AccountStatusRequest(BaseModel):
    """Admin toggle for customer active status."""

    is_active: bool


class MaintenanceCreateRequest(BaseModel):
    """Schedule or record vehicle maintenance."""

    vehicle_id: int = Field(..., gt=0)
    service_type: str = Field(..., min_length=2, max_length=80)
    description: Optional[str] = None
    odometer_at_service: int = Field(..., ge=0)
    next_service_km: Optional[int] = Field(default=None, ge=0)
    service_cost: Decimal = Field(default=Decimal("0.00"), ge=0)
    service_date: date
    completion_date: Optional[date] = None
    status: str = "Scheduled"
    performed_by: Optional[str] = Field(default=None, max_length=120)

    @field_validator("status")
    @classmethod
    def check_status(cls, v: str) -> str:
        if v not in {"Scheduled", "In Progress", "Completed"}:
            raise ValueError("Status must be Scheduled, In Progress, or Completed.")
        return v


class MaintenanceUpdateRequest(BaseModel):
    """Update or complete a maintenance record."""

    status: Optional[str] = None
    completion_date: Optional[date] = None
    service_cost: Optional[Decimal] = Field(default=None, ge=0)
    next_service_km: Optional[int] = Field(default=None, ge=0)
    performed_by: Optional[str] = Field(default=None, max_length=120)
    description: Optional[str] = None

    @field_validator("status")
    @classmethod
    def check_status(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in {"Scheduled", "In Progress", "Completed"}:
            raise ValueError("Invalid maintenance status.")
        return v


class MaintenanceRecordOut(BaseModel):
    """Maintenance record returned to admin."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    vehicle_id: int
    vehicle_label: str = ""
    service_type: str
    description: Optional[str] = None
    odometer_at_service: int
    next_service_km: Optional[int] = None
    service_cost: Decimal
    service_date: date
    completion_date: Optional[date] = None
    status: str
    performed_by: Optional[str] = None
    created_at: datetime


class MonthlyRevenuePoint(BaseModel):
    """Monthly revenue chart data point."""

    month: str
    revenue: Decimal
    bookings_count: int


class MostRentedVehicleItem(BaseModel):
    """Top performing fleet vehicle."""

    vehicle_id: int
    vehicle_name: str
    registration_number: str
    bookings_count: int
    revenue: Decimal


class AdminAnalyticsOut(BaseModel):
    """Business KPIs, fleet utilization, and chart series."""

    total_registered_users: int
    total_vehicles: int
    available_vehicles: int
    rented_vehicles: int
    maintenance_vehicles: int
    active_rentals: int
    completed_rentals: int
    pending_bookings: int
    total_revenue: Decimal
    total_refunds: Decimal
    net_revenue: Decimal
    vehicle_utilization_percent: float
    most_rented_vehicles: List[MostRentedVehicleItem]
    monthly_revenue: List[MonthlyRevenuePoint]


class AdminFinanceOut(BaseModel):
    """Financial management overview."""

    total_gross_revenue: Decimal
    total_refunds: Decimal
    net_revenue: Decimal
    outstanding_amount: Decimal
    outstanding_bookings: List[BookingOut]
    recent_payments: List[PaymentOut]
