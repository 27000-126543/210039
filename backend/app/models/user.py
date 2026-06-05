from sqlalchemy import Column, String, UUID, ForeignKey, Boolean, Integer
from sqlalchemy.orm import relationship
import uuid

from app.db.base import Base, TimestampMixin


class UserRole:
    ADMIN = "admin"
    CHEMIST = "chemist"
    BIOLOGIST = "biologist"
    LEADER = "leader"
    RESEARCHER = "researcher"


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    role = Column(String(20), nullable=False, default=UserRole.RESEARCHER)
    is_active = Column(Boolean, default=True)
    
    group_id = Column(UUID(as_uuid=True), ForeignKey("research_groups.id"), nullable=True)
    group = relationship("ResearchGroup", back_populates="members", foreign_keys=[group_id])
    
    tasks = relationship("SimulationTask", back_populates="owner")
    approvals = relationship("ApprovalRecord", back_populates="approver")


class ResearchGroup(Base, TimestampMixin):
    __tablename__ = "research_groups"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    description = Column(String(500))
    leader_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    status = Column(String(20), default="active")
    consecutive_errors = Column(Integer, default=0)
    
    members = relationship("User", back_populates="group", foreign_keys="User.group_id")
    tasks = relationship("SimulationTask", back_populates="group")
