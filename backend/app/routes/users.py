"""User profile and RBAC-protected user routes."""
from typing import List

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.settings import Settings, get_settings
from app.middleware.auth import get_current_user, require_admin
from app.models.user import User
from app.schemas.auth import UserSummary
from app.schemas.common import ApiResponse
from app.schemas.user import UserProfileOut, UserProfileUpdateRequest, UserWithProfileOut
from app.services import user_service

router = APIRouter(prefix="/users", tags=["Users & Profiles"])


@router.get(
    "/me",
    response_model=ApiResponse[UserWithProfileOut],
    summary="Get current authenticated user and profile",
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[UserWithProfileOut]:
    data = user_service.get_user_with_profile(db, current_user)
    return ApiResponse[UserWithProfileOut](
        success=True,
        message="User profile retrieved.",
        data=data,
    )


@router.put(
    "/me/profile",
    response_model=ApiResponse[UserWithProfileOut],
    summary="Complete or update current user profile",
)
def update_my_profile(
    payload: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[UserWithProfileOut]:
    data = user_service.update_user_profile(db, current_user, payload)
    return ApiResponse[UserWithProfileOut](
        success=True,
        message="Profile saved successfully.",
        data=data,
    )


@router.post(
    "/me/licence-upload",
    response_model=ApiResponse[UserProfileOut],
    summary="Upload driving licence document",
)
async def upload_licence_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[UserProfileOut]:
    profile = await user_service.save_driving_licence_document(db, current_user, file, settings)
    return ApiResponse[UserProfileOut](
        success=True,
        message="Driving licence document uploaded.",
        data=profile,
    )


@router.get(
    "",
    response_model=ApiResponse[List[UserSummary]],
    summary="Admin-only: list registered accounts",
)
def admin_list_users(
    _admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ApiResponse[List[UserSummary]]:
    users = user_service.list_all_users(db)
    return ApiResponse[List[UserSummary]](
        success=True,
        message="Users retrieved.",
        data=users,
    )
