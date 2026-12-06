"""Phase 7 tests for dynamic pricing engine, admin pricing rules, and trip cost calculator."""
from datetime import date, datetime, timedelta, timezone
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
from app.models.pricing import PricingRule
from app.models.user import User
from app.utils.security import create_access_token, hash_password
from app.utils.seed_data import seed_catalog_data


@pytest.fixture()
def pricing_env():
    """Isolated DB with seeded vehicles, rules, admin, and customer tokens."""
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
        admin = User(
            full_name="Pricing Admin",
            email="pricing.admin@driveease.com",
            phone_number="+919922220001",
            password_hash=hash_password("AdminPass123"),
            role="admin",
        )
        cust = User(
            full_name="Karthik Iyer",
            email="karthik@example.com",
            phone_number="+919922220002",
            password_hash=hash_password("KarthikPass123"),
            role="customer",
        )
        db.add_all([admin, cust])
        db.commit()
        db.refresh(admin)
        db.refresh(cust)

        tokens = {
            "admin": create_access_token(admin.id, "admin", test_settings),
            "customer": create_access_token(cust.id, "customer", test_settings),
            "cust_id": cust.id,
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
        yield client, TestingSession, tokens

    app.dependency_overrides.clear()
    engine.dispose()


def test_admin_pricing_rule_management_and_rbac(pricing_env) -> None:
    """Admins can create/toggle/delete pricing rules; customers are rejected with 403."""
    client, _session_cls, tokens = pricing_env
    cust_h = {"Authorization": f"Bearer {tokens['customer']}"}
    admin_h = {"Authorization": f"Bearer {tokens['admin']}"}

    new_rule = {
        "name": "December Holiday Surge",
        "rule_type": "holiday",
        "multiplier": 1.20,
        "start_date": "2026-12-24",
        "end_date": "2027-01-02",
        "priority": 5,
        "description": "Peak year-end holiday pricing.",
    }

    assert client.post("/api/v1/pricing/rules", json=new_rule, headers=cust_h).status_code == 403

    created = client.post("/api/v1/pricing/rules", json=new_rule, headers=admin_h)
    assert created.status_code == 201
    rule_id = created.json()["data"]["id"]

    toggled = client.patch(f"/api/v1/pricing/rules/{rule_id}/toggle", headers=admin_h)
    assert toggled.status_code == 200
    assert toggled.json()["data"]["is_active"] is False

    deleted = client.delete(f"/api/v1/pricing/rules/{rule_id}", headers=admin_h)
    assert deleted.status_code == 200


def test_dynamic_pricing_weekend_duration_advance_and_demand(pricing_env) -> None:
    """Quote applies weekend surge, long-stay discount, early-bird, and high-demand surge."""
    client, session_cls, tokens = pricing_env

    # Add an early_bird and high_demand rule
    db: Session = session_cls()
    try:
        db.add_all(
            [
                PricingRule(
                    name="Early Bird 14d",
                    rule_type="early_bird",
                    multiplier=Decimal("0.950"),
                    min_advance_days=14,
                    priority=15,
                ),
                PricingRule(
                    name="High Demand Surge",
                    rule_type="high_demand",
                    multiplier=Decimal("1.100"),
                    priority=12,
                ),
            ]
        )
        # Book vehicle 2 in SUV category (2 SUVs total -> 50% utilization triggers high_demand)
        pickup_future = datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc)  # Friday (weekend)
        return_future = pickup_future + timedelta(days=7)
        db.add(
            Booking(
                booking_code="DE-2026-DEMAND1",
                user_id=tokens["cust_id"],
                vehicle_id=2,
                pickup_location_id=2,
                return_location_id=2,
                pickup_datetime=pickup_future,
                return_datetime=return_future,
                driver_name="Karthik Iyer",
                driver_phone="+919922220002",
                driver_licence_number="KA012026445566",
                base_rental_amount=Decimal("25200.00"),
                total_amount=Decimal("25200.00"),
                status="Confirmed",
            )
        )
        db.commit()
    finally:
        db.close()

    res = client.post(
        "/api/v1/pricing/quote",
        json={
            "vehicle_id": 1,
            "pickup_datetime": "2026-12-25T10:00:00Z",
            "return_datetime": "2027-01-01T10:00:00Z",
            "insurance_selected": True,
        },
    )
    assert res.status_code == 200
    quote = res.json()["data"]
    assert quote["rental_days"] == 7
    assert quote["weekend_days"] >= 3
    assert quote["demand_utilization_percent"] == 50.0
    rule_types = {r["rule_type"] for r in quote["applied_rules"]}
    assert {"weekend", "long_duration", "early_bird", "high_demand"}.issubset(rule_types)


def test_trip_cost_calculator_manual_and_geopy_hub_distance(pricing_env) -> None:
    """Trip calculator distinguishes estimates from fixed charges and uses Geopy for hub distances."""
    client, _session_cls, _tokens = pricing_env

    manual = client.post(
        "/api/v1/pricing/trip-calculator",
        json={
            "vehicle_id": 3,
            "starting_location": "Bengaluru",
            "destination": "Mysuru",
            "estimated_distance_km": 300,
            "rental_days": 3,
            "fuel_type": "Hybrid",
            "expected_mileage_kmpl": 20,
            "insurance_selected": True,
        },
    )
    assert manual.status_code == 200
    m_data = manual.json()["data"]
    assert m_data["is_estimate"] is True
    assert "ESTIMATE ONLY" in m_data["disclaimer"]
    assert m_data["distance_source"] == "user_input"
    assert float(m_data["estimated_fuel_units"]) == 15.0  # 300 / 20
    assert float(m_data["rental_charges"]) == 7200.0  # 3 * 2400

    geopy_res = client.post(
        "/api/v1/pricing/trip-calculator",
        json={
            "vehicle_id": 1,
            "starting_location": "Bengaluru Airport",
            "destination": "Mumbai Bandra",
            "starting_location_id": 1,
            "destination_location_id": 3,
            "rental_days": 4,
            "fuel_type": "Diesel",
            "expected_mileage_kmpl": 16,
            "insurance_selected": False,
        },
    )
    assert geopy_res.status_code == 200
    g_data = geopy_res.json()["data"]
    assert g_data["distance_source"] == "geopy_hub_coordinates"
    assert float(g_data["estimated_distance_km"]) > 800.0
