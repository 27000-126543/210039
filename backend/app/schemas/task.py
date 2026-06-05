from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime

from app.schemas.common import TimestampMixin
from app.models.task import TaskStatus, ApprovalStatus, ReactionType


class QMRegionConfig(BaseModel):
    residues: List[str] = Field(default_factory=list)
    atoms: List[int] = Field(default_factory=list)
    method: str = "B3LYP"
    basis_set: str = "6-31G(d)"
    link_atoms: List[Dict[str, Any]] = Field(default_factory=list)


class MMRegionConfig(BaseModel):
    force_field: str = "ff14SB"
    solvent_model: str = "TIP3P"
    cutoff: float = 10.0


class TaskBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    enzyme_name: Optional[str] = None
    enzyme_ec: Optional[str] = None
    reaction_type: Optional[str] = None
    substrate_name: Optional[str] = None
    qm_method: str = "B3LYP"
    basis_set: str = "6-31G(d)"


class TaskCreate(TaskBase):
    pdb_file_id: Optional[UUID] = None


class TaskUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    qm_region: Optional[Dict[str, Any]] = None
    mm_region: Optional[Dict[str, Any]] = None
    active_site_residues: Optional[List[str]] = None


class TaskSubmit(BaseModel):
    task_id: UUID


class TaskResponse(TaskBase, TimestampMixin):
    id: UUID
    user_id: UUID
    group_id: Optional[UUID] = None
    status: str
    approval_status: str
    pdb_file_id: Optional[UUID] = None
    pdb_filename: Optional[str] = None
    basis_set_level: int
    qm_region: Optional[Dict[str, Any]] = None
    mm_region: Optional[Dict[str, Any]] = None
    active_site_residues: Optional[List[str]] = None
    reaction_barrier: Optional[float] = None
    reaction_energy: Optional[float] = None
    computation_time: Optional[float] = None
    progress: int
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


class TaskDetailResponse(TaskResponse):
    username: Optional[str] = None
    group_name: Optional[str] = None


class TaskStatusUpdate(BaseModel):
    status: str
    message: Optional[str] = None
    progress: Optional[int] = None


class ComputationLogCreate(BaseModel):
    task_id: UUID
    step: str
    energy_gradient: Optional[float] = None
    boundary_error: Optional[float] = None
    scf_converged: bool = True
    scf_iterations: Optional[int] = None
    current_energy: Optional[float] = None
    temperature: Optional[float] = None


class ComputationLogResponse(TimestampMixin):
    id: UUID
    task_id: UUID
    step: str
    energy_gradient: Optional[float] = None
    boundary_error: Optional[float] = None
    scf_converged: bool
    scf_iterations: Optional[int] = None
    current_energy: Optional[float] = None
    log_type: str
    message: str
    metrics: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True

    @classmethod
    def from_orm(cls, obj):
        step_messages = {
            'active_site_detection': '活性位点检测中',
            'param_validation': '参数校验中',
            'qm_region_setup': 'QM区域设置中',
            'mm_region_setup': 'MM区域设置中',
            'scf_calculation': 'SCF迭代计算中',
            'geometry_optimization': '几何优化中',
        }
        
        data = {
            'id': obj.id,
            'task_id': obj.task_id,
            'step': obj.step,
            'energy_gradient': obj.energy_gradient,
            'boundary_error': obj.boundary_error,
            'scf_converged': obj.scf_converged,
            'scf_iterations': obj.scf_iterations,
            'current_energy': obj.current_energy,
            'log_type': obj.step.split('_')[0] if '_' in obj.step else 'calculation',
            'message': step_messages.get(obj.step, f'执行步骤: {obj.step}'),
            'metrics': {
                'energy_gradient': obj.energy_gradient,
                'boundary_error': obj.boundary_error,
                'scf_converged': obj.scf_converged,
                'scf_iterations': obj.scf_iterations,
                'current_energy': obj.current_energy,
            } if obj.energy_gradient is not None else None,
            'created_at': obj.created_at,
            'updated_at': obj.updated_at,
        }
        return cls(**data)


class AdjustmentLogCreate(BaseModel):
    task_id: UUID
    adjustment_type: str
    old_value: str
    new_value: str
    reason: str
    metrics_before: Optional[Dict[str, Any]] = None
    metrics_after: Optional[Dict[str, Any]] = None


class AdjustmentLogResponse(TimestampMixin):
    id: UUID
    task_id: UUID
    adjustment_type: str
    old_value: str
    new_value: str
    reason: str
    metrics_before: Optional[Dict[str, Any]] = None
    metrics_after: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class EnergyProfileCreate(BaseModel):
    task_id: UUID
    reaction_coordinate_value: float
    energy: float
    gradient: Optional[float] = None
    is_transition_state: bool = False
    is_intermediate: bool = False


class EnergyProfileResponse(TimestampMixin):
    id: UUID
    task_id: UUID
    reaction_coordinate: float
    energy: float
    gradient_norm: Optional[float] = None
    boundary_error: Optional[float] = None
    scf_converged: Optional[bool] = True
    is_transition_state: bool
    is_intermediate: bool

    class Config:
        from_attributes = True
        populate_by_name = True

    @classmethod
    def from_orm(cls, obj):
        return cls(
            id=obj.id,
            task_id=obj.task_id,
            reaction_coordinate=obj.reaction_coordinate_value,
            energy=obj.energy,
            gradient_norm=obj.gradient if obj.gradient is not None else 0.0,
            boundary_error=0.0,
            scf_converged=True,
            is_transition_state=obj.is_transition_state,
            is_intermediate=obj.is_intermediate,
            created_at=obj.created_at,
            updated_at=obj.updated_at,
        )


class ActiveSiteDetectionRequest(BaseModel):
    pdb_file_id: UUID
    threshold: float = 6.0
    ligand_residue_name: Optional[str] = None


class QMRegionResponse(BaseModel):
    residues: List[str]
    atom_count: int
    qm_method: str
    basis_set: str


class QMMMPartitionResponse(BaseModel):
    qm_region: QMRegionResponse
    mm_region_size: int
    active_site_residues: List[str]
    ligand_residues: List[str]
    link_atoms: List[Dict[str, Any]]


class FileUploadResponse(BaseModel):
    file_id: UUID
    filename: str
    original_filename: str
    file_size: int
    file_type: str

    class Config:
        from_attributes = True

    @classmethod
    def model_validate(cls, obj):
        return cls(
            file_id=obj.id,
            filename=obj.filename,
            original_filename=obj.original_filename,
            file_size=obj.file_size,
            file_type=obj.file_type,
        )
