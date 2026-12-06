"""User profile management and secure licence upload service."""
from pathlib import Path
from typing import List
import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.settings import Settings
from app.models.user import User, UserProfile
from app.schemas.auth import UserSummary
from app.schemas.user import UserProfileOut, UserProfileUpdateRequest, UserWithProfileOut
from app.utils.sanitize import validate_file_magic_bytes

ALLOWED_LICENCE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}
ALLOWED_LICENCE_CONTENT_TYPES = {
    "image/jpeg",
    "image/png",
    "application/pdf",
}


def get_or_create_profile(db: Session, user: User) -> UserProfile:
    """Ensure every user has an associated UserProfile row."""
    if user.profile is not None:
        return user.profile
    profile = db.execute(
        select(UserProfile).where(UserProfile.user_id == user.id)
    ).scalar_one_or_none()
    if profile is None:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def get_user_with_profile(db: Session, user: User) -> UserWithProfileOut:
    """Return user summary alongside profile details."""
    profile = get_or_create_profile(db, user)
    return UserWithProfileOut(
        user=UserSummary.model_validate(user),
        profile=UserProfileOut.model_validate(profile),
    )


def update_user_profile(
    db: Session,
    user: User,
    payload: UserProfileUpdateRequest,
) -> UserWithProfileOut:
    """Complete or update customer profile and preferences."""
    phone_conflict = db.execute(
        select(User).where(User.phone_number == payload.phone_number, User.id != user.id)
    ).scalar_one_or_none()
    if phone_conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This phone number is already associated with another account.",
        )

    licence_conflict = db.execute(
        select(UserProfile).where(
            UserProfile.driving_licence_number == payload.driving_licence_number,
            UserProfile.user_id != user.id,
        )
    ).scalar_one_or_none()
    if licence_conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This driving licence number is already registered with another account.",
        )

    profile = get_or_create_profile(db, user)

    user.full_name = payload.full_name
    user.phone_number = payload.phone_number
    user.is_profile_completed = True

    profile.residential_address = payload.residential_address
    profile.city = payload.city
    profile.state = payload.state
    profile.postal_code = payload.postal_code
    if profile.driving_licence_number != payload.driving_licence_number:
        profile.is_licence_verified = False
    profile.driving_licence_number = payload.driving_licence_number
    profile.driving_licence_expiry = payload.driving_licence_expiry
    profile.preferred_vehicle_category = payload.preferred_vehicle_category
    profile.preferred_fuel_type = payload.preferred_fuel_type
    profile.preferred_rental_budget = payload.preferred_rental_budget
    profile.preferred_transmission = payload.preferred_transmission

    db.commit()
    db.refresh(user)
    db.refresh(profile)

    return UserWithProfileOut(
        user=UserSummary.model_validate(user),
        profile=UserProfileOut.model_validate(profile),
    )


async def save_driving_licence_document(
    db: Session,
    user: User,
    file: UploadFile,
    settings: Settings,
) -> UserProfileOut:
    """Validate and securely store an uploaded driving licence document."""
    filename = file.filename or ""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_LICENCE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Allowed types: JPG, PNG, PDF.",
        )
    if file.content_type not in ALLOWED_LICENCE_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file content type.",
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) == 0 or len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File must be non-empty and under {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )
    if not validate_file_magic_bytes(content, ext):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content does not match the declared image or PDF format.",
        )

    target_dir = Path(settings.UPLOAD_DIR) / "licences"
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"licence_{user.id}_{uuid.uuid4().hex}{ext}"
    file_path = target_dir / safe_name
    file_path.write_bytes(content)

    profile = get_or_create_profile(db, user)
    profile.driving_licence_doc_url = f"/uploads/licences/{safe_name}"
    db.commit()
    db.refresh(profile)
    return UserProfileOut.model_validate(profile)


def list_all_users(db: Session) -> List[UserSummary]:
    """Admin-only listing of registered users."""
    users = db.execute(select(User).order_by(User.created_at.desc())).scalars().all()
    return [UserSummary.model_validate(u) for u in users]
