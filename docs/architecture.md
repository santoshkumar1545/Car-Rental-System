# DriveEase System Architecture

## Overview
DriveEase follows a decoupled **Client–Server REST architecture**:
- **Frontend (`frontend/`)**: React.js (Vite), Tailwind CSS, Lucide React icons, Axios API client.
- **Backend (`backend/`)**: Python FastAPI with layered separation (`routes` -> `controllers` -> `services` -> `models`), Pydantic schemas, and centralized exception middleware.
- **Database (`database/`)**: MySQL 8.0 accessed via SQLAlchemy ORM + PyMySQL (wired in Phase 2).

## Request Lifecycle
1. React components call domain hooks (e.g., `useHealthCheck`).
2. Hooks invoke Axios services (`src/services/*`) configured with `VITE_API_BASE_URL` (or Vite `/api` dev proxy).
3. FastAPI routes (`app/routes/*`) validate request payloads via Pydantic schemas (`app/schemas/*`).
4. Controllers (`app/controllers/*`) delegate business rules to services (`app/services/*`) and ORM models (`app/models/*`).
5. Responses use a standardized envelope (`ApiResponse` / `ErrorResponse`).
