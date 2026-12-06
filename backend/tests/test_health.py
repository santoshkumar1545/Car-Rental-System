"""Phase 1 unit and integration tests for DriveEase backend core."""
from fastapi.testclient import TestClient

from app.config.settings import Settings, get_settings
from app.main import app

client = TestClient(app)


def test_root_endpoint() -> None:
    """Root endpoint should return service metadata and links."""
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "DriveEase"
    assert body["version"] == "1.0.0"
    assert body["health"] == "/api/v1/health"


def test_health_check_endpoint() -> None:
    """Health endpoint should return standardized ApiResponse with healthy status."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["message"] == "DriveEase API is running."
    assert body["data"]["service"] == "DriveEase"
    assert body["data"]["status"] == "healthy"
    assert body["data"]["version"] == "1.0.0"
    assert "timestamp" in body["data"]


def test_not_found_returns_standard_error_shape() -> None:
    """Unknown routes should return consistent JSON error structure."""
    response = client.get("/api/v1/nonexistent-endpoint")
    assert response.status_code == 404
    body = response.json()
    assert body["detail"] == "Not Found"


def test_cors_headers_for_allowed_origin() -> None:
    """CORS middleware should allow configured frontend origin."""
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_settings_database_url_construction() -> None:
    """Settings should construct a valid SQLAlchemy MySQL URL."""
    settings = Settings(
        DB_USER="drive_user",
        DB_PASSWORD="secret",
        DB_HOST="localhost",
        DB_PORT=3306,
        DB_NAME="driveease_db",
    )
    assert (
        settings.database_url
        == "mysql+pymysql://drive_user:secret@localhost:3306/driveease_db?charset=utf8mb4"
    )


def test_get_settings_returns_cached_instance() -> None:
    """get_settings should return the same cached Settings instance."""
    assert get_settings() is get_settings()
