from typing import Optional
from fastapi import APIRouter, Depends, Query

from app.schemas import SuccessResponse
from app.api.deps import get_stats_service
from app.services import StatisticsService
from app.core.security import get_current_user, require_role
from app.models import User, UserRole

router = APIRouter(prefix="/stats", tags=["统计"])


@router.get("/dashboard", response_model=SuccessResponse[dict])
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    stats_service: StatisticsService = Depends(get_stats_service),
):
    stats = stats_service.get_dashboard_stats()
    return SuccessResponse(data=stats)


@router.get("/daily", response_model=SuccessResponse[list])
async def get_daily_stats(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    stats_service: StatisticsService = Depends(get_stats_service),
):
    stats = stats_service.get_daily_stats(days=days)
    return SuccessResponse(data=stats)


@router.get("/groups/ranking", response_model=SuccessResponse[list])
async def get_group_ranking(
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    stats_service: StatisticsService = Depends(get_stats_service),
):
    ranking = stats_service.get_group_ranking(limit=limit)
    return SuccessResponse(data=ranking)


@router.get("/adjustments", response_model=SuccessResponse[dict])
async def get_adjustment_stats(
    current_user: User = Depends(get_current_user),
    stats_service: StatisticsService = Depends(get_stats_service),
):
    stats = stats_service.get_adjustment_stats()
    return SuccessResponse(data=stats)


@router.get("/reaction-types", response_model=SuccessResponse[list])
async def get_reaction_type_stats(
    current_user: User = Depends(get_current_user),
    stats_service: StatisticsService = Depends(get_stats_service),
):
    stats = stats_service.get_reaction_type_distribution()
    return SuccessResponse(data=stats)


@router.get("/approvals", response_model=SuccessResponse[dict])
async def get_approval_stats(
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.CHEMIST, UserRole.BIOLOGIST)),
    stats_service: StatisticsService = Depends(get_stats_service),
):
    stats = stats_service.get_approval_stats()
    return SuccessResponse(data=stats)


@router.get("/report", response_model=SuccessResponse[dict])
async def export_stats_report(
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    stats_service: StatisticsService = Depends(get_stats_service),
):
    report = stats_service.export_stats_report()
    return SuccessResponse(data=report, message="统计报告已生成")
