"""Idempotent sample catalog seeder for DriveEase (locations, categories, vehicles, images)."""
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.database import SessionLocal
from app.models.location import RentalLocation
from app.models.pricing import Coupon, PricingRule
from app.models.vehicle import Vehicle, VehicleCategory, VehicleImage


def _upsert_locations(db: Session, specs: list[dict]) -> dict[str, RentalLocation]:
    """Insert missing rental hubs idempotently and return them keyed by code."""
    locations: dict[str, RentalLocation] = {}
    for spec in specs:
        loc = db.execute(
            select(RentalLocation).where(RentalLocation.code == spec["code"])
        ).scalar_one_or_none()
        if loc is None:
            loc = RentalLocation(**spec)
            db.add(loc)
            db.flush()
        locations[spec["code"]] = loc
    return locations


def _insert_vehicles(
    db: Session,
    specs: list[dict],
    categories: dict[str, VehicleCategory],
    locations: dict[str, RentalLocation],
) -> int:
    """Insert missing vehicles and primary images idempotently by registration number."""
    created_vehicles = 0
    for raw_spec in specs:
        spec = dict(raw_spec)
        existing = db.execute(
            select(Vehicle).where(Vehicle.registration_number == spec["registration_number"])
        ).scalar_one_or_none()
        if existing is not None:
            continue
        image_url = spec.pop("image")
        cat_slug = spec.pop("category")
        loc_code = spec.pop("location")
        vehicle = Vehicle(
            category_id=categories[cat_slug].id,
            location_id=locations[loc_code].id,
            **spec,
        )
        db.add(vehicle)
        db.flush()
        db.add(
            VehicleImage(
                vehicle_id=vehicle.id,
                image_url=image_url,
                alt_text=f"{vehicle.brand} {vehicle.model}",
                is_primary=True,
                display_order=0,
            )
        )
        created_vehicles += 1
    return created_vehicles


