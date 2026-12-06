-- ============================================================================
-- DriveEase Sample Fleet & Configuration Seed Data
-- Safe to run after database/schema.sql
-- ============================================================================

USE driveease_db;

INSERT IGNORE INTO rental_locations (id, name, code, address, city, state, postal_code, latitude, longitude, contact_phone, opening_hours)
VALUES
  (1, 'DriveEase Bengaluru Airport Hub', 'BLR-APT', 'Kempegowda International Airport Road, Devanahalli', 'Bengaluru', 'Karnataka', '560300', 13.198635, 77.706593, '+91-80-40001001', '00:00 - 23:59'),
  (2, 'DriveEase Indiranagar Central', 'BLR-IND', '100 Feet Road, HAL 2nd Stage, Indiranagar', 'Bengaluru', 'Karnataka', '560038', 12.978369, 77.640836, '+91-80-40001002', '06:00 - 23:00'),
  (3, 'DriveEase Mumbai Bandra Hub', 'BOM-BND', 'Linking Road, Bandra West', 'Mumbai', 'Maharashtra', '400050', 19.060692, 72.836249, '+91-22-40002001', '06:00 - 23:00'),
  (4, 'DriveEase Pune Koregaon Hub', 'PNQ-KGP', 'North Main Road, Koregaon Park', 'Pune', 'Maharashtra', '411001', 18.536208, 73.893975, '+91-20-40003001', '07:00 - 22:30');

INSERT IGNORE INTO vehicle_categories (id, name, slug, description, base_deposit_amount, icon_name)
VALUES
  (1, 'SUV', 'suv', 'Spacious multi-utility vehicles ideal for family road trips and highway cruising.', 6000.00, 'Car'),
  (2, 'Sedan', 'sedan', 'Refined executive and city sedans balancing comfort and efficiency.', 5000.00, 'CarFront'),
  (3, 'Hatchback', 'hatchback', 'Agile compact cars built for effortless urban commuting.', 3500.00, 'Gauge'),
  (4, 'Luxury', 'luxury', 'Flagship premium automobiles with executive comfort and performance.', 15000.00, 'Crown'),
  (5, 'Electric', 'electric', 'Zero-emission electric vehicles with silent torque and smart telemetry.', 7000.00, 'Zap');

INSERT IGNORE INTO vehicles (
  id, category_id, location_id, brand, model, manufacturing_year, registration_number,
  color, fuel_type, transmission, seating_capacity, mileage_kmpl, boot_space_liters,
  daily_rate, hourly_extension_rate, security_deposit, odometer_km, next_service_due_km,
  allows_multi_location_return, availability_status, features_json, description, rental_conditions
)
VALUES
  (1, 1, 1, 'Mahindra', 'XUV700 AX7', 2025, 'KA01DE7001', 'Midnight Black', 'Diesel', 'Automatic', 7, 16.50, 240, 3400.00, 350.00, 6000.00, 14200, 20000, TRUE, 'Available',
   JSON_OBJECT('ac', true, 'gps', true, 'sunroof', true, 'adas', true, 'apple_carplay', true),
   '7-seater flagship SUV with ADAS, panoramic sunroof, and dual-zone climate control.',
   'Minimum driver age 21. Valid LMV driving licence required. 300 km/day free allowance.'),
  (2, 1, 2, 'Toyota', 'Innova Hycross VX', 2025, 'KA03DE2204', 'Platinum White', 'Hybrid', 'Automatic', 7, 21.10, 300, 3600.00, 380.00, 6000.00, 9800, 15000, TRUE, 'Available',
   JSON_OBJECT('ac', true, 'gps', true, 'captain_seats', true, 'rear_camera', true),
   'Self-charging strong hybrid MPV delivering exceptional mileage for long family trips.',
   'Minimum driver age 21. Return with matching fuel level.'),
  (3, 2, 2, 'Honda', 'City ZX e:HEV', 2024, 'KA03DE1189', 'Radiant Red', 'Hybrid', 'Automatic', 5, 24.50, 410, 2400.00, 250.00, 5000.00, 18400, 20000, TRUE, 'Available',
   JSON_OBJECT('ac', true, 'gps', true, 'sunroof', true, 'lane_watch', true),
   'Smooth hybrid sedan built for comfortable city and intercity drives.',
   '250 km/day included. Tolls and parking borne by renter.'),
  (4, 3, 1, 'Hyundai', 'i20 Asta (O)', 2024, 'KA01DE4412', 'Titan Grey', 'Petrol', 'Manual', 5, 20.30, 311, 1650.00, 180.00, 3500.00, 21500, 25000, FALSE, 'Available',
   JSON_OBJECT('ac', true, 'bluetooth', true, 'wireless_charging', true, 'sunroof', true),
   'Feature-packed premium hatchback ideal for nimble city travel.',
   'Same-city hub return only.'),
  (5, 5, 2, 'Tata', 'Nexon.ev Empowered LR', 2025, 'KA03DE9005', 'Intensi-Teal', 'Electric', 'Automatic', 5, 32.00, 350, 2600.00, 280.00, 7000.00, 6400, 15000, TRUE, 'Available',
   JSON_OBJECT('ac', true, 'gps', true, 'fast_charging', true, 'ventilated_seats', true, '360_camera', true),
   'Long-range electric SUV with 360-degree camera and DC fast-charging support.',
   'Return with at least 20% battery charge.'),
  (6, 4, 3, 'BMW', '330Li M Sport', 2025, 'MH02DE8801', 'Mineral White', 'Petrol', 'Automatic', 5, 14.80, 480, 7800.00, 800.00, 15000.00, 7200, 15000, TRUE, 'Available',
   JSON_OBJECT('ac', true, 'gps', true, 'panoramic_sunroof', true, 'harman_kardon', true, 'ambient_lighting', true),
   'Long-wheelbase luxury sports sedan tailored for executive travel.',
   'Minimum driver age 25 with 3+ years licence history.');

INSERT IGNORE INTO pricing_rules (id, name, rule_type, category_id, multiplier, flat_adjustment, min_days, min_advance_days, priority, is_active, description)
VALUES
  (1, 'Weekend Surge Pricing', 'weekend', NULL, 1.150, 0.00, NULL, NULL, 10, TRUE, '15% dynamic surge applied on Friday–Sunday rental days.'),
  (2, 'Weekly Long-Stay Discount', 'long_duration', NULL, 0.900, 0.00, 7, NULL, 20, TRUE, '10% discount automatically applied for rentals of 7 days or more.'),
  (3, 'Early Bird Advance Discount', 'early_bird', NULL, 0.950, 0.00, NULL, 14, 30, TRUE, '5% discount when booked at least 14 days before pickup.');

INSERT IGNORE INTO coupons (id, code, description, discount_type, discount_value, min_booking_amount, max_discount_amount, usage_limit, valid_from, valid_until, is_active)
VALUES
  (1, 'WELCOME10', '10% off on your first DriveEase rental (up to ₹1,000).', 'percentage', 10.00, 2000.00, 1000.00, 1000, '2026-01-01 00:00:00', '2027-12-31 23:59:59', TRUE),
  (2, 'DRIVE500', 'Flat ₹500 off on bookings above ₹5,000.', 'flat', 500.00, 5000.00, 500.00, 500, '2026-01-01 00:00:00', '2027-12-31 23:59:59', TRUE);
