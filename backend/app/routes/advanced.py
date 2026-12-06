"""Routes for inspections, loyalty, reminders, reviews, emergencies, maintenance prediction & weather."""
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.settings import Settings, get_settings
from app.middleware.auth import get_current_user, require_admin
from app.models.user import User
from app.schemas.advanced import (
    EmergencyCreateRequest,
    EmergencyOut,
    EmergencyUpdateRequest,
    InspectionCreateRequest,
    InspectionImageOut,
    InspectionOut,
    LoyaltySummaryOut,
    MaintenancePredictionOut,
    ReminderDispatchOut,
    ReviewCreateRequest,
    ReviewOut,
    WeatherSuggestionOut,
)
from app.schemas.common import ApiResponse
from app.services import advanced_service

router = APIRouter(prefix="/advanced", tags=["Inspections, Loyalty & Advanced Modules"])


@router.post(
    "/inspections",
    response_model=ApiResponse[InspectionOut],
    status_code=status.HTTP_201_CREATED,
    summary="Create digital pickup or return vehicle inspection",
)
def create_inspection(
    payload: InspectionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[InspectionOut]:
    data = advanced_service.create_inspection(db, current_user, payload, settings)
    return ApiResponse[InspectionOut](
        success=True, message="Vehicle inspection recorded.", data=data
    )


@router.get(
    "/inspections/booking/{booking_id}",
    response_model=ApiResponse[List[InspectionOut]],
    summary="List inspections for a booking",
)
def get_booking_inspections(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[List[InspectionOut]]:
    data = advanced_service.list_booking_inspections(db, booking_id, current_user)
    return ApiResponse[List[InspectionOut]](
        success=True, message="Inspections retrieved.", data=data
    )


@router.post(
    "/inspections/{inspection_id}/images",
    response_model=ApiResponse[InspectionImageOut],
    status_code=status.HTTP_201_CREATED,
    summary="Upload photo for a digital inspection",
)
async def upload_inspection_image(
    inspection_id: int,
    file: UploadFile = File(...),
    caption: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[InspectionImageOut]:
    data = await advanced_service.upload_inspection_image(
        db, inspection_id, current_user, file, caption, settings
    )
    return ApiResponse[InspectionImageOut](
        success=True, message="Inspection photo uploaded.", data=data
    )


@router.get(
    "/inspections/{inspection_id}/pdf",
    summary="Download digital inspection report PDF",
)
def download_inspection_pdf(
    inspection_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    pdf_bytes = advanced_service.get_inspection_pdf_bytes(db, inspection_id, current_user)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="inspection-{inspection_id}.pdf"'
        },
    )


@router.get(
    "/loyalty/me",
    response_model=ApiResponse[LoyaltySummaryOut],
    summary="Get loyalty tier, points balance, and transactions",
)
def get_my_loyalty(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[LoyaltySummaryOut]:
    data = advanced_service.get_loyalty_summary(db, current_user)
    return ApiResponse[LoyaltySummaryOut](
        success=True, message="Loyalty summary retrieved.", data=data
    )


@router.post(
    "/reviews",
    response_model=ApiResponse[ReviewOut],
    status_code=status.HTTP_201_CREATED,
    summary="Submit a verified customer review after rental completion",
)
def submit_review(
    payload: ReviewCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[ReviewOut]:
    data = advanced_service.create_review(db, current_user, payload)
    return ApiResponse[ReviewOut](
        success=True, message="Thank you for your review!", data=data
    )


@router.post(
    "/emergencies",
    response_model=ApiResponse[EmergencyOut],
    status_code=status.HTTP_201_CREATED,
    summary="Request roadside assistance during an active rental",
)
def request_emergency(
    payload: EmergencyCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[EmergencyOut]:
    data = advanced_service.create_emergency_request(db, current_user, payload)
    return ApiResponse[EmergencyOut](
        success=True, message="Emergency roadside assistance request submitted.", data=data
    )


@router.get(
    "/emergencies/me",
    response_model=ApiResponse[List[EmergencyOut]],
    summary="List emergency requests submitted by current customer",
)
def get_my_emergencies(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[List[EmergencyOut]]:
    data = advanced_service.list_my_emergencies(db, current_user.id)
    return ApiResponse[List[EmergencyOut]](
        success=True, message="Emergency requests retrieved.", data=data
    )


@router.get(
    "/emergencies",
    response_model=ApiResponse[List[EmergencyOut]],
    summary="Admin: List all roadside emergency requests",
)
def admin_list_emergencies(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[List[EmergencyOut]]:
    data = advanced_service.list_all_emergencies(db)
    return ApiResponse[List[EmergencyOut]](
        success=True, message="All emergency requests retrieved.", data=data
    )


@router.patch(
    "/emergencies/{request_id}",
    response_model=ApiResponse[EmergencyOut],
    summary="Admin: Dispatch or resolve an emergency request",
)
def admin_update_emergency(
    request_id: int,
    payload: EmergencyUpdateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[EmergencyOut]:
    data = advanced_service.update_emergency_request(db, request_id, payload)
    return ApiResponse[EmergencyOut](
        success=True, message="Emergency request updated.", data=data
    )


@router.get(
    "/maintenance-predictions",
    response_model=ApiResponse[List[MaintenancePredictionOut]],
    summary="Admin: Predict upcoming vehicle maintenance needs",
)
def get_maintenance_predictions(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[List[MaintenancePredictionOut]]:
    data = advanced_service.predict_maintenance_needs(db)
    return ApiResponse[List[MaintenancePredictionOut]](
        success=True, message="Maintenance predictions generated.", data=data
    )


@router.post(
    "/reminders/dispatch",
    response_model=ApiResponse[ReminderDispatchOut],
    summary="Admin: Dispatch smart pickup, return, payment & licence expiry reminders",
)
def dispatch_reminders(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[ReminderDispatchOut]:
    data = advanced_service.dispatch_smart_reminders(db, settings)
    return ApiResponse[ReminderDispatchOut](
        success=True, message="Smart reminders dispatched.", data=data
    )


@router.get(
    "/weather-suggestions",
    response_model=ApiResponse[WeatherSuggestionOut],
    summary="Get weather-aware travel & vehicle suggestions",
)
def get_weather_suggestions(
    city: str = Query(default="Bengaluru"),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[WeatherSuggestionOut]:
    data = advanced_service.get_weather_suggestions(city, settings)
    return ApiResponse[WeatherSuggestionOut](
        success=True, message="Weather suggestions retrieved.", data=data
    )
