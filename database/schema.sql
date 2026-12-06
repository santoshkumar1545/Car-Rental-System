-- ============================================================================
-- DriveEase Smart Car Rental Management System - MySQL 8.0 Schema
-- Normalized 21-table relational database with constraints, indexes & triggers
-- ============================================================================

CREATE DATABASE IF NOT EXISTS driveease_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE driveease_db;

SET FOREIGN_KEY_CHECKS = 0;

-- 1. users
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(120) NOT NULL,
  email VARCHAR(255) NOT NULL UNIQUE,
  phone_number VARCHAR(20) NULL UNIQUE,
  password_hash VARCHAR(255) NULL,
  google_id VARCHAR(255) NULL UNIQUE,
  auth_provider VARCHAR(30) NOT NULL DEFAULT 'local',
  role VARCHAR(20) NOT NULL DEFAULT 'customer',
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  is_email_verified BOOLEAN NOT NULL DEFAULT FALSE,
  is_profile_completed BOOLEAN NOT NULL DEFAULT FALSE,
  email_verification_token VARCHAR(255) NULL,
  email_verification_expires_at DATETIME NULL,
  password_reset_token VARCHAR(255) NULL,
  password_reset_expires_at DATETIME NULL,
  referral_code VARCHAR(20) NULL UNIQUE,
  referred_by_user_id INT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT ck_users_role CHECK (role IN ('customer', 'admin')),
  CONSTRAINT ck_users_auth_provider CHECK (auth_provider IN ('local', 'google')),
  CONSTRAINT fk_users_referred_by FOREIGN KEY (referred_by_user_id) REFERENCES users(id) ON DELETE SET NULL,
  INDEX ix_users_email (email),
  INDEX ix_users_phone (phone_number),
  INDEX ix_users_role (role)
) ENGINE=InnoDB;

-- 2. user_profiles
CREATE TABLE IF NOT EXISTS user_profiles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  residential_address TEXT NULL,
  city VARCHAR(100) NULL,
  state VARCHAR(100) NULL,
  postal_code VARCHAR(20) NULL,
  driving_licence_number VARCHAR(50) NULL UNIQUE,
  driving_licence_expiry DATE NULL,
  driving_licence_doc_url VARCHAR(500) NULL,
  is_licence_verified BOOLEAN NOT NULL DEFAULT FALSE,
  preferred_vehicle_category VARCHAR(50) NULL,
  preferred_fuel_type VARCHAR(30) NULL,
  preferred_rental_budget DECIMAL(10, 2) NULL,
  preferred_transmission VARCHAR(30) NULL,
  loyalty_tier VARCHAR(20) NOT NULL DEFAULT 'Silver',
  total_loyalty_points INT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT ck_user_profiles_loyalty_tier CHECK (loyalty_tier IN ('Silver', 'Gold', 'Platinum')),
  CONSTRAINT ck_user_profiles_points_nonneg CHECK (total_loyalty_points >= 0),
  CONSTRAINT fk_user_profiles_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 3. rental_locations
CREATE TABLE IF NOT EXISTS rental_locations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(150) NOT NULL,
  code VARCHAR(20) NOT NULL UNIQUE,
  address TEXT NOT NULL,
  city VARCHAR(100) NOT NULL,
  state VARCHAR(100) NOT NULL,
  postal_code VARCHAR(20) NULL,
  latitude DECIMAL(9, 6) NULL,
  longitude DECIMAL(9, 6) NULL,
  contact_phone VARCHAR(20) NULL,
  opening_hours VARCHAR(100) NOT NULL DEFAULT '06:00 - 23:00',
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX ix_rental_locations_city (city)
) ENGINE=InnoDB;

