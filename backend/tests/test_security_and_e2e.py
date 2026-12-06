"""Phase 13 security hardening and end-to-end customer+admin lifecycle tests."""
from datetime import date, datetime, timedelta, timezone
import hashlib
import hmac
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
from app.main import app, create_app
from app.middleware.security import SlidingWindowRateLimiter
from app.models.user import User
from app.utils.sanitize import sanitize_text, validate_file_magic_bytes
from app.utils.security import create_access_token, hash_password
from app.utils.seed_data import seed_catalog_data


@pytest.fixture()
def e2e_env(tmp_path: Path):
    """Isolated end-to-end environment with seeded fleet and Razorpay test credentials."""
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
        JWT_SECRET_KEY="e2e-test-secret-key-at-least-32-characters-long",
        UPLOAD_DIR=str(tmp_path / "uploads"),
        INVOICE_DIR=str(tmp_path / "invoices"),
        RAZORPAY_KEY_ID="rzp_test_e2e123",
        RAZORPAY_KEY_SECRET="e2e_razorpay_secret",
    )

    db: Session = TestingSession()
    try:
        seed_catalog_data(db)
        admin = User(
            full_name="E2E Admin",
            email="e2e.admin@driveease.com",
            phone_number="+919988880001",
            password_hash=hash_password("AdminPass123"),
            role="admin",
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        admin_token = create_access_token(admin.id, "admin", test_settings)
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
        yield client, test_settings, admin_token

    app.dependency_overrides.clear()
    engine.dispose()


def test_security_headers_rate_limiter_sanitization_and_prod_guard(e2e_env) -> None:
    """Verify security headers, rate limiter, magic-byte file guard, and production secret check."""
    client, _settings, _admin_token = e2e_env

    # Security response headers present
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.headers["x-content-type-options"] == "nosniff"
    assert health.headers["x-frame-options"] == "DENY"
    assert health.headers["referrer-policy"] == "strict-origin-when-cross-origin"

    # Auth endpoints include Cache-Control: no-store
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "BadPassword1"},
    )
    assert bad_login.headers["cache-control"] == "no-store"

    # Rate limiter blocks after max_requests
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    assert limiter.is_allowed("1.2.3.4:/login")[0] is True
    assert limiter.is_allowed("1.2.3.4:/login")[0] is True
    allowed, retry = limiter.is_allowed("1.2.3.4:/login")
    assert allowed is False
    assert retry >= 1

    # Sanitization escapes HTML & magic byte check rejects spoofed executable bytes
    assert "&lt;script&gt;" in sanitize_text("<script>alert(1)</script>")
    assert validate_file_magic_bytes(b"MZ\x90\x00fake-exe", ".png") is False
    assert validate_file_magic_bytes(b"\x89PNG\r\n\x1a\nvalid", ".png") is True

    # Production mode rejects default secret
    with pytest.raises(ValueError):
        Settings(
            APP_ENV="production",
            JWT_SECRET_KEY="dev-only-change-this-secret-key-at-least-32-chars",
        ).validate_production_security()


