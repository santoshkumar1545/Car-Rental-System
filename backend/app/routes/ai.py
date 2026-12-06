"""AI-based vehicle recommendations and interactive Rental Assistant routes."""
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.middleware.auth import get_optional_current_user
from app.models.user import User
from app.schemas.ai import (
    AssistantQueryOut,
    AssistantQueryRequest,
    RecommendationRequest,
    RecommendationResponseOut,
)
from app.schemas.common import ApiResponse
from app.services import ai_service

router = APIRouter(prefix="/ai", tags=["AI Recommendations & Assistant"])


@router.post(
    "/recommendations",
    response_model=ApiResponse[RecommendationResponseOut],
    summary="Get personalized content-based vehicle recommendations",
)
def get_recommendations(
    payload: RecommendationRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[RecommendationResponseOut]:
    data = ai_service.recommend_vehicles(db, payload, user=current_user)
    return ApiResponse[RecommendationResponseOut](
        success=True, message="Recommendations generated.", data=data
    )


@router.post(
    "/assistant",
    response_model=ApiResponse[AssistantQueryOut],
    summary="Query the live-inventory AI Rental Assistant",
)
def query_assistant(
    payload: AssistantQueryRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[AssistantQueryOut]:
    data = ai_service.answer_rental_assistant(db, payload, user=current_user)
    return ApiResponse[AssistantQueryOut](
        success=True, message="Assistant response generated.", data=data
    )
