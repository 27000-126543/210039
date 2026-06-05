from typing import List, Optional, Tuple
from uuid import UUID
from sqlalchemy.orm import Session
import logging

from app.models import User, ResearchGroup, UserRole
from app.schemas import UserCreate, UserUpdate, ResearchGroupCreate, ResearchGroupUpdate
from app.core.security import get_password_hash, verify_password
from app.core.exceptions import PermissionDeniedException

logger = logging.getLogger(__name__)


class UserService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_user(self, user_data: UserCreate) -> User:
        hashed_password = get_password_hash(user_data.password)
        user = User(
            username=user_data.username,
            email=user_data.email,
            full_name=user_data.full_name,
            role=user_data.role,
            hashed_password=hashed_password,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def get_user(self, user_id: UUID) -> Optional[User]:
        return self.db.query(User).filter(User.id == user_id).first()
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        return self.db.query(User).filter(User.username == username).first()
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        return self.db.query(User).filter(User.email == email).first()
    
    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        user = self.get_user_by_username(username)
        if not user:
            user = self.get_user_by_email(username)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user
    
    def get_users(
        self,
        skip: int = 0,
        limit: int = 20,
        role: Optional[str] = None,
        group_id: Optional[UUID] = None,
    ) -> Tuple[List[User], int]:
        query = self.db.query(User)
        
        if role:
            query = query.filter(User.role == role)
        
        if group_id:
            query = query.filter(User.group_id == group_id)
        
        total = query.count()
        users = query.order_by(User.username).offset(skip).limit(limit).all()
        return users, total
    
    def update_user(self, user_id: UUID, user_data: UserUpdate, current_user: User) -> User:
        user = self.get_user(user_id)
        if not user:
            return None
        
        if str(current_user.id) != str(user_id) and current_user.role != UserRole.ADMIN:
            raise PermissionDeniedException("您没有权限修改此用户")
        
        for field, value in user_data.model_dump(exclude_unset=True).items():
            setattr(user, field, value)
        
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def delete_user(self, user_id: UUID, current_user: User) -> bool:
        if current_user.role != UserRole.ADMIN:
            raise PermissionDeniedException("只有管理员可以删除用户")
        
        user = self.get_user(user_id)
        if not user:
            return False
        
        self.db.delete(user)
        self.db.commit()
        return True


class ResearchGroupService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_group(self, group_data: ResearchGroupCreate) -> ResearchGroup:
        group = ResearchGroup(
            **group_data.model_dump(exclude_unset=True),
        )
        self.db.add(group)
        self.db.commit()
        self.db.refresh(group)
        return group
    
    def get_group(self, group_id: UUID) -> Optional[ResearchGroup]:
        return self.db.query(ResearchGroup).filter(ResearchGroup.id == group_id).first()
    
    def get_groups(
        self,
        skip: int = 0,
        limit: int = 20,
        status: Optional[str] = None,
    ) -> Tuple[List[ResearchGroup], int]:
        query = self.db.query(ResearchGroup)
        
        if status:
            query = query.filter(ResearchGroup.status == status)
        
        total = query.count()
        groups = query.order_by(ResearchGroup.name).offset(skip).limit(limit).all()
        return groups, total
    
    def update_group(
        self,
        group_id: UUID,
        group_data: ResearchGroupUpdate,
        current_user: User,
    ) -> Optional[ResearchGroup]:
        group = self.get_group(group_id)
        if not group:
            return None
        
        if (
            current_user.role != UserRole.ADMIN
            and str(current_user.id) != str(group.leader_id)
        ):
            raise PermissionDeniedException("您没有权限修改此课题组")
        
        for field, value in group_data.model_dump(exclude_unset=True).items():
            setattr(group, field, value)
        
        self.db.commit()
        self.db.refresh(group)
        return group
    
    def resume_group_tasks(self, group_id: UUID, current_user: User) -> Optional[ResearchGroup]:
        if current_user.role != UserRole.ADMIN and str(current_user.id) != str(current_user.group_id):
            raise PermissionDeniedException("您没有权限恢复此课题组")
        
        group = self.get_group(group_id)
        if not group:
            return None
        
        group.status = "active"
        group.consecutive_errors = 0
        
        self.db.commit()
        self.db.refresh(group)
        return group
    
    def add_member(self, group_id: UUID, user_id: UUID, current_user: User) -> bool:
        group = self.get_group(group_id)
        user = self.db.query(User).filter(User.id == user_id).first()
        
        if not group or not user:
            return False
        
        if (
            current_user.role != UserRole.ADMIN
            and str(current_user.id) != str(group.leader_id)
        ):
            raise PermissionDeniedException("您没有权限添加成员")
        
        user.group_id = group_id
        self.db.commit()
        return True
    
    def remove_member(self, group_id: UUID, user_id: UUID, current_user: User) -> bool:
        group = self.get_group(group_id)
        user = self.db.query(User).filter(User.id == user_id).first()
        
        if not group or not user:
            return False
        
        if (
            current_user.role != UserRole.ADMIN
            and str(current_user.id) != str(group.leader_id)
        ):
            raise PermissionDeniedException("您没有权限移除成员")
        
        if str(user.id) == str(group.leader_id):
            raise PermissionDeniedException("不能移除课题组组长")
        
        user.group_id = None
        self.db.commit()
        return True
