from sqlalchemy import Column, String, UUID, ForeignKey, Float, Integer, Boolean, Text, JSON, Enum
from sqlalchemy.orm import relationship
import uuid
from enum import Enum as PyEnum

from app.db.base import Base, TimestampMixin


class TaskStatus(str, PyEnum):
    PENDING = "pending"
    ACTIVE_SITE_DETECTION = "active_site_detection"
    PARAM_VALIDATION = "param_validation"
    CALCULATING = "calculating"
    REACTION_SCAN = "reaction_scan"
    COMPLETED = "completed"
    ERROR = "error"
    CANCELLED = "cancelled"


class ApprovalStatus(str, PyEnum):
    PENDING_LEVEL1 = "pending_level1"
    APPROVED_LEVEL1 = "approved_level1"
    REJECTED_LEVEL1 = "rejected_level1"
    PENDING_LEVEL2 = "pending_level2"
    APPROVED_LEVEL2 = "approved_level2"
    REJECTED_LEVEL2 = "rejected_level2"
    PUBLISHED = "published"


class ReactionType(str, PyEnum):
    OXIDOREDUCTASE = "oxidoreductase"
    TRANSFERASE = "transferase"
    HYDROLASE = "hydrolase"
    LYASE = "lyase"
    ISOMERASE = "isomerase"
    LIGASE = "ligase"
    TRANSLOCASE = "translocase"


class SimulationTask(Base, TimestampMixin):
    __tablename__ = "simulation_tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    group_id = Column(UUID(as_uuid=True), ForeignKey("research_groups.id"), nullable=True)
    
    status = Column(String(30), default=TaskStatus.PENDING)
    approval_status = Column(String(30), default=ApprovalStatus.PENDING_LEVEL1)
    
    pdb_file_id = Column(UUID(as_uuid=True), ForeignKey("files.id"), nullable=True)
    pdb_filename = Column(String(255))
    
    enzyme_name = Column(String(100))
    enzyme_ec = Column(String(20))
    reaction_type = Column(String(50))
    substrate_name = Column(String(100))
    
    qm_method = Column(String(50), default="B3LYP")
    basis_set = Column(String(50), default="6-31G(d)")
    basis_set_level = Column(Integer, default=3)
    
    qm_region = Column(JSON)
    mm_region = Column(JSON)
    active_site_residues = Column(JSON)
    
    reaction_coordinate = Column(JSON)
    reaction_barrier = Column(Float)
    reaction_energy = Column(Float)
    
    computation_time = Column(Float)
    progress = Column(Integer, default=0)
    
    boundary_error_count = Column(Integer, default=0)
    scf_not_converged_count = Column(Integer, default=0)
    
    error_message = Column(Text)
    
    owner = relationship("User", back_populates="tasks")
    group = relationship("ResearchGroup", back_populates="tasks")
    pdb_file = relationship("FileRecord", foreign_keys=[pdb_file_id])
    computation_logs = relationship("ComputationLog", back_populates="task", cascade="all, delete-orphan")
    adjustment_logs = relationship("AdjustmentLog", back_populates="task", cascade="all, delete-orphan")
    approval_records = relationship("ApprovalRecord", back_populates="task", cascade="all, delete-orphan")
    mutation_recommendations = relationship("MutationRecommendation", back_populates="task", cascade="all, delete-orphan")
    energy_profiles = relationship("EnergyProfile", back_populates="task", cascade="all, delete-orphan")


class ComputationLog(Base, TimestampMixin):
    __tablename__ = "computation_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("simulation_tasks.id"), nullable=False)
    
    step = Column(String(50))
    energy_gradient = Column(Float)
    boundary_error = Column(Float)
    scf_converged = Column(Boolean, default=True)
    scf_iterations = Column(Integer)
    current_energy = Column(Float)
    temperature = Column(Float)
    
    task = relationship("SimulationTask", back_populates="computation_logs")


class AdjustmentLog(Base, TimestampMixin):
    __tablename__ = "adjustment_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("simulation_tasks.id"), nullable=False)
    
    adjustment_type = Column(String(30))
    old_value = Column(String(100))
    new_value = Column(String(100))
    reason = Column(Text)
    metrics_before = Column(JSON)
    metrics_after = Column(JSON)
    
    task = relationship("SimulationTask", back_populates="adjustment_logs")


class EnergyProfile(Base, TimestampMixin):
    __tablename__ = "energy_profiles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("simulation_tasks.id"), nullable=False)
    
    reaction_coordinate_value = Column(Float)
    energy = Column(Float)
    gradient = Column(Float)
    is_transition_state = Column(Boolean, default=False)
    is_intermediate = Column(Boolean, default=False)
    
    task = relationship("SimulationTask", back_populates="energy_profiles")
