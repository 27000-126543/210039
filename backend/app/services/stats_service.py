from typing import Dict, List, Optional
from datetime import datetime, timedelta
from sqlalchemy import func, and_
from sqlalchemy.orm import Session
import logging

from app.models import (
    SimulationTask,
    TaskStatus,
    ApprovalStatus,
    AdjustmentLog,
    ResearchGroup,
)

logger = logging.getLogger(__name__)


class StatisticsService:
    def __init__(self, db: Session):
        self.db = db
    
    def get_dashboard_stats(self) -> Dict:
        total_tasks = self.db.query(func.count(SimulationTask.id)).scalar()
        completed_tasks = self.db.query(func.count(SimulationTask.id)).filter(
            SimulationTask.status == TaskStatus.COMPLETED
        ).scalar()
        running_tasks = self.db.query(func.count(SimulationTask.id)).filter(
            SimulationTask.status.in_([
                TaskStatus.CALCULATING,
                TaskStatus.REACTION_SCAN,
                TaskStatus.ACTIVE_SITE_DETECTION,
                TaskStatus.PARAM_VALIDATION,
            ])
        ).scalar()
        error_tasks = self.db.query(func.count(SimulationTask.id)).filter(
            SimulationTask.status == TaskStatus.ERROR
        ).scalar()
        
        avg_barrier = self.db.query(func.avg(SimulationTask.reaction_barrier)).filter(
            SimulationTask.reaction_barrier.isnot(None)
        ).scalar()
        
        avg_computation_time = self.db.query(func.avg(SimulationTask.computation_time)).filter(
            SimulationTask.computation_time.isnot(None)
        ).scalar()
        
        pending_approvals = self.db.query(func.count(SimulationTask.id)).filter(
            SimulationTask.approval_status.in_([
                ApprovalStatus.PENDING_LEVEL1,
                ApprovalStatus.PENDING_LEVEL2,
            ])
        ).scalar()
        
        published = self.db.query(func.count(SimulationTask.id)).filter(
            SimulationTask.approval_status == ApprovalStatus.PUBLISHED
        ).scalar()
        
        completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        return {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "running_tasks": running_tasks,
            "error_tasks": error_tasks,
            "completion_rate": round(completion_rate, 2),
            "avg_reaction_barrier": round(avg_barrier or 0, 2),
            "avg_computation_time": round(avg_computation_time or 0, 2),
            "average_reaction_barrier": round(avg_barrier or 0, 2),
            "average_computation_time": round(avg_computation_time or 0, 2),
            "pending_approvals": pending_approvals,
            "published_results": published,
        }
    
    def get_daily_stats(self, days: int = 30) -> List[Dict]:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        daily_stats = []
        
        for i in range(days):
            current_date = start_date + timedelta(days=i)
            next_date = current_date + timedelta(days=1)
            
            tasks_created = self.db.query(func.count(SimulationTask.id)).filter(
                and_(
                    SimulationTask.created_at >= current_date,
                    SimulationTask.created_at < next_date,
                )
            ).scalar() or 0
            
            tasks_completed = self.db.query(func.count(SimulationTask.id)).filter(
                and_(
                    SimulationTask.status == TaskStatus.COMPLETED,
                    SimulationTask.updated_at >= current_date,
                    SimulationTask.updated_at < next_date,
                )
            ).scalar() or 0
            
            avg_barrier = self.db.query(func.avg(SimulationTask.reaction_barrier)).filter(
                and_(
                    SimulationTask.status == TaskStatus.COMPLETED,
                    SimulationTask.updated_at >= current_date,
                    SimulationTask.updated_at < next_date,
                    SimulationTask.reaction_barrier.isnot(None),
                )
            ).scalar() or 0
            
            daily_stats.append({
                "date": current_date.strftime("%Y-%m-%d"),
                "tasks_created": tasks_created,
                "tasks_completed": tasks_completed,
                "average_barrier": round(avg_barrier, 2),
            })
        
        return daily_stats
    
    def get_group_ranking(self, limit: int = 10) -> List[Dict]:
        groups = self.db.query(ResearchGroup).all()
        rankings = []
        
        for group in groups:
            total_tasks = self.db.query(func.count(SimulationTask.id)).filter(
                SimulationTask.group_id == group.id
            ).scalar() or 0
            
            completed_tasks = self.db.query(func.count(SimulationTask.id)).filter(
                and_(
                    SimulationTask.group_id == group.id,
                    SimulationTask.status == TaskStatus.COMPLETED,
                )
            ).scalar() or 0
            
            avg_barrier = self.db.query(func.avg(SimulationTask.reaction_barrier)).filter(
                and_(
                    SimulationTask.group_id == group.id,
                    SimulationTask.reaction_barrier.isnot(None),
                )
            ).scalar() or 0
            
            completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
            
            rankings.append({
                "group_id": str(group.id),
                "group_name": group.name,
                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "completion_rate": round(completion_rate, 2),
                "average_barrier": round(avg_barrier, 2),
                "status": group.status,
            })
        
        rankings.sort(key=lambda x: -x["completed_tasks"])
        return rankings[:limit]
    
    def get_adjustment_stats(self) -> Dict:
        total_adjustments = self.db.query(func.count(AdjustmentLog.id)).scalar() or 0
        
        basis_upgrades = self.db.query(func.count(AdjustmentLog.id)).filter(
            AdjustmentLog.adjustment_type == "basis_upgrade"
        ).scalar() or 0
        
        qm_expansions = self.db.query(func.count(AdjustmentLog.id)).filter(
            AdjustmentLog.adjustment_type == "qm_expansion"
        ).scalar() or 0
        
        scf_adjustments = self.db.query(func.count(AdjustmentLog.id)).filter(
            AdjustmentLog.adjustment_type == "scf_adjustment"
        ).scalar() or 0
        
        return {
            "total_adjustments": total_adjustments,
            "basis_upgrades": basis_upgrades,
            "qm_expansions": qm_expansions,
            "scf_adjustments": scf_adjustments,
            "adjustment_rate": round(
                total_adjustments / max(1, self.db.query(func.count(SimulationTask.id)).scalar() or 1) * 100,
                2
            ),
        }
    
    def get_reaction_type_distribution(self) -> List[Dict]:
        results = self.db.query(
            SimulationTask.reaction_type,
            func.count(SimulationTask.id),
            func.avg(SimulationTask.reaction_barrier),
        ).filter(
            SimulationTask.reaction_type.isnot(None)
        ).group_by(SimulationTask.reaction_type).all()
        
        return [
            {
                "reaction_type": rt,
                "count": count,
                "average_barrier": round(avg or 0, 2),
            }
            for rt, count, avg in results
        ]
    
    def get_approval_stats(self) -> Dict:
        pending_level1 = self.db.query(func.count(SimulationTask.id)).filter(
            SimulationTask.approval_status == ApprovalStatus.PENDING_LEVEL1
        ).scalar() or 0
        
        pending_level2 = self.db.query(func.count(SimulationTask.id)).filter(
            SimulationTask.approval_status == ApprovalStatus.PENDING_LEVEL2
        ).scalar() or 0
        
        approved_level1 = self.db.query(func.count(SimulationTask.id)).filter(
            SimulationTask.approval_status == ApprovalStatus.APPROVED_LEVEL1
        ).scalar() or 0
        
        approved_level2 = self.db.query(func.count(SimulationTask.id)).filter(
            SimulationTask.approval_status == ApprovalStatus.PUBLISHED
        ).scalar() or 0
        
        rejected = self.db.query(func.count(SimulationTask.id)).filter(
            SimulationTask.approval_status.in_([
                ApprovalStatus.REJECTED_LEVEL1,
                ApprovalStatus.REJECTED_LEVEL2,
            ])
        ).scalar() or 0
        
        return {
            "pending_level1": pending_level1,
            "pending_level2": pending_level2,
            "approved_level1": approved_level1,
            "approved_level2": approved_level2,
            "rejected": rejected,
            "published": approved_level2,
        }
    
    def export_stats_report(self) -> Dict:
        return {
            "generated_at": datetime.now().isoformat(),
            "dashboard": self.get_dashboard_stats(),
            "last_30_days": self.get_daily_stats(30),
            "group_ranking": self.get_group_ranking(),
            "adjustment_stats": self.get_adjustment_stats(),
            "reaction_types": self.get_reaction_type_distribution(),
            "approval_stats": self.get_approval_stats(),
        }
