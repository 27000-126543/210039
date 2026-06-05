from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import numpy as np
import logging

logger = logging.getLogger(__name__)


@dataclass
class EnergyDecompositionResult:
    residue_id: str
    total_contribution: float
    electrostatic: float
    van_der_waals: float
    hydrogen_bond: float
    hydrophobic: float


class EnergyDecompositionAnalyzer:
    AMINO_ACID_PROPERTIES = {
        'ALA': {'hydrophobicity': 1.8, 'charge': 0, 'polarity': 0.0},
        'ARG': {'hydrophobicity': -4.5, 'charge': 1, 'polarity': 1.0},
        'ASN': {'hydrophobicity': -3.5, 'charge': 0, 'polarity': 0.6},
        'ASP': {'hydrophobicity': -3.5, 'charge': -1, 'polarity': 1.0},
        'CYS': {'hydrophobicity': 2.5, 'charge': 0, 'polarity': 0.4},
        'GLN': {'hydrophobicity': -3.5, 'charge': 0, 'polarity': 0.6},
        'GLU': {'hydrophobicity': -3.5, 'charge': -1, 'polarity': 1.0},
        'GLY': {'hydrophobicity': -0.4, 'charge': 0, 'polarity': 0.0},
        'HIS': {'hydrophobicity': -3.2, 'charge': 0.5, 'polarity': 0.8},
        'ILE': {'hydrophobicity': 4.5, 'charge': 0, 'polarity': 0.0},
        'LEU': {'hydrophobicity': 3.8, 'charge': 0, 'polarity': 0.0},
        'LYS': {'hydrophobicity': -3.9, 'charge': 1, 'polarity': 1.0},
        'MET': {'hydrophobicity': 1.9, 'charge': 0, 'polarity': 0.1},
        'PHE': {'hydrophobicity': 2.8, 'charge': 0, 'polarity': 0.0},
        'PRO': {'hydrophobicity': -1.6, 'charge': 0, 'polarity': 0.0},
        'SER': {'hydrophobicity': -0.8, 'charge': 0, 'polarity': 0.4},
        'THR': {'hydrophobicity': -0.7, 'charge': 0, 'polarity': 0.4},
        'TRP': {'hydrophobicity': -0.9, 'charge': 0, 'polarity': 0.2},
        'TYR': {'hydrophobicity': -1.3, 'charge': 0, 'polarity': 0.5},
        'VAL': {'hydrophobicity': 4.2, 'charge': 0, 'polarity': 0.0},
    }
    
    def __init__(self):
        pass
    
    def analyze_energy_contributions(
        self,
        active_site_residues: List[str],
        transition_state_energy: float,
        distance_to_substrate: Dict[str, float] = None
    ) -> List[EnergyDecompositionResult]:
        results = []
        
        for residue_id in active_site_residues:
            parts = residue_id.split('_')
            if len(parts) >= 3:
                res_name = parts[2]
            else:
                continue
            
            props = self.AMINO_ACID_PROPERTIES.get(res_name, {'hydrophobicity': 0, 'charge': 0, 'polarity': 0.5})
            
            distance = distance_to_substrate.get(residue_id, 5.0) if distance_to_substrate else 5.0
            distance_factor = max(0.1, 1.0 - distance / 10.0)
            
            electrostatic = props['charge'] * transition_state_energy * 0.3 * distance_factor
            van_der_waals = -abs(props['hydrophobicity']) * 0.5 * distance_factor
            hydrogen_bond = props['polarity'] * transition_state_energy * 0.2 * distance_factor
            hydrophobic = props['hydrophobicity'] * 0.4 * distance_factor
            
            total = electrostatic + van_der_waals + hydrogen_bond + hydrophobic
            
            results.append(EnergyDecompositionResult(
                residue_id=residue_id,
                total_contribution=total,
                electrostatic=electrostatic,
                van_der_waals=van_der_waals,
                hydrogen_bond=hydrogen_bond,
                hydrophobic=hydrophobic
            ))
        
        results.sort(key=lambda x: x.total_contribution)
        return results


