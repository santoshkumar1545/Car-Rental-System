# DriveEase REST API Reference

Base URL: `http://localhost:8000/api/v1`  
Interactive Swagger UI: `http://localhost:8000/docs`

## 1. Health & Diagnostics
- `GET /health` — Service readiness & version
- `GET /health/db` — MySQL connectivity check (`SELECT 1`)

## 2. Authentication & Profiles
- `POST /auth/register` — Register customer account (`full_name`, `email`, `phone_number`, `password`, optional `referral_code`)
- `POST /auth/login` — Authenticate with email & password
- `POST /auth/google` — Authenticate via Google OAuth ID token
- `POST /auth/refresh` — Exchange refresh token for new JWT pair
- `POST /auth/logout` — Authenticated session logout
- `POST /auth/verify-email` / `POST /auth/resend-verification` — Email token verification
- `POST /auth/forgot-password` / `POST /auth/reset-password` — Email-verified password recovery
- `GET /users/me` — Get current user & profile
- `PUT /users/me/profile` — Complete or update profile, driving licence & preferences
- `POST /users/me/licence-upload` — Upload driving licence copy (JPG/PNG/PDF with magic-byte check)
- `GET /users` *(Admin)* — List registered users

## 3. Vehicles, Search & Comparison
- `GET /vehicles/categories` — List vehicle categories
- `GET /vehicles/locations` — List active rental hubs
- `GET /vehicles/filters/meta` — Distinct brands, seats, and price bounds
- `GET /vehicles` — Multi-filter discovery (`search`, `category`, `location_id`, `fuel_type`, `transmission`, `brand`, `min_price`, `max_price`, `min_seats`, `min_rating`, `pickup_datetime`, `return_datetime`, `sort_by`)
- `GET /vehicles/compare?vehicle_ids=1,2,3&priority=balanced` — Compare 2–3 vehicles
- `GET /vehicles/{vehicle_id}` — Vehicle specs, gallery, rental terms & reviews
- `POST /vehicles/{vehicle_id}/favourite` & `GET /vehicles/favourites/me` — Toggle & list favourites
- `POST /vehicles` *(Admin)*, `PUT /vehicles/{vehicle_id}` *(Admin)*, `PATCH /vehicles/{vehicle_id}/availability` *(Admin)*, `DELETE /vehicles/{vehicle_id}` *(Admin)*
- `POST /vehicles/{vehicle_id}/images` *(Admin)*, `POST /vehicles/{vehicle_id}/images/url` *(Admin)*, `DELETE /vehicles/{vehicle_id}/images/{image_id}` *(Admin)*

## 4. Bookings & Smart Availability
- `GET /bookings/vehicles/{vehicle_id}/availability` — Blocked booking/maintenance dates
- `POST /bookings` — Create conflict-free reservation with dynamic pricing, coupons & loyalty points
- `GET /bookings/me` & `GET /bookings/{booking_id}` — Customer bookings & owner/admin detail
- `POST /bookings/{booking_id}/cancel` — Cancel with policy-based refund tier
- `POST /bookings/{booking_id}/extend` — Extend return time subject to availability
- `GET /bookings` *(Admin)* & `PATCH /bookings/{booking_id}/status` *(Admin)*

## 5. Dynamic Pricing & Trip Cost Calculator
- `POST /pricing/quote` — Live transparent dynamic pricing breakdown
- `POST /pricing/trip-calculator` — Trip cost & Geopy distance estimator (`is_estimate: true`)
- `GET /pricing/rules`, `POST /pricing/rules` *(Admin)*, `PUT /pricing/rules/{id}` *(Admin)*, `PATCH /pricing/rules/{id}/toggle` *(Admin)*, `DELETE /pricing/rules/{id}` *(Admin)*

## 6. Payments, Refunds & PDFs
- `POST /payments/create-order` — Create Razorpay test-mode order
- `POST /payments/verify` — Verify HMAC-SHA256 signature, confirm booking & issue PDF invoice
- `POST /payments/record-failure` — Log payment failure
- `GET /payments/me` & `GET /payments` *(Admin)*
- `POST /payments/{payment_id}/refund` *(Admin)* — Process Razorpay refund
- `GET /payments/invoices/me`, `GET /payments/invoices/{booking_id}`, `GET /payments/invoices/{booking_id}/pdf`
- `GET /payments/agreements/{booking_id}/pdf` — Downloadable digital rental agreement

## 7. Dashboards, AI & Advanced Modules
- `GET /dashboard/customer`, `PATCH /dashboard/notifications/{id}/read`, `POST /dashboard/notifications/read-all`
- `GET /admin/analytics`, `GET /admin/finance`, `GET /admin/customers`, `GET /admin/customers/{id}/bookings`, `PATCH /admin/customers/{id}/verify-licence`, `PATCH /admin/customers/{id}/status`, `GET /admin/maintenance`, `POST /admin/maintenance`, `PATCH /admin/maintenance/{id}`
- `POST /ai/recommendations` & `POST /ai/assistant`
- `POST /advanced/inspections`, `GET /advanced/inspections/booking/{booking_id}`, `POST /advanced/inspections/{id}/images`, `GET /advanced/inspections/{id}/pdf`
- `GET /advanced/loyalty/me`, `POST /advanced/reviews`, `GET /advanced/weather-suggestions`
- `POST /advanced/emergencies`, `GET /advanced/emergencies/me`, `GET /advanced/emergencies` *(Admin)*, `PATCH /advanced/emergencies/{id}` *(Admin)*
- `GET /advanced/maintenance-predictions` *(Admin)*, `POST /advanced/reminders/dispatch` *(Admin)*
