"""Booking, availability calendar, cancellation, extension, and admin routes."""
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.middleware.auth import get_current_user, require_admin
from app.models.user import User
from app.schemas.booking import (
    AdminBookingStatusUpdateRequest,
    BookingCancelRequest,
    BookingCreateRequest,
    BookingExtendRequest,
    BookingOut,
    CancellationResultOut,
    VehicleAvailabilityOut,
)
from app.schemas.common import ApiResponse
from app.services import booking_service

router = APIRouter(prefix="/bookings", tags=["Bookings & Availability"])


@router.get(
    "/vehicles/{vehicle_id}/availability",
    response_model=ApiResponse[VehicleAvailabilityOut],
    summary="Get smart availability calendar for a vehicle",
)
def get_vehicle_availability(
    vehicle_id: int,
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    db: Session = Depends(get_db),
) -> ApiResponse[VehicleAvailabilityOut]:
    data = booking_service.get_vehicle_availability(db, vehicle_id, start_date, end_date)
    return ApiResponse[VehicleAvailabilityOut](
        success=True, message="Vehicle availability retrieved.", data=data
    )


@router.get(
    "/me",
    response_model=ApiResponse[List[BookingOut]],
    summary="List bookings for current customer",
)
def get_my_bookings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[List[BookingOut]]:
    data = booking_service.list_my_bookings(db, current_user.id)
    return ApiResponse[List[BookingOut]](
        success=True, message="Bookings retrieved.", data=data
    )


@router.post(
    "",
    response_model=ApiResponse[BookingOut],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new vehicle booking",
)
def create_booking(
    payload: BookingCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[BookingOut]:
    data = booking_service.create_booking(db, current_user, payload)
    return ApiResponse[BookingOut](
        success=True,
        message="Booking created successfully.",
        data=data,
    )


@router.get(
    "",
    response_model=ApiResponse[List[BookingOut]],
    summary="Admin: List all bookings",
)
def admin_list_bookings(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    vehicle_id: Optional[int] = Query(default=None, gt=0),
    search: Optional[str] = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[List[BookingOut]]:
    data = booking_service.list_all_bookings(db, status_filter, vehicle_id, search)
    return ApiResponse[List[BookingOut]](
        success=True, message="All bookings retrieved.", data=data
    )


@router.get(
    "/{booking_id}",
    response_model=ApiResponse[BookingOut],
    summary="Get booking details (owner or admin only)",
)
def get_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[BookingOut]:
    data = booking_service.get_booking_for_user(db, booking_id, current_user)
    return ApiResponse[BookingOut](
        success=True, message="Booking retrieved.", data=data
    )


@router.post(
    "/{booking_id}/cancel",
    response_model=ApiResponse[CancellationResultOut],
    summary="Cancel a booking and compute refund policy",
)
def cancel_booking(
    booking_id: int,
    payload: BookingCancelRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[CancellationResultOut]:
    data = booking_service.cancel_booking(db, booking_id, current_user, payload.reason)
    return ApiResponse[CancellationResultOut](
        success=True,
        message="Booking cancelled successfully.",
        data=data,
    )


@router.post(
    "/{booking_id}/extend",
    response_model=ApiResponse[BookingOut],
    summary="Extend rental return time subject to availability",
)
def extend_booking(
    booking_id: int,
    payload: BookingExtendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[BookingOut]:
    data = booking_service.extend_booking(db, booking_id, current_user, payload.additional_hours)
    return ApiResponse[BookingOut](
        success=True,
        message="Rental extended successfully.",
        data=data,
    )


@router.patch(
    "/{booking_id}/status",
    response_model=ApiResponse[BookingOut],
    summary="Admin: Update booking status",
)
def admin_update_status(
    booking_id: int,
    payload: AdminBookingStatusUpdateRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[BookingOut]:
    data = booking_service.admin_update_booking_status(
        db, booking_id, admin_user, payload.status, payload.remarks
    )
    return ApiResponse[BookingOut](
        success=True,
        message=f"Booking status updated to {payload.status}.",
        data=data,
    )
