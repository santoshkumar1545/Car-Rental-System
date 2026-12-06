"""Phase 10 tests for Admin Dashboard, Customer Verification, Finance, Maintenance, and Analytics."""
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
from app.models.payment import Payment
from app.models.user import User, UserProfile
from app.models.vehicle import Vehicle
from app.utils.security import create_access_token, hash_password
from app.utils.seed_data import seed_catalog_data


@pytest.fixture()
def admin_env():
    """Isolated DB with seeded vehicles, customers, bookings, payments, and admin token."""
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
            full_name="Chief Admin",
            email="chief.admin@driveease.com",
            phone_number="+919955550001",
            password_hash=hash_password("AdminPass123"),
            role="admin",
        )
        cust = User(
            full_name="Neha Gupta",
            email="neha@example.com",
            phone_number="+919955550002",
            password_hash=hash_password("NehaPass123"),
            role="customer",
        )
        db.add_all([admin, cust])
        db.flush()
        db.add(
            UserProfile(
                user_id=cust.id,
                driving_licence_number="MH0120260004455",
                driving_licence_expiry=date(2030, 1, 1),
            )
        )

        b_comp = Booking(
            booking_code="DE-2026-ADM1",
            user_id=cust.id,
            vehicle_id=1,
            pickup_location_id=1,
            return_location_id=1,
            pickup_datetime=datetime(2026, 11, 10, 10, 0, tzinfo=timezone.utc),
            return_datetime=datetime(2026, 11, 12, 10, 0, tzinfo=timezone.utc),
            driver_name="Neha Gupta",
            driver_phone="+919955550002",
            driver_licence_number="MH0120260004455",
            base_rental_amount=Decimal("6800.00"),
            total_amount=Decimal("8000.00"),
            status="Completed",
        )
        b_active = Booking(
            booking_code="DE-2026-ADM2",
            user_id=cust.id,
            vehicle_id=2,
            pickup_location_id=2,
            return_location_id=2,
            pickup_datetime=datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc),
            return_datetime=datetime(2026, 12, 6, 10, 0, tzinfo=timezone.utc),
            driver_name="Neha Gupta",
            driver_phone="+919955550002",
            driver_licence_number="MH0120260004455",
            base_rental_amount=Decimal("10800.00"),
            total_amount=Decimal("12500.00"),
            status="Active",
        )
        b_pend = Booking(
            booking_code="DE-2026-ADM3",
            user_id=cust.id,
            vehicle_id=3,
            pickup_location_id=2,
            return_location_id=2,
            pickup_datetime=datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc),
            return_datetime=datetime(2026, 12, 17, 10, 0, tzinfo=timezone.utc),
            driver_name="Neha Gupta",
            driver_phone="+919955550002",
            driver_licence_number="MH0120260004455",
            base_rental_amount=Decimal("4800.00"),
            total_amount=Decimal("5500.00"),
            status="Pending",
        )
        db.add_all([b_comp, b_active, b_pend])
        db.flush()

        db.add_all(
            [
                Payment(
                    booking_id=b_comp.id,
                    user_id=cust.id,
                    transaction_id="pay_Adm01",
                    amount=Decimal("8000.00"),
                    status="Success",
                ),
                Payment(
                    booking_id=b_active.id,
                    user_id=cust.id,
                    transaction_id="pay_Adm02",
                    amount=Decimal("12500.00"),
                    refund_amount=Decimal("1000.00"),
                    status="Partially Refunded",
                ),
            ]
        )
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


def test_admin_rbac_analytics_and_finance(admin_env) -> None:
    """Admin analytics & finance compute KPIs accurately; customers get 403."""
    client, _session_cls, tokens = admin_env
    cust_h = {"Authorization": f"Bearer {tokens['customer']}"}
    admin_h = {"Authorization": f"Bearer {tokens['admin']}"}

    assert client.get("/api/v1/admin/analytics", headers=cust_h).status_code == 403
    assert client.get("/api/v1/admin/finance", headers=cust_h).status_code == 403

    ana = client.get("/api/v1/admin/analytics", headers=admin_h)
    assert ana.status_code == 200
    a_data = ana.json()["data"]
    assert a_data["total_registered_users"] == 1
    assert a_data["total_vehicles"] == 6
    assert a_data["active_rentals"] == 1
    assert a_data["completed_rentals"] == 1
    assert a_data["pending_bookings"] == 1
    assert float(a_data["total_revenue"]) == 20500.0
    assert float(a_data["net_revenue"]) == 19500.0
    assert a_data["vehicle_utilization_percent"] > 0
    assert len(a_data["monthly_revenue"]) == 2
    assert len(a_data["most_rented_vehicles"]) == 2

    fin = client.get("/api/v1/admin/finance", headers=admin_h)
    assert fin.status_code == 200
    f_data = fin.json()["data"]
    assert float(f_data["total_gross_revenue"]) == 20500.0
    assert float(f_data["total_refunds"]) == 1000.0
    assert float(f_data["outstanding_amount"]) == 5500.0


def test_customer_licence_verification_and_maintenance_sync(admin_env) -> None:
    """Admin can verify customer licences, view history, and schedule/complete maintenance."""
    client, session_cls, tokens = admin_env
    admin_h = {"Authorization": f"Bearer {tokens['admin']}"}
    cust_id = tokens["cust_id"]

    custs = client.get("/api/v1/admin/customers", headers=admin_h)
    assert custs.status_code == 200
    assert len(custs.json()["data"]) == 1

    verified = client.patch(
        f"/api/v1/admin/customers/{cust_id}/verify-licence",
        json={"is_verified": True},
        headers=admin_h,
    )
    assert verified.status_code == 200
    assert verified.json()["data"]["is_licence_verified"] is True

    hist = client.get(f"/api/v1/admin/customers/{cust_id}/bookings", headers=admin_h)
    assert hist.status_code == 200
    assert len(hist.json()["data"]) == 3

    # Start maintenance on vehicle 4 -> sets vehicle status to Maintenance
    m_res = client.post(
        "/api/v1/admin/maintenance",
        json={
            "vehicle_id": 4,
            "service_type": "Brake Pad Replacement",
            "odometer_at_service": 21600,
            "next_service_km": 30000,
            "service_cost": 3200,
            "service_date": date.today().isoformat(),
            "status": "In Progress",
        },
        headers=admin_h,
    )
    assert m_res.status_code == 201
    m_id = m_res.json()["data"]["id"]

    db = session_cls()
    try:
        assert db.get(Vehicle, 4).availability_status == "Maintenance"
    finally:
        db.close()

    # Complete maintenance -> restores vehicle to Available
    done_res = client.patch(
        f"/api/v1/admin/maintenance/{m_id}",
        json={"status": "Completed"},
        headers=admin_h,
    )
    assert done_res.status_code == 200

    db = session_cls()
    try:
        v4 = db.get(Vehicle, 4)
        assert v4.availability_status == "Available"
        assert v4.next_service_due_km == 30000
    finally:
        db.close()