def test_spoofed_magic_bytes_upload_rejected(e2e_env) -> None:
    """Uploading executable bytes disguised as licence.png must return 400."""
    client, _settings, _admin_token = e2e_env
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test User",
            "email": "spoof@example.com",
            "phone_number": "+919988880099",
            "password": "Password123",
        },
    )
    token = reg.json()["data"]["access_token"]
    res = client.post(
        "/api/v1/users/me/licence-upload",
        files={"file": ("spoof.png", b"MZ\x90\x00not-really-a-png", "image/png")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 400


def test_full_end_to_end_customer_and_admin_journey(e2e_env, monkeypatch) -> None:
    """Complete E2E journey from registration to checkout, PDF, inspection, completion & analytics."""
    client, settings, admin_token = e2e_env
    admin_h = {"Authorization": f"Bearer {admin_token}"}

    # 1. Register & complete profile
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Kiran Deshmukh",
            "email": "kiran@example.com",
            "phone_number": "+919988880002",
            "password": "KiranPass123",
        },
    )
    assert reg.status_code == 201
    cust_token = reg.json()["data"]["access_token"]
    cust_h = {"Authorization": f"Bearer {cust_token}"}

    prof = client.put(
        "/api/v1/users/me/profile",
        json={
            "full_name": "Kiran Deshmukh",
            "phone_number": "+919988880002",
            "residential_address": "12 MG Road, Bengaluru",
            "city": "Bengaluru",
            "state": "Karnataka",
            "postal_code": "560001",
            "driving_licence_number": "KA012026998800",
            "driving_licence_expiry": (date.today() + timedelta(days=730)).isoformat(),
            "preferred_vehicle_category": "SUV",
            "preferred_fuel_type": "Diesel",
            "preferred_rental_budget": 4000,
            "preferred_transmission": "Automatic",
        },
        headers=cust_h,
    )
    assert prof.status_code == 200
    assert prof.json()["data"]["user"]["is_profile_completed"] is True

    # 2. Discover & compare vehicles
    cars = client.get("/api/v1/vehicles", params={"category": "suv"}).json()["data"]["items"]
    assert len(cars) == 2
    cmp_res = client.get(
        "/api/v1/vehicles/compare",
        params={"vehicle_ids": f"{cars[0]['id']},{cars[1]['id']}", "priority": "lowest_price"},
    )
    assert cmp_res.status_code == 200

    # 3. Create booking & pay via Razorpay HMAC verification
    pickup = datetime(2026, 12, 22, 10, 0, tzinfo=timezone.utc)
    ret = pickup + timedelta(days=2)

    booking = client.post(
        "/api/v1/bookings",
        json={
            "vehicle_id": 1,
            "pickup_location_id": 1,
            "return_location_id": 2,
            "pickup_datetime": pickup.isoformat(),
            "return_datetime": ret.isoformat(),
            "driver_name": "Kiran Deshmukh",
            "driver_phone": "+919988880002",
            "driver_licence_number": "KA012026998800",
            "insurance_selected": True,
        },
        headers=cust_h,
    ).json()["data"]

    mock_rp = MagicMock()
    mock_rp.status_code = 200
    mock_rp.json.return_value = {"id": "order_E2E_001"}
    monkeypatch.setattr(httpx, "post", lambda *_a, **_kw: mock_rp)

    order = client.post(
        "/api/v1/payments/create-order",
        json={"booking_id": booking["id"], "payment_method": "UPI"},
        headers=cust_h,
    ).json()["data"]

    sig = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode("utf-8"),
        f"{order['order_id']}|pay_E2E_001".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    verify = client.post(
        "/api/v1/payments/verify",
        json={
            "booking_id": booking["id"],
            "razorpay_order_id": order["order_id"],
            "razorpay_payment_id": "pay_E2E_001",
            "razorpay_signature": sig,
            "payment_method": "UPI",
        },
        headers=cust_h,
    )
    assert verify.status_code == 200

    # 4. Download Invoice & Agreement PDFs
    assert client.get(f"/api/v1/payments/invoices/{booking['id']}/pdf", headers=cust_h).content.startswith(b"%PDF-")
    assert client.get(f"/api/v1/payments/agreements/{booking['id']}/pdf", headers=cust_h).content.startswith(b"%PDF-")

    # 5. Pickup inspection + Admin marks Active + Emergency + Admin Completes + Review
    insp = client.post(
        "/api/v1/advanced/inspections",
        json={
            "booking_id": booking["id"],
            "inspection_type": "pickup",
            "odometer_reading": 14300,
            "fuel_level_percent": 100,
        },
        headers=cust_h,
    )
    assert insp.status_code == 201

    assert (
        client.patch(
            f"/api/v1/bookings/{booking['id']}/status",
            json={"status": "Active"},
            headers=admin_h,
        ).status_code
        == 200
    )

    em = client.post(
        "/api/v1/advanced/emergencies",
        json={
            "booking_id": booking["id"],
            "issue_type": "battery",
            "location_text": "Indiranagar 100ft Rd",
            "description": "Battery warning indicator lit.",
        },
        headers=cust_h,
    )
    assert em.status_code == 201

    assert (
        client.patch(
            f"/api/v1/bookings/{booking['id']}/status",
            json={"status": "Completed"},
            headers=admin_h,
        ).status_code
        == 200
    )

    rev = client.post(
        "/api/v1/advanced/reviews",
        json={"booking_id": booking["id"], "rating": 5, "title": "Reliable E2E Trip"},
        headers=cust_h,
    )
    assert rev.status_code == 201

    # 6. Admin Analytics reflects completed trip & revenue
    ana = client.get("/api/v1/admin/analytics", headers=admin_h).json()["data"]
    assert ana["completed_rentals"] == 1
    assert float(ana["total_revenue"]) > 0
