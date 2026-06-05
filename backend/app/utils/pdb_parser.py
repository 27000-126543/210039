from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import numpy as np
import logging
import re

logger = logging.getLogger(__name__)


@dataclass
class Atom:
    serial: int
    name: str
    element: str
    residue_name: str
    chain_id: str
    residue_seq: int
    x: float
    y: float
    z: float
    occupancy: float = 1.0
    temp_factor: float = 0.0


@dataclass
class Residue:
    chain_id: str
    seq: int
    name: str
    atoms: List[Atom]
    
    @property
    def identifier(self) -> str:
        return f"{self.chain_id}_{self.seq}_{self.name}"
    
    @property
    def center(self) -> Tuple[float, float, float]:
        if not self.atoms:
            return (0.0, 0.0, 0.0)
        coords = np.array([(a.x, a.y, a.z) for a in self.atoms])
        return tuple(np.mean(coords, axis=0))


class PDBParser:
    def __init__(self):
        self.atoms: List[Atom] = []
        self.residues: Dict[str, Residue] = {}
        self.header_info: Dict = {}
    
    def parse(self, pdb_content: str) -> 'PDBParser':
        current_residue = None
        
        for line in pdb_content.split('\n'):
            if line.startswith('ATOM') or line.startswith('HETATM'):
                atom = self._parse_atom_line(line)
                if atom:
                    self.atoms.append(atom)
                    residue_key = f"{atom.chain_id}_{atom.residue_seq}_{atom.residue_name}"
                    
                    if residue_key not in self.residues:
                        self.residues[residue_key] = Residue(
                            chain_id=atom.chain_id,
                            seq=atom.residue_seq,
                            name=atom.residue_name,
                            atoms=[]
                        )
                    self.residues[residue_key].atoms.append(atom)
            
            elif line.startswith('HEADER'):
                self._parse_header(line)
        
        return self
    
    def _parse_atom_line(self, line: str) -> Optional[Atom]:
        try:
            return Atom(
                serial=int(line[6:11].strip()),
                name=line[12:16].strip(),
                residue_name=line[17:20].strip(),
                chain_id=line[21:22].strip() or 'A',
                residue_seq=int(line[22:26].strip()),
                x=float(line[30:38].strip()),
                y=float(line[38:46].strip()),
                z=float(line[46:54].strip()),
                occupancy=float(line[54:60].strip()) if line[54:60].strip() else 1.0,
                temp_factor=float(line[60:66].strip()) if line[60:66].strip() else 0.0,
                element=line[76:78].strip() if len(line) >= 78 else self._guess_element(line[12:16].strip())
            )
        except Exception as e:
            logger.warning(f"解析原子行失败: {line[:50]}... 错误: {e}")
            return None
    
    def _guess_element(self, atom_name: str) -> str:
        match = re.match(r'^([A-Za-z]+)', atom_name)
        if match:
            element = match.group(1).upper()
            element_map = {
                'C': 'C', 'CA': 'C', 'CB': 'C', 'CG': 'C', 'CD': 'C', 'CE': 'C', 'CZ': 'C',
                'N': 'N', 'ND': 'N', 'NE': 'N', 'NZ': 'N', 'NH': 'N',
                'O': 'O', 'OG': 'O', 'OD': 'O', 'OE': 'O', 'OH': 'O',
                'S': 'S', 'SG': 'S', 'SD': 'S',
                'P': 'P', 'MG': 'Mg', 'ZN': 'Zn', 'FE': 'Fe', 'CA': 'Ca',
                'NA': 'Na', 'K': 'K', 'CL': 'Cl'
            }
            return element_map.get(atom_name.upper(), element[:1])
        return 'C'
    
    def _parse_header(self, line: str):
        try:
            classification = line[10:50].strip()
            pdb_id = line[62:66].strip()
            self.header_info['classification'] = classification
            self.header_info['pdb_id'] = pdb_id
        except:
            pass
    
    def get_residue_by_id(self, chain_id: str, seq: int) -> Optional[Residue]:
        for residue in self.residues.values():
            if residue.chain_id == chain_id and residue.seq == seq:
                return residue
        return None
    
    def get_ligand_residues(self) -> List[Residue]:
        ligand_names = {'LIG', 'UNK', 'GOL', 'EDO', 'ACT', 'DMS'}
        amino_acids = {
            'ALA', 'ARG', 'ASN', 'ASP', 'CYS', 'GLN', 'GLU', 'GLY', 'HIS', 'ILE',
            'LEU', 'LYS', 'MET', 'PHE', 'PRO', 'SER', 'THR', 'TRP', 'TYR', 'VAL',
            'A', 'T', 'C', 'G', 'U', 'DA', 'DT', 'DC', 'DG', 'DU'
        }
        water_names = {'HOH', 'WAT', 'SOL'}
        
        ligands = []
        for residue in self.residues.values():
            if (residue.name not in amino_acids and 
                residue.name not in water_names and
                len(residue.atoms) > 1):
                ligands.append(residue)
        return ligands
    
    def get_water_residues(self) -> List[Residue]:
        water_names = {'HOH', 'WAT', 'SOL'}
        return [r for r in self.residues.values() if r.name in water_names]
    
    def get_protein_residues(self) -> List[Residue]:
        amino_acids = {
            'ALA', 'ARG', 'ASN', 'ASP', 'CYS', 'GLN', 'GLU', 'GLY', 'HIS', 'ILE',
            'LEU', 'LYS', 'MET', 'PHE', 'PRO', 'SER', 'THR', 'TRP', 'TYR', 'VAL'
        }
        return [r for r in self.residues.values() if r.name in amino_acids]
    
    def calculate_distance(self, atom1: Atom, atom2: Atom) -> float:
        return np.sqrt(
            (atom1.x - atom2.x)**2 +
            (atom1.y - atom2.y)**2 +
            (atom1.z - atom2.z)**2
        )
    
    def get_residues_within_threshold(
        self,
        target_residues: List[Residue],
        threshold: float = 6.0
    ) -> List[Residue]:
        target_atoms = [a for r in target_residues for a in r.atoms]
        nearby_residues = set()
        
        for residue in self.residues.values():
            for atom in residue.atoms:
                for target_atom in target_atoms:
                    dist = self.calculate_distance(atom, target_atom)
                    if dist <= threshold:
                        nearby_residues.add(residue.identifier)
                        break
                else:
                    continue
                break
        
        return [self.residues[rid] for rid in nearby_residues]
    
    def get_sequence(self) -> Dict[str, str]:
        three_to_one = {
            'ALA': 'A', 'ARG': 'R', 'ASN': 'N', 'ASP': 'D', 'CYS': 'C',
            'GLN': 'Q', 'GLU': 'E', 'GLY': 'G', 'HIS': 'H', 'ILE': 'I',
            'LEU': 'L', 'LYS': 'K', 'MET': 'M', 'PHE': 'F', 'PRO': 'P',
            'SER': 'S', 'THR': 'T', 'TRP': 'W', 'TYR': 'Y', 'VAL': 'V'
        }
        
        sequences = {}
        for residue in sorted(self.get_protein_residues(), key=lambda r: (r.chain_id, r.seq)):
            if residue.chain_id not in sequences:
                sequences[residue.chain_id] = []
            sequences[residue.chain_id].append(three_to_one.get(residue.name, 'X'))
        
        return {chain: ''.join(seq) for chain, seq in sequences.items()}


def validate_pdb_file(content: str) -> Tuple[bool, str]:
    if not content or len(content.strip()) == 0:
        return False, "PDB文件为空"
    
    has_atom = False
    for line in content.split('\n')[:100]:
        if line.startswith('ATOM') or line.startswith('HETATM'):
            if len(line) < 54:
                return False, f"原子行格式不正确: {line[:50]}"
            has_atom = True
            break
    
    if not has_atom:
        return False, "未找到ATOM或HETATM记录"
    
    return True, "PDB文件有效"
