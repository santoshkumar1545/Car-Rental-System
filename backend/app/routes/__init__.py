"""API routes package."""
from fastapi import APIRouter

from app.routes.admin import router as admin_router
from app.routes.advanced import router as advanced_router
from app.routes.ai import router as ai_router
from app.routes.auth import router as auth_router
from app.routes.bookings import router as bookings_router
from app.routes.dashboard import router as dashboard_router
from app.routes.health import router as health_router
from app.routes.payments import router as payments_router
from app.routes.pricing import router as pricing_router
from app.routes.users import router as users_router
from app.routes.vehicles import router as vehicles_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["Health"])
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(vehicles_router)
api_router.include_router(bookings_router)
api_router.include_router(pricing_router)
api_router.include_router(payments_router)
api_router.include_router(dashboard_router)
api_router.include_router(admin_router)
api_router.include_router(advanced_router)
api_router.include_router(ai_router)

__all__ = ["api_router"]
