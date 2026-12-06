"""VehicleCategory, Vehicle, and VehicleImage ORM models."""
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base
from app.models.mixins import CreatedAtMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.engagement import Favourite, Review
    from app.models.location import RentalLocation
    from app.models.maintenance import MaintenanceRecord
    from app.models.pricing import PricingRule


class VehicleCategory(TimestampMixin, Base):
    """Vehicle categories such as SUV, Sedan, Hatchback, Luxury, Electric."""

    __tablename__ = "vehicle_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    base_deposit_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("5000.00"), nullable=False
    )
    icon_name: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    vehicles: Mapped[List["Vehicle"]] = relationship(back_populates="category")
    pricing_rules: Mapped[List["PricingRule"]] = relationship(back_populates="category")


class Vehicle(TimestampMixin, Base):
    """Fleet vehicle catalog with specs, pricing, and utilization metadata."""

    __tablename__ = "vehicles"
    __table_args__ = (
        CheckConstraint(
            "fuel_type IN ('Petrol', 'Diesel', 'Electric', 'Hybrid')",
            name="ck_vehicles_fuel_type",
        ),
        CheckConstraint(
            "transmission IN ('Automatic', 'Manual')",
            name="ck_vehicles_transmission",
        ),
        CheckConstraint(
            "availability_status IN ('Available', 'Rented', 'Maintenance', 'Inactive')",
            name="ck_vehicles_status",
        ),
        CheckConstraint("seating_capacity > 0", name="ck_vehicles_seats_pos"),
        CheckConstraint("daily_rate > 0", name="ck_vehicles_daily_rate_pos"),
        Index("ix_vehicles_discovery", "category_id", "availability_status", "daily_rate"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("vehicle_categories.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    location_id: Mapped[int] = mapped_column(
        ForeignKey("rental_locations.id", ondelete="RESTRICT"), index=True, nullable=False
    )

    brand: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    model: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    manufacturing_year: Mapped[int] = mapped_column(Integer, nullable=False)
    registration_number: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    vin: Mapped[Optional[str]] = mapped_column(String(30), unique=True, nullable=True)
    color: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)

    fuel_type: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    transmission: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    seating_capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    mileage_kmpl: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    boot_space_liters: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    daily_rate: Mapped[Decimal] = mapped_column(Numeric(10, 2), index=True, nullable=False)
    hourly_extension_rate: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    security_deposit: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("5000.00"), nullable=False
    )

    odometer_km: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    next_service_due_km: Mapped[int] = mapped_column(Integer, default=10000, nullable=False)
    allows_multi_location_return: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    availability_status: Mapped[str] = mapped_column(
        String(30), default="Available", index=True, nullable=False
    )

    features_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rental_conditions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    average_rating: Mapped[Decimal] = mapped_column(
        Numeric(3, 2), default=Decimal("0.00"), nullable=False
    )
    total_reviews: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_bookings_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    category: Mapped["VehicleCategory"] = relationship(back_populates="vehicles")
    location: Mapped["RentalLocation"] = relationship(back_populates="vehicles")
    images: Mapped[List["VehicleImage"]] = relationship(
        back_populates="vehicle", cascade="all, delete-orphan", order_by="VehicleImage.display_order"
    )
    bookings: Mapped[List["Booking"]] = relationship(back_populates="vehicle")
    reviews: Mapped[List["Review"]] = relationship(
        back_populates="vehicle", cascade="all, delete-orphan"
    )
    favourites: Mapped[List["Favourite"]] = relationship(
        back_populates="vehicle", cascade="all, delete-orphan"
    )
    maintenance_records: Mapped[List["MaintenanceRecord"]] = relationship(
        back_populates="vehicle", cascade="all, delete-orphan"
    )


class VehicleImage(CreatedAtMixin, Base):
    """Gallery images associated with a fleet vehicle."""

    __tablename__ = "vehicle_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    alt_text: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    vehicle: Mapped["Vehicle"] = relationship(back_populates="images")
