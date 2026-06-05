from sqlalchemy import Column, String, UUID, ForeignKey, Integer, Text, Float
from sqlalchemy.orm import relationship
import uuid

from app.db.base import Base, TimestampMixin


class ApprovalRecord(Base, TimestampMixin):
    __tablename__ = "approval_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("simulation_tasks.id"), nullable=False)
    approver_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    approval_level = Column(Integer, nullable=False)
    status = Column(String(20), nullable=False)
    comments = Column(Text)
    
    structure_valid = Column(String(20))
    convergence_valid = Column(String(20))
    qmmm_partition_valid = Column(String(20))
    energy_curve_smooth = Column(String(20))
    biological_relevance = Column(String(20))
    mutation_physiologically_valid = Column(String(20))
    experimentally_verifiable = Column(String(20))
    
    task = relationship("SimulationTask", back_populates="approval_records")
    approver = relationship("User", back_populates="approvals")


class MutationRecommendation(Base, TimestampMixin):
    __tablename__ = "mutation_recommendations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("simulation_tasks.id"), nullable=False)
    
    residue_position = Column(Integer, nullable=False)
    chain_id = Column(String(5))
    original_aa = Column(String(1), nullable=False)
    suggested_aa = Column(String(1), nullable=False)
    
    predicted_barrier_reduction = Column(Float)
    confidence_score = Column(Float)
    priority_rank = Column(Integer)
    
    energy_contribution = Column(Float)
    distance_to_substrate = Column(Float)
    conservation_score = Column(Float)
    hydrophobicity_change = Column(Float)
    charge_change = Column(Float)
    
    rationale = Column(Text)
    supporting_references = Column(Text)
    
    experimental_validation_status = Column(String(20), default="pending")
    
    task = relationship("SimulationTask", back_populates="mutation_recommendations")
