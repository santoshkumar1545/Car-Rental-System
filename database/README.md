# DriveEase Database Scripts

This directory contains the MySQL 8.0 DDL schema, triggers, and initial catalog seed scripts.

## Files
- `schema.sql`: Creates `driveease_db`, all 21 normalized InnoDB tables, foreign keys, indexes, check constraints, and triggers (`trg_bookings_prevent_overlap_insert`, `trg_bookings_prevent_overlap_update`) that prevent overlapping `Confirmed` or `Active` bookings for the same vehicle.
- `seed.sql`: Inserts initial rental hubs, vehicle categories, sample vehicles, dynamic pricing rules, and promotional coupons.

## Setup Instructions (MySQL 8.0)

1. Ensure MySQL Server 8.0 is running on `localhost:3306`.
2. Execute the schema and seed scripts using MySQL CLI (or MySQL Workbench):

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < database\schema.sql
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < database\seed.sql
```

3. Configure `backend/.env` with your MySQL credentials (`DB_USER`, `DB_PASSWORD`, `DB_NAME=driveease_db`).
4. Verify connectivity from the running FastAPI backend via `GET http://localhost:8000/api/v1/health/db`.