-- 4. vehicle_categories
CREATE TABLE IF NOT EXISTS vehicle_categories (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(50) NOT NULL UNIQUE,
  slug VARCHAR(50) NOT NULL UNIQUE,
  description TEXT NULL,
  base_deposit_amount DECIMAL(10, 2) NOT NULL DEFAULT 5000.00,
  icon_name VARCHAR(50) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 5. vehicles
CREATE TABLE IF NOT EXISTS vehicles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  category_id INT NOT NULL,
  location_id INT NOT NULL,
  brand VARCHAR(80) NOT NULL,
  model VARCHAR(100) NOT NULL,
  manufacturing_year INT NOT NULL,
  registration_number VARCHAR(30) NOT NULL UNIQUE,
  vin VARCHAR(30) NULL UNIQUE,
  color VARCHAR(40) NULL,
  fuel_type VARCHAR(30) NOT NULL,
  transmission VARCHAR(30) NOT NULL,
  seating_capacity INT NOT NULL,
  mileage_kmpl DECIMAL(6, 2) NOT NULL,
  boot_space_liters INT NULL,
  daily_rate DECIMAL(10, 2) NOT NULL,
  hourly_extension_rate DECIMAL(10, 2) NULL,
  security_deposit DECIMAL(10, 2) NOT NULL DEFAULT 5000.00,
  odometer_km INT NOT NULL DEFAULT 0,
  next_service_due_km INT NOT NULL DEFAULT 10000,
  allows_multi_location_return BOOLEAN NOT NULL DEFAULT FALSE,
  availability_status VARCHAR(30) NOT NULL DEFAULT 'Available',
  features_json JSON NULL,
  description TEXT NULL,
  rental_conditions TEXT NULL,
  average_rating DECIMAL(3, 2) NOT NULL DEFAULT 0.00,
  total_reviews INT NOT NULL DEFAULT 0,
  total_bookings_count INT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT ck_vehicles_fuel_type CHECK (fuel_type IN ('Petrol', 'Diesel', 'Electric', 'Hybrid')),
  CONSTRAINT ck_vehicles_transmission CHECK (transmission IN ('Automatic', 'Manual')),
  CONSTRAINT ck_vehicles_status CHECK (availability_status IN ('Available', 'Rented', 'Maintenance', 'Inactive')),
  CONSTRAINT ck_vehicles_seats_pos CHECK (seating_capacity > 0),
  CONSTRAINT ck_vehicles_daily_rate_pos CHECK (daily_rate > 0),
  CONSTRAINT fk_vehicles_category FOREIGN KEY (category_id) REFERENCES vehicle_categories(id) ON DELETE RESTRICT,
  CONSTRAINT fk_vehicles_location FOREIGN KEY (location_id) REFERENCES rental_locations(id) ON DELETE RESTRICT,
  INDEX ix_vehicles_discovery (category_id, availability_status, daily_rate),
  INDEX ix_vehicles_brand (brand),
  INDEX ix_vehicles_fuel (fuel_type),
  INDEX ix_vehicles_transmission (transmission)
) ENGINE=InnoDB;

-- 6. vehicle_images
CREATE TABLE IF NOT EXISTS vehicle_images (
  id INT AUTO_INCREMENT PRIMARY KEY,
  vehicle_id INT NOT NULL,
  image_url VARCHAR(500) NOT NULL,
  alt_text VARCHAR(150) NULL,
  is_primary BOOLEAN NOT NULL DEFAULT FALSE,
  display_order INT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_vehicle_images_vehicle FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE,
  INDEX ix_vehicle_images_vehicle (vehicle_id)
) ENGINE=InnoDB;

-- 7. pricing_rules
CREATE TABLE IF NOT EXISTS pricing_rules (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  rule_type VARCHAR(40) NOT NULL,
  category_id INT NULL,
  multiplier DECIMAL(5, 3) NOT NULL DEFAULT 1.000,
  flat_adjustment DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  min_days INT NULL,
  min_advance_days INT NULL,
  start_date DATE NULL,
  end_date DATE NULL,
  priority INT NOT NULL DEFAULT 10,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  description TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT ck_pricing_rules_type CHECK (rule_type IN ('weekend', 'holiday', 'seasonal', 'high_demand', 'long_duration', 'early_bird')),
  CONSTRAINT ck_pricing_rules_multiplier_pos CHECK (multiplier > 0),
  CONSTRAINT fk_pricing_rules_category FOREIGN KEY (category_id) REFERENCES vehicle_categories(id) ON DELETE SET NULL,
  INDEX ix_pricing_rules_type (rule_type)
) ENGINE=InnoDB;

