import sys
sys.path.insert(0, 'd:/新项目/210039/backend')

from app.db.session import get_db
from app.models import SimulationTask, EnergyProfile, ComputationLog, TaskStatus
from datetime import datetime

db = next(get_db())

try:
    print("Querying tasks...")
    query = db.query(SimulationTask).filter(SimulationTask.status == TaskStatus.COMPLETED)
    tasks = query.all()
    print(f"Found {len(tasks)} completed tasks")
    
    for task in tasks:
        print(f"\nTask: {task.name}")
        print(f"  Energy profiles: {db.query(EnergyProfile).filter(EnergyProfile.task_id == task.id).count()}")
        print(f"  Computation logs: {db.query(ComputationLog).filter(ComputationLog.task_id == task.id).count()}")
        
        energy_profile = db.query(EnergyProfile).filter(EnergyProfile.task_id == task.id).order_by(EnergyProfile.step).all()
        for ep in energy_profile[:3]:
            print(f"    EP: step={ep.step}, coord={ep.reaction_coordinate_value}, energy={ep.energy}")
    
    print("\nExport would work!")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
