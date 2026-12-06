"""Phase 3 tests for authentication, JWT, email verification, password reset, OAuth, RBAC, and profiles."""
from datetime import date, timedelta
from pathlib import Path
from typing import Dict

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
from app.services import auth_service
from app.utils.security import hash_password


@pytest.fixture()
def test_client(tmp_path: Path):
    """Provide a TestClient backed by an isolated in-memory SQLite DB and temp upload dir."""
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
        GOOGLE_CLIENT_ID="",
    )

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    def override_get_settings() -> Settings:
        return test_settings

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings

    with TestClient(app) as client:
        yield client, TestingSession, test_settings

    app.dependency_overrides.clear()
    engine.dispose()


def _register_payload(email: str = "aarav@example.com", phone: str = "+919876543210") -> Dict:
    return {
        "full_name": "Aarav Sharma",
        "email": email,
        "phone_number": phone,
        "password": "Password123",
    }


def test_register_login_refresh_and_logout(test_client) -> None:
    """User can register, login, refresh token, and logout without exposing password_hash."""
    client, _session_cls, _settings = test_client

    reg_res = client.post("/api/v1/auth/register", json=_register_payload())
    assert reg_res.status_code == 201
    reg_data = reg_res.json()["data"]
    assert reg_data["user"]["email"] == "aarav@example.com"
    assert reg_data["user"]["is_profile_completed"] is False
    assert reg_data["user"]["is_email_verified"] is False
    assert "password_hash" not in reg_data["user"]

    # Duplicate email blocked
    dup_res = client.post(
        "/api/v1/auth/register",
        json=_register_payload(phone="+919876543299"),
    )
    assert dup_res.status_code == 409

    # Wrong password rejected
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "aarav@example.com", "password": "WrongPassword1"},
    )
    assert bad_login.status_code == 401

    # Valid login succeeds
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "aarav@example.com", "password": "Password123"},
    )
    assert login_res.status_code == 200
    tokens = login_res.json()["data"]

    # Refresh fails if access token is passed instead of refresh token
    bad_refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["access_token"]},
    )
    assert bad_refresh.status_code == 401

    # Valid refresh token yields new pair
    refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_res.status_code == 200
    new_access = refresh_res.json()["data"]["access_token"]

    # Logout requires valid Bearer token
    logout_res = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {new_access}"},
    )
    assert logout_res.status_code == 200


def test_email_verification_and_password_reset_flow(test_client, monkeypatch) -> None:
    """Verification and password reset tokens validate properly and update credentials."""
    client, _session_cls, _settings = test_client
    captured: Dict[str, str] = {}

    def fake_send_verify(_email, _name, token, _settings):
        captured["verify_token"] = token
        return {"sent": True, "reason": "captured"}

    def fake_send_reset(_email, _name, token, _settings):
        captured["reset_token"] = token
        return {"sent": True, "reason": "captured"}

    monkeypatch.setattr(auth_service, "send_verification_email", fake_send_verify)
    monkeypatch.setattr(auth_service, "send_password_reset_email", fake_send_reset)

    reg_res = client.post("/api/v1/auth/register", json=_register_payload())
    assert reg_res.status_code == 201
    assert "verify_token" in captured

    # Invalid token rejected
    bad_verify = client.post("/api/v1/auth/verify-email", json={"token": "invalid-token-12345"})
    assert bad_verify.status_code == 400

    # Valid verification token marks email verified
    ok_verify = client.post(
        "/api/v1/auth/verify-email",
        json={"token": captured["verify_token"]},
    )
    assert ok_verify.status_code == 200
    assert ok_verify.json()["data"]["is_email_verified"] is True

    # Forgot password (non-existent email still returns 200 without leaking)
    unknown_forgot = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "nobody@example.com"},
    )
    assert unknown_forgot.status_code == 200

    # Forgot password for existing user sends reset token
    forgot_res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "aarav@example.com"},
    )
    assert forgot_res.status_code == 200
    assert "reset_token" in captured

    reset_res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": captured["reset_token"], "new_password": "NewPassword456"},
    )
    assert reset_res.status_code == 200

    # Old password no longer works; new password works
    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "aarav@example.com", "password": "Password123"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "aarav@example.com", "password": "NewPassword456"},
    )
    assert new_login.status_code == 200


