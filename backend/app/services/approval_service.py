from typing import List, Optional, Tuple
from uuid import UUID
from sqlalchemy.orm import Session
import logging

from app.models import (
    SimulationTask,
    ApprovalStatus,
    ApprovalRecord,
    User,
    UserRole,
)
from app.core.exceptions import TaskNotFoundException, PermissionDeniedException

logger = logging.getLogger(__name__)


class ApprovalService:
    def __init__(self, db: Session):
        self.db = db
    
    def get_pending_approvals(
        self,
        user: User,
        approval_level: Optional[int] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[List[SimulationTask], int]:
        query = self.db.query(SimulationTask)
        
        if user.role == UserRole.CHEMIST or user.role == UserRole.RESEARCHER:
            query = query.filter(
                SimulationTask.approval_status == ApprovalStatus.PENDING_LEVEL1
            )
        elif user.role == UserRole.BIOLOGIST:
            query = query.filter(
                SimulationTask.approval_status == ApprovalStatus.PENDING_LEVEL2
            )
        elif user.role != UserRole.ADMIN:
            return [], 0
        
        if approval_level == 1:
            query = query.filter(SimulationTask.approval_status == ApprovalStatus.PENDING_LEVEL1)
        elif approval_level == 2:
            query = query.filter(SimulationTask.approval_status == ApprovalStatus.PENDING_LEVEL2)
        
        total = query.count()
        tasks = query.order_by(SimulationTask.updated_at.desc()).offset(skip).limit(limit).all()
        return tasks, total
    
    def get_approval_history(self, task_id: UUID) -> List[ApprovalRecord]:
        return (
            self.db.query(ApprovalRecord)
            .filter(ApprovalRecord.task_id == task_id)
            .order_by(ApprovalRecord.created_at)
            .all()
        )
    
    def _check_approval_permission(self, user: User, current_status: str) -> bool:
        if user.role == UserRole.ADMIN:
            return True
        
        if (user.role == UserRole.CHEMIST or user.role == UserRole.RESEARCHER) and current_status == ApprovalStatus.PENDING_LEVEL1:
            return True
        
        if user.role == UserRole.BIOLOGIST and current_status == ApprovalStatus.PENDING_LEVEL2:
            return True
        
        return False
    
    def approve_task(
        self,
        task_id: UUID,
        user: User,
        comments: Optional[str] = None,
        checks: Optional[dict] = None,
    ) -> SimulationTask:
        task = self.db.query(SimulationTask).filter(SimulationTask.id == task_id).first()
        if not task:
            raise TaskNotFoundException(str(task_id))
        
        if not self._check_approval_permission(user, task.approval_status):
            raise PermissionDeniedException("您没有权限审批此任务")
        
        approval_level = 1 if task.approval_status == ApprovalStatus.PENDING_LEVEL1 else 2
        
        approval_record = ApprovalRecord(
            task_id=task_id,
            approver_id=user.id,
            approval_level=approval_level,
            status="approved",
            comments=comments,
            **(checks or {}),
        )
        self.db.add(approval_record)
        
        if task.approval_status == ApprovalStatus.PENDING_LEVEL1:
            task.approval_status = ApprovalStatus.PENDING_LEVEL2
        elif task.approval_status == ApprovalStatus.PENDING_LEVEL2:
            task.approval_status = ApprovalStatus.PUBLISHED
        
        self.db.commit()
        self.db.refresh(task)
        
        return task
    
    def reject_task(
        self,
        task_id: UUID,
        user: User,
        comments: str,
        checks: Optional[dict] = None,
    ) -> SimulationTask:
        task = self.db.query(SimulationTask).filter(SimulationTask.id == task_id).first()
        if not task:
            raise TaskNotFoundException(str(task_id))
        
        if not self._check_approval_permission(user, task.approval_status):
            raise PermissionDeniedException("您没有权限驳回此任务")
        
        approval_level = 1 if task.approval_status == ApprovalStatus.PENDING_LEVEL1 else 2
        
        approval_record = ApprovalRecord(
            task_id=task_id,
            approver_id=user.id,
            approval_level=approval_level,
            status="rejected",
            comments=comments,
            **(checks or {}),
        )
        self.db.add(approval_record)
        
        if task.approval_status == ApprovalStatus.PENDING_LEVEL1:
            task.approval_status = ApprovalStatus.REJECTED_LEVEL1
        elif task.approval_status == ApprovalStatus.PENDING_LEVEL2:
            task.approval_status = ApprovalStatus.REJECTED_LEVEL2
        
        self.db.commit()
        self.db.refresh(task)
        
        return task
    
    def resubmit_for_approval(self, task_id: UUID, user: User) -> SimulationTask:
        task = self.db.query(SimulationTask).filter(SimulationTask.id == task_id).first()
        if not task:
            raise TaskNotFoundException(str(task_id))
        
        if task.user_id != user.id and user.role != UserRole.ADMIN:
            raise PermissionDeniedException("您没有权限重新提交此任务")
        
        if task.approval_status in [ApprovalStatus.REJECTED_LEVEL1, ApprovalStatus.REJECTED_LEVEL2]:
            task.approval_status = ApprovalStatus.PENDING_LEVEL1
            self.db.commit()
            self.db.refresh(task)
        
        return task
    
    def get_published_tasks(
        self,
        skip: int = 0,
        limit: int = 20,
        enzyme_ec: Optional[str] = None,
        reaction_type: Optional[str] = None,
    ) -> Tuple[List[SimulationTask], int]:
        query = self.db.query(SimulationTask).filter(
            SimulationTask.approval_status == ApprovalStatus.PUBLISHED
        )
        
        if enzyme_ec:
            query = query.filter(SimulationTask.enzyme_ec.ilike(f"%{enzyme_ec}%"))
        
        if reaction_type:
            query = query.filter(SimulationTask.reaction_type == reaction_type)
        
        total = query.count()
        tasks = query.order_by(SimulationTask.updated_at.desc()).offset(skip).limit(limit).all()
        return tasks, total
