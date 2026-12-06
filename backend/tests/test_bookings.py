"""Phase 6 tests for bookings, availability calendar, extensions, cancellations, and admin lifecycle."""
from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.config.database import Base, get_db
from app.config.settings import Settings, get_settings
from app.main import app
from app.models.maintenance import MaintenanceRecord
from app.models.user import User, UserProfile
from app.models.vehicle import Vehicle
from app.utils.security import create_access_token, hash_password
from app.utils.seed_data import seed_catalog_data


@pytest.fixture()
def booking_env():
    """Isolated DB with seeded fleet, admin, and two customers."""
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
            full_name="Ops Admin",
            email="ops.admin@driveease.com",
            phone_number="+919911110001",
            password_hash=hash_password("AdminPass123"),
            role="admin",
        )
        cust1 = User(
            full_name="Ananya Rao",
            email="ananya@example.com",
            phone_number="+919911110002",
            password_hash=hash_password("AnanyaPass123"),
            role="customer",
        )
        cust2 = User(
            full_name="Vikram Seth",
            email="vikram@example.com",
            phone_number="+919911110003",
            password_hash=hash_password("VikramPass123"),
            role="customer",
        )
        db.add_all([admin, cust1, cust2])
        db.flush()
        db.add(UserProfile(user_id=cust1.id, total_loyalty_points=500))
        db.add(UserProfile(user_id=cust2.id, total_loyalty_points=0))

        # Scheduled maintenance for vehicle 2 on Dec 28, 2026
        db.add(
            MaintenanceRecord(
                vehicle_id=2,
                service_type="15k Periodic Service",
                odometer_at_service=10000,
                service_date=date(2026, 12, 28),
                completion_date=date(2026, 12, 29),
                status="Scheduled",
            )
        )
        db.commit()
        db.refresh(admin)
        db.refresh(cust1)
        db.refresh(cust2)

        tokens = {
            "admin": create_access_token(admin.id, "admin", test_settings),
            "cust1": create_access_token(cust1.id, "customer", test_settings),
            "cust2": create_access_token(cust2.id, "customer", test_settings),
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


def test_booking_creation_coupons_loyalty_and_multi_location(booking_env) -> None:
    """Booking creation calculates totals, validates multi-location return, and protects access."""
    client, _session_cls, tokens = booking_env
    h1 = {"Authorization": f"Bearer {tokens['cust1']}"}
    h2 = {"Authorization": f"Bearer {tokens['cust2']}"}

    # Fixed Monday-to-Wednesday weekday window (no weekend surge)
    base_now = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)
    pickup = base_now.isoformat()
    ret = (base_now + timedelta(days=2)).isoformat()

    # Vehicle 4 disallows multi-location return -> 400
    bad_loc = client.post(
        "/api/v1/bookings",
        json={
            "vehicle_id": 4,
            "pickup_location_id": 1,
            "return_location_id": 2,
            "pickup_datetime": pickup,
            "return_datetime": ret,
            "driver_name": "Ananya Rao",
            "driver_phone": "+919911110002",
            "driver_licence_number": "KA0120261112233",
        },
        headers=h1,
    )
    assert bad_loc.status_code == 400

    # Vehicle 1 allows multi-location return + coupon + loyalty points
    ok_res = client.post(
        "/api/v1/bookings",
        json={
            "vehicle_id": 1,
            "pickup_location_id": 1,
            "return_location_id": 2,
            "pickup_datetime": pickup,
            "return_datetime": ret,
            "driver_name": "Ananya Rao",
            "driver_phone": "+919911110002",
            "driver_licence_number": "KA0120261112233",
            "insurance_selected": True,
            "coupon_code": "WELCOME10",
            "loyalty_points_to_redeem": 200,
        },
        headers=h1,
    )
    assert ok_res.status_code == 201
    booking = ok_res.json()["data"]
    assert booking["booking_code"].startswith("DE-")
    assert booking["status"] == "Pending"
    assert float(booking["discount_amount"]) == 680.0  # 10% of 2*3400
    assert booking["loyalty_points_redeemed"] == 200

    # Another user cannot read or cancel someone else's booking
    forbid = client.get(f"/api/v1/bookings/{booking['id']}", headers=h2)
    assert forbid.status_code == 403


