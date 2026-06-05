from typing import Generator
from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.security import get_current_user
from app.models import User
from app.services import (
    TaskService,
    UserService,
    ResearchGroupService,
    ApprovalService,
    StatisticsService,
)


def get_task_service(
    db: Session = Depends(get_db),
) -> TaskService:
    return TaskService(db)


def get_user_service(
    db: Session = Depends(get_db),
) -> UserService:
    return UserService(db)


def get_group_service(
    db: Session = Depends(get_db),
) -> ResearchGroupService:
    return ResearchGroupService(db)


def get_approval_service(
    db: Session = Depends(get_db),
) -> ApprovalService:
    return ApprovalService(db)


def get_stats_service(
    db: Session = Depends(get_db),
) -> StatisticsService:
    return StatisticsService(db)