def test_google_oauth_unconfigured_and_verified(test_client, monkeypatch) -> None:
    """Google config reflects availability, returns 503 when unconfigured, and succeeds when verified."""
    client, _session_cls, settings = test_client

    cfg_before = client.get("/api/v1/auth/google/config")
    assert cfg_before.status_code == 200
    assert cfg_before.json()["data"] == {"enabled": False, "client_id": None}

    unconfigured = client.post(
        "/api/v1/auth/google",
        json={"id_token": "mock-google-id-token-123456"},
    )
    assert unconfigured.status_code == 503

    settings.GOOGLE_CLIENT_ID = "test-google-client-id"
    cfg_after = client.get("/api/v1/auth/google/config")
    assert cfg_after.status_code == 200
    assert cfg_after.json()["data"] == {
        "enabled": True,
        "client_id": "test-google-client-id",
    }
    monkeypatch.setattr(
        auth_service,
        "verify_google_id_token",
        lambda _token, _s: {
            "sub": "google-sub-999",
            "email": "priya.google@example.com",
            "name": "Priya Nair",
            "email_verified": "true",
        },
    )

    ok_google = client.post(
        "/api/v1/auth/google",
        json={"id_token": "valid-google-id-token-123456"},
    )
    assert ok_google.status_code == 200
    user_data = ok_google.json()["data"]["user"]
    assert user_data["auth_provider"] == "google"
    assert user_data["is_email_verified"] is True
    assert user_data["is_profile_completed"] is False


def test_profile_completion_update_and_licence_upload(test_client) -> None:
    """Authenticated user can complete profile, update it, and upload valid licence files."""
    client, _session_cls, _settings = test_client

    reg = client.post("/api/v1/auth/register", json=_register_payload())
    token = reg.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Expired driving licence rejected
    expired_payload = {
        "full_name": "Aarav Sharma",
        "phone_number": "+919876543210",
        "residential_address": "42 Indiranagar 100ft Rd",
        "city": "Bengaluru",
        "state": "Karnataka",
        "postal_code": "560038",
        "driving_licence_number": "KA0120260001122",
        "driving_licence_expiry": (date.today() - timedelta(days=5)).isoformat(),
        "preferred_vehicle_category": "SUV",
        "preferred_fuel_type": "Diesel",
        "preferred_rental_budget": 3500,
        "preferred_transmission": "Automatic",
    }
    bad_profile = client.put("/api/v1/users/me/profile", json=expired_payload, headers=headers)
    assert bad_profile.status_code == 422

    # Valid profile completion succeeds
    valid_payload = {
        **expired_payload,
        "driving_licence_expiry": (date.today() + timedelta(days=365)).isoformat(),
    }
    ok_profile = client.put("/api/v1/users/me/profile", json=valid_payload, headers=headers)
    assert ok_profile.status_code == 200
    data = ok_profile.json()["data"]
    assert data["user"]["is_profile_completed"] is True
    assert data["profile"]["driving_licence_number"] == "KA0120260001122"
    assert data["profile"]["preferred_vehicle_category"] == "SUV"

    # Disallowed file extension rejected
    bad_upload = client.post(
        "/api/v1/users/me/licence-upload",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
        headers=headers,
    )
    assert bad_upload.status_code == 400

    # Valid PNG licence upload succeeds
    ok_upload = client.post(
        "/api/v1/users/me/licence-upload",
        files={"file": ("licence.png", b"\x89PNG\r\n\x1a\nfake-png-bytes", "image/png")},
        headers=headers,
    )
    assert ok_upload.status_code == 200
    assert ok_upload.json()["data"]["driving_licence_doc_url"].startswith("/uploads/licences/")


def test_role_based_access_control(test_client) -> None:
    """Admin-only endpoints deny customer tokens (403) and allow admin tokens (200)."""
    client, session_cls, _settings = test_client

    reg = client.post("/api/v1/auth/register", json=_register_payload())
    customer_token = reg.json()["data"]["access_token"]

    denied = client.get(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {customer_token}"},
    )
    assert denied.status_code == 403

    # Create admin user in DB and log in
    db: Session = session_cls()
    try:
        admin = User(
            full_name="System Admin",
            email="admin@driveease.com",
            phone_number="+919999999999",
            password_hash=hash_password("AdminPass123"),
            role="admin",
            is_active=True,
            is_email_verified=True,
            is_profile_completed=True,
        )
        db.add(admin)
        db.commit()
    finally:
        db.close()

    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@driveease.com", "password": "AdminPass123"},
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["data"]["access_token"]

    allowed = client.get(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert allowed.status_code == 200
    assert len(allowed.json()["data"]) == 2
