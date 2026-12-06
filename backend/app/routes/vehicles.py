"""Vehicle management, discovery, filtering, comparison, and favourites routes."""
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.settings import Settings, get_settings
from app.middleware.auth import get_current_user, require_admin
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.vehicle import (
    RentalLocationOut,
    VehicleAvailabilityUpdateRequest,
    VehicleCategoryOut,
    VehicleComparisonOut,
    VehicleCreateRequest,
    VehicleDetailOut,
    VehicleFilterMetaOut,
    VehicleImageOut,
    VehicleImageUrlRequest,
    VehicleListPageOut,
    VehicleUpdateRequest,
)
from app.services import vehicle_service

router = APIRouter(prefix="/vehicles", tags=["Vehicles & Discovery"])


@router.get(
    "/categories",
    response_model=ApiResponse[List[VehicleCategoryOut]],
    summary="List all vehicle categories",
)
def get_categories(db: Session = Depends(get_db)) -> ApiResponse[List[VehicleCategoryOut]]:
    data = vehicle_service.list_categories(db)
    return ApiResponse[List[VehicleCategoryOut]](
        success=True, message="Vehicle categories retrieved.", data=data
    )


@router.get(
    "/locations",
    response_model=ApiResponse[List[RentalLocationOut]],
    summary="List active rental pickup/return locations",
)
def get_locations(db: Session = Depends(get_db)) -> ApiResponse[List[RentalLocationOut]]:
    data = vehicle_service.list_locations(db, active_only=True)
    return ApiResponse[List[RentalLocationOut]](
        success=True, message="Rental locations retrieved.", data=data
    )


@router.get(
    "/filters/meta",
    response_model=ApiResponse[VehicleFilterMetaOut],
    summary="Get dynamic filter metadata (brands, seats, price bounds)",
)
def get_filter_meta(db: Session = Depends(get_db)) -> ApiResponse[VehicleFilterMetaOut]:
    data = vehicle_service.get_filter_metadata(db)
    return ApiResponse[VehicleFilterMetaOut](
        success=True, message="Filter metadata retrieved.", data=data
    )


@router.get(
    "/compare",
    response_model=ApiResponse[VehicleComparisonOut],
    summary="Compare up to 3 vehicles side by side with priority highlighting",
)
def compare_vehicles(
    vehicle_ids: str = Query(..., description="Comma-separated 2 to 3 vehicle IDs, e.g. 1,2,3"),
    priority: str = Query(
        default="balanced",
        description="lowest_price | best_mileage | highest_rating | most_spacious | balanced",
    ),
    db: Session = Depends(get_db),
) -> ApiResponse[VehicleComparisonOut]:
    try:
        parsed_ids = [int(x.strip()) for x in vehicle_ids.split(",") if x.strip()]
    except ValueError as exc:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail="vehicle_ids must be integers.") from exc

    data = vehicle_service.compare_vehicles(db, parsed_ids, priority=priority)
    return ApiResponse[VehicleComparisonOut](
        success=True, message="Vehicle comparison generated.", data=data
    )


