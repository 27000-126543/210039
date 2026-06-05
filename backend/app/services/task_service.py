from typing import List, Optional, Tuple
from uuid import UUID
from sqlalchemy.orm import Session
import logging

from app.models import (
    SimulationTask,
    TaskStatus,
    ApprovalStatus,
    ComputationLog,
    AdjustmentLog,
    EnergyProfile,
    User,
    ResearchGroup,
    MutationRecommendation,
)
from app.schemas import TaskCreate, TaskUpdate
from app.core.exceptions import (
    TaskNotFoundException,
    TaskStatusException,
    GroupSuspendedException,
)
from app.engine import (
    ActiveSiteDetector,
    QMRegionPartitioner,
    AdaptiveComputationEngine,
    ComputationMetrics,
    GroupMonitor,
    generate_reaction_coordinate,
    simulate_energy_profile,
    EnergyDecompositionAnalyzer,
    MutationRecommender,
)
from app.utils.pdb_parser import PDBParser
from app.core.websocket import ws_manager

logger = logging.getLogger(__name__)

group_monitor = GroupMonitor()


class TaskService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_task(self, task_data: TaskCreate, user: User) -> SimulationTask:
        if user.group_id:
            group = self.db.query(ResearchGroup).filter(ResearchGroup.id == user.group_id).first()
            if group and group.status == "suspended":
                raise GroupSuspendedException(str(user.group_id))
        
        task = SimulationTask(
            **task_data.model_dump(exclude_unset=True),
            user_id=user.id,
            group_id=user.group_id,
            status=TaskStatus.PENDING,
            approval_status=ApprovalStatus.PENDING_LEVEL1,
            basis_set_level=3,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task
    
    def get_task(self, task_id: UUID) -> Optional[SimulationTask]:
        return self.db.query(SimulationTask).filter(SimulationTask.id == task_id).first()
    
    def get_tasks(
        self,
        user: User,
        skip: int = 0,
        limit: int = 20,
        status: Optional[str] = None,
    ) -> Tuple[List[SimulationTask], int]:
        query = self.db.query(SimulationTask)
        
        if user.role != "admin":
            query = query.filter(
                (SimulationTask.user_id == user.id) |
                (SimulationTask.group_id == user.group_id)
            )
        
        if status:
            query = query.filter(SimulationTask.status == status)
        
        total = query.count()
        tasks = query.order_by(SimulationTask.created_at.desc()).offset(skip).limit(limit).all()
        return tasks, total
    
    def update_task(self, task_id: UUID, task_data: TaskUpdate) -> SimulationTask:
        task = self.get_task(task_id)
        if not task:
            raise TaskNotFoundException(str(task_id))
        
        for field, value in task_data.model_dump(exclude_unset=True).items():
            setattr(task, field, value)
        
        self.db.commit()
        self.db.refresh(task)
        return task
    
    def delete_task(self, task_id: UUID) -> bool:
        task = self.get_task(task_id)
        if not task:
            raise TaskNotFoundException(str(task_id))
        
        self.db.delete(task)
        self.db.commit()
        return True
    
    async def submit_task(self, task_id: UUID, pdb_content: str) -> SimulationTask:
        task = self.get_task(task_id)
        if not task:
            raise TaskNotFoundException(str(task_id))
        
        if task.status not in [TaskStatus.PENDING, TaskStatus.ERROR]:
            raise TaskStatusException(str(task_id), task.status, TaskStatus.PENDING)
        
        task.status = TaskStatus.ACTIVE_SITE_DETECTION
        task.progress = 10
        self.db.commit()
        
        await ws_manager.send_status_update(
            str(task_id),
            TaskStatus.ACTIVE_SITE_DETECTION,
            progress=10,
            message="开始检测活性位点"
        )
        
        return task
    
    async def detect_active_site(
        self,
        task_id: UUID,
        pdb_content: str,
        threshold: float = 6.0
    ) -> dict:
        task = self.get_task(task_id)
        if not task:
            raise TaskNotFoundException(str(task_id))
        
        parser = PDBParser()
        parser.parse(pdb_content)
        
        detector = ActiveSiteDetector(parser)
        active_site_info = detector.detect_active_site(threshold=threshold)
        
        partitioner = QMRegionPartitioner(parser)
        qmmm_partition = partitioner.partition_qmmm(
            active_site_info,
            qm_method=task.qm_method,
            basis_set=task.basis_set
        )
        
        task.active_site_residues = active_site_info["active_site_residues"]
        task.qm_region = qmmm_partition["qm_region"]
        task.mm_region = qmmm_partition["mm_region"]
        task.status = TaskStatus.PARAM_VALIDATION
        task.progress = 25
        
        self.db.commit()
        
        await ws_manager.send_status_update(
            str(task_id),
            TaskStatus.PARAM_VALIDATION,
            progress=25,
            message=f"识别到 {len(active_site_info['active_site_residues'])} 个活性位点残基"
        )
        
        return {
            "active_site": active_site_info,
            "qmmm_partition": qmmm_partition,
        }
    
    async def validate_parameters(self, task_id: UUID) -> dict:
        task = self.get_task(task_id)
        if not task:
            raise TaskNotFoundException(str(task_id))
        
        validation_results = {
            "qm_region_valid": task.qm_region is not None,
            "basis_set_valid": task.basis_set in ["STO-3G", "3-21G", "6-31G", "6-31G(d)", "def2-SVP", "def2-TZVP"],
            "method_valid": task.qm_method in ["B3LYP", "HF", "MP2", "PBE", "TPSS"],
            "active_site_valid": task.active_site_residues is not None and len(task.active_site_residues) > 0,
        }
        
        all_valid = all(validation_results.values())
        
        if all_valid:
            task.status = TaskStatus.CALCULATING
            task.progress = 30
            self.db.commit()
            
            await ws_manager.send_status_update(
                str(task_id),
                TaskStatus.CALCULATING,
                progress=30,
                message="参数校验通过，开始QM/MM计算"
            )
        else:
            task.status = TaskStatus.PENDING
            self.db.commit()
            
            await ws_manager.send_status_update(
                str(task_id),
                TaskStatus.PENDING,
                progress=0,
                message="参数校验失败，请检查设置"
            )
        
        return {
            "valid": all_valid,
            "checks": validation_results,
        }
    
    async def run_qmmm_calculation(self, task_id: UUID) -> dict:
        task = self.get_task(task_id)
        if not task:
            raise TaskNotFoundException(str(task_id))
        
        adaptive_engine = AdaptiveComputationEngine()
        
        total_steps = 20
        for step in range(total_steps):
            progress = 30 + int(step / total_steps * 40)
            
            energy_gradient = 0.0001 + (0.0005 - 0.0001) * (1 - step / total_steps)
            boundary_error = 0.3 + 0.4 * (1 - step / total_steps)
            scf_converged = step > 2 or energy_gradient < 0.0004
            
            metrics = ComputationMetrics(
                energy_gradient=energy_gradient,
                boundary_error=boundary_error,
                scf_converged=scf_converged,
                scf_iterations=15 + step % 10,
                current_energy=-1000.0 + step * 5.0,
                step=f"opt_step_{step}",
            )
            
            log_entry = ComputationLog(
                task_id=task_id,
                step=f"opt_step_{step}",
                energy_gradient=metrics.energy_gradient,
                boundary_error=metrics.boundary_error,
                scf_converged=metrics.scf_converged,
                scf_iterations=metrics.scf_iterations,
                current_energy=metrics.current_energy,
            )
            self.db.add(log_entry)
            
            current_config = {
                "qm_region": task.qm_region or {},
            }
            
            adjustments, new_config = adaptive_engine.check_and_adjust(
                str(task_id), metrics, current_config
            )
            
            for adj in adjustments:
                adj_log = AdjustmentLog(
                    task_id=task_id,
                    adjustment_type=adj["type"],
                    old_value=adj["old_value"],
                    new_value=adj["new_value"],
                    reason=adj["reason"],
                    metrics_before={
                        "energy_gradient": metrics.energy_gradient,
                        "boundary_error": metrics.boundary_error,
                    },
                )
                self.db.add(adj_log)
                
                await ws_manager.send_adjustment_notification(str(task_id), adj)
                
                if "qm_region" in new_config:
                    task.qm_region = new_config["qm_region"]
            
            self.db.commit()
            
            await ws_manager.send_status_update(
                str(task_id),
                TaskStatus.CALCULATING,
                progress=progress,
                message=f"QM/MM优化步骤 {step + 1}/{total_steps}"
            )
            
            await ws_manager.send_computation_log(
                str(task_id),
                {
                    "step": step,
                    "energy_gradient": metrics.energy_gradient,
                    "boundary_error": metrics.boundary_error,
                    "scf_converged": metrics.scf_converged,
                    "current_energy": metrics.current_energy,
                }
            )
        
        if task.group_id:
            has_error = any(
                log.boundary_error > 0.5
                for log in self.db.query(ComputationLog)
                .filter(ComputationLog.task_id == task_id)
                .all()
            )
            
            should_suspend, error_count = group_monitor.record_boundary_error(
                str(task.group_id), has_error
            )
            
            if should_suspend:
                group = self.db.query(ResearchGroup).filter(
                    ResearchGroup.id == task.group_id
                ).first()
                if group:
                    group.status = "suspended"
                    group.consecutive_errors = error_count
                    self.db.commit()
        
        task.status = TaskStatus.REACTION_SCAN
        task.progress = 70
        self.db.commit()
        
        await ws_manager.send_status_update(
            str(task_id),
            TaskStatus.REACTION_SCAN,
            progress=70,
            message="开始反应坐标扫描"
        )
        
        return {"status": "optimization_completed"}
    
    async def run_reaction_scan(self, task_id: UUID) -> dict:
        task = self.get_task(task_id)
        if not task:
            raise TaskNotFoundException(str(task_id))
        
        rc_values = generate_reaction_coordinate(num_points=20)
        energy_data = simulate_energy_profile(
            rc_values,
            barrier_height=22.5,
            reaction_energy=-3.0,
            noise_level=0.3
        )
        
        for i, point in enumerate(energy_data):
            progress = 70 + int(i / len(energy_data) * 25)
            
            energy_profile = EnergyProfile(
                task_id=task_id,
                **point
            )
            self.db.add(energy_profile)
            
            if i % 5 == 0:
                self.db.commit()
                await ws_manager.send_status_update(
                    str(task_id),
                    TaskStatus.REACTION_SCAN,
                    progress=progress,
                    message=f"反应坐标扫描 {i + 1}/{len(energy_data)}"
                )
        
        self.db.commit()
        
        energies = [p["energy"] for p in energy_data]
        rc_coords = [p["reaction_coordinate_value"] for p in energy_data]
        
        max_energy_idx = energies.index(max(energies))
        reaction_barrier = energies[max_energy_idx] - energies[0]
        reaction_energy = energies[-1] - energies[0]
        
        task.reaction_barrier = reaction_barrier
        task.reaction_energy = reaction_energy
        task.status = TaskStatus.COMPLETED
        task.progress = 100
        task.approval_status = ApprovalStatus.PENDING_LEVEL1
        
        self.db.commit()
        
        await ws_manager.send_status_update(
            str(task_id),
            TaskStatus.COMPLETED,
            progress=100,
            message=f"计算完成！反应势垒: {reaction_barrier:.2f} kcal/mol"
        )
        
        return {
            "reaction_barrier": reaction_barrier,
            "reaction_energy": reaction_energy,
            "energy_profile": energy_data,
        }
    
    def get_task_energy_profile(self, task_id: UUID) -> List[EnergyProfile]:
        profiles = (
            self.db.query(EnergyProfile)
            .filter(EnergyProfile.task_id == task_id)
            .order_by(EnergyProfile.reaction_coordinate_value)
            .all()
        )
        return profiles
    
    def get_task_computation_logs(
        self, task_id: UUID, limit: int = 100
    ) -> List[ComputationLog]:
        logs = (
            self.db.query(ComputationLog)
            .filter(ComputationLog.task_id == task_id)
            .order_by(ComputationLog.created_at.asc())
            .limit(limit)
            .all()
        )
        
        for log in logs:
            if log.energy_gradient is None:
                log.energy_gradient = 0.0
            if log.boundary_error is None:
                log.boundary_error = 0.0
            if log.scf_iterations is None:
                log.scf_iterations = 0
            if log.current_energy is None:
                log.current_energy = 0.0
        
        return logs
    
    def get_task_adjustment_logs(self, task_id: UUID) -> List[AdjustmentLog]:
        return (
            self.db.query(AdjustmentLog)
            .filter(AdjustmentLog.task_id == task_id)
            .order_by(AdjustmentLog.created_at)
            .all()
        )
    
    def get_mutation_recommendations(
        self, task_id: UUID
    ) -> List[MutationRecommendation]:
        return (
            self.db.query(MutationRecommendation)
            .filter(MutationRecommendation.task_id == task_id)
            .order_by(MutationRecommendation.priority_rank)
            .all()
        )
    
    async def generate_mutation_recommendations(self, task_id: UUID) -> List[MutationRecommendation]:
        task = self.get_task(task_id)
        if not task:
            raise TaskNotFoundException(str(task_id))
        
        if not task.active_site_residues:
            return []
        
        energy_analyzer = EnergyDecompositionAnalyzer()
        energy_contributions = energy_analyzer.analyze_energy_contributions(
            task.active_site_residues,
            transition_state_energy=task.reaction_barrier or 20.0,
        )
        
        recommender = MutationRecommender()
        recommendations = recommender.recommend_mutations(
            task.active_site_residues,
            energy_contributions,
            reaction_barrier=task.reaction_barrier or 20.0,
            top_k=10,
        )
        
        existing_recs = self.get_mutation_recommendations(task_id)
        for rec in existing_recs:
            self.db.delete(rec)
        
        for rec_data in recommendations:
            rec = MutationRecommendation(
                task_id=task_id,
                **rec_data,
            )
            self.db.add(rec)
        
        self.db.commit()
        
        return self.get_mutation_recommendations(task_id)
