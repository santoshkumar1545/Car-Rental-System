# DriveEase — Smart Car Rental Management System

**DriveEase** is a full-stack, production-style smart car rental platform built with **React 18, Vite, Tailwind CSS, FastAPI, SQLAlchemy 2.0, and MySQL 8.0** (with optional SQLite support for instant local previews and isolated testing). It delivers end-to-end vehicle discovery, side-by-side comparison, dynamic pricing, trip cost estimation, real-time conflict-free booking, Razorpay checkout, downloadable PDF invoices/agreements/inspections, Google OAuth Sign-In, Dark & Light themes, AI vehicle recommendations, and an Admin Control Center.

---

## Table of Contents

1. [Core Features](#core-features)
2. [Tech Stack](#tech-stack)
3. [Repository Structure](#repository-structure)
4. [Quick Start (Local Development)](#quick-start-local-development)
5. [Google OAuth Setup Guide](#google-oauth-setup-guide)
6. [Environment Variables Reference](#environment-variables-reference)
7. [Database Schema & Seeding](#database-schema--seeding)
8. [Frontend Routes Overview](#frontend-routes-overview)
9. [Backend API Summary](#backend-api-summary)
10. [Docker Production Deployment](#docker-production-deployment)
11. [Testing & Build Verification](#testing--build-verification)
12. [Security Highlights](#security-highlights)

---

## Core Features

### 1. Authentication, Google Login & Driver Onboarding
- **Email/Password & JWT (`HS256`) Auth**: Access + refresh tokens, `bcrypt` password hashing, email verification tokens, and forgot/reset password flows ([auth.py](backend/app/routes/auth.py)).
- **Google OAuth Sign-In**: Seamless Google Identity Services (`Continue with Google`) integration on Login and Register pages with automatic backend client-ID discovery (`GET /api/v1/auth/google/config`) and Google ID token verification (`POST /api/v1/auth/google`).
- **Role-Based Access Control (RBAC)**: `customer` and `admin` roles enforced via FastAPI dependencies and frontend `ProtectedRoute`.
- **Profile & Licence Verification**: Profile completion workflow with residential details, driving licence expiry validation, and driving licence upload (`JPG`, `PNG`, `PDF`) verified with magic-byte checks.

### 2. Fleet Discovery, Comparison & UI Experience
- **Dark & Light Modes**: Persistent `ThemeContext` (`localStorage` + zero-flash boot script) with a refreshed Midnight Sapphire dark theme, Cool Pearl Mist light theme, and a live Light/Dark toggle in the navbar ([ThemeContext.jsx](frontend/src/context/ThemeContext.jsx)).
- **Multi-Criteria Fleet Search**: Search and filter by hub location, category (`SUV`, `Sedan`, `Hatchback`, `Luxury`, `Electric`), fuel type, transmission, brand, seating capacity, minimum rating, price range, and live date-range availability ([VehiclesPage.jsx](frontend/src/pages/VehiclesPage.jsx)).
- **Side-by-Side Comparison**: Compare up to 3 vehicles across specifications, mileage, luggage capacity, safety features, and priority-weighted highlights (`Balanced Value`, `Budget Friendly`, `Family Comfort`, `Fuel Economy`).
- **Reviews & Favourites**: Verified renter star ratings, written reviews, and saved favourite vehicles.

### 3. Booking Engine, Dynamic Pricing & Payments
- **Conflict-Free Availability Calendar**: Monthly booked-date calendar view plus double-booking prevention enforced both in the service layer and via MySQL `BEFORE INSERT` / `BEFORE UPDATE` triggers ([booking_guard.py](backend/app/services/booking_guard.py), [schema.sql](database/schema.sql)).
- **Dynamic Pricing Engine**: Configurable pricing rules supporting weekend surge (`1.15x`), holidays, seasonal demand, high fleet utilization, long-stay discounts (`7+ days`), and early-bird advance discounts (`14+ days`) ([pricing_service.py](backend/app/services/pricing_service.py)).
- **Geopy Trip Cost Calculator**: Distance, fuel expense, rental breakdown, insurance, platform fee, GST, and refundable security deposit estimator across DriveEase hubs.
- **Multi-Location Return, Extensions & Tiered Cancellations**: Enforce hub return eligibility, extend active bookings with hourly/daily pricing, and apply tiered refund/loyalty restoration policies on cancellation.
- **Razorpay Test Checkout & ReportLab PDFs**: Order creation, HMAC-SHA256 signature verification, payment refunds, and downloadable PDF Tax Invoices, Digital Rental Agreements, and Pickup/Return Vehicle Inspection Reports ([pdf_service.py](backend/app/services/pdf_service.py)).

### 4. AI Modules, Dashboards & Post-Booking Care
- **AI Vehicle Recommendations**: Content-based matching factoring passenger count, trip purpose, profile preferences, and past rental history ([ai_service.py](backend/app/services/ai_service.py)).
- **Floating AI Rental Assistant**: Live fleet-grounded assistant answering customer questions with real vehicle availability, rates, and direct links ([RentalAssistantWidget.jsx](frontend/src/components/RentalAssistantWidget.jsx)).
- **Customer Dashboard**: Consolidated view of active rentals, upcoming trips, past bookings, notifications, favourites, loyalty tier (`Silver` / `Gold` / `Platinum`), referral code, and weather-aware trip advisories.
- **Admin Control Center**: Fleet CRUD & image management, booking lifecycle management, pricing rule manager, customer licence approval/rejection, maintenance status & mileage predictions, financial ledger, and Recharts revenue/utilization analytics ([AdminDashboardPage.jsx](frontend/src/pages/AdminDashboardPage.jsx)).
- **24/7 Emergency Roadside Assistance**: Instant roadside incident reporting and support tracking.

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 18, Vite 6, React Router 6, Tailwind CSS 3, Axios, Lucide Icons, Recharts |
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy 2.0, Pydantic v2, Uvicorn, HTTPX |
| **Database** | MySQL 8.0 (`pymysql`) + optional SQLite (`DATABASE_URL`) for quick preview/tests |
| **Security & Auth** | `bcrypt`, HS256 JWT tokens, Google OAuth2 ID token verification, Rate Limiting, Input Sanitization |
| **Documents & Geo** | ReportLab (PDF Invoices, Agreements, Inspections), Geopy (hub distance), Razorpay SDK/HMAC |
| **Testing & DevOps** | Pytest, Docker & Docker Compose, Nginx |

---

## Repository Structure

```text
Car Rental System/
├── backend/
│   ├── app/
│   │   ├── config/
│   │   │   ├── database.py          # SQLAlchemy engine (MySQL & SQLite preview support) + Base
│   │   │   └── settings.py          # Pydantic environment settings (resolves backend/.env cleanly)
│   │   ├── controllers/
│   │   │   └── health_controller.py # Service & DB health response builders
│   │   ├── middleware/
│   │   │   ├── auth.py              # JWT decoding & RBAC dependencies (get_current_user, require_admin)
│   │   │   ├── error_handler.py     # Global HTTP & validation error handlers
│   │   │   └── security.py          # Security headers & in-memory sliding-window rate limiter
│   │   ├── models/                  # 21 normalized SQLAlchemy ORM models
│   │   │   ├── user.py              # User, UserProfile
│   │   │   ├── location.py          # RentalLocation
│   │   │   ├── vehicle.py           # VehicleCategory, Vehicle, VehicleImage
│   │   │   ├── booking.py           # Booking, BookingStatusHistory
│   │   │   ├── pricing.py           # PricingRule, Coupon
│   │   │   ├── payment.py           # Payment, Invoice
│   │   │   ├── agreement.py         # RentalAgreement
│   │   │   ├── inspection.py        # VehicleInspection
│   │   │   ├── engagement.py        # Review, Favourite, Notification, ReferralReward
│   │   │   ├── emergency.py         # EmergencyRequest
│   │   │   └── maintenance.py       # MaintenanceRecord
│   │   ├── routes/                  # FastAPI API v1 routers (/api/v1/*)
│   │   │   ├── auth.py, users.py, vehicles.py, bookings.py, pricing.py
│   │   │   ├── payments.py, dashboard.py, admin.py, ai.py, advanced.py, health.py
│   │   ├── schemas/                 # Pydantic request/response schemas + ApiResponse envelope
│   │   ├── services/                # Business logic, PDF generation, dynamic pricing, AI & email
│   │   ├── utils/
│   │   │   ├── sanitize.py          # XSS / control-character input sanitization helpers
│   │   │   ├── security.py          # Password hashing, HS256 JWT helpers, magic-byte file checks
│   │   │   └── seed_data.py         # Idempotent core (6 cars) & extended (18 cars, 4 hubs) seeders
│   │   └── main.py                  # FastAPI app initialization, CORS, static mounts, router registration
│   ├── tests/                       # 46 automated backend unit & end-to-end integration tests
│   ├── Dockerfile
│   ├── pytest.ini
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Navbar.jsx                 # Sticky navigation + Light/Dark theme switcher
│   │   │   ├── VehicleCard.jsx            # Fleet card with favourite & comparison toggles
│   │   │   ├── AvailabilityCalendar.jsx   # Monthly pickup/return date availability calendar
│   │   │   ├── CompareTray.jsx            # Floating 3-car comparison tray
│   │   │   ├── GoogleSignInButton.jsx     # Auto-configured Google Identity Services button
│   │   │   ├── ProfileForm.jsx            # Driver details & driving licence upload form
│   │   │   ├── RentalAssistantWidget.jsx  # Floating AI Rental Assistant chat widget
│   │   │   ├── ProtectedRoute.jsx         # Auth & admin role route guard
│   │   │   └── StatusBadge.jsx            # API connectivity status pill
│   │   ├── context/
│   │   │   ├── ThemeContext.jsx           # Dark/Light theme state persisted in localStorage
│   │   │   ├── AuthContext.jsx            # Auth tokens, profile refresh & Google login actions
│   │   │   ├── ComparisonContext.jsx      # Compare drawer selection state (up to 3 vehicles)
│   │   │   └── AppContext.jsx             # Global app/API status state
│   │   ├── pages/                         # 25+ lazy-loaded customer, auth, booking & admin pages
│   │   ├── services/                      # Modular Axios API clients with token refresh interceptor
│   │   ├── styles/index.css               # Tailwind layers + Midnight Navy Dark & Pearl Mist Light themes
│   │   ├── App.jsx                        # Code-split React Router configuration
│   │   └── main.jsx
│   ├── Dockerfile
│   ├── nginx.conf                         # Production Nginx SPA routing & /api reverse proxy
│   ├── tailwind.config.js
│   ├── vite.config.js                     # Dev server (port 5173) & /api proxy to port 8000
│   └── .env.example
├── database/
│   ├── schema.sql                         # Full MySQL 8.0 DDL (21 tables + overlap-prevention triggers)
│   ├── seed.sql                           # Sample hubs, categories, fleet, pricing rules & coupons
│   └── README.md
├── docs/
│   ├── architecture.md                    # System architecture & layered data-flow documentation
│   └── api_reference.md                   # Detailed endpoint specifications
├── docker-compose.yml                     # Full MySQL + FastAPI + Nginx multi-container stack
├── .env.example                           # Unified sample environment variables
└── README.md
```

---

## Quick Start (Local Development)

### Option A: Standard Setup with MySQL 8.0

1. **Create and seed the MySQL database:**
   ```powershell
   & "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < database\schema.sql
   & "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < database\seed.sql
   ```

2. **Start the Backend (Port `8000`):**
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   Copy-Item .env.example .env
   # Update backend\.env with DB_PASSWORD, JWT_SECRET_KEY, and optional keys
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
   ```
   Optionally seed the full 18-car, 4-hub catalog via Python:
   ```powershell
   $env:PYTHONPATH="."; .\.venv\Scripts\python.exe -m app.utils.seed_data
   ```

3. **Start the Frontend (Port `5173`):**
   ```powershell
   cd frontend
   npm install
   Copy-Item .env.example .env
   npm run dev
   ```

4. **Open in Browser:**
   - **Frontend App:** `http://localhost:5173` (or `http://127.0.0.1:5173`)
   - **Swagger API Docs:** `http://localhost:8000/docs`

### Option B: Zero-MySQL Instant Local Preview (SQLite)

Want to preview the full website without configuring a local MySQL instance yet?

```powershell
# From repository root: seed preview.db with 18 cars & 4 hubs
$env:DATABASE_URL="sqlite:///./backend/preview.db"
$env:PYTHONPATH="backend"
backend\.venv\Scripts\python.exe -c "from app.config.database import init_db_tables; init_db_tables()"
backend\.venv\Scripts\python.exe -m app.utils.seed_data

# Start backend on port 8000
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000

# In another terminal, start frontend on port 5173
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

---

## Google OAuth Setup Guide

1. Go to [Google Cloud Console Credentials](https://console.cloud.google.com/apis/credentials) (or **Google Auth Platform → Clients → Create Client**).
2. Choose **Application type:** `Web application`.
3. Under **Authorized JavaScript origins**, add:
   - `http://127.0.0.1:5173`
   - `http://localhost:5173`
4. Leave **Authorized redirect URIs** empty (DriveEase uses Google Identity Services' ID-token popup callback via `https://accounts.google.com/gsi/client`).
5. Copy the generated **Client ID** into `GOOGLE_CLIENT_ID=` in `backend/.env` (and optionally `VITE_GOOGLE_CLIENT_ID=` in `frontend/.env`), and **Client Secret** into `GOOGLE_CLIENT_SECRET=` in `backend/.env`.
6. Restart the backend server. `GET /api/v1/auth/google/config` will automatically supply the public Client ID to `/login` and `/register`.

---

## Environment Variables Reference

| Variable | Location | Purpose |
| --- | --- | --- |
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | `backend/.env` | MySQL 8.0 connection settings |
| `DATABASE_URL` | Optional env | Overrides MySQL URL (e.g. `sqlite:///./backend/preview.db`) |
| `JWT_SECRET_KEY`, `JWT_ALGORITHM` | `backend/.env` | Signing secret (`>=32` chars in production) & algorithm (`HS256`) |
| `CORS_ORIGINS`, `FRONTEND_URL` | `backend/.env` | Allowed browser origins and frontend base URL |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | `backend/.env` | Google OAuth2 credentials for Sign In With Google |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` | `backend/.env` | Razorpay Test Mode keys (returns `503` cleanly when unconfigured) |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM` | `backend/.env` | Transactional emails (verification, password reset, reminders) |
| `OPENWEATHER_API_KEY` | `backend/.env` | Live hub weather suggestions (graceful fallback when unset) |
| `VITE_API_BASE_URL` | `frontend/.env` | Backend API v1 URL (`http://localhost:8000/api/v1`) |
| `VITE_GOOGLE_CLIENT_ID` | `frontend/.env` | Optional frontend override for Google Client ID |

> **Security Note:** Never commit `backend/.env`, `frontend/.env`, `.db` files, or generated `uploads/` / `invoices/`. All of these are excluded via [.gitignore](.gitignore).

---

## Database Schema & Seeding

- **Schema:** [database/schema.sql](database/schema.sql) defines **21 normalized tables** (`users`, `user_profiles`, `rental_locations`, `vehicle_categories`, `vehicles`, `vehicle_images`, `pricing_rules`, `coupons`, `bookings`, `booking_status_history`, `payments`, `invoices`, `rental_agreements`, `vehicle_inspections`, `reviews`, `favourites`, `notifications`, `maintenance_records`, `emergency_requests`, `referral_rewards`, etc.) plus overlap-prevention MySQL triggers.
- **Seeded Fleet (`seed_extended_fleet_data`)**: **18 vehicles** across 5 categories (`SUV`, `Sedan`, `Hatchback`, `Luxury`, `Electric`) and **4 hubs** (`Bengaluru Airport`, `Bengaluru Indiranagar`, `Mumbai Bandra`, `Pune Koregaon`), plus dynamic pricing rules and sample coupons (`WELCOME10`, `DRIVE500`).

---

## Frontend Routes Overview

- **Public Routes:** `/` (Landing Page), `/cars` (Fleet Discovery), `/cars/:id` (Vehicle Details & Availability Calendar), `/compare` (Side-by-Side Comparison), `/trip-calculator` (Trip Cost Estimator), `/recommendations` (AI Vehicle Finder), `/status` (System Health)
- **Auth Routes:** `/login`, `/register`, `/forgot-password`, `/reset-password`, `/verify-email`
- **Customer Protected Routes:** `/complete-profile`, `/profile`, `/dashboard`, `/bookings`, `/book/:vehicleId`, `/bookings/:id/confirmation`, `/bookings/:id/pay`, `/bookings/:id/invoice`, `/bookings/:id/inspection`, `/rewards-support`
- **Admin Protected Routes:** `/admin`, `/admin/vehicles`, `/admin/bookings`, `/admin/pricing`, `/admin/analytics`

---

## Backend API Summary

All endpoints are prefixed with `/api/v1` and documented interactively at `/docs` and in [docs/api_reference.md](docs/api_reference.md):

- `/auth` — Register, login, token refresh, logout, email verification, password reset, Google OAuth (`/google/config`, `/google`)
- `/users` — Current user profile read/update, driving licence upload
- `/vehicles` — Fleet search/filter/sort/compare, filter metadata, hubs, categories, availability calendar, favourites, reviews
- `/pricing` — Dynamic rate quotes, trip cost calculator, coupons
- `/bookings` — Booking creation, cancellation, extension, lifecycle status history
- `/payments` — Razorpay order creation, HMAC verification, refunds, PDF invoices & agreements
- `/dashboard` — Personalized customer summary & notification read states
- `/ai` — Content-based fleet recommendations & live-inventory AI Rental Assistant
- `/advanced` — Digital inspections & PDF reports, loyalty/referrals, emergency requests, weather advisories
- `/admin` — Admin RBAC KPIs, fleet CRUD, licence verification, maintenance sync/predictions, financial analytics

---

## Docker Production Deployment

```bash
# 1. Copy .env.example to .env at repository root and set strong passwords & JWT_SECRET_KEY
cp .env.example .env

# 2. Build and start MySQL 8.0 + FastAPI + Nginx frontend
docker compose up -d --build
```

- **Frontend (Nginx):** `http://localhost`
- **Backend API:** `http://localhost:8000`
- **MySQL 8.0:** `localhost:3306`

See [docs/architecture.md](docs/architecture.md) for container networking and system architecture diagrams.

---

## Testing & Build Verification

```powershell
# Backend automated test suite (46 tests covering auth, OAuth, DB constraints, booking overlaps, pricing, payments, PDFs, AI, RBAC & security)
backend\.venv\Scripts\python.exe -m pytest backend\tests -c backend\pytest.ini --rootdir=backend

# Frontend production bundle (code-split Vite build)
npm --prefix frontend run build
```

---

## Security Highlights

- HS256 JWT access/refresh separation and `bcrypt` password hashing
- Role-based access control separating `customer` and `admin` privileges
- Magic-byte file validation (`JPG` / `PNG` / `PDF`) + size enforcement on uploads
- Request rate limiting, security response headers, and XSS input sanitization
- Razorpay webhook/payment signature verification via HMAC-SHA256
- Production startup guard rejecting placeholder `JWT_SECRET_KEY` values
