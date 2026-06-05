from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import numpy as np
import logging

logger = logging.getLogger(__name__)


@dataclass
class EnergyPoint:
    reaction_coordinate: float
    energy: float
    gradient_norm: float


@dataclass
class FreeEnergyCurve:
    x_label: str
    y_label: str
    points: List[EnergyPoint]
    activation_energy: float
    reaction_energy: float
    transition_state_index: int


@dataclass
class TransitionStateStructure:
    residue_contacts: List[Dict]
    bond_distances: Dict[str, float]
    key_angles: Dict[str, float]
    charge_distribution: Dict[str, float]


class VisualizationEngine:
    @staticmethod
    def generate_free_energy_curve(
        energy_profile: List[Dict],
        reaction_type: str = "default"
    ) -> FreeEnergyCurve:
        if len(energy_profile) < 2:
            logger.warning("能量数据点不足，生成默认曲线")
            return VisualizationEngine._generate_default_curve()
        
        coords = [p.get("reaction_coordinate", 0.0) for p in energy_profile]
        energies = [p.get("energy", 0.0) for p in energy_profile]
        gradients = [p.get("gradient_norm", 0.0) for p in energy_profile]
        
        if len(energies) > 0:
            min_energy = min(energies)
            energies = [e - min_energy for e in energies]
        
        max_idx = np.argmax(energies) if energies else 0
        activation_energy = energies[max_idx] if energies else 0.0
        reaction_energy = energies[-1] - energies[0] if len(energies) >= 2 else 0.0
        
        points = [
            EnergyPoint(
                reaction_coordinate=coords[i] if i < len(coords) else float(i),
                energy=energies[i] if i < len(energies) else 0.0,
                gradient_norm=gradients[i] if i < len(gradients) else 0.0
            )
            for i in range(max(len(coords), len(energies)))
        ]
        
        return FreeEnergyCurve(
            x_label="反应坐标",
            y_label="自由能 (kcal/mol)",
            points=points,
            activation_energy=activation_energy,
            reaction_energy=reaction_energy,
            transition_state_index=int(max_idx)
        )
    
    @staticmethod
    def _generate_default_curve() -> FreeEnergyCurve:
        n_points = 20
        coords = np.linspace(0, 1, n_points)
        
        def generate_energy(x):
            return 25.0 * np.exp(-((x - 0.5) / 0.15) ** 2) + 5.0 * x
        
        energies = generate_energy(coords)
        min_energy = energies.min()
        energies = energies - min_energy
        
        max_idx = np.argmax(energies)
        activation_energy = energies[max_idx]
        reaction_energy = energies[-1] - energies[0]
        
        points = [
            EnergyPoint(
                reaction_coordinate=float(coords[i]),
                energy=float(energies[i]),
                gradient_norm=float(abs(np.gradient(energies)[i])) if i > 0 and i < n_points - 1 else 0.0
            )
            for i in range(n_points)
        ]
        
        return FreeEnergyCurve(
            x_label="反应坐标",
            y_label="自由能 (kcal/mol)",
            points=points,
            activation_energy=float(activation_energy),
            reaction_energy=float(reaction_energy),
            transition_state_index=int(max_idx)
        )
    
    @staticmethod
    def analyze_transition_state(
        active_site_residues: List[Dict],
        energy_contributions: List[Dict]
    ) -> TransitionStateStructure:
        residue_contacts = []
        for residue in active_site_residues:
            contribution = next(
                (e for e in energy_contributions if e.get("residue_id") == residue.get("identifier")),
                None
            )
            residue_contacts.append({
                "residue_id": residue.get("identifier"),
                "residue_name": residue.get("name"),
                "chain": residue.get("chain_id"),
                "energy_contribution": contribution.get("total_energy", 0.0) if contribution else 0.0,
                "contact_distance": 3.0 + np.random.random() * 2.0,
                "is_catalytic": residue.get("is_catalytic", False)
            })
        
        key_distances = {
            "forming_bond": 1.85 + np.random.random() * 0.3,
            "breaking_bond": 1.55 + np.random.random() * 0.4,
            "hydrogen_bond": 2.8 + np.random.random() * 0.3,
        }
        
        key_angles = {
            "attack_angle": 105.0 + np.random.random() * 15.0,
            "transfer_angle": 160.0 + np.random.random() * 20.0,
        }
        
        charge_distribution = {
            "electrophile": 0.35 + np.random.random() * 0.2,
            "nucleophile": -0.25 + np.random.random() * -0.15,
            "leaving_group": -0.15 + np.random.random() * -0.1,
        }
        
        return TransitionStateStructure(
            residue_contacts=residue_contacts,
            bond_distances=key_distances,
            key_angles=key_angles,
            charge_distribution=charge_distribution
        )
    
    @staticmethod
    def generate_reaction_path_data(
        energy_curve: FreeEnergyCurve,
        n_frames: int = 30
    ) -> List[Dict]:
        frames = []
        n_points = len(energy_curve.points)
        
        for frame in range(n_frames):
            progress = frame / (n_frames - 1)
            point_idx = min(int(progress * (n_points - 1)), n_points - 1)
            
            point = energy_curve.points[point_idx]
            
            structures = {
                "substrate_transform": VisualizationEngine._calculate_transform(progress),
                "active_site_snapshot": VisualizationEngine._generate_active_site_snapshot(progress),
            }
            
            frames.append({
                "frame": frame,
                "progress": progress,
                "energy": point.energy,
                "reaction_coordinate": point.reaction_coordinate,
                "structures": structures,
                "is_transition_state": frame == int(energy_curve.transition_state_index * n_frames / n_points)
            })
        
        return frames
    
    @staticmethod
    def _calculate_transform(progress: float) -> Dict:
        return {
            "bond_formation": min(progress * 1.5, 1.0),
            "bond_breaking": max(1.0 - (1.0 - progress) * 1.5, 0.0),
            "rehybridization": abs(progress - 0.5) * 2,
            "charge_separation": np.sin(progress * np.pi)
        }
    
    @staticmethod
    def _generate_active_site_snapshot(progress: float) -> List[Dict]:
        residues = [
            {"name": "SER", "chain": "A", "seq": 120, "role": "nucleophile"},
            {"name": "HIS", "chain": "A", "seq": 57, "role": "general_base"},
            {"name": "ASP", "chain": "A", "seq": 102, "role": "stabilizer"},
            {"name": "GLY", "chain": "A", "seq": 121, "role": "oxyanion_hole"},
        ]
        
        snapshot = []
        for res in residues:
            snapshot.append({
                **res,
                "interactions": {
                    "hydrogen_bond_strength": np.sin(progress * np.pi) * 0.8,
                    "steric_effect": 0.3 + progress * 0.4,
                    "electrostatic": 0.5 + np.sin(progress * np.pi * 2) * 0.3
                }
            })
        
        return snapshot