-- 8. coupons
CREATE TABLE IF NOT EXISTS coupons (
  id INT AUTO_INCREMENT PRIMARY KEY,
  code VARCHAR(40) NOT NULL UNIQUE,
  description VARCHAR(255) NULL,
  discount_type VARCHAR(20) NOT NULL,
  discount_value DECIMAL(10, 2) NOT NULL,
  min_booking_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  max_discount_amount DECIMAL(10, 2) NULL,
  usage_limit INT NULL,
  used_count INT NOT NULL DEFAULT 0,
  valid_from DATETIME NOT NULL,
  valid_until DATETIME NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT ck_coupons_type CHECK (discount_type IN ('percentage', 'flat')),
  CONSTRAINT ck_coupons_value_pos CHECK (discount_value > 0),
  CONSTRAINT ck_coupons_used_nonneg CHECK (used_count >= 0)
) ENGINE=InnoDB;

-- 9. bookings
CREATE TABLE IF NOT EXISTS bookings (
  id INT AUTO_INCREMENT PRIMARY KEY,
  booking_code VARCHAR(30) NOT NULL UNIQUE,
  user_id INT NOT NULL,
  vehicle_id INT NOT NULL,
  pickup_location_id INT NOT NULL,
  return_location_id INT NOT NULL,
  pickup_datetime DATETIME NOT NULL,
  return_datetime DATETIME NOT NULL,
  actual_return_datetime DATETIME NULL,
  driver_name VARCHAR(120) NOT NULL,
  driver_phone VARCHAR(20) NOT NULL,
  driver_licence_number VARCHAR(50) NOT NULL,
  driver_licence_doc_url VARCHAR(500) NULL,
  insurance_selected BOOLEAN NOT NULL DEFAULT FALSE,
  insurance_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  base_rental_amount DECIMAL(10, 2) NOT NULL,
  dynamic_pricing_adjustment DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  pricing_breakdown_json JSON NULL,
  coupon_id INT NULL,
  discount_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  loyalty_points_redeemed INT NOT NULL DEFAULT 0,
  loyalty_discount_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  tax_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  service_fee DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  security_deposit DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  total_amount DECIMAL(10, 2) NOT NULL,
  status VARCHAR(30) NOT NULL DEFAULT 'Pending',
  cancellation_reason TEXT NULL,
  cancelled_at DATETIME NULL,
  refund_status VARCHAR(30) NOT NULL DEFAULT 'None',
  extension_hours INT NOT NULL DEFAULT 0,
  notes TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT ck_bookings_status CHECK (status IN ('Pending', 'Confirmed', 'Active', 'Completed', 'Cancelled')),
  CONSTRAINT ck_bookings_refund_status CHECK (refund_status IN ('None', 'Pending', 'Processed', 'Failed')),
  CONSTRAINT ck_bookings_valid_window CHECK (return_datetime > pickup_datetime),
  CONSTRAINT ck_bookings_total_nonneg CHECK (total_amount >= 0),
  CONSTRAINT fk_bookings_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT,
  CONSTRAINT fk_bookings_vehicle FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE RESTRICT,
  CONSTRAINT fk_bookings_pickup_loc FOREIGN KEY (pickup_location_id) REFERENCES rental_locations(id) ON DELETE RESTRICT,
  CONSTRAINT fk_bookings_return_loc FOREIGN KEY (return_location_id) REFERENCES rental_locations(id) ON DELETE RESTRICT,
  CONSTRAINT fk_bookings_coupon FOREIGN KEY (coupon_id) REFERENCES coupons(id) ON DELETE SET NULL,
  INDEX ix_bookings_user (user_id),
  INDEX ix_bookings_vehicle_dates_status (vehicle_id, status, pickup_datetime, return_datetime)
) ENGINE=InnoDB;

