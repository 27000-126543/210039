import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.db.session import get_db
from app.models import User, SimulationTask, TaskStatus
from app.core.security import create_access_token

db = next(get_db())

try:
    user = db.query(User).filter(User.username == 'demo').first()
    print(f"User: {user.username}, role: {user.role}, group_id: {user.group_id}")
    
    query = db.query(SimulationTask).filter(SimulationTask.status == TaskStatus.COMPLETED)
    print(f"Raw query count: {query.count()}")
    
    from sqlalchemy import or_
    filters = [SimulationTask.user_id == user.id]
    if user.group_id is not None:
        filters.append(SimulationTask.group_id == user.group_id)
    print(f"Filters: {filters}")
    
    query = query.filter(or_(*filters))
    tasks = query.all()
    print(f"Tasks after filter: {len(tasks)}")
    
    for task in tasks:
        print(f"  - {task.name} (id: {task.id})")
        print(f"    active_site_residues: {task.active_site_residues}, type: {type(task.active_site_residues)}")
    
    print("\nExport test successful!")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
