"""Customer dashboard and notification routes."""
from typing import Dict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.dashboard import CustomerDashboardOut, NotificationOut
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["Customer Dashboard"])


@router.get(
    "/customer",
    response_model=ApiResponse[CustomerDashboardOut],
    summary="Get personalized customer dashboard",
)
def get_customer_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[CustomerDashboardOut]:
    data = dashboard_service.get_customer_dashboard(db, current_user)
    return ApiResponse[CustomerDashboardOut](
        success=True, message="Customer dashboard loaded.", data=data
    )


@router.patch(
    "/notifications/{notification_id}/read",
    response_model=ApiResponse[NotificationOut],
    summary="Mark a notification as read",
)
def read_notification(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[NotificationOut]:
    data = dashboard_service.mark_notification_read(db, current_user.id, notification_id)
    return ApiResponse[NotificationOut](
        success=True, message="Notification marked as read.", data=data
    )


@router.post(
    "/notifications/read-all",
    response_model=ApiResponse[Dict[str, int]],
    summary="Mark all customer notifications as read",
)
def read_all_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[Dict[str, int]]:
    updated = dashboard_service.mark_all_notifications_read(db, current_user.id)
    return ApiResponse[Dict[str, int]](
        success=True,
        message="All notifications marked as read.",
        data={"updated_count": updated},
    )