def test_availability_calendar_overlap_extension_and_lifecycle(booking_env) -> None:
    """Confirmed bookings block calendar, prevent overlaps, support extensions & admin lifecycle."""
    client, session_cls, tokens = booking_env
    h1 = {"Authorization": f"Bearer {tokens['cust1']}"}
    h2 = {"Authorization": f"Bearer {tokens['cust2']}"}
    admin_h = {"Authorization": f"Bearer {tokens['admin']}"}

    # Vehicle 2 maintenance shows in availability calendar
    maint_avail = client.get("/api/v1/bookings/vehicles/2/availability")
    assert maint_avail.status_code == 200
    assert "2026-12-28" in maint_avail.json()["data"]["blocked_dates"]

    start = datetime.now(timezone.utc) + timedelta(days=10)
    end = start + timedelta(days=2)

    b1 = client.post(
        "/api/v1/bookings",
        json={
            "vehicle_id": 1,
            "pickup_location_id": 1,
            "return_location_id": 1,
            "pickup_datetime": start.isoformat(),
            "return_datetime": end.isoformat(),
            "driver_name": "Ananya Rao",
            "driver_phone": "+919911110002",
            "driver_licence_number": "KA0120261112233",
        },
        headers=h1,
    ).json()["data"]

    # Admin confirms b1
    conf = client.patch(
        f"/api/v1/bookings/{b1['id']}/status",
        json={"status": "Confirmed", "remarks": "Approved"},
        headers=admin_h,
    )
    assert conf.status_code == 200
    assert conf.json()["data"]["status"] == "Confirmed"

    # Overlapping booking by cust2 is blocked with 409
    overlap = client.post(
        "/api/v1/bookings",
        json={
            "vehicle_id": 1,
            "pickup_location_id": 1,
            "return_location_id": 1,
            "pickup_datetime": (start + timedelta(hours=12)).isoformat(),
            "return_datetime": (end + timedelta(days=1)).isoformat(),
            "driver_name": "Vikram Seth",
            "driver_phone": "+919911110003",
            "driver_licence_number": "KA0120267778899",
        },
        headers=h2,
    )
    assert overlap.status_code == 409

    # Extend confirmed booking by 4 hours
    ext = client.post(
        f"/api/v1/bookings/{b1['id']}/extend",
        json={"additional_hours": 4},
        headers=h1,
    )
    assert ext.status_code == 200
    assert ext.json()["data"]["extension_hours"] == 4

    # Admin marks Active -> vehicle becomes Rented
    act = client.patch(
        f"/api/v1/bookings/{b1['id']}/status",
        json={"status": "Active"},
        headers=admin_h,
    )
    assert act.status_code == 200

    db = session_cls()
    try:
        assert db.get(Vehicle, 1).availability_status == "Rented"
    finally:
        db.close()

    # Admin marks Completed -> vehicle returns to Available & booking count increments
    comp = client.patch(
        f"/api/v1/bookings/{b1['id']}/status",
        json={"status": "Completed"},
        headers=admin_h,
    )
    assert comp.status_code == 200

    db = session_cls()
    try:
        v1 = db.get(Vehicle, 1)
        assert v1.availability_status == "Available"
        assert v1.total_bookings_count == 1
    finally:
        db.close()


def test_cancellation_policy_and_point_restoration(booking_env) -> None:
    """Cancelling a confirmed booking >=48h ahead gives 100% policy and restores loyalty points."""
    client, session_cls, tokens = booking_env
    h1 = {"Authorization": f"Bearer {tokens['cust1']}"}
    admin_h = {"Authorization": f"Bearer {tokens['admin']}"}

    start = datetime.now(timezone.utc) + timedelta(days=4)
    end = start + timedelta(days=2)

    b = client.post(
        "/api/v1/bookings",
        json={
            "vehicle_id": 3,
            "pickup_location_id": 2,
            "return_location_id": 2,
            "pickup_datetime": start.isoformat(),
            "return_datetime": end.isoformat(),
            "driver_name": "Ananya Rao",
            "driver_phone": "+919911110002",
            "driver_licence_number": "KA0120261112233",
            "loyalty_points_to_redeem": 300,
        },
        headers=h1,
    ).json()["data"]

    client.patch(
        f"/api/v1/bookings/{b['id']}/status",
        json={"status": "Confirmed"},
        headers=admin_h,
    )

    cancel_res = client.post(
        f"/api/v1/bookings/{b['id']}/cancel",
        json={"reason": "Change in travel schedule"},
        headers=h1,
    )
    assert cancel_res.status_code == 200
    cancel_data = cancel_res.json()["data"]
    assert cancel_data["refund_percentage"] == 100
    assert cancel_data["booking"]["status"] == "Cancelled"
    assert cancel_data["booking"]["refund_status"] == "Pending"

    db = session_cls()
    try:
        profile = db.query(UserProfile).filter(UserProfile.user_id == 2).one()
        assert profile.total_loyalty_points == 500
    finally:
        db.close()