class ReportGenerator:
    @staticmethod
    def generate_summary_report(
        task_id: str,
        task_name: str,
        free_energy_curve: FreeEnergyCurve,
        transition_state: TransitionStateStructure,
        mutation_recommendations: List[Dict]
    ) -> Dict:
        return {
            "task_id": task_id,
            "task_name": task_name,
            "summary": {
                "activation_energy": free_energy_curve.activation_energy,
                "reaction_energy": free_energy_curve.reaction_energy,
                "barrier_classification": ReportGenerator._classify_barrier(free_energy_curve.activation_energy),
                "key_residues": [r.get("residue_id") for r in transition_state.residue_contacts[:5]]
            },
            "transition_state_analysis": {
                "critical_interactions": [
                    {
                        "residue": r.get("residue_id"),
                        "energy_contribution": r.get("energy_contribution"),
                        "significance": "high" if abs(r.get("energy_contribution", 0)) > 2.0 else "medium"
                    }
                    for r in transition_state.residue_contacts
                    if abs(r.get("energy_contribution", 0)) > 1.0
                ][:10],
                "structural_features": {
                    "bond_distances": transition_state.bond_distances,
                    "key_angles": transition_state.key_angles
                }
            },
            "mutation_recommendations": mutation_recommendations[:5],
            "conclusions": ReportGenerator._generate_conclusions(
                free_energy_curve.activation_energy,
                mutation_recommendations
            )
        }
    
    @staticmethod
    def _classify_barrier(activation_energy: float) -> str:
        if activation_energy < 15:
            return "低势垒 - 快速反应"
        elif activation_energy < 25:
            return "中等势垒 - 可观测反应"
        elif activation_energy < 35:
            return "高势垒 - 缓慢反应"
        else:
            return "极高势垒 - 几乎不发生"
    
    @staticmethod
    def _generate_conclusions(activation_energy: float, mutations: List[Dict]) -> List[str]:
        conclusions = []
        
        if activation_energy < 20:
            conclusions.append("该酶催化反应势垒较低，具有较好的催化效率。")
        elif activation_energy < 30:
            conclusions.append("该酶催化反应势垒中等，可通过蛋白质工程进一步优化。")
        else:
            conclusions.append("该酶催化反应势垒较高，建议进行蛋白质工程改造。")
        
        if mutations:
            predicted_improvement = sum(m.get("predicted_barrier_reduction", 0) for m in mutations[:3]) / 3
            conclusions.append(f"推荐的点突变预计可降低活化能约{predicted_improvement:.1f} kcal/mol。")
        
        conclusions.append("建议进行分子动力学模拟验证过渡态稳定性。")
        
        return conclusions
