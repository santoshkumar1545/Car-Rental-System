"""Admin dashboard, customer verification, finance, maintenance, and analytics routes."""
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.middleware.auth import require_admin
from app.models.user import User
from app.schemas.admin import (
    AccountStatusRequest,
    AdminAnalyticsOut,
    AdminCustomerOut,
    AdminFinanceOut,
    LicenceVerifyRequest,
    MaintenanceCreateRequest,
    MaintenanceRecordOut,
    MaintenanceUpdateRequest,
)
from app.schemas.booking import BookingOut
from app.schemas.common import ApiResponse
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["Admin Dashboard & Analytics"])


@router.get(
    "/analytics",
    response_model=ApiResponse[AdminAnalyticsOut],
    summary="Admin: Business KPIs, utilization, and revenue analytics",
)
def get_analytics(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[AdminAnalyticsOut]:
    data = admin_service.get_admin_analytics(db)
    return ApiResponse[AdminAnalyticsOut](
        success=True, message="Analytics retrieved.", data=data
    )


@router.get(
    "/finance",
    response_model=ApiResponse[AdminFinanceOut],
    summary="Admin: Financial management summary",
)
def get_finance(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[AdminFinanceOut]:
    data = admin_service.get_financial_overview(db)
    return ApiResponse[AdminFinanceOut](
        success=True, message="Financial summary retrieved.", data=data
    )


@router.get(
    "/customers",
    response_model=ApiResponse[List[AdminCustomerOut]],
    summary="Admin: List registered customers",
)
def list_customers(
    search: Optional[str] = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[List[AdminCustomerOut]]:
    data = admin_service.list_customers(db, search=search)
    return ApiResponse[List[AdminCustomerOut]](
        success=True, message="Customers retrieved.", data=data
    )


@router.get(
    "/customers/{user_id}/bookings",
    response_model=ApiResponse[List[BookingOut]],
    summary="Admin: Get booking history for a specific customer",
)
def get_customer_bookings(
    user_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[List[BookingOut]]:
    data = admin_service.get_customer_booking_history(db, user_id)
    return ApiResponse[List[BookingOut]](
        success=True, message="Customer booking history retrieved.", data=data
    )


@router.patch(
    "/customers/{user_id}/verify-licence",
    response_model=ApiResponse[AdminCustomerOut],
    summary="Admin: Verify or revoke a customer's driving licence",
)
def verify_customer_licence(
    user_id: int,
    payload: LicenceVerifyRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[AdminCustomerOut]:
    data = admin_service.set_customer_licence_verification(db, user_id, payload.is_verified)
    return ApiResponse[AdminCustomerOut](
        success=True, message="Driving licence verification updated.", data=data
    )


@router.patch(
    "/customers/{user_id}/status",
    response_model=ApiResponse[AdminCustomerOut],
    summary="Admin: Activate or deactivate a customer account",
)
def update_customer_status(
    user_id: int,
    payload: AccountStatusRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[AdminCustomerOut]:
    data = admin_service.set_customer_active_status(db, user_id, payload.is_active)
    return ApiResponse[AdminCustomerOut](
        success=True, message="Customer account status updated.", data=data
    )


@router.get(
    "/maintenance",
    response_model=ApiResponse[List[MaintenanceRecordOut]],
    summary="Admin: List vehicle maintenance records",
)
def list_maintenance(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[List[MaintenanceRecordOut]]:
    data = admin_service.list_maintenance_records(db)
    return ApiResponse[List[MaintenanceRecordOut]](
        success=True, message="Maintenance records retrieved.", data=data
    )


@router.post(
    "/maintenance",
    response_model=ApiResponse[MaintenanceRecordOut],
    status_code=status.HTTP_201_CREATED,
    summary="Admin: Schedule or record vehicle maintenance",
)
def create_maintenance(
    payload: MaintenanceCreateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[MaintenanceRecordOut]:
    data = admin_service.create_maintenance_record(db, payload)
    return ApiResponse[MaintenanceRecordOut](
        success=True, message="Maintenance scheduled.", data=data
    )


@router.patch(
    "/maintenance/{record_id}",
    response_model=ApiResponse[MaintenanceRecordOut],
    summary="Admin: Update or complete a maintenance record",
)
def update_maintenance(
    record_id: int,
    payload: MaintenanceUpdateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[MaintenanceRecordOut]:
    data = admin_service.update_maintenance_record(db, record_id, payload)
    return ApiResponse[MaintenanceRecordOut](
        success=True, message="Maintenance record updated.", data=data
    )
