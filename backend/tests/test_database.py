"""Phase 2 tests for normalized ORM schema, constraints, overlap guard, and DB health."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

import app.models  # noqa: F401
from app.config.database import Base, get_db
from app.main import app
from app.models import (
    Booking,
    BookingStatusHistory,
    Favourite,
    Inspection,
    InspectionImage,
    RentalLocation,
    Review,
    User,
    UserProfile,
    Vehicle,
    VehicleCategory,
    VehicleImage,
)
from app.services.booking_guard import (
    BookingConflictError,
    assert_no_overlapping_booking,
    has_overlapping_booking,
)

EXPECTED_TABLES = {
    "users",
    "user_profiles",
    "vehicles",
    "vehicle_images",
    "vehicle_categories",
    "bookings",
    "booking_status_history",
    "payments",
    "invoices",
    "reviews",
    "favourites",
    "inspections",
    "inspection_images",
    "maintenance_records",
    "notifications",
    "loyalty_points",
    "coupons",
    "pricing_rules",
    "rental_locations",
    "rental_agreements",
    "emergency_requests",
}


@pytest.fixture()
def db_session() -> Session:
    """Provide an isolated in-memory SQLite DB with foreign keys enforced."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _seed_core_entities(db: Session) -> tuple[User, RentalLocation, Vehicle]:
    user = User(
        full_name="Aarav Sharma",
        email="aarav@example.com",
        phone_number="+919876543210",
        password_hash="hashed_secret",
        role="customer",
    )
    location = RentalLocation(
        name="Bengaluru Airport Hub",
        code="BLR-APT",
        address="Airport Road",
        city="Bengaluru",
        state="Karnataka",
    )
    category = VehicleCategory(name="SUV", slug="suv")
    db.add_all([user, location, category])
    db.flush()

    vehicle = Vehicle(
        category_id=category.id,
        location_id=location.id,
        brand="Mahindra",
        model="XUV700",
        manufacturing_year=2025,
        registration_number="KA01DE7001",
        fuel_type="Diesel",
        transmission="Automatic",
        seating_capacity=7,
        mileage_kmpl=Decimal("16.50"),
        daily_rate=Decimal("3400.00"),
    )
    db.add(vehicle)
    db.commit()
    db.refresh(user)
    db.refresh(location)
    db.refresh(vehicle)
    return user, location, vehicle


def test_all_21_tables_registered_in_metadata() -> None:
    """All 21 required tables must exist in SQLAlchemy Base metadata."""
    assert EXPECTED_TABLES.issubset(set(Base.metadata.tables.keys()))
    assert len(Base.metadata.tables) == 21


def test_schema_sql_contains_all_tables_and_overlap_triggers() -> None:
    """MySQL DDL script must define all 21 tables and overlap triggers."""
    schema_path = Path(__file__).resolve().parents[2] / "database" / "schema.sql"
    sql_text = schema_path.read_text(encoding="utf-8")
    for table_name in EXPECTED_TABLES:
        assert f"CREATE TABLE IF NOT EXISTS {table_name}" in sql_text
    assert "trg_bookings_prevent_overlap_insert" in sql_text
    assert "trg_bookings_prevent_overlap_update" in sql_text


def test_user_profile_and_vehicle_image_relationships(db_session: Session) -> None:
    """ORM relationships and cascading saves should work cleanly."""
    user, _loc, vehicle = _seed_core_entities(db_session)
    profile = UserProfile(
        user_id=user.id,
        city="Bengaluru",
        driving_licence_number="KA0120260001122",
        preferred_vehicle_category="SUV",
    )
    img = VehicleImage(
        vehicle_id=vehicle.id,
        image_url="https://example.com/xuv700.jpg",
        is_primary=True,
    )
    db_session.add_all([profile, img])
    db_session.commit()

    db_session.refresh(user)
    db_session.refresh(vehicle)
    assert user.profile is not None
    assert user.profile.driving_licence_number == "KA0120260001122"
    assert len(vehicle.images) == 1
    assert vehicle.images[0].is_primary is True


