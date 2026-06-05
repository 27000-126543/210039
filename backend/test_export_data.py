from fastapi.testclient import TestClient
from app.main import app
import json
client = TestClient(app)

login = client.post('/api/v1/auth/login', json={'username': 'demo', 'password': 'demo123'})
token = login.json()['data']['access_token']
headers = {'Authorization': f'Bearer {token}'}

r = client.get('/api/v1/tasks/export/data?export_format=json', headers=headers)
data = r.json()
print(f'导出 {len(data)} 条任务')
if data:
    task = data[0]
    tn = task["task_name"]
    print(f'任务: {tn}')
    print(f'能量曲线点数: {len(task["energy_profile"])}')
    print(f'计算日志数: {len(task["computation_logs"])}')
    if task['energy_profile']:
        ep = task['energy_profile'][0]
        rc = ep.get("reaction_coordinate")
        en = ep.get("energy")
        print(f'  第一个能量点: reaction_coordinate={rc}, energy={en}')
    if task['computation_logs']:
        log = task['computation_logs'][0]
        eg = log.get("energy_gradient")
        be = log.get("boundary_error")
        print(f'  第一条日志: energy_gradient={eg}, boundary_error={be}')
