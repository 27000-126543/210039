import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.db.session import get_db
from app.models import User, SimulationTask, EnergyProfile, ComputationLog, TaskStatus
from datetime import datetime
from sqlalchemy import or_

db = next(get_db())

try:
    user = db.query(User).filter(User.username == 'demo').first()
    print(f"User: {user.username}, role: {user.role}, group_id: {user.group_id}")
    
    query = db.query(SimulationTask).filter(SimulationTask.status == TaskStatus.COMPLETED)
    
    if user.role != "admin":
        filters = [SimulationTask.user_id == user.id]
        if user.group_id is not None:
            filters.append(SimulationTask.group_id == user.group_id)
        query = query.filter(or_(*filters))
    
    tasks = query.all()
    print(f"Found {len(tasks)} tasks for export")
    
    export_data = []
    for task in tasks:
        print(f"\nProcessing task: {task.name}")
        
        energy_profile = db.query(EnergyProfile).filter(EnergyProfile.task_id == task.id).order_by(EnergyProfile.step).all()
        print(f"  Energy profiles: {len(energy_profile)}")
        
        computation_logs = db.query(ComputationLog).filter(ComputationLog.task_id == task.id).order_by(ComputationLog.created_at).all()
        print(f"  Computation logs: {len(computation_logs)}")
        
        task_data = {
            "task_id": str(task.id),
            "task_name": task.name,
            "enzyme_name": task.enzyme_name,
            "enzyme_ec": task.enzyme_ec,
            "reaction_type": task.reaction_type,
            "qm_method": task.qm_method,
            "basis_set": task.basis_set,
            "reaction_barrier": task.reaction_barrier,
            "reaction_energy": task.reaction_energy,
            "computation_time": task.computation_time,
            "active_site_residues": task.active_site_residues,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            "energy_profile": [],
            "computation_logs": [],
        }
        
        for ep in energy_profile:
            ep_data = {
                "step": ep.step,
                "reaction_coordinate": ep.reaction_coordinate_value,
                "energy": ep.energy,
                "gradient_norm": ep.gradient,
                "boundary_error": 0.0,
                "scf_converged": True,
            }
            task_data["energy_profile"].append(ep_data)
        
        for cl in computation_logs:
            cl_data = {
                "step": cl.step,
                "energy_gradient": cl.energy_gradient or 0.0,
                "boundary_error": cl.boundary_error or 0.0,
                "scf_converged": cl.scf_converged,
                "scf_iterations": cl.scf_iterations,
                "current_energy": cl.current_energy,
                "created_at": cl.created_at.isoformat() if cl.created_at else None,
            }
            task_data["computation_logs"].append(cl_data)
        
        export_data.append(task_data)
        print(f"  Task data built successfully")
    
    print(f"\nTotal export data: {len(export_data)} tasks")
    
    if len(export_data) > 0:
        import json
        json_str = json.dumps(export_data, ensure_ascii=False)
        print(f"JSON serialization successful, length: {len(json_str)} bytes")
    
    print("\nFull export test successful!")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