def test_favourite_unique_constraint_prevents_duplicates(db_session: Session) -> None:
    """A user cannot favourite the same vehicle twice."""
    user, _loc, vehicle = _seed_core_entities(db_session)
    db_session.add(Favourite(user_id=user.id, vehicle_id=vehicle.id))
    db_session.commit()

    db_session.add(Favourite(user_id=user.id, vehicle_id=vehicle.id))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_booking_constraints_and_status_history(db_session: Session) -> None:
    """Check constraints reject invalid date windows and ratings."""
    user, location, vehicle = _seed_core_entities(db_session)
    now = datetime.now(timezone.utc)

    invalid_booking = Booking(
        booking_code="DE-2026-BAD1",
        user_id=user.id,
        vehicle_id=vehicle.id,
        pickup_location_id=location.id,
        return_location_id=location.id,
        pickup_datetime=now + timedelta(days=2),
        return_datetime=now + timedelta(days=1),
        driver_name=user.full_name,
        driver_phone="+919876543210",
        driver_licence_number="KA0120260001122",
        base_rental_amount=Decimal("3400.00"),
        total_amount=Decimal("3400.00"),
    )
    db_session.add(invalid_booking)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    valid_booking = Booking(
        booking_code="DE-2026-0001",
        user_id=user.id,
        vehicle_id=vehicle.id,
        pickup_location_id=location.id,
        return_location_id=location.id,
        pickup_datetime=now + timedelta(days=1),
        return_datetime=now + timedelta(days=3),
        driver_name=user.full_name,
        driver_phone="+919876543210",
        driver_licence_number="KA0120260001122",
        base_rental_amount=Decimal("6800.00"),
        total_amount=Decimal("7400.00"),
        status="Confirmed",
    )
    db_session.add(valid_booking)
    db_session.flush()

    db_session.add(
        BookingStatusHistory(
            booking_id=valid_booking.id,
            old_status="Pending",
            new_status="Confirmed",
            changed_by_user_id=user.id,
            remarks="Payment verified",
        )
    )
    inspection = Inspection(
        booking_id=valid_booking.id,
        vehicle_id=vehicle.id,
        inspection_type="pickup",
        odometer_reading=14200,
        fuel_level_percent=90,
    )
    db_session.add(inspection)
    db_session.flush()
    db_session.add(
        InspectionImage(inspection_id=inspection.id, image_url="https://example.com/front.jpg")
    )
    db_session.add(
        Review(
            user_id=user.id,
            vehicle_id=vehicle.id,
            booking_id=valid_booking.id,
            rating=5,
            title="Smooth SUV",
        )
    )
    db_session.commit()

    db_session.refresh(valid_booking)
    assert len(valid_booking.status_history) == 1
    assert len(valid_booking.inspections) == 1
    assert valid_booking.review is not None


def test_overlapping_confirmed_booking_prevention(db_session: Session) -> None:
    """Overlap guard must block overlapping Confirmed/Active bookings and allow non-overlapping."""
    user, location, vehicle = _seed_core_entities(db_session)
    start = datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc)
    end = datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc)

    confirmed = Booking(
        booking_code="DE-2026-0002",
        user_id=user.id,
        vehicle_id=vehicle.id,
        pickup_location_id=location.id,
        return_location_id=location.id,
        pickup_datetime=start,
        return_datetime=end,
        driver_name=user.full_name,
        driver_phone="+919876543210",
        driver_licence_number="KA0120260001122",
        base_rental_amount=Decimal("10200.00"),
        total_amount=Decimal("10200.00"),
        status="Confirmed",
    )
    db_session.add(confirmed)
    db_session.commit()

    # Partial overlap inside existing window -> blocked
    with pytest.raises(BookingConflictError):
        assert_no_overlapping_booking(
            db_session,
            vehicle.id,
            start + timedelta(days=1),
            end + timedelta(days=1),
        )

    # Exact same booking excluded (e.g., extension check) -> allowed
    assert (
        has_overlapping_booking(
            db_session,
            vehicle.id,
            start,
            end,
            exclude_booking_id=confirmed.id,
        )
        is False
    )

    # Adjacent window starting right at previous return_datetime -> allowed
    assert (
        has_overlapping_booking(
            db_session,
            vehicle.id,
            end,
            end + timedelta(days=2),
        )
        is False
    )

    # Cancelled booking on another window should not block
    cancelled = Booking(
        booking_code="DE-2026-0003",
        user_id=user.id,
        vehicle_id=vehicle.id,
        pickup_location_id=location.id,
        return_location_id=location.id,
        pickup_datetime=end + timedelta(days=5),
        return_datetime=end + timedelta(days=7),
        driver_name=user.full_name,
        driver_phone="+919876543210",
        driver_licence_number="KA0120260001122",
        base_rental_amount=Decimal("6800.00"),
        total_amount=Decimal("6800.00"),
        status="Cancelled",
    )
    db_session.add(cancelled)
    db_session.commit()

    assert (
        has_overlapping_booking(
            db_session,
            vehicle.id,
            end + timedelta(days=5),
            end + timedelta(days=7),
        )
        is False
    )


def test_database_health_endpoint_with_test_session(db_session: Session) -> None:
    """GET /api/v1/health/db should return 200 when database executes SELECT 1."""

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        client = TestClient(app)
        response = client.get("/api/v1/health/db")
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["connected"] is True
        assert body["data"]["dialect"] == "sqlite"
    finally:
        app.dependency_overrides.clear()
