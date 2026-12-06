"""Phase 8 tests for Razorpay test-mode verification, refunds, PDF invoices, and agreements."""
from datetime import datetime, timedelta, timezone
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
from app.main import app
from app.models.user import User
from app.utils.security import create_access_token, hash_password
from app.utils.seed_data import seed_catalog_data


@pytest.fixture()
def payment_env(tmp_path: Path):
    """Isolated DB with seeded fleet, customer booking, and Razorpay test config."""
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
        INVOICE_DIR=str(tmp_path / "invoices"),
        UPLOAD_DIR=str(tmp_path / "uploads"),
        RAZORPAY_KEY_ID="",
        RAZORPAY_KEY_SECRET="",
    )

    db: Session = TestingSession()
    try:
        seed_catalog_data(db)
        admin = User(
            full_name="Finance Admin",
            email="finance.admin@driveease.com",
            phone_number="+919933330001",
            password_hash=hash_password("AdminPass123"),
            role="admin",
        )
        cust = User(
            full_name="Sneha Kulkarni",
            email="sneha@example.com",
            phone_number="+919933330002",
            password_hash=hash_password("SnehaPass123"),
            role="customer",
        )
        db.add_all([admin, cust])
        db.commit()
        db.refresh(admin)
        db.refresh(cust)

        tokens = {
            "admin": create_access_token(admin.id, "admin", test_settings),
            "customer": create_access_token(cust.id, "customer", test_settings),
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


def _create_pending_booking(client: TestClient, token: str) -> dict:
    base_now = datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc)
    res = client.post(
        "/api/v1/bookings",
        json={
            "vehicle_id": 3,
            "pickup_location_id": 2,
            "return_location_id": 2,
            "pickup_datetime": base_now.isoformat(),
            "return_datetime": (base_now + timedelta(days=2)).isoformat(),
            "driver_name": "Sneha Kulkarni",
            "driver_phone": "+919933330002",
            "driver_licence_number": "KA032026990011",
            "insurance_selected": True,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 201
    return res.json()["data"]


def test_razorpay_unconfigured_returns_503_and_records_failure(payment_env) -> None:
    """Payment creation never fakes success when gateway keys are absent."""
    client, _settings, tokens = payment_env
    booking = _create_pending_booking(client, tokens["customer"])
    headers = {"Authorization": f"Bearer {tokens['customer']}"}

    unconf = client.post(
        "/api/v1/payments/create-order",
        json={"booking_id": booking["id"], "payment_method": "UPI"},
        headers=headers,
    )
    assert unconf.status_code == 503

    fail_rec = client.post(
        "/api/v1/payments/record-failure",
        json={"booking_id": booking["id"], "failure_reason": "UPI timeout"},
        headers=headers,
    )
    assert fail_rec.status_code == 200
    assert fail_rec.json()["data"]["status"] == "Failed"


def test_razorpay_hmac_verification_pdf_invoice_agreement_and_refund(
    payment_env, monkeypatch
) -> None:
    """Valid HMAC confirms booking & generates PDFs; tampered signature fails; admin can refund."""
    client, settings, tokens = payment_env
    settings.RAZORPAY_KEY_ID = "rzp_test_driveease123"
    settings.RAZORPAY_KEY_SECRET = "test_secret_key_for_hmac"

    booking = _create_pending_booking(client, tokens["customer"])
    cust_h = {"Authorization": f"Bearer {tokens['customer']}"}
    admin_h = {"Authorization": f"Bearer {tokens['admin']}"}

    def fake_httpx_post(url: str, **_kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        if url.endswith("/v1/orders"):
            mock_resp.json.return_value = {"id": "order_RPTest001"}
        elif "/refund" in url:
            mock_resp.json.return_value = {"id": "rfnd_RPTest001"}
        return mock_resp

    monkeypatch.setattr(httpx, "post", fake_httpx_post)

    # 1. Create order
    order_res = client.post(
        "/api/v1/payments/create-order",
        json={"booking_id": booking["id"], "payment_method": "Credit Card"},
        headers=cust_h,
    )
    assert order_res.status_code == 200
    order = order_res.json()["data"]
    assert order["order_id"] == "order_RPTest001"

    # 2. Tampered signature rejected
    bad_verify = client.post(
        "/api/v1/payments/verify",
        json={
            "booking_id": booking["id"],
            "razorpay_order_id": "order_RPTest001",
            "razorpay_payment_id": "pay_RPTest001",
            "razorpay_signature": "tampered_signature_000000",
        },
        headers=cust_h,
    )
    assert bad_verify.status_code == 400

    # 3. Genuine HMAC-SHA256 signature accepted
    valid_sig = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode("utf-8"),
        b"order_RPTest001|pay_RPTest001",
        hashlib.sha256,
    ).hexdigest()

    ok_verify = client.post(
        "/api/v1/payments/verify",
        json={
            "booking_id": booking["id"],
            "razorpay_order_id": "order_RPTest001",
            "razorpay_payment_id": "pay_RPTest001",
            "razorpay_signature": valid_sig,
            "payment_method": "Credit Card",
        },
        headers=cust_h,
    )
    assert ok_verify.status_code == 200
    payment = ok_verify.json()["data"]
    assert payment["status"] == "Success"
    assert payment["transaction_id"] == "pay_RPTest001"

    # Booking automatically transitioned to Confirmed
    b_res = client.get(f"/api/v1/bookings/{booking['id']}", headers=cust_h)
    assert b_res.json()["data"]["status"] == "Confirmed"

    # 4. Invoice PDF and Digital Rental Agreement PDF stream cleanly
    inv_pdf = client.get(f"/api/v1/payments/invoices/{booking['id']}/pdf", headers=cust_h)
    assert inv_pdf.status_code == 200
    assert inv_pdf.headers["content-type"] == "application/pdf"
    assert inv_pdf.content.startswith(b"%PDF-")

    agr_pdf = client.get(f"/api/v1/payments/agreements/{booking['id']}/pdf", headers=cust_h)
    assert agr_pdf.status_code == 200
    assert agr_pdf.headers["content-type"] == "application/pdf"
    assert agr_pdf.content.startswith(b"%PDF-")

    # 5. Customer blocked from issuing refund; admin succeeds
    assert (
        client.post(
            f"/api/v1/payments/{payment['id']}/refund",
            json={"notes": "test"},
            headers=cust_h,
        ).status_code
        == 403
    )

    refund_res = client.post(
        f"/api/v1/payments/{payment['id']}/refund",
        json={"notes": "Approved cancellation refund"},
        headers=admin_h,
    )
    assert refund_res.status_code == 200
    assert refund_res.json()["data"]["status"] == "Refunded"
    assert refund_res.json()["data"]["refund_reference_id"] == "rfnd_RPTest001"
