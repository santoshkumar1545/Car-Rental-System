"""Controller for system health and readiness checks."""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.config.database import check_database_connection
from app.config.settings import Settings
from app.schemas.common import ApiResponse, DatabaseHealthData, HealthData


def get_health_status(settings: Settings) -> ApiResponse[HealthData]:
    """Build the standardized health check response."""
    payload = HealthData(
        service=settings.APP_NAME,
        status="healthy",
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        timestamp=datetime.now(timezone.utc),
    )
    return ApiResponse[HealthData](
        success=True,
        message="DriveEase API is running.",
        data=payload,
    )


def get_database_health_status(
    settings: Settings, db: Session
) -> ApiResponse[DatabaseHealthData]:
    """Check active database connectivity and return structured status."""
    connected, detail = check_database_connection(db)
    payload = DatabaseHealthData(
        connected=connected,
        dialect=db.bind.dialect.name if db.bind is not None else "mysql",
        database_name=settings.DB_NAME,
        detail=detail,
        timestamp=datetime.now(timezone.utc),
    )
    return ApiResponse[DatabaseHealthData](
        success=connected,
        message="Database check completed.",
        data=payload,
    )
