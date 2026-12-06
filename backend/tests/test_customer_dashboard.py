"""Phase 9 tests for Customer Dashboard aggregation, recommendations, and notifications."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.config.database import Base, get_db
from app.config.settings import Settings, get_settings
from app.main import app
from app.models.booking import Booking
from app.models.engagement import Favourite, Notification
from app.models.payment import Payment
from app.models.user import User, UserProfile
from app.utils.security import create_access_token, hash_password
from app.utils.seed_data import seed_catalog_data


@pytest.fixture()
def dashboard_env():
    """Isolated DB with seeded vehicles, bookings across statuses, favourites, payments, and alerts."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    test_settings = Settings(JWT_SECRET_KEY="unit-test-secret-key-at-least-32-characters-long")

    db: Session = TestingSession()
    try:
        seed_catalog_data(db)
        user1 = User(
            full_name="Divya Menon",
            email="divya@example.com",
            phone_number="+919944440001",
            password_hash=hash_password("DivyaPass123"),
            role="customer",
            is_profile_completed=True,
        )
        user2 = User(
            full_name="Other User",
            email="other@example.com",
            phone_number="+919944440002",
            password_hash=hash_password("OtherPass123"),
            role="customer",
        )
        db.add_all([user1, user2])
        db.flush()

        db.add(
            UserProfile(
                user_id=user1.id,
                preferred_vehicle_category="Electric",
                preferred_fuel_type="Electric",
                preferred_rental_budget=Decimal("3000.00"),
                preferred_transmission="Automatic",
                loyalty_tier="Gold",
                total_loyalty_points=450,
            )
        )

        now = datetime.now(timezone.utc)
        b_active = Booking(
            booking_code="DE-2026-ACT1",
            user_id=user1.id,
            vehicle_id=3,
            pickup_location_id=2,
            return_location_id=2,
            pickup_datetime=now - timedelta(days=1),
            return_datetime=now + timedelta(days=1),
            driver_name="Divya Menon",
            driver_phone="+919944440001",
            driver_licence_number="KA032026000111",
            base_rental_amount=Decimal("4800.00"),
            total_amount=Decimal("5900.00"),
            status="Active",
        )
        b_upcoming = Booking(
            booking_code="DE-2026-UPC1",
            user_id=user1.id,
            vehicle_id=5,
            pickup_location_id=2,
            return_location_id=2,
            pickup_datetime=now + timedelta(days=10),
            return_datetime=now + timedelta(days=12),
            driver_name="Divya Menon",
            driver_phone="+919944440001",
            driver_licence_number="KA032026000111",
            base_rental_amount=Decimal("5200.00"),
            total_amount=Decimal("6400.00"),
            status="Confirmed",
        )
        b_past = Booking(
            booking_code="DE-2026-PAS1",
            user_id=user1.id,
            vehicle_id=4,
            pickup_location_id=1,
            return_location_id=1,
            pickup_datetime=now - timedelta(days=20),
            return_datetime=now - timedelta(days=18),
            driver_name="Divya Menon",
            driver_phone="+919944440001",
            driver_licence_number="KA032026000111",
            base_rental_amount=Decimal("3300.00"),
            total_amount=Decimal("4000.00"),
            status="Completed",
        )
        db.add_all([b_active, b_upcoming, b_past])
        db.flush()

        db.add(Favourite(user_id=user1.id, vehicle_id=5))
        db.add(
            Payment(
                booking_id=b_upcoming.id,
                user_id=user1.id,
                gateway="razorpay",
                transaction_id="pay_TestDash01",
                payment_method="UPI",
                amount=Decimal("6400.00"),
                status="Success",
            )
        )
        n1 = Notification(
            user_id=user1.id,
            title="Upcoming Pickup",
            message="Your Tata Nexon.ev pickup is scheduled soon.",
            notification_type="pickup_reminder",
            is_read=False,
        )
        n2 = Notification(
            user_id=user1.id,
            title="Gold Tier Unlocked",
            message="You earned Gold member benefits.",
            notification_type="loyalty",
            is_read=False,
        )
        n_other = Notification(
            user_id=user2.id,
            title="Private Alert",
            message="For user 2 only.",
            is_read=False,
        )
        db.add_all([n1, n2, n_other])
        db.commit()
        db.refresh(n1)
        db.refresh(n_other)

        tokens = {
            "user1": create_access_token(user1.id, "customer", test_settings),
            "user2": create_access_token(user2.id, "customer", test_settings),
            "n1_id": n1.id,
            "n_other_id": n_other.id,
        }
    finally:
        db.close()

    def override_get_db():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: test_settings

    with TestClient(app) as client:
        yield client, tokens

    app.dependency_overrides.clear()
    engine.dispose()


def test_customer_dashboard_aggregation_and_recommendations(dashboard_env) -> None:
    """Dashboard returns categorized bookings, favourites, payments, alerts, and top preference match."""
    client, tokens = dashboard_env

    assert client.get("/api/v1/dashboard/customer").status_code == 401

    res = client.get(
        "/api/v1/dashboard/customer",
        headers={"Authorization": f"Bearer {tokens['user1']}"},
    )
    assert res.status_code == 200
    data = res.json()["data"]

    assert data["user"]["full_name"] == "Divya Menon"
    assert data["profile"]["loyalty_tier"] == "Gold"
    assert len(data["current_bookings"]) == 1
    assert len(data["upcoming_reservations"]) == 1
    assert len(data["previous_rentals"]) == 1
    assert len(data["favourite_vehicles"]) == 1
    assert data["favourite_vehicles"][0]["id"] == 5
    assert len(data["payment_history"]) == 1
    assert data["unread_notifications_count"] == 2
    assert len(data["available_cars"]) > 0

    # Top recommendation should be Tata Nexon.ev (Electric, Automatic, <=3000)
    top_rec = data["recommended_vehicles"][0]
    assert top_rec["vehicle"]["id"] == 5
    assert top_rec["match_score"] >= 70


def test_notification_read_and_ownership_protection(dashboard_env) -> None:
    """Customers can mark their own notifications read and cannot touch others' alerts."""
    client, tokens = dashboard_env
    h1 = {"Authorization": f"Bearer {tokens['user1']}"}

    # Cannot mark another user's notification
    other_res = client.patch(
        f"/api/v1/dashboard/notifications/{tokens['n_other_id']}/read",
        headers=h1,
    )
    assert other_res.status_code == 404

    one_res = client.patch(
        f"/api/v1/dashboard/notifications/{tokens['n1_id']}/read",
        headers=h1,
    )
    assert one_res.status_code == 200
    assert one_res.json()["data"]["is_read"] is True

    all_res = client.post("/api/v1/dashboard/notifications/read-all", headers=h1)
    assert all_res.status_code == 200
    assert all_res.json()["data"]["updated_count"] == 1