@router.get(
    "/favourites/me",
    response_model=ApiResponse[List[int]],
    summary="List vehicle IDs favourited by current user",
)
def get_my_favourites(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[List[int]]:
    ids = vehicle_service.list_user_favourite_ids(db, current_user.id)
    return ApiResponse[List[int]](
        success=True, message="Favourite vehicle IDs retrieved.", data=ids
    )


@router.get(
    "",
    response_model=ApiResponse[VehicleListPageOut],
    summary="Discover, filter, and sort vehicles",
)
def list_vehicles(
    search: Optional[str] = Query(default=None, description="Search by brand or model"),
    category: Optional[str] = Query(default=None, description="Category slug(s), comma-separated"),
    location_id: Optional[int] = Query(default=None, gt=0),
    availability_status: Optional[str] = Query(default=None),
    fuel_type: Optional[str] = Query(default=None, description="Petrol, Diesel, Electric, Hybrid"),
    transmission: Optional[str] = Query(default=None, description="Automatic or Manual"),
    brand: Optional[str] = Query(default=None),
    min_price: Optional[Decimal] = Query(default=None, ge=0),
    max_price: Optional[Decimal] = Query(default=None, ge=0),
    min_seats: Optional[int] = Query(default=None, ge=2),
    min_rating: Optional[Decimal] = Query(default=None, ge=0, le=5),
    pickup_datetime: Optional[datetime] = Query(default=None),
    return_datetime: Optional[datetime] = Query(default=None),
    sort_by: str = Query(
        default="newest",
        description="price_asc | price_desc | popular | rating_desc | newest",
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    db: Session = Depends(get_db),
) -> ApiResponse[VehicleListPageOut]:
    data = vehicle_service.list_vehicles(
        db=db,
        search=search,
        category_slug=category,
        location_id=location_id,
        availability_status=availability_status,
        fuel_type=fuel_type,
        transmission=transmission,
        brand=brand,
        min_price=min_price,
        max_price=max_price,
        min_seats=min_seats,
        min_rating=min_rating,
        pickup_datetime=pickup_datetime,
        return_datetime=return_datetime,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )
    return ApiResponse[VehicleListPageOut](
        success=True, message="Vehicles retrieved.", data=data
    )


@router.get(
    "/{vehicle_id}",
    response_model=ApiResponse[VehicleDetailOut],
    summary="Get full vehicle specifications, images, and reviews",
)
def get_vehicle_detail(
    vehicle_id: int,
    db: Session = Depends(get_db),
) -> ApiResponse[VehicleDetailOut]:
    data = vehicle_service.get_vehicle_detail(db, vehicle_id)
    return ApiResponse[VehicleDetailOut](
        success=True, message="Vehicle details retrieved.", data=data
    )


@router.post(
    "/{vehicle_id}/favourite",
    response_model=ApiResponse[Dict[str, bool]],
    summary="Toggle favourite status for a vehicle",
)
def toggle_favourite(
    vehicle_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[Dict[str, bool]]:
    is_fav = vehicle_service.toggle_favourite(db, current_user.id, vehicle_id)
    return ApiResponse[Dict[str, bool]](
        success=True,
        message="Added to favourites." if is_fav else "Removed from favourites.",
        data={"is_favourite": is_fav},
    )


@router.post(
    "",
    response_model=ApiResponse[VehicleDetailOut],
    status_code=status.HTTP_201_CREATED,
    summary="Admin: Add a new fleet vehicle",
)
def create_vehicle(
    payload: VehicleCreateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[VehicleDetailOut]:
    data = vehicle_service.create_vehicle(db, payload)
    return ApiResponse[VehicleDetailOut](
        success=True, message="Vehicle created successfully.", data=data
    )


@router.put(
    "/{vehicle_id}",
    response_model=ApiResponse[VehicleDetailOut],
    summary="Admin: Update vehicle details",
)
def update_vehicle(
    vehicle_id: int,
    payload: VehicleUpdateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[VehicleDetailOut]:
    data = vehicle_service.update_vehicle(db, vehicle_id, payload)
    return ApiResponse[VehicleDetailOut](
        success=True, message="Vehicle updated successfully.", data=data
    )


@router.patch(
    "/{vehicle_id}/availability",
    response_model=ApiResponse[VehicleDetailOut],
    summary="Admin: Update vehicle availability status",
)
def update_availability(
    vehicle_id: int,
    payload: VehicleAvailabilityUpdateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[VehicleDetailOut]:
    data = vehicle_service.update_vehicle_availability(db, vehicle_id, payload.availability_status)
    return ApiResponse[VehicleDetailOut](
        success=True, message="Vehicle availability updated.", data=data
    )


@router.delete(
    "/{vehicle_id}",
    response_model=ApiResponse[None],
    summary="Admin: Delete a vehicle",
)
def delete_vehicle(
    vehicle_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[None]:
    vehicle_service.delete_vehicle(db, vehicle_id)
    return ApiResponse[None](
        success=True, message="Vehicle deleted successfully.", data=None
    )


@router.post(
    "/{vehicle_id}/images/url",
    response_model=ApiResponse[VehicleImageOut],
    status_code=status.HTTP_201_CREATED,
    summary="Admin: Attach an image URL to a vehicle",
)
def add_image_url(
    vehicle_id: int,
    payload: VehicleImageUrlRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[VehicleImageOut]:
    img = vehicle_service.add_vehicle_image_url(db, vehicle_id, payload)
    return ApiResponse[VehicleImageOut](
        success=True, message="Vehicle image added.", data=img
    )


@router.post(
    "/{vehicle_id}/images",
    response_model=ApiResponse[VehicleImageOut],
    status_code=status.HTTP_201_CREATED,
    summary="Admin: Upload a vehicle image file",
)
async def upload_image(
    vehicle_id: int,
    file: UploadFile = File(...),
    is_primary: bool = Form(default=False),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[VehicleImageOut]:
    img = await vehicle_service.upload_vehicle_image(db, vehicle_id, file, is_primary, settings)
    return ApiResponse[VehicleImageOut](
        success=True, message="Vehicle image uploaded.", data=img
    )


@router.delete(
    "/{vehicle_id}/images/{image_id}",
    response_model=ApiResponse[None],
    summary="Admin: Delete a vehicle image",
)
def delete_image(
    vehicle_id: int,
    image_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[None]:
    vehicle_service.delete_vehicle_image(db, vehicle_id, image_id)
    return ApiResponse[None](
        success=True, message="Vehicle image removed.", data=None
    )