def seed_catalog_data(db: Session) -> dict:
    """Populate core rental hubs, categories, 6 baseline vehicles, pricing rules, and coupons."""
    locations_spec = [
        {
            "name": "DriveEase Bengaluru Airport Hub",
            "code": "BLR-APT",
            "address": "Kempegowda International Airport Road, Devanahalli",
            "city": "Bengaluru",
            "state": "Karnataka",
            "postal_code": "560300",
            "latitude": Decimal("13.198635"),
            "longitude": Decimal("77.706593"),
            "contact_phone": "+91-80-40001001",
            "opening_hours": "00:00 - 23:59",
        },
        {
            "name": "DriveEase Indiranagar Central",
            "code": "BLR-IND",
            "address": "100 Feet Road, HAL 2nd Stage, Indiranagar",
            "city": "Bengaluru",
            "state": "Karnataka",
            "postal_code": "560038",
            "latitude": Decimal("12.978369"),
            "longitude": Decimal("77.640836"),
            "contact_phone": "+91-80-40001002",
            "opening_hours": "06:00 - 23:00",
        },
        {
            "name": "DriveEase Mumbai Bandra Hub",
            "code": "BOM-BND",
            "address": "Linking Road, Bandra West",
            "city": "Mumbai",
            "state": "Maharashtra",
            "postal_code": "400050",
            "latitude": Decimal("19.060692"),
            "longitude": Decimal("72.836249"),
            "contact_phone": "+91-22-40002001",
            "opening_hours": "06:00 - 23:00",
        },
    ]

    locations = _upsert_locations(db, locations_spec)

    categories_spec = [
        ("SUV", "suv", "Spacious multi-utility vehicles for highway & family trips.", Decimal("6000.00"), "Car"),
        ("Sedan", "sedan", "Refined sedans balancing comfort and efficiency.", Decimal("5000.00"), "CarFront"),
        ("Hatchback", "hatchback", "Agile compact cars built for city commuting.", Decimal("3500.00"), "Gauge"),
        ("Luxury", "luxury", "Flagship executive automobiles with premium interiors.", Decimal("15000.00"), "Crown"),
        ("Electric", "electric", "Zero-emission electric vehicles with fast charging.", Decimal("7000.00"), "Zap"),
    ]

    categories = {}
    for name, slug, desc, deposit, icon in categories_spec:
        cat = db.execute(
            select(VehicleCategory).where(VehicleCategory.slug == slug)
        ).scalar_one_or_none()
        if cat is None:
            cat = VehicleCategory(
                name=name,
                slug=slug,
                description=desc,
                base_deposit_amount=deposit,
                icon_name=icon,
            )
            db.add(cat)
            db.flush()
        categories[slug] = cat

    vehicles_spec = [
        {
            "category": "suv",
            "location": "BLR-APT",
            "brand": "Mahindra",
            "model": "XUV700 AX7",
            "manufacturing_year": 2025,
            "registration_number": "KA01DE7001",
            "color": "Midnight Black",
            "fuel_type": "Diesel",
            "transmission": "Automatic",
            "seating_capacity": 7,
            "mileage_kmpl": Decimal("16.50"),
            "boot_space_liters": 240,
            "daily_rate": Decimal("3400.00"),
            "hourly_extension_rate": Decimal("350.00"),
            "security_deposit": Decimal("6000.00"),
            "odometer_km": 14200,
            "next_service_due_km": 20000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "gps": True, "sunroof": True, "adas": True},
            "description": "7-seater flagship SUV with ADAS, panoramic sunroof, and dual-zone climate control.",
            "rental_conditions": "Minimum driver age 21. Valid LMV licence required. 300 km/day free allowance.",
            "image": "https://images.unsplash.com/photo-1519641471654-76ce0107ad1b?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "suv",
            "location": "BLR-IND",
            "brand": "Toyota",
            "model": "Innova Hycross VX",
            "manufacturing_year": 2025,
            "registration_number": "KA03DE2204",
            "color": "Platinum White",
            "fuel_type": "Hybrid",
            "transmission": "Automatic",
            "seating_capacity": 7,
            "mileage_kmpl": Decimal("21.10"),
            "boot_space_liters": 300,
            "daily_rate": Decimal("3600.00"),
            "hourly_extension_rate": Decimal("380.00"),
            "security_deposit": Decimal("6000.00"),
            "odometer_km": 9800,
            "next_service_due_km": 15000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "gps": True, "captain_seats": True, "rear_camera": True},
            "description": "Self-charging strong hybrid MPV delivering exceptional mileage for family trips.",
            "rental_conditions": "Minimum driver age 21. Return with matching fuel level.",
            "image": "https://images.unsplash.com/photo-1533473359331-0135ef1b58bf?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "sedan",
            "location": "BLR-IND",
            "brand": "Honda",
            "model": "City ZX e:HEV",
            "manufacturing_year": 2024,
            "registration_number": "KA03DE1189",
            "color": "Radiant Red",
            "fuel_type": "Hybrid",
            "transmission": "Automatic",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("24.50"),
            "boot_space_liters": 410,
            "daily_rate": Decimal("2400.00"),
            "hourly_extension_rate": Decimal("250.00"),
            "security_deposit": Decimal("5000.00"),
            "odometer_km": 18400,
            "next_service_due_km": 20000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "gps": True, "sunroof": True, "lane_watch": True},
            "description": "Refined hybrid sedan built for comfortable city and intercity drives.",
            "rental_conditions": "250 km/day included. Tolls and parking borne by renter.",
            "image": "https://images.unsplash.com/photo-1552519507-da3b142c6e3d?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "hatchback",
            "location": "BLR-APT",
            "brand": "Hyundai",
            "model": "i20 Asta (O)",
            "manufacturing_year": 2024,
            "registration_number": "KA01DE4412",
            "color": "Titan Grey",
            "fuel_type": "Petrol",
            "transmission": "Manual",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("20.30"),
            "boot_space_liters": 311,
            "daily_rate": Decimal("1650.00"),
            "hourly_extension_rate": Decimal("180.00"),
            "security_deposit": Decimal("3500.00"),
            "odometer_km": 21500,
            "next_service_due_km": 25000,
            "allows_multi_location_return": False,
            "features_json": {"ac": True, "bluetooth": True, "wireless_charging": True, "sunroof": True},
            "description": "Feature-packed premium hatchback ideal for nimble urban travel.",
            "rental_conditions": "Same-city hub return only.",
            "image": "https://images.unsplash.com/photo-1549317661-bd32c8ce0db2?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "electric",
            "location": "BLR-IND",
            "brand": "Tata",
            "model": "Nexon.ev Empowered LR",
            "manufacturing_year": 2025,
            "registration_number": "KA03DE9005",
            "color": "Intensi-Teal",
            "fuel_type": "Electric",
            "transmission": "Automatic",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("32.00"),
            "boot_space_liters": 350,
            "daily_rate": Decimal("2600.00"),
            "hourly_extension_rate": Decimal("280.00"),
            "security_deposit": Decimal("7000.00"),
            "odometer_km": 6400,
            "next_service_due_km": 15000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "gps": True, "fast_charging": True, "360_camera": True},
            "description": "Long-range electric SUV with 360-degree camera and DC fast-charging support.",
            "rental_conditions": "Return with at least 20% battery charge.",
            "image": "https://images.unsplash.com/photo-1560958089-b8a1929cea89?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "luxury",
            "location": "BOM-BND",
            "brand": "BMW",
            "model": "330Li M Sport",
            "manufacturing_year": 2025,
            "registration_number": "MH02DE8801",
            "color": "Mineral White",
            "fuel_type": "Petrol",
            "transmission": "Automatic",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("14.80"),
            "boot_space_liters": 480,
            "daily_rate": Decimal("7800.00"),
            "hourly_extension_rate": Decimal("800.00"),
            "security_deposit": Decimal("15000.00"),
            "odometer_km": 7200,
            "next_service_due_km": 15000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "gps": True, "panoramic_sunroof": True, "harman_kardon": True},
            "description": "Long-wheelbase luxury sports sedan tailored for executive travel.",
            "rental_conditions": "Minimum driver age 25 with 3+ years licence history.",
            "image": "https://images.unsplash.com/photo-1555215695-3004980ad54e?auto=format&fit=crop&w=1000&q=80",
        },
    ]

    created_vehicles = _insert_vehicles(db, vehicles_spec, categories, locations)

    if db.execute(select(PricingRule).limit(1)).scalar_one_or_none() is None:
        db.add_all(
            [
                PricingRule(
                    name="Weekend Surge Pricing",
                    rule_type="weekend",
                    multiplier=Decimal("1.150"),
                    priority=10,
                    description="15% dynamic adjustment on Friday-Sunday rental days.",
                ),
                PricingRule(
                    name="Weekly Long-Stay Discount",
                    rule_type="long_duration",
                    multiplier=Decimal("0.900"),
                    min_days=7,
                    priority=20,
                    description="10% automatic discount for rentals of 7 days or more.",
                ),
            ]
        )

    if db.execute(select(Coupon).limit(1)).scalar_one_or_none() is None:
        db.add(
            Coupon(
                code="WELCOME10",
                description="10% off your first DriveEase rental (up to ₹1,000).",
                discount_type="percentage",
                discount_value=Decimal("10.00"),
                min_booking_amount=Decimal("2000.00"),
                max_discount_amount=Decimal("1000.00"),
                usage_limit=1000,
                valid_from=datetime(2026, 1, 1, tzinfo=timezone.utc),
                valid_until=datetime(2027, 12, 31, tzinfo=timezone.utc),
            )
        )

    db.commit()
    return {"locations": len(locations), "categories": len(categories), "vehicles_added": created_vehicles}