-- 10. booking_status_history
CREATE TABLE IF NOT EXISTS booking_status_history (
  id INT AUTO_INCREMENT PRIMARY KEY,
  booking_id INT NOT NULL,
  old_status VARCHAR(30) NULL,
  new_status VARCHAR(30) NOT NULL,
  changed_by_user_id INT NULL,
  remarks TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_bsh_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
  CONSTRAINT fk_bsh_user FOREIGN KEY (changed_by_user_id) REFERENCES users(id) ON DELETE SET NULL,
  INDEX ix_bsh_booking (booking_id)
) ENGINE=InnoDB;

-- 11. payments
CREATE TABLE IF NOT EXISTS payments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  booking_id INT NOT NULL,
  user_id INT NOT NULL,
  gateway VARCHAR(40) NOT NULL DEFAULT 'razorpay',
  gateway_order_id VARCHAR(120) NULL UNIQUE,
  gateway_payment_id VARCHAR(120) NULL UNIQUE,
  gateway_signature VARCHAR(255) NULL,
  transaction_id VARCHAR(120) NULL UNIQUE,
  payment_method VARCHAR(30) NULL,
  amount DECIMAL(10, 2) NOT NULL,
  currency VARCHAR(10) NOT NULL DEFAULT 'INR',
  payment_type VARCHAR(30) NOT NULL DEFAULT 'booking',
  status VARCHAR(30) NOT NULL DEFAULT 'Pending',
  refund_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  refund_reference_id VARCHAR(120) NULL,
  failure_reason TEXT NULL,
  paid_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT ck_payments_type CHECK (payment_type IN ('booking', 'deposit', 'extension', 'refund')),
  CONSTRAINT ck_payments_status CHECK (status IN ('Pending', 'Success', 'Failed', 'Refunded', 'Partially Refunded')),
  CONSTRAINT ck_payments_amount_nonneg CHECK (amount >= 0),
  CONSTRAINT fk_payments_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE RESTRICT,
  CONSTRAINT fk_payments_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT,
  INDEX ix_payments_booking (booking_id),
  INDEX ix_payments_user (user_id),
  INDEX ix_payments_status (status)
) ENGINE=InnoDB;

