"""Phase 5 tests for multi-criteria vehicle search, sorting, and car comparison."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.config.database import Base, get_db
from app.main import app
from app.models.booking import Booking
from app.models.user import User
from app.models.vehicle import Vehicle
from app.utils.security import hash_password
from app.utils.seed_data import seed_catalog_data


@pytest.fixture()
def search_client():
    """Isolated seeded catalog with bookings and ratings for filter/sort/compare tests."""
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

    db: Session = TestingSession()
    try:
        seed_catalog_data(db)
        user = User(
            full_name="Rohan Verma",
            email="rohan@example.com",
            phone_number="+919811112222",
            password_hash=hash_password("RohanPass123"),
            role="customer",
        )
        db.add(user)
        db.flush()

        # Assign varied ratings & popularity counts for sorting assertions
        v1 = db.get(Vehicle, 1)  # XUV700 (3400, 7 seats)
        v3 = db.get(Vehicle, 3)  # City Hybrid (2400, 5 seats)
        v4 = db.get(Vehicle, 4)  # i20 (1650, 5 seats)
        v1.average_rating = Decimal("4.90")
        v1.total_reviews = 18
        v1.total_bookings_count = 42
        v3.average_rating = Decimal("4.60")
        v3.total_reviews = 10
        v3.total_bookings_count = 65
        v4.average_rating = Decimal("4.10")
        v4.total_reviews = 5
        v4.total_bookings_count = 15

        # Confirmed booking on vehicle 1 from Dec 20-23, 2026
        db.add(
            Booking(
                booking_code="DE-2026-SRCH1",
                user_id=user.id,
                vehicle_id=1,
                pickup_location_id=1,
                return_location_id=1,
                pickup_datetime=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
                return_datetime=datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc),
                driver_name=user.full_name,
                driver_phone="+919811112222",
                driver_licence_number="KA0120260008899",
                base_rental_amount=Decimal("10200.00"),
                total_amount=Decimal("10200.00"),
                status="Confirmed",
            )
        )
        db.commit()
    finally:
        db.close()

    def override_get_db():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    engine.dispose()


def test_filter_metadata_and_multi_criteria_filtering(search_client: TestClient) -> None:
    """Filter metadata and combined price/fuel/seats/brand/rating/date filters work."""
    meta = search_client.get("/api/v1/vehicles/filters/meta")
    assert meta.status_code == 200
    meta_data = meta.json()["data"]
    assert "Mahindra" in meta_data["brands"]
    assert 7 in meta_data["seat_options"]

    # Price range 2000-3500 + Automatic
    res = search_client.get(
        "/api/v1/vehicles",
        params={"min_price": 2000, "max_price": 3500, "transmission": "Automatic"},
    )
    assert res.status_code == 200
    items = res.json()["data"]["items"]
    assert all(2000 <= float(c["daily_rate"]) <= 3500 for c in items)
    assert all(c["transmission"] == "Automatic" for c in items)

    # 7-seater Hybrid filter
    hyb_res = search_client.get(
        "/api/v1/vehicles",
        params={"min_seats": 7, "fuel_type": "Hybrid"},
    )
    assert hyb_res.status_code == 200
    assert hyb_res.json()["data"]["total"] == 1
    assert hyb_res.json()["data"]["items"][0]["brand"] == "Toyota"

    # Rating >= 4.8
    top_res = search_client.get("/api/v1/vehicles", params={"min_rating": 4.8})
    assert top_res.status_code == 200
    assert top_res.json()["data"]["total"] == 1
    assert top_res.json()["data"]["items"][0]["id"] == 1

    # Date window overlapping vehicle 1's Confirmed booking excludes vehicle 1
    avail_res = search_client.get(
        "/api/v1/vehicles",
        params={
            "pickup_datetime": "2026-12-21T10:00:00Z",
            "return_datetime": "2026-12-22T10:00:00Z",
        },
    )
    assert avail_res.status_code == 200
    returned_ids = [c["id"] for c in avail_res.json()["data"]["items"]]
    assert 1 not in returned_ids
    assert len(returned_ids) == 5


def test_sorting_modes(search_client: TestClient) -> None:
    """All 5 sorting options order vehicles accurately."""
    low = search_client.get("/api/v1/vehicles", params={"sort_by": "price_asc"}).json()["data"]["items"]
    assert float(low[0]["daily_rate"]) <= float(low[-1]["daily_rate"])

    high = search_client.get("/api/v1/vehicles", params={"sort_by": "price_desc"}).json()["data"]["items"]
    assert float(high[0]["daily_rate"]) >= float(high[-1]["daily_rate"])

    popular = search_client.get("/api/v1/vehicles", params={"sort_by": "popular"}).json()["data"]["items"]
    assert popular[0]["id"] == 3  # 65 bookings

    rated = search_client.get("/api/v1/vehicles", params={"sort_by": "rating_desc"}).json()["data"]["items"]
    assert rated[0]["id"] == 1  # 4.90 rating

    newest = search_client.get("/api/v1/vehicles", params={"sort_by": "newest"}).json()["data"]["items"]
    assert newest[0]["manufacturing_year"] == 2025


def test_vehicle_comparison_priorities_and_validation(search_client: TestClient) -> None:
    """Comparison endpoint compares up to 3 vehicles and highlights best option by priority."""
    # Compare XUV700 (id=1, 3400/day, 7 seats), City Hybrid (id=3, 2400/day, 24.5 kmpl), i20 (id=4, 1650/day)
    cheap_cmp = search_client.get(
        "/api/v1/vehicles/compare",
        params={"vehicle_ids": "1,3,4", "priority": "lowest_price"},
    )
    assert cheap_cmp.status_code == 200
    assert cheap_cmp.json()["data"]["recommended_vehicle_id"] == 4
    assert cheap_cmp.json()["data"]["metric_winners"]["lowest_price"] == 4

    mileage_cmp = search_client.get(
        "/api/v1/vehicles/compare",
        params={"vehicle_ids": "1,3,4", "priority": "best_mileage"},
    )
    assert mileage_cmp.status_code == 200
    assert mileage_cmp.json()["data"]["recommended_vehicle_id"] == 3

    space_cmp = search_client.get(
        "/api/v1/vehicles/compare",
        params={"vehicle_ids": "1,3,4", "priority": "most_spacious"},
    )
    assert space_cmp.status_code == 200
    assert space_cmp.json()["data"]["recommended_vehicle_id"] == 1

    # Validation: < 2 or > 3 vehicles rejected
    too_few = search_client.get("/api/v1/vehicles/compare", params={"vehicle_ids": "1"})
    assert too_few.status_code == 400

    too_many = search_client.get("/api/v1/vehicles/compare", params={"vehicle_ids": "1,2,3,4"})
    assert too_many.status_code == 400

    missing = search_client.get("/api/v1/vehicles/compare", params={"vehicle_ids": "1,9999"})
    assert missing.status_code == 404