class MutationRecommender:
    AMINO_ACIDS = list('ACDEFGHIKLMNPQRSTVWY')
    
    CONSERVATION_SCORES = {
        'ALA': 0.7, 'CYS': 0.8, 'ASP': 0.6, 'GLU': 0.6, 'PHE': 0.7,
        'GLY': 0.9, 'HIS': 0.5, 'ILE': 0.7, 'LYS': 0.5, 'LEU': 0.7,
        'MET': 0.6, 'ASN': 0.5, 'PRO': 0.8, 'GLN': 0.5, 'ARG': 0.5,
        'SER': 0.7, 'THR': 0.6, 'VAL': 0.7, 'TRP': 0.8, 'TYR': 0.6,
    }
    
    def __init__(self):
        self.energy_analyzer = EnergyDecompositionAnalyzer()
    
    def recommend_mutations(
        self,
        active_site_residues: List[str],
        energy_contributions: List[EnergyDecompositionResult],
        reaction_barrier: float,
        top_k: int = 10
    ) -> List[Dict]:
        recommendations = []
        
        energy_dict = {e.residue_id: e for e in energy_contributions}
        
        for residue_id in active_site_residues:
            parts = residue_id.split('_')
            if len(parts) < 3:
                continue
                
            chain_id = parts[0]
            seq_num = int(parts[1]) if parts[1].isdigit() else 0
            original_aa = parts[2]
            
            energy_contrib = energy_dict.get(residue_id)
            if not energy_contrib:
                continue
            
            if energy_contrib.total_contribution > 0:
                candidate_mutations = self._generate_mutation_candidates(
                    original_aa, energy_contrib
                )
                
                for mutation in candidate_mutations:
                    predicted_impact = self._predict_barrier_reduction(
                        energy_contrib, mutation['suggested_aa']
                    )
                    
                    confidence = self._calculate_confidence(
                        original_aa, mutation['suggested_aa'], energy_contrib
                    )
                    
                    recommendations.append({
                        'residue_position': seq_num,
                        'chain_id': chain_id,
                        'original_aa': original_aa,
                        'suggested_aa': mutation['suggested_aa'],
                        'predicted_barrier_reduction': predicted_impact,
                        'confidence_score': confidence,
                        'energy_contribution': energy_contrib.total_contribution,
                        'distance_to_substrate': mutation.get('distance', 5.0),
                        'conservation_score': self.CONSERVATION_SCORES.get(original_aa, 0.5),
                        'hydrophobicity_change': mutation.get('hydro_change', 0.0),
                        'charge_change': mutation.get('charge_change', 0.0),
                        'rationale': mutation.get('rationale', ''),
                        'supporting_references': self._get_supporting_references(original_aa, mutation['suggested_aa'])
                    })
        
        recommendations.sort(key=lambda x: -x['predicted_barrier_reduction'] * x['confidence_score'])
        
        for i, rec in enumerate(recommendations[:top_k]):
            rec['priority_rank'] = i + 1
        
        return recommendations[:top_k]
    
    def _generate_mutation_candidates(self, original_aa: str, energy_contrib: EnergyDecompositionResult) -> List[Dict]:
        candidates = []
        original_props = EnergyDecompositionAnalyzer.AMINO_ACID_PROPERTIES.get(original_aa, {})
        
        if energy_contrib.electrostatic > 0:
            if original_props.get('charge', 0) >= 0:
                for aa in ['D', 'E']:
                    candidates.append({
                        'suggested_aa': aa,
                        'rationale': '引入负电荷增强静电稳定作用',
                        'charge_change': -1 - original_props.get('charge', 0),
                        'hydro_change': EnergyDecompositionAnalyzer.AMINO_ACID_PROPERTIES.get(aa, {}).get('hydrophobicity', 0) - original_props.get('hydrophobicity', 0)
                    })
        
        if energy_contrib.hydrophobic > 0:
            for aa in ['L', 'I', 'V', 'F', 'W']:
                candidates.append({
                    'suggested_aa': aa,
                    'rationale': '增加疏水相互作用稳定过渡态',
                    'charge_change': EnergyDecompositionAnalyzer.AMINO_ACID_PROPERTIES.get(aa, {}).get('charge', 0) - original_props.get('charge', 0),
                    'hydro_change': EnergyDecompositionAnalyzer.AMINO_ACID_PROPERTIES.get(aa, {}).get('hydrophobicity', 0) - original_props.get('hydrophobicity', 0)
                })
        
        if energy_contrib.hydrogen_bond > 0:
            for aa in ['S', 'T', 'N', 'Q', 'Y', 'H']:
                candidates.append({
                    'suggested_aa': aa,
                    'rationale': '增强氢键供体/受体能力',
                    'charge_change': EnergyDecompositionAnalyzer.AMINO_ACID_PROPERTIES.get(aa, {}).get('charge', 0) - original_props.get('charge', 0),
                    'hydro_change': EnergyDecompositionAnalyzer.AMINO_ACID_PROPERTIES.get(aa, {}).get('hydrophobicity', 0) - original_props.get('hydrophobicity', 0)
                })
        
        seen = set()
        unique_candidates = []
        for c in candidates:
            if c['suggested_aa'] not in seen and c['suggested_aa'] != original_aa:
                seen.add(c['suggested_aa'])
                unique_candidates.append(c)
        
        return unique_candidates
    
    def _predict_barrier_reduction(self, energy_contrib: EnergyDecompositionResult, new_aa: str) -> float:
        new_props = EnergyDecompositionAnalyzer.AMINO_ACID_PROPERTIES.get(new_aa, {})
        
        improvement_factor = 0.0
        
        if energy_contrib.total_contribution > 0:
            if new_props.get('charge', 0) < 0 and energy_contrib.electrostatic > 0:
                improvement_factor += 0.3
            
            if new_props.get('hydrophobicity', 0) > 0 and energy_contrib.hydrophobic > 0:
                improvement_factor += 0.2
            
            if new_props.get('polarity', 0) > 0.5 and energy_contrib.hydrogen_bond > 0:
                improvement_factor += 0.2
        
        max_reduction = min(energy_contrib.total_contribution * 0.8, 5.0)
        return max_reduction * improvement_factor
    
    def _calculate_confidence(self, original_aa: str, suggested_aa: str, energy_contrib: EnergyDecompositionResult) -> float:
        confidence = 0.5
        
        if energy_contrib.total_contribution > 2.0:
            confidence += 0.2
        elif energy_contrib.total_contribution > 1.0:
            confidence += 0.1
        
        original_cons = self.CONSERVATION_SCORES.get(original_aa, 0.5)
        if original_cons < 0.7:
            confidence += 0.1
        
        similar_properties = self._check_property_similarity(original_aa, suggested_aa)
        if similar_properties:
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def _check_property_similarity(self, aa1: str, aa2: str) -> bool:
        props1 = EnergyDecompositionAnalyzer.AMINO_ACID_PROPERTIES.get(aa1, {})
        props2 = EnergyDecompositionAnalyzer.AMINO_ACID_PROPERTIES.get(aa2, {})
        
        charge1 = props1.get('charge', 0)
        charge2 = props2.get('charge', 0)
        
        if abs(charge1 - charge2) > 0.5:
            return False
        
        hydro1 = props1.get('hydrophobicity', 0)
        hydro2 = props2.get('hydrophobicity', 0)
        
        return abs(hydro1 - hydro2) < 4.0
    
    def _get_supporting_references(self, original_aa: str, suggested_aa: str) -> str:
        refs = []
        
        charge_change = (
            EnergyDecompositionAnalyzer.AMINO_ACID_PROPERTIES.get(suggested_aa, {}).get('charge', 0) -
            EnergyDecompositionAnalyzer.AMINO_ACID_PROPERTIES.get(original_aa, {}).get('charge', 0)
        )
        
        if charge_change < 0:
            refs.append("负电荷残基可通过静电相互作用稳定带正电的过渡态")
        
        hydro_change = (
            EnergyDecompositionAnalyzer.AMINO_ACID_PROPERTIES.get(suggested_aa, {}).get('hydrophobicity', 0) -
            EnergyDecompositionAnalyzer.AMINO_ACID_PROPERTIES.get(original_aa, {}).get('hydrophobicity', 0)
        )
        
        if hydro_change > 0:
            refs.append("疏水残基可通过疏水效应稳定过渡态的疏水区域")
        
        if suggested_aa in ['S', 'T', 'Y', 'H']:
            refs.append("极性残基可作为氢键供体/受体参与过渡态稳定")
        
        return "; ".join(refs)