def seed_extended_fleet_data(db: Session) -> dict:
    """Seed the core catalog plus an additional hub and 12 diverse fleet vehicles."""
    base_summary = seed_catalog_data(db)

    extra_locations_spec = [
        {
            "name": "DriveEase Pune Koregaon Hub",
            "code": "PNQ-KGP",
            "address": "North Main Road, Koregaon Park",
            "city": "Pune",
            "state": "Maharashtra",
            "postal_code": "411001",
            "latitude": Decimal("18.536208"),
            "longitude": Decimal("73.893975"),
            "contact_phone": "+91-20-40003001",
            "opening_hours": "07:00 - 22:30",
        }
    ]
    _upsert_locations(db, extra_locations_spec)

    locations = {
        loc.code: loc for loc in db.execute(select(RentalLocation)).scalars().all()
    }
    categories = {
        cat.slug: cat for cat in db.execute(select(VehicleCategory)).scalars().all()
    }

    extended_vehicles_spec = [
        {
            "category": "hatchback",
            "location": "BLR-IND",
            "brand": "Maruti Suzuki",
            "model": "Swift ZXi+",
            "manufacturing_year": 2025,
            "registration_number": "KA03DE1021",
            "color": "Pearl Arctic White",
            "fuel_type": "Petrol",
            "transmission": "Manual",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("24.80"),
            "boot_space_liters": 265,
            "daily_rate": Decimal("1350.00"),
            "hourly_extension_rate": Decimal("150.00"),
            "security_deposit": Decimal("3500.00"),
            "odometer_km": 8200,
            "next_service_due_km": 15000,
            "allows_multi_location_return": False,
            "features_json": {"ac": True, "bluetooth": True, "apple_carplay": True, "rear_camera": True},
            "description": "Nimble and highly fuel-efficient compact hatchback for everyday Bengaluru commutes.",
            "rental_conditions": "300 km/day limit. Same-city hub return.",
            "image": "https://images.unsplash.com/photo-1541899481282-d53bffe3c35d?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "hatchback",
            "location": "BOM-BND",
            "brand": "Tata",
            "model": "Altroz iTurbo XZ+",
            "manufacturing_year": 2024,
            "registration_number": "MH02DE3104",
            "color": "Harbour Blue",
            "fuel_type": "Petrol",
            "transmission": "Manual",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("19.30"),
            "boot_space_liters": 345,
            "daily_rate": Decimal("1550.00"),
            "hourly_extension_rate": Decimal("170.00"),
            "security_deposit": Decimal("3500.00"),
            "odometer_km": 12400,
            "next_service_due_km": 20000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "cruise_control": True, "harman_audio": True, "ambient_lighting": True},
            "description": "5-star safety-rated turbo hatchback with spacious boot and responsive highway manners.",
            "rental_conditions": "Minimum driver age 21. Valid LMV licence required.",
            "image": "https://images.unsplash.com/photo-1502877338535-766e1452684a?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "sedan",
            "location": "BLR-APT",
            "brand": "Volkswagen",
            "model": "Virtus GT Plus",
            "manufacturing_year": 2025,
            "registration_number": "KA01DE5510",
            "color": "Curcuma Yellow",
            "fuel_type": "Petrol",
            "transmission": "Automatic",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("18.60"),
            "boot_space_liters": 521,
            "daily_rate": Decimal("2550.00"),
            "hourly_extension_rate": Decimal("270.00"),
            "security_deposit": Decimal("5000.00"),
            "odometer_km": 6800,
            "next_service_due_km": 15000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "sunroof": True, "dsg_gearbox": True, "ventilated_seats": True},
            "description": "Enthusiast TSI turbo sedan with 7-speed DSG gearbox and generous 521L luggage bay.",
            "rental_conditions": "FASTag enabled. Intercity travel permitted.",
            "image": "https://images.unsplash.com/photo-1542362567-b07e54358753?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "sedan",
            "location": "BOM-BND",
            "brand": "Skoda",
            "model": "Slavia Style 1.5 TSI",
            "manufacturing_year": 2024,
            "registration_number": "MH02DE4290",
            "color": "Lava Blue",
            "fuel_type": "Petrol",
            "transmission": "Manual",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("19.00"),
            "boot_space_liters": 521,
            "daily_rate": Decimal("2200.00"),
            "hourly_extension_rate": Decimal("230.00"),
            "security_deposit": Decimal("5000.00"),
            "odometer_km": 15900,
            "next_service_due_km": 20000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "gps": True, "sunroof": True, "cruise_control": True},
            "description": "European-tuned executive sedan built for Mumbai–Pune expressway cruising.",
            "rental_conditions": "Return with matching fuel level.",
            "image": "https://images.unsplash.com/photo-1583121274602-3e2820c69888?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "sedan",
            "location": "PNQ-KGP",
            "brand": "Hyundai",
            "model": "Verna SX(O) Turbo",
            "manufacturing_year": 2025,
            "registration_number": "MH12DE6102",
            "color": "Abyss Black",
            "fuel_type": "Petrol",
            "transmission": "Automatic",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("20.00"),
            "boot_space_liters": 528,
            "daily_rate": Decimal("2350.00"),
            "hourly_extension_rate": Decimal("240.00"),
            "security_deposit": Decimal("5000.00"),
            "odometer_km": 5400,
            "next_service_due_km": 15000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "adas": True, "bose_audio": True, "heated_seats": True},
            "description": "Futuristic turbo-petrol sedan featuring Level-2 ADAS and ventilated front seats.",
            "rental_conditions": "300 km/day free allowance.",
            "image": "https://images.unsplash.com/photo-1494976388531-d1058494cdd8?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "suv",
            "location": "BLR-IND",
            "brand": "Kia",
            "model": "Seltos GTX+",
            "manufacturing_year": 2025,
            "registration_number": "KA03DE7731",
            "color": "Pewter Olive",
            "fuel_type": "Diesel",
            "transmission": "Automatic",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("19.10"),
            "boot_space_liters": 433,
            "daily_rate": Decimal("2850.00"),
            "hourly_extension_rate": Decimal("290.00"),
            "security_deposit": Decimal("6000.00"),
            "odometer_km": 11200,
            "next_service_due_km": 20000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "panoramic_sunroof": True, "adas": True, "360_camera": True},
            "description": "Stylish diesel automatic compact SUV with dual panoramic screens and 360 camera.",
            "rental_conditions": "Minimum driver age 21. Valid LMV licence required.",
            "image": "https://images.unsplash.com/photo-1609521263047-f8f205293f24?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "suv",
            "location": "BLR-APT",
            "brand": "Mahindra",
            "model": "Thar Roxx MX5",
            "manufacturing_year": 2025,
            "registration_number": "KA01DE4044",
            "color": "Everest White",
            "fuel_type": "Diesel",
            "transmission": "Manual",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("15.20"),
            "boot_space_liters": 447,
            "daily_rate": Decimal("3200.00"),
            "hourly_extension_rate": Decimal("320.00"),
            "security_deposit": Decimal("6000.00"),
            "odometer_km": 7900,
            "next_service_due_km": 15000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "sunroof": True, "hill_descent": True, "all_terrain": True},
            "description": "5-door rugged adventure SUV ready for Coorg, Chikmagalur, and coastal road trips.",
            "rental_conditions": "Off-road abuse or river crossing strictly prohibited.",
            "image": "https://images.unsplash.com/photo-1533473359331-0135ef1b58bf?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "suv",
            "location": "BOM-BND",
            "brand": "Toyota",
            "model": "Fortuner Legender 4x4",
            "manufacturing_year": 2025,
            "registration_number": "MH02DE9911",
            "color": "Platinum Pearl",
            "fuel_type": "Diesel",
            "transmission": "Automatic",
            "seating_capacity": 7,
            "mileage_kmpl": Decimal("14.20"),
            "boot_space_liters": 296,
            "daily_rate": Decimal("5400.00"),
            "hourly_extension_rate": Decimal("550.00"),
            "security_deposit": Decimal("10000.00"),
            "odometer_km": 9100,
            "next_service_due_km": 15000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "4x4": True, "powered_tailgate": True, "jbl_audio": True},
            "description": "Commanding 7-seater 4x4 SUV engineered for executive group and highway expeditions.",
            "rental_conditions": "Minimum driver age 23. 300 km/day included.",
            "image": "https://images.unsplash.com/photo-1617788138017-80ad40651399?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "electric",
            "location": "BLR-APT",
            "brand": "MG",
            "model": "ZS EV Exclusive Pro",
            "manufacturing_year": 2025,
            "registration_number": "KA01DE8120",
            "color": "Ferris White",
            "fuel_type": "Electric",
            "transmission": "Automatic",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("35.00"),
            "boot_space_liters": 448,
            "daily_rate": Decimal("3100.00"),
            "hourly_extension_rate": Decimal("310.00"),
            "security_deposit": Decimal("7000.00"),
            "odometer_km": 5100,
            "next_service_due_km": 15000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "panoramic_sunroof": True, "adas": True, "fast_charging": True},
            "description": "461 km certified-range electric SUV with panoramic skyroof and Level-2 ADAS.",
            "rental_conditions": "Return with at least 20% state of charge.",
            "image": "https://images.unsplash.com/photo-1590362891991-f776e747a588?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "electric",
            "location": "PNQ-KGP",
            "brand": "BYD",
            "model": "Atto 3 Superior",
            "manufacturing_year": 2025,
            "registration_number": "MH12DE7400",
            "color": "Surf Blue",
            "fuel_type": "Electric",
            "transmission": "Automatic",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("38.00"),
            "boot_space_liters": 440,
            "daily_rate": Decimal("3900.00"),
            "hourly_extension_rate": Decimal("390.00"),
            "security_deposit": Decimal("8000.00"),
            "odometer_km": 4300,
            "next_service_due_km": 15000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "rotating_screen": True, "blade_battery": True, "adas": True},
            "description": "Born-electric crossover with 521 km range, Blade Battery safety, and rotating touchscreen.",
            "rental_conditions": "CCS2 fast charging cable stored in boot.",
            "image": "https://images.unsplash.com/photo-1560958089-b8a1929cea89?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "luxury",
            "location": "BLR-APT",
            "brand": "Mercedes-Benz",
            "model": "C200 Progressive",
            "manufacturing_year": 2025,
            "registration_number": "KA01DE9500",
            "color": "Obsidian Black",
            "fuel_type": "Petrol",
            "transmission": "Automatic",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("16.90"),
            "boot_space_liters": 455,
            "daily_rate": Decimal("8900.00"),
            "hourly_extension_rate": Decimal("900.00"),
            "security_deposit": Decimal("15000.00"),
            "odometer_km": 4600,
            "next_service_due_km": 15000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "mbux": True, "burmester_audio": True, "ambient_lighting": True},
            "description": "Mild-hybrid luxury sedan featuring portrait MBUX cockpit and whisper-quiet cabin.",
            "rental_conditions": "Minimum driver age 25 with 3+ years driving licence history.",
            "image": "https://images.unsplash.com/photo-1618843479313-40f8afb4b4d8?auto=format&fit=crop&w=1000&q=80",
        },
        {
            "category": "luxury",
            "location": "BLR-IND",
            "brand": "Audi",
            "model": "Q5 Technology Quattro",
            "manufacturing_year": 2025,
            "registration_number": "KA03DE9800",
            "color": "Navarra Blue",
            "fuel_type": "Petrol",
            "transmission": "Automatic",
            "seating_capacity": 5,
            "mileage_kmpl": Decimal("13.50"),
            "boot_space_liters": 520,
            "daily_rate": Decimal("9800.00"),
            "hourly_extension_rate": Decimal("950.00"),
            "security_deposit": Decimal("15000.00"),
            "odometer_km": 5800,
            "next_service_due_km": 15000,
            "allows_multi_location_return": True,
            "features_json": {"ac": True, "quattro_awd": True, "virtual_cockpit": True, "panoramic_sunroof": True},
            "description": "All-wheel-drive flagship luxury SUV delivering effortless grand-touring refinement.",
            "rental_conditions": "Minimum driver age 25. Dedicated VIP roadside assistance included.",
            "image": "https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?auto=format&fit=crop&w=1000&q=80",
        },
    ]

    added = _insert_vehicles(db, extended_vehicles_spec, categories, locations)
    db.commit()
    return {
        "locations": len(locations),
        "categories": len(categories),
        "vehicles_added": base_summary["vehicles_added"] + added,
    }


if __name__ == "__main__":
    session = SessionLocal()
    try:
        summary = seed_extended_fleet_data(session)
        print("DriveEase catalog seeded:", summary)
    finally:
        session.close()
