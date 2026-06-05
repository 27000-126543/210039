from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import logging
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class ComputationMetrics:
    energy_gradient: float = 0.0
    boundary_error: float = 0.0
    scf_converged: bool = True
    scf_iterations: int = 0
    reaction_barrier: float = 0.0
    current_energy: float = 0.0
    step: str = ""


class AdaptiveComputationEngine:
    BASIS_SET_LEVELS = [
        "STO-3G",
        "3-21G",
        "6-31G",
        "6-31G(d)",
        "def2-SVP",
        "def2-TZVP"
    ]
    
    THRESHOLDS = {
        "energy_gradient": 0.0003,
        "boundary_error": 0.5,
        "scf_iterations": 50,
        "reaction_barrier": 30.0
    }
    
    def __init__(self):
        self.adjustment_history: List[Dict] = []
    
    def check_and_adjust(
        self,
        task_id: str,
        metrics: ComputationMetrics,
        current_config: Dict
    ) -> Tuple[List[Dict], Dict]:
        adjustments = []
        new_config = current_config.copy()
        
        if metrics.boundary_error > self.THRESHOLDS["boundary_error"]:
            adjustment = self._adjust_boundary_error(task_id, metrics, new_config)
            if adjustment:
                adjustments.append(adjustment)
                self._record_adjustment(task_id, adjustment, metrics)
        
        if metrics.reaction_barrier > self.THRESHOLDS["reaction_barrier"]:
            adjustment = self._adjust_reaction_barrier(task_id, metrics, new_config)
            if adjustment:
                adjustments.append(adjustment)
                self._record_adjustment(task_id, adjustment, metrics)
        
        if not metrics.scf_converged:
            adjustment = self._adjust_scf_convergence(task_id, metrics, new_config)
            if adjustment:
                adjustments.append(adjustment)
                self._record_adjustment(task_id, adjustment, metrics)
        
        if metrics.energy_gradient > self.THRESHOLDS["energy_gradient"]:
            adjustment = self._adjust_gradient_convergence(task_id, metrics, new_config)
            if adjustment:
                adjustments.append(adjustment)
                self._record_adjustment(task_id, adjustment, metrics)
        
        return adjustments, new_config
    
    def _adjust_boundary_error(
        self,
        task_id: str,
        metrics: ComputationMetrics,
        current_config: Dict
    ) -> Optional[Dict]:
        qm_region = current_config.get("qm_region", {})
        current_basis_level = qm_region.get("basis_set_level", 3)
        
        if len(qm_region.get("residues", [])) < 50:
            return {
                "type": "qm_expansion",
                "field": "qm_region",
                "old_value": f"{len(qm_region.get('residues', []))} residues",
                "new_value": "expanded",
                "reason": f"边界误差 {metrics.boundary_error:.4f} 超过阈值 {self.THRESHOLDS['boundary_error']}",
                "expansion_delta": 2.0
            }
        elif current_basis_level < len(self.BASIS_SET_LEVELS) - 1:
            new_basis = self.BASIS_SET_LEVELS[current_basis_level + 1]
            return {
                "type": "basis_upgrade",
                "field": "basis_set",
                "old_value": qm_region.get("basis_set", "6-31G(d)"),
                "new_value": new_basis,
                "reason": f"边界误差 {metrics.boundary_error:.4f} 超过阈值",
                "new_basis_level": current_basis_level + 1
            }
        
        return None
    
    def _adjust_reaction_barrier(
        self,
        task_id: str,
        metrics: ComputationMetrics,
        current_config: Dict
    ) -> Optional[Dict]:
        qm_region = current_config.get("qm_region", {})
        current_basis_level = qm_region.get("basis_set_level", 3)
        
        if current_basis_level < len(self.BASIS_SET_LEVELS) - 1:
            new_basis = self.BASIS_SET_LEVELS[current_basis_level + 1]
            return {
                "type": "basis_upgrade",
                "field": "basis_set",
                "old_value": qm_region.get("basis_set", "6-31G(d)"),
                "new_value": new_basis,
                "reason": f"反应势垒 {metrics.reaction_barrier:.2f} kcal/mol 超过阈值 {self.THRESHOLDS['reaction_barrier']}",
                "new_basis_level": current_basis_level + 1
            }
        
        return None
    
    def _adjust_scf_convergence(
        self,
        task_id: str,
        metrics: ComputationMetrics,
        current_config: Dict
    ) -> Optional[Dict]:
        qm_region = current_config.get("qm_region", {})
        
        return {
            "type": "scf_adjustment",
            "field": "scf_options",
            "old_value": "default",
            "new_value": "tight convergence + damping",
            "reason": "SCF未收敛，调整收敛参数",
            "scf_options": {
                "max_cycles": 100,
                "damping": True,
                "level_shifting": 0.5
            }
        }
    
    def _adjust_gradient_convergence(
        self,
        task_id: str,
        metrics: ComputationMetrics,
        current_config: Dict
    ) -> Optional[Dict]:
        qm_region = current_config.get("qm_region", {})
        current_basis_level = qm_region.get("basis_set_level", 3)
        
        if current_basis_level < len(self.BASIS_SET_LEVELS) - 1:
            new_basis = self.BASIS_SET_LEVELS[current_basis_level + 1]
            return {
                "type": "basis_upgrade",
                "field": "basis_set",
                "old_value": qm_region.get("basis_set", "6-31G(d)"),
                "new_value": new_basis,
                "reason": f"能量梯度 {metrics.energy_gradient:.6f} 超过收敛阈值",
                "new_basis_level": current_basis_level + 1
            }
        
        return None
    
    def _record_adjustment(self, task_id: str, adjustment: Dict, metrics: ComputationMetrics):
        record = {
            "task_id": task_id,
            "adjustment_type": adjustment["type"],
            "old_value": adjustment["old_value"],
            "new_value": adjustment["new_value"],
            "reason": adjustment["reason"],
            "metrics_before": {
                "energy_gradient": metrics.energy_gradient,
                "boundary_error": metrics.boundary_error,
                "scf_converged": metrics.scf_converged,
                "reaction_barrier": metrics.reaction_barrier
            },
            "timestamp": None
        }
        self.adjustment_history.append(record)
    
    def apply_adjustment(self, adjustment: Dict, current_config: Dict) -> Dict:
        new_config = current_config.copy()
        qm_region = new_config.get("qm_region", {}).copy()
        
        if adjustment["type"] == "basis_upgrade":
            qm_region["basis_set"] = adjustment["new_value"]
            qm_region["basis_set_level"] = adjustment.get("new_basis_level", 3)
        elif adjustment["type"] == "qm_expansion":
            pass
        elif adjustment["type"] == "scf_adjustment":
            new_config["scf_options"] = adjustment.get("scf_options", {})
        
        new_config["qm_region"] = qm_region
        return new_config