def generate_free_energy_curve(
    reaction_coordinates: List[float],
    energies: List[float],
    confidence: float = 0.95
) -> Dict:
    rc_array = np.array(reaction_coordinates)
    energy_array = np.array(energies)
    
    from scipy.interpolate import make_interp_spline
    from scipy import stats
    
    x_smooth = np.linspace(rc_array.min(), rc_array.max(), 100)
    spl = make_interp_spline(rc_array, energy_array, k=3)
    y_smooth = spl(x_smooth)
    
    ts_idx = np.argmax(y_smooth)
    ts_rc = x_smooth[ts_idx]
    ts_energy = y_smooth[ts_idx]
    
    reactant_energy = y_smooth[0]
    product_energy = y_smooth[-1]
    barrier_height = ts_energy - reactant_energy
    reaction_energy = product_energy - reactant_energy
    
    std_error = np.std(energy_array - spl(rc_array))
    confidence_interval = stats.norm.ppf((1 + confidence) / 2) * std_error
    
    return {
        'reaction_coordinate': x_smooth.tolist(),
        'free_energy': y_smooth.tolist(),
        'confidence_interval': confidence_interval,
        'lower_bound': (y_smooth - confidence_interval).tolist(),
        'upper_bound': (y_smooth + confidence_interval).tolist(),
        'transition_state': {
            'rc_value': float(ts_rc),
            'energy': float(ts_energy)
        },
        'barrier_height': float(barrier_height),
        'reaction_energy': float(reaction_energy),
        'reactant_energy': float(reactant_energy),
        'product_energy': float(product_energy)
    }
