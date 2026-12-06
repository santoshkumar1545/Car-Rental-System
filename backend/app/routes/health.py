"""Health check route definitions."""
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.settings import Settings, get_settings
from app.controllers.health_controller import get_database_health_status, get_health_status
from app.schemas.common import ApiResponse, DatabaseHealthData, HealthData

router = APIRouter()


@router.get("/health", response_model=ApiResponse[HealthData], summary="Service Health Check")
async def health_check(settings: Settings = Depends(get_settings)) -> ApiResponse[HealthData]:
    """Verify that the DriveEase FastAPI service is online."""
    return get_health_status(settings)


@router.get(
    "/health/db",
    response_model=ApiResponse[DatabaseHealthData],
    summary="Database Health Check",
)
async def database_health_check(
    response: Response,
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> ApiResponse[DatabaseHealthData]:
    """Verify database connectivity through the configured SQLAlchemy session."""
    result = get_database_health_status(settings, db)
    if not result.success:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