-- 12. invoices
CREATE TABLE IF NOT EXISTS invoices (
  id INT AUTO_INCREMENT PRIMARY KEY,
  invoice_number VARCHAR(40) NOT NULL UNIQUE,
  booking_id INT NOT NULL UNIQUE,
  payment_id INT NULL,
  subtotal DECIMAL(10, 2) NOT NULL,
  tax_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  discount_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  total_amount DECIMAL(10, 2) NOT NULL,
  pdf_file_path VARCHAR(500) NULL,
  issued_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_invoices_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE RESTRICT,
  CONSTRAINT fk_invoices_payment FOREIGN KEY (payment_id) REFERENCES payments(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- 13. rental_agreements
CREATE TABLE IF NOT EXISTS rental_agreements (
  id INT AUTO_INCREMENT PRIMARY KEY,
  agreement_number VARCHAR(40) NOT NULL UNIQUE,
  booking_id INT NOT NULL UNIQUE,
  user_id INT NOT NULL,
  vehicle_id INT NOT NULL,
  terms_version VARCHAR(20) NOT NULL DEFAULT '1.0',
  terms_text TEXT NOT NULL,
  accepted_by_customer BOOLEAN NOT NULL DEFAULT FALSE,
  accepted_at DATETIME NULL,
  pdf_file_path VARCHAR(500) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_ra_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
  CONSTRAINT fk_ra_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT,
  CONSTRAINT fk_ra_vehicle FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- 14. inspections
CREATE TABLE IF NOT EXISTS inspections (
  id INT AUTO_INCREMENT PRIMARY KEY,
  booking_id INT NOT NULL,
  vehicle_id INT NOT NULL,
  inspector_user_id INT NULL,
  inspection_type VARCHAR(20) NOT NULL,
  odometer_reading INT NOT NULL,
  fuel_level_percent INT NOT NULL,
  exterior_condition VARCHAR(30) NOT NULL DEFAULT 'Good',
  interior_condition VARCHAR(30) NOT NULL DEFAULT 'Good',
  scratches_damages_notes TEXT NULL,
  checklist_json JSON NULL,
  report_pdf_path VARCHAR(500) NULL,
  inspected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT ck_inspections_type CHECK (inspection_type IN ('pickup', 'return')),
  CONSTRAINT ck_inspections_fuel_range CHECK (fuel_level_percent BETWEEN 0 AND 100),
  CONSTRAINT ck_inspections_odometer_nonneg CHECK (odometer_reading >= 0),
  CONSTRAINT fk_inspections_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
  CONSTRAINT fk_inspections_vehicle FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE RESTRICT,
  CONSTRAINT fk_inspections_inspector FOREIGN KEY (inspector_user_id) REFERENCES users(id) ON DELETE SET NULL,
  INDEX ix_inspections_booking (booking_id)
) ENGINE=InnoDB;

-- 15. inspection_images
CREATE TABLE IF NOT EXISTS inspection_images (
  id INT AUTO_INCREMENT PRIMARY KEY,
  inspection_id INT NOT NULL,
  image_url VARCHAR(500) NOT NULL,
  caption VARCHAR(150) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_inspection_images_inspection FOREIGN KEY (inspection_id) REFERENCES inspections(id) ON DELETE CASCADE,
  INDEX ix_inspection_images_inspection (inspection_id)
) ENGINE=InnoDB;

-- 16. maintenance_records
CREATE TABLE IF NOT EXISTS maintenance_records (
  id INT AUTO_INCREMENT PRIMARY KEY,
  vehicle_id INT NOT NULL,
  service_type VARCHAR(80) NOT NULL,
  description TEXT NULL,
  odometer_at_service INT NOT NULL,
  next_service_km INT NULL,
  service_cost DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  service_date DATE NOT NULL,
  completion_date DATE NULL,
  status VARCHAR(30) NOT NULL DEFAULT 'Scheduled',
  performed_by VARCHAR(120) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT ck_maintenance_status CHECK (status IN ('Scheduled', 'In Progress', 'Completed')),
  CONSTRAINT ck_maintenance_odometer_nonneg CHECK (odometer_at_service >= 0),
  CONSTRAINT fk_maintenance_vehicle FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE,
  INDEX ix_maintenance_vehicle (vehicle_id)
) ENGINE=InnoDB;

-- 17. reviews
CREATE TABLE IF NOT EXISTS reviews (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  vehicle_id INT NOT NULL,
  booking_id INT NOT NULL UNIQUE,
  rating INT NOT NULL,
  title VARCHAR(120) NULL,
  comment TEXT NULL,
  is_verified_rental BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT ck_reviews_rating CHECK (rating BETWEEN 1 AND 5),
  CONSTRAINT fk_reviews_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_reviews_vehicle FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE,
  CONSTRAINT fk_reviews_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
  INDEX ix_reviews_user (user_id),
  INDEX ix_reviews_vehicle (vehicle_id)
) ENGINE=InnoDB;

-- 18. favourites
CREATE TABLE IF NOT EXISTS favourites (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  vehicle_id INT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_favourites_user_vehicle UNIQUE (user_id, vehicle_id),
  CONSTRAINT fk_favourites_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_favourites_vehicle FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE,
  INDEX ix_favourites_user (user_id),
  INDEX ix_favourites_vehicle (vehicle_id)
) ENGINE=InnoDB;

-- 19. notifications
CREATE TABLE IF NOT EXISTS notifications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  title VARCHAR(150) NOT NULL,
  message TEXT NOT NULL,
  notification_type VARCHAR(40) NOT NULL DEFAULT 'general',
  is_read BOOLEAN NOT NULL DEFAULT FALSE,
  email_sent BOOLEAN NOT NULL DEFAULT FALSE,
  scheduled_for DATETIME NULL,
  sent_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_notifications_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX ix_notifications_user (user_id),
  INDEX ix_notifications_is_read (is_read)
) ENGINE=InnoDB;

-- 20. loyalty_points
CREATE TABLE IF NOT EXISTS loyalty_points (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  booking_id INT NULL,
  points_change INT NOT NULL,
  transaction_type VARCHAR(30) NOT NULL,
  description VARCHAR(255) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT ck_loyalty_transaction_type CHECK (transaction_type IN ('earned', 'redeemed', 'referral_bonus', 'expired', 'adjustment')),
  CONSTRAINT fk_loyalty_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_loyalty_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE SET NULL,
  INDEX ix_loyalty_user (user_id)
) ENGINE=InnoDB;

-- 21. emergency_requests
CREATE TABLE IF NOT EXISTS emergency_requests (
  id INT AUTO_INCREMENT PRIMARY KEY,
  booking_id INT NOT NULL,
  user_id INT NOT NULL,
  vehicle_id INT NOT NULL,
  issue_type VARCHAR(60) NOT NULL,
  description TEXT NOT NULL,
  location_text VARCHAR(255) NOT NULL,
  latitude DECIMAL(9, 6) NULL,
  longitude DECIMAL(9, 6) NULL,
  status VARCHAR(30) NOT NULL DEFAULT 'Open',
  assigned_responder VARCHAR(120) NULL,
  resolved_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT ck_emergency_issue_type CHECK (issue_type IN ('breakdown', 'accident', 'flat_tire', 'battery', 'fuel', 'other')),
  CONSTRAINT ck_emergency_status CHECK (status IN ('Open', 'Dispatched', 'Resolved', 'Cancelled')),
  CONSTRAINT fk_emergency_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
  CONSTRAINT fk_emergency_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_emergency_vehicle FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE RESTRICT,
  INDEX ix_emergency_booking (booking_id),
  INDEX ix_emergency_user (user_id),
  INDEX ix_emergency_status (status)
) ENGINE=InnoDB;

SET FOREIGN_KEY_CHECKS = 1;

-- ============================================================================
-- Triggers: Prevent overlapping Confirmed or Active bookings for same vehicle
-- ============================================================================
DELIMITER $$

DROP TRIGGER IF EXISTS trg_bookings_prevent_overlap_insert$$
CREATE TRIGGER trg_bookings_prevent_overlap_insert
BEFORE INSERT ON bookings
FOR EACH ROW
BEGIN
  IF NEW.status IN ('Confirmed', 'Active') THEN
    IF EXISTS (
      SELECT 1 FROM bookings
      WHERE vehicle_id = NEW.vehicle_id
        AND status IN ('Confirmed', 'Active')
        AND pickup_datetime < NEW.return_datetime
        AND return_datetime > NEW.pickup_datetime
    ) THEN
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Overlapping confirmed or active booking exists for this vehicle.';
    END IF;
  END IF;
END$$

DROP TRIGGER IF EXISTS trg_bookings_prevent_overlap_update$$
CREATE TRIGGER trg_bookings_prevent_overlap_update
BEFORE UPDATE ON bookings
FOR EACH ROW
BEGIN
  IF NEW.status IN ('Confirmed', 'Active') THEN
    IF EXISTS (
      SELECT 1 FROM bookings
      WHERE vehicle_id = NEW.vehicle_id
        AND id <> NEW.id
        AND status IN ('Confirmed', 'Active')
        AND pickup_datetime < NEW.return_datetime
        AND return_datetime > NEW.pickup_datetime
    ) THEN
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Overlapping confirmed or active booking exists for this vehicle.';
    END IF;
  END IF;
END$$

DELIMITER ;
