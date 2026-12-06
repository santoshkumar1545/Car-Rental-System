"""Pydantic schemas for the Customer Dashboard and Notifications."""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.auth import UserSummary
from app.schemas.booking import BookingOut
from app.schemas.payment import InvoiceOut, PaymentOut
from app.schemas.user import UserProfileOut
from app.schemas.vehicle import VehicleListItemOut


class NotificationOut(BaseModel):
    """In-app notification record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    message: str
    notification_type: str
    is_read: bool
    email_sent: bool
    scheduled_for: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    created_at: datetime


class RecommendedVehicleOut(BaseModel):
    """Vehicle recommendation paired with a human-readable match reason."""

    vehicle: VehicleListItemOut
    match_score: int
    match_reasons: List[str]


class CustomerDashboardOut(BaseModel):
    """Complete personalized payload for the Customer Dashboard."""

    user: UserSummary
    profile: UserProfileOut
    available_cars: List[VehicleListItemOut]
    current_bookings: List[BookingOut]
    upcoming_reservations: List[BookingOut]
    previous_rentals: List[BookingOut]
    favourite_vehicles: List[VehicleListItemOut]
    payment_history: List[PaymentOut]
    invoices: List[InvoiceOut]
    notifications: List[NotificationOut]
    unread_notifications_count: int
    recommended_vehicles: List[RecommendedVehicleOut]
