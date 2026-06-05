from typing import List, Dict, Tuple, Optional
import logging
import numpy as np

from app.utils.pdb_parser import PDBParser, Residue, Atom

logger = logging.getLogger(__name__)


class ActiveSiteDetector:
    CATALYTIC_RESIDUES = {
        'SER': {'SG'},
        'HIS': {'ND1', 'NE2'},
        'ASP': {'OD1', 'OD2'},
        'GLU': {'OE1', 'OE2'},
        'CYS': {'SG'},
        'LYS': {'NZ'},
        'TYR': {'OH'},
        'ARG': {'NH1', 'NH2'},
        'ASN': {'OD1'},
        'GLN': {'OE1'}
    }
    
    METAL_RESIDUES = {
        'ZN', 'MG', 'FE', 'CA', 'MN', 'CU', 'CO', 'NI'
    }
    
    def __init__(self, pdb_parser: PDBParser):
        self.parser = pdb_parser
        self.threshold = 6.0
    
    def detect_active_site(
        self,
        threshold: float = 6.0,
        ligand_name: Optional[str] = None
    ) -> Dict:
        self.threshold = threshold
        
        ligands = self._identify_ligands(ligand_name)
        if not ligands:
            logger.warning("未识别到配体，使用催化残基预测活性位点")
            residues = self._predict_by_catalytic_residues()
        else:
            residues = self._find_nearby_residues(ligands, threshold)
        
        catalytic_residues = self._identify_catalytic_residues(residues)
        metal_ions = self._identify_metal_ions(residues)
        key_waters = self._identify_key_waters(ligands, threshold=4.0)
        
        return {
            "ligands": [r.identifier for r in ligands],
            "active_site_residues": sorted([r.identifier for r in residues]),
            "catalytic_residues": sorted([r.identifier for r in catalytic_residues]),
            "metal_ions": [r.identifier for r in metal_ions],
            "key_waters": [r.identifier for r in key_waters],
            "residue_count": len(residues),
            "threshold_used": threshold
        }
    
    def _identify_ligands(self, ligand_name: Optional[str] = None) -> List[Residue]:
        all_ligands = self.parser.get_ligand_residues()
        
        if ligand_name:
            filtered = [r for r in all_ligands if r.name.upper() == ligand_name.upper()]
            if filtered:
                return filtered
        
        if all_ligands:
            return all_ligands
        
        return []
    
    def _find_nearby_residues(
        self,
        target_residues: List[Residue],
        threshold: float
    ) -> List[Residue]:
        nearby = self.parser.get_residues_within_threshold(target_residues, threshold)
        
        protein_residues = [r for r in nearby if self._is_protein_residue(r)]
        return protein_residues
    
    def _is_protein_residue(self, residue: Residue) -> bool:
        amino_acids = {
            'ALA', 'ARG', 'ASN', 'ASP', 'CYS', 'GLN', 'GLU', 'GLY', 'HIS', 'ILE',
            'LEU', 'LYS', 'MET', 'PHE', 'PRO', 'SER', 'THR', 'TRP', 'TYR', 'VAL'
        }
        return residue.name in amino_acids
    
    def _identify_catalytic_residues(self, residues: List[Residue]) -> List[Residue]:
        catalytic = []
        for residue in residues:
            if residue.name in self.CATALYTIC_RESIDUES:
                sidechain_atoms = self.CATALYTIC_RESIDUES[residue.name]
                if any(atom.name in sidechain_atoms for atom in residue.atoms):
                    catalytic.append(residue)
        return catalytic
    
    def _identify_metal_ions(self, residues: List[Residue]) -> List[Residue]:
        metals = []
        all_residues = list(self.parser.residues.values())
        
        for residue in all_residues:
            if residue.name.upper() in self.METAL_RESIDUES:
                for protein_res in residues:
                    dist = self._min_residue_distance(residue, protein_res)
                    if dist <= self.threshold:
                        metals.append(residue)
                        break
        return metals
    
    def _identify_key_waters(
        self,
        ligands: List[Residue],
        threshold: float = 4.0
    ) -> List[Residue]:
        waters = self.parser.get_water_residues()
        key_waters = []
        
        for water in waters:
            for ligand in ligands:
                dist = self._min_residue_distance(water, ligand)
                if dist <= threshold:
                    key_waters.append(water)
                    break
        
        return key_waters[:10]
    
    def _min_residue_distance(self, res1: Residue, res2: Residue) -> float:
        min_dist = float('inf')
        for a1 in res1.atoms:
            for a2 in res2.atoms:
                dist = self.parser.calculate_distance(a1, a2)
                if dist < min_dist:
                    min_dist = dist
        return min_dist
    
    def _predict_by_catalytic_residues(self) -> List[Residue]:
        protein_residues = self.parser.get_protein_residues()
        catalytic_residues = self._identify_catalytic_residues(protein_residues)
        
        if catalytic_residues:
            return self._find_nearby_residues(catalytic_residues, self.threshold)
        
        return protein_residues[:20]


