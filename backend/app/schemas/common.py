"""Shared Pydantic response schemas."""
from datetime import datetime
from typing import Generic, Optional, TypeVar
from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """Standardized API success wrapper."""

    success: bool = True
    message: str
    data: Optional[T] = None


class ErrorResponse(BaseModel):
    """Standardized API error wrapper."""

    success: bool = False
    error: str
    detail: Optional[str] = None
    path: Optional[str] = None
    timestamp: datetime


class HealthData(BaseModel):
    """Health check payload."""

    service: str
    status: str
    version: str
    environment: str
    timestamp: datetime


class DatabaseHealthData(BaseModel):
    """Database connectivity probe payload."""

    connected: bool
    dialect: str
    database_name: str
    detail: str
    timestamp: datetime
