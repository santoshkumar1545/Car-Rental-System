"""SQLAlchemy ORM models registry."""
from app.models.agreement import RentalAgreement
from app.models.booking import Booking, BookingStatusHistory
from app.models.emergency import EmergencyRequest
from app.models.engagement import Favourite, LoyaltyPoint, Notification, Review
from app.models.inspection import Inspection, InspectionImage
from app.models.location import RentalLocation
from app.models.maintenance import MaintenanceRecord
from app.models.payment import Invoice, Payment
from app.models.pricing import Coupon, PricingRule
from app.models.user import User, UserProfile
from app.models.vehicle import Vehicle, VehicleCategory, VehicleImage

__all__ = [
    "Booking",
    "BookingStatusHistory",
    "Coupon",
    "EmergencyRequest",
    "Favourite",
    "Inspection",
    "InspectionImage",
    "Invoice",
    "LoyaltyPoint",
    "MaintenanceRecord",
    "Notification",
    "Payment",
    "PricingRule",
    "RentalAgreement",
    "RentalLocation",
    "Review",
    "User",
    "UserProfile",
    "Vehicle",
    "VehicleCategory",
    "VehicleImage",
]