class GroupMonitor:
    CONSECUTIVE_ERROR_THRESHOLD = 3
    
    def __init__(self):
        self.group_error_counts: Dict[str, int] = {}
    
    def record_boundary_error(self, group_id: str, has_error: bool) -> Tuple[bool, int]:
        if group_id not in self.group_error_counts:
            self.group_error_counts[group_id] = 0
        
        if has_error:
            self.group_error_counts[group_id] += 1
        else:
            self.group_error_counts[group_id] = 0
        
        error_count = self.group_error_counts[group_id]
        should_suspend = error_count >= self.CONSECUTIVE_ERROR_THRESHOLD
        
        return should_suspend, error_count
    
    def reset_group_errors(self, group_id: str):
        self.group_error_counts[group_id] = 0
    
    def get_group_status(self, group_id: str) -> Dict:
        error_count = self.group_error_counts.get(group_id, 0)
        return {
            "group_id": group_id,
            "consecutive_errors": error_count,
            "threshold": self.CONSECUTIVE_ERROR_THRESHOLD,
            "status": "suspended" if error_count >= self.CONSECUTIVE_ERROR_THRESHOLD else "active"
        }


def generate_reaction_coordinate(num_points: int = 20) -> List[float]:
    return np.linspace(0, 1, num_points).tolist()


def simulate_energy_profile(
    reaction_coordinate: List[float],
    barrier_height: float = 25.0,
    reaction_energy: float = -5.0,
    noise_level: float = 0.5
) -> List[Dict]:
    results = []
    
    for rc in reaction_coordinate:
        ts_position = 0.5
        barrier_shape = 4 * barrier_height * rc * (1 - rc)
        reaction_slope = reaction_energy * rc
        
        gaussian_noise = np.random.normal(0, noise_level)
        total_energy = barrier_shape + reaction_slope + gaussian_noise
        
        is_ts = abs(rc - ts_position) < 0.05
        is_intermediate = abs(rc - 0.3) < 0.03 or abs(rc - 0.7) < 0.03
        
        results.append({
            "reaction_coordinate_value": rc,
            "energy": total_energy,
            "gradient": abs(4 * barrier_height * (1 - 2 * rc)) + reaction_energy,
            "is_transition_state": is_ts,
            "is_intermediate": is_intermediate
        })
    
    return results
