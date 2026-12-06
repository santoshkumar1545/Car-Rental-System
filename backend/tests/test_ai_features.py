"""Phase 11 tests for content-based AI recommendations and grounded Rental Assistant."""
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
from app.models.user import User, UserProfile
from app.utils.security import create_access_token, hash_password
from app.utils.seed_data import seed_catalog_data


@pytest.fixture()
def ai_env():
    """Isolated DB with seeded vehicles, user profile preferences, and booking history."""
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
        user = User(
            full_name="Siddharth Nair",
            email="sid@example.com",
            phone_number="+919966660001",
            password_hash=hash_password("SidPass123"),
            role="customer",
        )
        db.add(user)
        db.flush()
        db.add(
            UserProfile(
                user_id=user.id,
                preferred_vehicle_category="SUV",
                preferred_fuel_type="Hybrid",
                preferred_rental_budget=Decimal("4000.00"),
                preferred_transmission="Automatic",
            )
        )
        now = datetime.now(timezone.utc)
        db.add(
            Booking(
                booking_code="DE-2026-AIHIST",
                user_id=user.id,
                vehicle_id=2,  # Innova Hycross (SUV, Hybrid)
                pickup_location_id=2,
                return_location_id=2,
                pickup_datetime=now - timedelta(days=15),
                return_datetime=now - timedelta(days=12),
                driver_name="Siddharth Nair",
                driver_phone="+919966660001",
                driver_licence_number="KA0320260005544",
                base_rental_amount=Decimal("10800.00"),
                total_amount=Decimal("10800.00"),
                status="Completed",
            )
        )
        db.commit()
        db.refresh(user)
        token = create_access_token(user.id, "customer", test_settings)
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
        yield client, token

    app.dependency_overrides.clear()
    engine.dispose()


def test_content_based_recommendations_with_passengers_and_history(ai_env) -> None:
    """6-passenger family trip recommends 7-seater SUVs and incorporates user history."""
    client, token = ai_env

    # Anonymous 6-passenger family trip
    anon_res = client.post(
        "/api/v1/ai/recommendations",
        json={"passengers": 6, "purpose": "family_trip"},
    )
    assert anon_res.status_code == 200
    anon_data = anon_res.json()["data"]
    assert anon_data["used_profile_preferences"] is False
    assert len(anon_data["recommendations"]) == 2
    assert all(r["vehicle"]["seating_capacity"] >= 6 for r in anon_data["recommendations"])

    # Authenticated user boosts Hybrid SUV from profile + booking history
    auth_res = client.post(
        "/api/v1/ai/recommendations",
        json={"passengers": 6, "purpose": "family_trip"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert auth_res.status_code == 200
    auth_data = auth_res.json()["data"]
    assert auth_data["used_profile_preferences"] is True
    assert auth_data["used_booking_history"] is True
    assert auth_data["recommendations"][0]["vehicle"]["brand"] == "Toyota"


def test_ai_rental_assistant_grounded_in_live_inventory(ai_env) -> None:
    """Assistant parses natural language and returns only real database vehicles & prices."""
    client, _token = ai_env

    # Prompt from specification
    res1 = client.post(
        "/api/v1/ai/assistant",
        json={"message": "I need a car for a family trip with five people under ₹3,000 per day."},
    )
    assert res1.status_code == 200
    d1 = res1.json()["data"]
    assert d1["parsed_constraints"]["passengers"] == 5
    assert float(d1["parsed_constraints"]["max_budget"]) == 3000.0
    assert d1["parsed_constraints"]["purpose"] == "family_trip"
    assert d1["exact_match_count"] >= 1
    for rec in d1["recommended_vehicles"]:
        assert rec["vehicle"]["seating_capacity"] >= 5
        assert float(rec["vehicle"]["daily_rate"]) <= 3000.0

    # Specific city + powertrain + transmission
    res2 = client.post(
        "/api/v1/ai/assistant",
        json={"message": "Automatic electric car in Bengaluru under ₹3,000 per day"},
    )
    assert res2.status_code == 200
    d2 = res2.json()["data"]
    assert d2["parsed_constraints"]["city"] == "Bengaluru"
    assert d2["parsed_constraints"]["transmission"] == "Automatic"
    assert d2["exact_match_count"] == 1
    assert d2["recommended_vehicles"][0]["vehicle"]["brand"] == "Tata"

    # Impossible budget returns 0 exact matches honestly without inventing cars
    res3 = client.post(
        "/api/v1/ai/assistant",
        json={"message": "7 seater luxury car under ₹1,000 per day"},
    )
    assert res3.status_code == 200
    assert res3.json()["data"]["exact_match_count"] == 0
    assert "No available vehicle matched" in res3.json()["data"]["reply"]
