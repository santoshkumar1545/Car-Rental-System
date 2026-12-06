"""Phase 12 tests for inspections, loyalty, reminders, reviews, emergencies, predictions & weather."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock

import httpx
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
from app.models.vehicle import Vehicle
from app.utils.security import create_access_token, hash_password
from app.utils.seed_data import seed_catalog_data


@pytest.fixture()
def advanced_env(tmp_path: Path):
    """Isolated DB with seeded fleet, referrer + referee users, and active/upcoming/pending bookings."""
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

    test_settings = Settings(
        JWT_SECRET_KEY="unit-test-secret-key-at-least-32-characters-long",
        UPLOAD_DIR=str(tmp_path / "uploads"),
        INVOICE_DIR=str(tmp_path / "invoices"),
    )

    db: Session = TestingSession()
    try:
        seed_catalog_data(db)
        admin = User(
            full_name="Ops Lead",
            email="ops.lead@driveease.com",
            phone_number="+919977770001",
            password_hash=hash_password("AdminPass123"),
            role="admin",
        )
        referrer = User(
            full_name="Referrer User",
            email="ref@example.com",
            phone_number="+919977770002",
            password_hash=hash_password("RefPass123"),
            role="customer",
            referral_code="REF2026",
        )
        db.add_all([admin, referrer])
        db.flush()
        db.add(UserProfile(user_id=referrer.id, total_loyalty_points=0))

        cust = User(
            full_name="Arjun Verma",
            email="arjun@example.com",
            phone_number="+919977770003",
            password_hash=hash_password("ArjunPass123"),
            role="customer",
            referred_by_user_id=referrer.id,
        )
        db.add(cust)
        db.flush()
        db.add(
            UserProfile(
                user_id=cust.id,
                driving_licence_number="KA0120260003344",
                driving_licence_expiry=date.today() + timedelta(days=10),  # triggers expiry reminder
                total_loyalty_points=0,
            )
        )

        # Make vehicle 3 overdue for maintenance prediction
        v3 = db.get(Vehicle, 3)
        v3.odometer_km = 20500
        v3.next_service_due_km = 20000

        now = datetime.now(timezone.utc)
        b_active = Booking(
            booking_code="DE-2026-ADV1",
            user_id=cust.id,
            vehicle_id=1,
            pickup_location_id=1,
            return_location_id=1,
            pickup_datetime=now - timedelta(hours=18),
            return_datetime=now + timedelta(hours=6),  # triggers return reminder
            driver_name="Arjun Verma",
            driver_phone="+919977770003",
            driver_licence_number="KA0120260003344",
            base_rental_amount=Decimal("6800.00"),
            total_amount=Decimal("8000.00"),
            status="Active",
        )
        b_conf = Booking(
            booking_code="DE-2026-ADV2",
            user_id=cust.id,
            vehicle_id=2,
            pickup_location_id=2,
            return_location_id=2,
            pickup_datetime=now + timedelta(hours=10),  # triggers pickup reminder
            return_datetime=now + timedelta(days=2),
            driver_name="Arjun Verma",
            driver_phone="+919977770003",
            driver_licence_number="KA0120260003344",
            base_rental_amount=Decimal("7200.00"),
            total_amount=Decimal("7200.00"),
            status="Confirmed",
        )
        b_pend = Booking(
            booking_code="DE-2026-ADV3",
            user_id=cust.id,
            vehicle_id=4,
            pickup_location_id=1,
            return_location_id=1,
            pickup_datetime=now + timedelta(hours=24),  # triggers payment due reminder
            return_datetime=now + timedelta(days=3),
            driver_name="Arjun Verma",
            driver_phone="+919977770003",
            driver_licence_number="KA0120260003344",
            base_rental_amount=Decimal("3300.00"),
            total_amount=Decimal("3300.00"),
            status="Pending",
        )
        db.add_all([b_active, b_conf, b_pend])
        db.commit()
        db.refresh(admin)
        db.refresh(referrer)
        db.refresh(cust)
        db.refresh(b_active)

        tokens = {
            "admin": create_access_token(admin.id, "admin", test_settings),
            "cust": create_access_token(cust.id, "customer", test_settings),
            "ref": create_access_token(referrer.id, "customer", test_settings),
            "active_booking_id": b_active.id,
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
        yield client, test_settings, tokens

    app.dependency_overrides.clear()
    engine.dispose()


def test_digital_inspection_photo_and_pdf_report(advanced_env) -> None:
    """Inspection records condition, uploads photo, updates odometer, and streams PDF report."""
    client, _settings, tokens = advanced_env
    cust_h = {"Authorization": f"Bearer {tokens['cust']}"}
    b_id = tokens["active_booking_id"]

    insp_res = client.post(
        "/api/v1/advanced/inspections",
        json={
            "booking_id": b_id,
            "inspection_type": "pickup",
            "odometer_reading": 14500,
            "fuel_level_percent": 95,
            "exterior_condition": "Good",
            "interior_condition": "Excellent",
            "scratches_damages_notes": "Small scuff on rear bumper",
            "checklist_json": {"tyres_ok": True, "lights_ok": True},
        },
        headers=cust_h,
    )
    assert insp_res.status_code == 201
    insp_id = insp_res.json()["data"]["id"]

    photo_res = client.post(
        f"/api/v1/advanced/inspections/{insp_id}/images",
        files={"file": ("bumper.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
        data={"caption": "Rear bumper"},
        headers=cust_h,
    )
    assert photo_res.status_code == 201

    pdf_res = client.get(f"/api/v1/advanced/inspections/{insp_id}/pdf", headers=cust_h)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")


def test_loyalty_referral_reviews_and_emergencies(advanced_env) -> None:
    """Completing trip awards loyalty & referral points, unlocks reviews, and emergencies resolve."""
    client, _settings, tokens = advanced_env
    cust_h = {"Authorization": f"Bearer {tokens['cust']}"}
    ref_h = {"Authorization": f"Bearer {tokens['ref']}"}
    admin_h = {"Authorization": f"Bearer {tokens['admin']}"}
    b_id = tokens["active_booking_id"]

    # Emergency allowed while booking is Active
    em_res = client.post(
        "/api/v1/advanced/emergencies",
        json={
            "booking_id": b_id,
            "issue_type": "flat_tire",
            "location_text": "NH-44 Devanahalli Toll",
            "description": "Rear left tyre punctured.",
        },
        headers=cust_h,
    )
    assert em_res.status_code == 201
    em_id = em_res.json()["data"]["id"]

    # Admin resolves emergency
    upd_em = client.patch(
        f"/api/v1/advanced/emergencies/{em_id}",
        json={"status": "Resolved", "assigned_responder": "Unit-7"},
        headers=admin_h,
    )
    assert upd_em.status_code == 200
    assert upd_em.json()["data"]["status"] == "Resolved"

    # Review blocked before completion
    early_rev = client.post(
        "/api/v1/advanced/reviews",
        json={"booking_id": b_id, "rating": 5, "title": "Early"},
        headers=cust_h,
    )
    assert early_rev.status_code == 400

    # Admin completes booking -> awards loyalty + referral points
    comp = client.patch(
        f"/api/v1/bookings/{b_id}/status",
        json={"status": "Completed"},
        headers=admin_h,
    )
    assert comp.status_code == 200

    cust_loy = client.get("/api/v1/advanced/loyalty/me", headers=cust_h).json()["data"]
    assert cust_loy["total_loyalty_points"] == 80  # 8000 // 100

    ref_loy = client.get("/api/v1/advanced/loyalty/me", headers=ref_h).json()["data"]
    assert ref_loy["total_loyalty_points"] == 250  # referral bonus

    # Review succeeds after completion and updates vehicle rating
    ok_rev = client.post(
        "/api/v1/advanced/reviews",
        json={"booking_id": b_id, "rating": 5, "title": "Excellent SUV", "comment": "Smooth drive."},
        headers=cust_h,
    )
    assert ok_rev.status_code == 201
    car_detail = client.get("/api/v1/vehicles/1").json()["data"]
    assert float(car_detail["average_rating"]) == 5.0
    assert car_detail["total_reviews"] == 1


def test_maintenance_predictions_smart_reminders_and_weather(advanced_env, monkeypatch) -> None:
    """Maintenance prediction flags overdue cars; reminders deduplicate; weather uses API when set."""
    client, settings, tokens = advanced_env
    admin_h = {"Authorization": f"Bearer {tokens['admin']}"}

    preds = client.get("/api/v1/advanced/maintenance-predictions", headers=admin_h)
    assert preds.status_code == 200
    assert preds.json()["data"][0]["urgency"] == "Overdue"
    assert preds.json()["data"][0]["vehicle_id"] == 3

    # First reminder dispatch creates all 4 reminder types
    rem1 = client.post("/api/v1/advanced/reminders/dispatch", headers=admin_h)
    assert rem1.status_code == 200
    d1 = rem1.json()["data"]
    assert d1["pickup_reminders"] == 1
    assert d1["return_reminders"] == 1
    assert d1["payment_reminders"] == 1
    assert d1["licence_expiry_reminders"] == 1

    # Second dispatch creates 0 duplicates
    rem2 = client.post("/api/v1/advanced/reminders/dispatch", headers=admin_h)
    assert rem2.json()["data"]["total_created"] == 0

    # Unconfigured weather returns configured=False cleanly
    w_unconf = client.get("/api/v1/advanced/weather-suggestions", params={"city": "Bengaluru"})
    assert w_unconf.status_code == 200
    assert w_unconf.json()["data"]["configured"] is False

    # Configured weather queries OpenWeather & recommends SUVs for rain
    settings.OPENWEATHER_API_KEY = "test_openweather_key"
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "weather": [{"main": "Rain"}],
        "main": {"temp": 22.5, "humidity": 88},
    }
    monkeypatch.setattr(httpx, "get", lambda *_args, **_kwargs: mock_resp)

    w_rain = client.get("/api/v1/advanced/weather-suggestions", params={"city": "Mumbai"})
    assert w_rain.status_code == 200
    w_data = w_rain.json()["data"]
    assert w_data["configured"] is True
    assert w_data["condition"] == "Rain"
    assert "SUV" in w_data["recommended_categories"]
