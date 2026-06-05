from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.schemas import (
    SuccessResponse,
    PaginatedResponse,
    TaskResponse,
)
from app.api.deps import get_approval_service
from app.services import ApprovalService
from app.core.security import get_current_user
from app.models import User

router = APIRouter(prefix="/approvals", tags=["审批"])


class ApprovalAction(BaseModel):
    comments: Optional[str] = None
    checks: Optional[dict] = None


@router.get("/pending", response_model=SuccessResponse[PaginatedResponse[TaskResponse]])
async def get_pending_approvals(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    approval_level: Optional[int] = Query(None, ge=1, le=2),
    current_user: User = Depends(get_current_user),
    approval_service: ApprovalService = Depends(get_approval_service),
):
    skip = (page - 1) * page_size
    tasks, total = approval_service.get_pending_approvals(
        user=current_user,
        approval_level=approval_level,
        skip=skip,
        limit=page_size,
    )
    
    return SuccessResponse(
        data=PaginatedResponse(
            items=tasks,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=(total + page_size - 1) // page_size,
        )
    )


@router.get("/{task_id}/history", response_model=SuccessResponse[List])
async def get_approval_history(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    approval_service: ApprovalService = Depends(get_approval_service),
):
    history = approval_service.get_approval_history(task_id)
    return SuccessResponse(data=history)


@router.post("/{task_id}/approve", response_model=SuccessResponse[TaskResponse])
async def approve_task(
    task_id: UUID,
    action: ApprovalAction,
    current_user: User = Depends(get_current_user),
    approval_service: ApprovalService = Depends(get_approval_service),
):
    task = approval_service.approve_task(
        task_id=task_id,
        user=current_user,
        comments=action.comments,
        checks=action.checks,
    )
    return SuccessResponse(data=task, message="审批通过")


@router.post("/{task_id}/reject", response_model=SuccessResponse[TaskResponse])
async def reject_task(
    task_id: UUID,
    action: ApprovalAction,
    current_user: User = Depends(get_current_user),
    approval_service: ApprovalService = Depends(get_approval_service),
):
    if not action.comments:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="驳回必须提供原因")
    
    task = approval_service.reject_task(
        task_id=task_id,
        user=current_user,
        comments=action.comments,
        checks=action.checks,
    )
    return SuccessResponse(data=task, message="已驳回")


@router.post("/{task_id}/resubmit", response_model=SuccessResponse[TaskResponse])
async def resubmit_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    approval_service: ApprovalService = Depends(get_approval_service),
):
    task = approval_service.resubmit_for_approval(task_id, current_user)
    return SuccessResponse(data=task, message="已重新提交审批")


@router.get("/published", response_model=SuccessResponse[PaginatedResponse[TaskResponse]])
async def get_published_results(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    enzyme_ec: Optional[str] = None,
    reaction_type: Optional[str] = None,
    approval_service: ApprovalService = Depends(get_approval_service),
):
    skip = (page - 1) * page_size
    tasks, total = approval_service.get_published_tasks(
        skip=skip,
        limit=page_size,
        enzyme_ec=enzyme_ec,
        reaction_type=reaction_type,
    )
    
    return SuccessResponse(
        data=PaginatedResponse(
            items=tasks,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=(total + page_size - 1) // page_size,
        )
    )
