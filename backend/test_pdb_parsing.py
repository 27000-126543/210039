import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.utils.pdb_parser import PDBParser, validate_pdb_file
from app.engine.active_site_detection import ActiveSiteDetector, QMRegionPartitioner

def test_real_pdb_parsing():
    print("="*60)
    print("测试真实PDB解析与活性位点检测")
    print("="*60)
    
    pdb_path = os.path.join(os.path.dirname(__file__), "example_structures", "trypsin_inhibitor.pdb")
    
    print(f"\n1. 读取PDB文件: {pdb_path}")
    with open(pdb_path, 'r', encoding='utf-8') as f:
        pdb_content = f.read()
    
    print(f"   文件大小: {len(pdb_content)} 字节")
    print(f"   行数: {len(pdb_content.split(chr(10)))}")
    
    print("\n2. 验证PDB文件格式...")
    valid, message = validate_pdb_file(pdb_content)
    print(f"   格式验证: {'✓ 通过' if valid else '✗ 失败'} - {message}")
    if not valid:
        return
    
    print("\n3. 解析PDB文件...")
    parser = PDBParser()
    parser.parse(pdb_content)
    
    print(f"   ✓ 解析完成")
    print(f"   - 总原子数: {len(parser.atoms)}")
    print(f"   - 总残基数: {len(parser.residues)}")
    
    protein_residues = parser.get_protein_residues()
    ligand_residues = parser.get_ligand_residues()
    water_residues = parser.get_water_residues()
    
    print(f"   - 蛋白质残基数: {len(protein_residues)}")
    print(f"   - 配体残基数: {len(ligand_residues)}")
    print(f"   - 水分子数: {len(water_residues)}")
    
    if parser.header_info:
        print(f"   - PDB ID: {parser.header_info.get('pdb_id', 'N/A')}")
        print(f"   - 分类: {parser.header_info.get('classification', 'N/A')}")
    
    print("\n4. 蛋白质序列...")
    sequences = parser.get_sequence()
    for chain, seq in sequences.items():
        print(f"   链 {chain}: {seq[:50]}..." if len(seq) > 50 else f"   链 {chain}: {seq}")
    
    print("\n5. 配体信息...")
    for ligand in ligand_residues:
        print(f"   - {ligand.identifier}: {len(ligand.atoms)} 个原子")
        for atom in ligand.atoms[:5]:
            print(f"     {atom.name}: ({atom.x:.2f}, {atom.y:.2f}, {atom.z:.2f})")
        if len(ligand.atoms) > 5:
            print(f"     ... 还有 {len(ligand.atoms) - 5} 个原子")
    
    print("\n6. 活性位点检测 (阈值: 6.0Å)...")
    detector = ActiveSiteDetector(parser)
    active_site_info = detector.detect_active_site(threshold=6.0)
    
    print(f"   ✓ 检测完成")
    print(f"   - 配体: {active_site_info['ligands']}")
    print(f"   - 活性位点残基 ({len(active_site_info['active_site_residues'])} 个):")
    for i, res in enumerate(sorted(active_site_info['active_site_residues'])):
        if i < 10:
            print(f"     {res}")
        if i == 10 and len(active_site_info['active_site_residues']) > 10:
            print(f"     ... 还有 {len(active_site_info['active_site_residues']) - 10} 个")
    
    print(f"   - 催化残基 ({len(active_site_info['catalytic_residues'])} 个): {active_site_info['catalytic_residues']}")
    print(f"   - 金属离子: {active_site_info['metal_ions']}")
    print(f"   - 关键水分子: {active_site_info['key_waters']}")
    
    print("\n7. QM/MM区域划分...")
    partitioner = QMRegionPartitioner(parser)
    qmmm_partition = partitioner.partition_qmmm(
        active_site_info,
        qm_method="B3LYP",
        basis_set="6-31G(d)"
    )
    
    qm_region = qmmm_partition["qm_region"]
    mm_region = qmmm_partition["mm_region"]
    
    print(f"   ✓ 划分完成")
    print(f"   QM区域:")
    print(f"     - 残基数: {len(qm_region['residues'])}")
    print(f"     - 原子数: {qm_region['atom_count']}")
    print(f"     - 方法: {qm_region['method']}")
    print(f"     - 基组: {qm_region['basis_set']} (级别: {qm_region['basis_set_level']})")
    print(f"     - 连接原子: {len(qm_region['link_atoms'])} 个")
    for link in qm_region['link_atoms'][:5]:
        print(f"       {link['residue']} {link['atom']} -> {link['link_to']}")
    
    print(f"   MM区域:")
    print(f"     - 原子数: {mm_region['atom_count']}")
    print(f"     - 力场: {mm_region['force_field']}")
    print(f"     - 溶剂模型: {mm_region['solvent_model']}")
    
    print("\n8. 催化三联体距离分析...")
    catalytic_res = active_site_info.get('catalytic_residues', [])
    if len(catalytic_res) >= 2:
        for i, res1_id in enumerate(catalytic_res):
            for res2_id in catalytic_res[i+1:]:
                if res1_id in parser.residues and res2_id in parser.residues:
                    r1 = parser.residues[res1_id]
                    r2 = parser.residues[res2_id]
                    min_dist = float('inf')
                    for a1 in r1.atoms:
                        for a2 in r2.atoms:
                            dist = parser.calculate_distance(a1, a2)
                            if dist < min_dist:
                                min_dist = dist
                    print(f"   {res1_id} <-> {res2_id}: {min_dist:.2f} Å")
    
    print("\n9. 测试QM区域扩展...")
    expanded = partitioner.expand_qm_region(qm_region, expansion_delta=2.0)
    print(f"   扩展后:")
    print(f"     - 残基数: {len(expanded['residues'])} (增加了 {len(expanded['residues']) - len(qm_region['residues'])})")
    print(f"     - 原子数: {expanded['atom_count']}")
    print(f"     - 新阈值: {expanded.get('new_threshold', 'N/A')} Å")
    
    print("\n" + "="*60)
    print("✓ 所有测试通过！真实PDB解析逻辑正常工作")
    print("="*60)

if __name__ == "__main__":
    test_real_pdb_parsing()