class QMRegionPartitioner:
    BASIS_SET_LEVELS = [
        "STO-3G",
        "3-21G",
        "6-31G",
        "6-31G(d)",
        "def2-SVP",
        "def2-TZVP"
    ]
    
    def __init__(self, pdb_parser: PDBParser):
        self.parser = pdb_parser
    
    def partition_qmmm(
        self,
        active_site_info: Dict,
        qm_method: str = "B3LYP",
        basis_set: str = "6-31G(d)"
    ) -> Dict:
        qm_residues = self._collect_qm_residues(active_site_info)
        qm_atoms = self._collect_qm_atoms(qm_residues)
        link_atoms = self._identify_link_atoms(qm_residues)
        
        qm_region = {
            "residues": qm_residues,
            "atom_count": len(qm_atoms),
            "atoms": [a.serial for a in qm_atoms],
            "method": qm_method,
            "basis_set": basis_set,
            "basis_set_level": self.BASIS_SET_LEVELS.index(basis_set) if basis_set in self.BASIS_SET_LEVELS else 3,
            "link_atoms": link_atoms
        }
        
        total_atoms = len(self.parser.atoms)
        mm_region = {
            "atom_count": total_atoms - len(qm_atoms),
            "force_field": "ff14SB",
            "solvent_model": "TIP3P"
        }
        
        return {
            "qm_region": qm_region,
            "mm_region": mm_region,
            "active_site_residues": active_site_info["active_site_residues"],
            "ligand_residues": active_site_info["ligands"],
            "link_atoms": link_atoms
        }
    
    def _collect_qm_residues(self, active_site_info: Dict) -> List[str]:
        qm_set = set()
        
        qm_set.update(active_site_info.get("ligands", []))
        qm_set.update(active_site_info.get("catalytic_residues", []))
        qm_set.update(active_site_info.get("metal_ions", []))
        qm_set.update(active_site_info.get("key_waters", []))
        
        return sorted(list(qm_set))
    
    def _collect_qm_atoms(self, qm_residues: List[str]) -> List[Atom]:
        atoms = []
        for residue_id in qm_residues:
            if residue_id in self.parser.residues:
                atoms.extend(self.parser.residues[residue_id].atoms)
        return atoms
    
    def _identify_link_atoms(self, qm_residues: List[str]) -> List[Dict]:
        link_atoms = []
        qm_set = set(qm_residues)
        
        for residue_id in qm_residues:
            if residue_id not in self.parser.residues:
                continue
            residue = self.parser.residues[residue_id]
            
            for atom in residue.atoms:
                if self._is_backbone_atom(atom):
                    neighbor_res = self._get_bonded_residue(residue, atom)
                    if neighbor_res and neighbor_res not in qm_set:
                        link_atoms.append({
                            "residue": residue_id,
                            "atom": atom.name,
                            "atom_serial": atom.serial,
                            "type": "C-C" if atom.name.startswith('C') else "N-C",
                            "link_to": neighbor_res
                        })
        
        return link_atoms
    
    def _is_backbone_atom(self, atom: Atom) -> bool:
        return atom.name in {'N', 'CA', 'C', 'O'}
    
    def _get_bonded_residue(self, residue: Residue, atom: Atom) -> Optional[str]:
        if atom.name == 'C':
            next_seq = residue.seq + 1
            for r in self.parser.residues.values():
                if r.chain_id == residue.chain_id and r.seq == next_seq:
                    return r.identifier
        elif atom.name == 'N':
            prev_seq = residue.seq - 1
            for r in self.parser.residues.values():
                if r.chain_id == residue.chain_id and r.seq == prev_seq:
                    return r.identifier
        return None
    
    def expand_qm_region(
        self,
        current_qm_region: Dict,
        expansion_delta: float = 2.0
    ) -> Dict:
        current_residues = current_qm_region.get("residues", [])
        current_threshold = 6.0
        
        if len(current_residues) < 50:
            current_threshold += expansion_delta
        
        residues_obj = [
            self.parser.residues[rid]
            for rid in current_residues
            if rid in self.parser.residues
        ]
        
        nearby = self.parser.get_residues_within_threshold(
            residues_obj,
            current_threshold
        )
        
        new_residues = set(current_residues)
        new_residues.update([r.identifier for r in nearby])
        
        new_atoms = self._collect_qm_atoms(list(new_residues))
        link_atoms = self._identify_link_atoms(list(new_residues))
        
        return {
            "residues": sorted(list(new_residues)),
            "atom_count": len(new_atoms),
            "atoms": [a.serial for a in new_atoms],
            "method": current_qm_region.get("method", "B3LYP"),
            "basis_set": current_qm_region.get("basis_set", "6-31G(d)"),
            "basis_set_level": current_qm_region.get("basis_set_level", 3),
            "link_atoms": link_atoms,
            "expanded": True,
            "new_threshold": current_threshold
        }
