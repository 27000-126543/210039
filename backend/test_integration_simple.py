import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient
from app.main import app
import json
import time

client = TestClient(app)

print("=" * 70)
print("QM/MM Platform Full Integration Test")
print("=" * 70)

# Step 1: Login
print("\n[1] User Login")
login = client.post('/api/v1/auth/login', json={'username': 'demo', 'password': 'demo123'})
assert login.status_code == 200
token = login.json()['data']['access_token']
headers = {'Authorization': f'Bearer {token}'}
print("  Login success")

# Step 2: Upload PDB file
print("\n[2] Upload PDB file")
pdb_content = open('example_structures/trypsin_inhibitor.pdb', 'r').read()
files = {'file': ('test_protein.pdb', pdb_content, 'application/octet-stream')}
upload_res = client.post('/api/v1/files/upload', files=files, headers=headers)
assert upload_res.status_code == 200, f"Upload failed: {upload_res.text}"
file_id = upload_res.json()['data']['file_id']
print(f"  File uploaded, file_id={file_id}")

# Step 3: Create task
print("\n[3] Create task")
task_data = {
    "name": "Full flow test - Trypsin catalytic reaction",
    "description": "Test PDB upload->create->submit->approve->export",
    "pdb_file_id": file_id,
    "enzyme_name": "Trypsin",
    "enzyme_ec": "3.4.21.4",
    "reaction_type": "hydrolase",
    "substrate_name": "BAM inhibitor",
    "qm_method": "B3LYP",
    "basis_set": "6-31G(d)",
}
create_res = client.post('/api/v1/tasks', json=task_data, headers=headers)
assert create_res.status_code == 200, f"Create task failed: {create_res.text}"
task_id = create_res.json()['data']['id']
print(f"  Task created, task_id={task_id}")

# Step 4: Submit task
print("\n[4] Submit task")
submit_res = client.post(f'/api/v1/tasks/{task_id}/submit', headers=headers)
assert submit_res.status_code == 200, f"Submit failed: {submit_res.text}"
print(f"  Task submitted")
print(f"  Task status: {submit_res.json()['data']['status']}")

# Wait a bit for background task
print("  Wait for background processing...")
time.sleep(3)

# Step 5: Check Dashboard stats
print("\n[5] Check Dashboard stats")
stats_res = client.get('/api/v1/stats/dashboard', headers=headers)
assert stats_res.status_code == 200
stats = stats_res.json()['data']
print(f"  Total tasks: {stats['total_tasks']}")
print(f"  Completion rate: {stats['completion_rate']}%")
print(f"  Avg barrier: {stats['avg_reaction_barrier']} kcal/mol")
print(f"  Avg time: {stats['avg_computation_time']} h")
print(f"  Pending approvals: {stats['pending_approvals']}")
print(f"  Stats retrieved")

# Step 6: Check pending approvals
print("\n[6] Check pending approvals")
pending_res = client.get('/api/v1/approvals/pending?page=1&page_size=10', headers=headers)
assert pending_res.status_code == 200
pending_data = pending_res.json()['data']
print(f"  Pending tasks count: {pending_data['total']}")
if pending_data['items']:
    item = pending_data['items'][0]
    print(f"  First task: {item['name']}")
    print(f"  Approval status: {item['approval_status']}")
print(f"  Pending list retrieved")

# Step 7: Get task detail and computation logs
print("\n[7] Get task detail and computation logs")
detail_res = client.get(f'/api/v1/tasks/{task_id}', headers=headers)
assert detail_res.status_code == 200
task_detail = detail_res.json()['data']
print(f"  Task name: {task_detail['name']}")
print(f"  Task status: {task_detail['status']}")

logs_res = client.get(f'/api/v1/tasks/{task_id}/logs?limit=5', headers=headers)
assert logs_res.status_code == 200
logs = logs_res.json()['data']
print(f"  Logs count: {len(logs)}")
if logs:
    log = logs[0]
    print(f"  First log:")
    print(f"    log_type: {log.get('log_type')}")
    print(f"    message: {log.get('message')}")
    print(f"    metrics: {json.dumps(log.get('metrics'), ensure_ascii=False)}")
print(f"  Task detail and logs retrieved")

# Step 8: Get energy profile
print("\n[8] Get energy profile")
energy_res = client.get(f'/api/v1/tasks/{task_id}/energy-profile', headers=headers)
assert energy_res.status_code == 200
energy_data = energy_res.json()['data']
print(f"  Energy points count: {len(energy_data)}")
if energy_data:
    ep = energy_data[0]
    print(f"  First point: reaction_coordinate={ep.get('reaction_coordinate'):.3f}, energy={ep.get('energy'):.3f}")
    print(f"  gradient_norm: {ep.get('gradient_norm')}")
print(f"  Energy profile retrieved")

# Step 9: Export data
print("\n[9] Export JSON data")
export_res = client.get('/api/v1/tasks/export/data?export_format=json', headers=headers)
assert export_res.status_code == 200
export_data = export_res.json()
print(f"  Exported tasks count: {len(export_data)}")
if export_data:
    exp_task = export_data[0]
    print(f"  Task: {exp_task['task_name']}")
    print(f"  Energy profile points: {len(exp_task['energy_profile'])}")
    print(f"  Computation logs: {len(exp_task['computation_logs'])}")
print(f"  JSON export success")

print("\n[10] Export CSV data")
export_csv_res = client.get('/api/v1/tasks/export/data?export_format=csv', headers=headers)
assert export_csv_res.status_code == 200
csv_content = export_csv_res.text
print(f"  CSV content length: {len(csv_content)} bytes")
assert "Task ID" in csv_content
assert "Reaction Barrier" in csv_content
print(f"  CSV export success")

print("\n" + "=" * 70)
print("All tests passed!")
print("=" * 70)
