"""Phase 4 tests for vehicle management, discovery, image uploads, and favourites."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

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
from app.models.engagement import Review
from app.models.user import User
from app.utils.security import create_access_token, hash_password
from app.utils.seed_data import seed_catalog_data, seed_extended_fleet_data


@pytest.fixture()
def vehicle_test_env(tmp_path: Path):
    """Set up an isolated DB, seeded catalog, and admin/customer tokens."""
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
    )

    db: Session = TestingSession()
    try:
        seed_catalog_data(db)
        admin = User(
            full_name="Fleet Admin",
            email="fleet.admin@driveease.com",
            phone_number="+919900000001",
            password_hash=hash_password("AdminPass123"),
            role="admin",
            is_active=True,
            is_email_verified=True,
            is_profile_completed=True,
        )
        customer = User(
            full_name="Meera Nair",
            email="meera@example.com",
            phone_number="+919900000002",
            password_hash=hash_password("Customer123"),
            role="customer",
            is_active=True,
            is_email_verified=True,
            is_profile_completed=True,
        )
        db.add_all([admin, customer])
        db.commit()
        db.refresh(admin)
        db.refresh(customer)
        admin_token = create_access_token(admin.id, admin.role, test_settings)
        customer_token = create_access_token(customer.id, customer.role, test_settings)
    finally:
        db.close()

    def override_get_db():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()

    def override_get_settings() -> Settings:
        return test_settings

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings

    with TestClient(app) as client:
        yield client, TestingSession, admin_token, customer_token

    app.dependency_overrides.clear()
    engine.dispose()


def test_seed_is_idempotent_and_lookups_work(vehicle_test_env) -> None:
    """Seed helper is idempotent and categories/locations endpoints return data."""
    client, session_cls, _admin_tok, _cust_tok = vehicle_test_env

    db = session_cls()
    try:
        second = seed_catalog_data(db)
        assert second["vehicles_added"] == 0
    finally:
        db.close()

    cats = client.get("/api/v1/vehicles/categories")
    assert cats.status_code == 200
    assert len(cats.json()["data"]) == 5

    locs = client.get("/api/v1/vehicles/locations")
    assert locs.status_code == 200
    assert len(locs.json()["data"]) == 3


def test_extended_fleet_seed_adds_12_cars_idempotently(vehicle_test_env) -> None:
    """Extended fleet seeder expands catalog to 18 vehicles and 4 hubs idempotently."""
    client, session_cls, _admin_tok, _cust_tok = vehicle_test_env
    db = session_cls()
    try:
        first = seed_extended_fleet_data(db)
        assert first["vehicles_added"] == 12
        second = seed_extended_fleet_data(db)
        assert second["vehicles_added"] == 0
    finally:
        db.close()

    all_res = client.get("/api/v1/vehicles", params={"page_size": 50})
    assert all_res.status_code == 200
    assert all_res.json()["data"]["total"] == 18

    locs = client.get("/api/v1/vehicles/locations")
    assert locs.status_code == 200
    assert len(locs.json()["data"]) == 4


def test_public_vehicle_discovery_and_detail_with_reviews(vehicle_test_env) -> None:
    """Public discovery lists vehicles and detail endpoint includes specs & reviews."""
    client, session_cls, _admin_tok, _cust_tok = vehicle_test_env

    all_res = client.get("/api/v1/vehicles")
    assert all_res.status_code == 200
    payload = all_res.json()["data"]
    assert payload["total"] == 6

    suv_res = client.get("/api/v1/vehicles", params={"category": "suv", "search": "XUV700"})
    assert suv_res.status_code == 200
    assert suv_res.json()["data"]["total"] == 1
    car_id = suv_res.json()["data"]["items"][0]["id"]

    # Attach a verified review to confirm detail endpoint returns reviews
    db = session_cls()
    try:
        now = datetime.now(timezone.utc)
        booking = Booking(
            booking_code="DE-2026-REV1",
            user_id=2,
            vehicle_id=car_id,
            pickup_location_id=1,
            return_location_id=1,
            pickup_datetime=now - timedelta(days=5),
            return_datetime=now - timedelta(days=2),
            driver_name="Meera Nair",
            driver_phone="+919900000002",
            driver_licence_number="KA012026998877",
            base_rental_amount=Decimal("6800.00"),
            total_amount=Decimal("6800.00"),
            status="Completed",
        )
        db.add(booking)
        db.flush()
        db.add(
            Review(
                user_id=2,
                vehicle_id=car_id,
                booking_id=booking.id,
                rating=5,
                title="Great highway SUV",
                comment="Clean car and smooth pickup.",
            )
        )
        db.commit()
    finally:
        db.close()

    detail_res = client.get(f"/api/v1/vehicles/{car_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()["data"]
    assert detail["brand"] == "Mahindra"
    assert len(detail["reviews"]) == 1
    assert detail["reviews"][0]["user_name"] == "Meera Nair"

    missing_res = client.get("/api/v1/vehicles/99999")
    assert missing_res.status_code == 404


def test_admin_vehicle_crud_images_and_rbac(vehicle_test_env) -> None:
    """Admin can create, edit, update status, upload images, and delete; customers get 403."""
    client, _session_cls, admin_token, customer_token = vehicle_test_env
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    cust_headers = {"Authorization": f"Bearer {customer_token}"}

    new_car = {
        "category_id": 2,
        "location_id": 1,
        "brand": "Skoda",
        "model": "Slavia Style",
        "manufacturing_year": 2025,
        "registration_number": "KA01DE5566",
        "fuel_type": "Petrol",
        "transmission": "Automatic",
        "seating_capacity": 5,
        "mileage_kmpl": 18.7,
        "boot_space_liters": 521,
        "daily_rate": 2300,
        "security_deposit": 5000,
    }

    # Customer blocked
    denied = client.post("/api/v1/vehicles", json=new_car, headers=cust_headers)
    assert denied.status_code == 403

    # Admin creates vehicle
    created = client.post("/api/v1/vehicles", json=new_car, headers=admin_headers)
    assert created.status_code == 201
    car_id = created.json()["data"]["id"]

    # Admin updates rate
    updated = client.put(
        f"/api/v1/vehicles/{car_id}",
        json={"daily_rate": 2450, "color": "Crystal Blue"},
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert float(updated.json()["data"]["daily_rate"]) == 2450.0

    # Admin toggles availability
    avail = client.patch(
        f"/api/v1/vehicles/{car_id}/availability",
        json={"availability_status": "Maintenance"},
        headers=admin_headers,
    )
    assert avail.status_code == 200
    assert avail.json()["data"]["availability_status"] == "Maintenance"

    # Admin uploads valid image and deletes it
    bad_img = client.post(
        f"/api/v1/vehicles/{car_id}/images",
        files={"file": ("bad.txt", b"not-an-image", "text/plain")},
        headers=admin_headers,
    )
    assert bad_img.status_code == 400

    ok_img = client.post(
        f"/api/v1/vehicles/{car_id}/images",
        files={"file": ("slavia.jpg", b"\xff\xd8\xff\xe0fake-jpeg", "image/jpeg")},
        data={"is_primary": "true"},
        headers=admin_headers,
    )
    assert ok_img.status_code == 201
    img_id = ok_img.json()["data"]["id"]

    del_img = client.delete(
        f"/api/v1/vehicles/{car_id}/images/{img_id}",
        headers=admin_headers,
    )
    assert del_img.status_code == 200

    # Admin deletes unbooked vehicle
    deleted = client.delete(f"/api/v1/vehicles/{car_id}", headers=admin_headers)
    assert deleted.status_code == 200


def test_favourite_toggle_and_list(vehicle_test_env) -> None:
    """Authenticated user can toggle favourites and retrieve favourite vehicle IDs."""
    client, _session_cls, _admin_token, customer_token = vehicle_test_env
    headers = {"Authorization": f"Bearer {customer_token}"}

    add_res = client.post("/api/v1/vehicles/1/favourite", headers=headers)
    assert add_res.status_code == 200
    assert add_res.json()["data"]["is_favourite"] is True

    list_res = client.get("/api/v1/vehicles/favourites/me", headers=headers)
    assert list_res.status_code == 200
    assert list_res.json()["data"] == [1]

    rem_res = client.post("/api/v1/vehicles/1/favourite", headers=headers)
    assert rem_res.status_code == 200
    assert rem_res.json()["data"]["is_favourite"] is False
