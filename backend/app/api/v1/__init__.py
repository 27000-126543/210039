from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.tasks import router as tasks_router
from app.api.v1.files import router as files_router
from app.api.v1.approval import router as approval_router
from app.api.v1.stats import router as stats_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(tasks_router)
api_router.include_router(files_router)
api_router.include_router(approval_router)
api_router.include_router(stats_router)

__all__ = ["api_router"]
