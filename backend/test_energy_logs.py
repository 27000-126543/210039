import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient
from app.main import app
import json
client = TestClient(app)
login = client.post('/api/v1/auth/login', json={'username': 'demo', 'password': 'demo123'})
token = login.json()['data']['access_token']
headers = {'Authorization': f'Bearer {token}'}
tasks = client.get('/api/v1/tasks', headers=headers)
task_id = tasks.json()['data']['items'][0]['id']
r = client.get(f'/api/v1/tasks/{task_id}/energy-profile', headers=headers)
print('Status:', r.status_code)
data = r.json()['data']
print('Data count:', len(data))
if data:
    print('First point keys:', list(data[0].keys()))
    assert 'reaction_coordinate' in data[0], 'Missing reaction_coordinate!'
    assert 'gradient_norm' in data[0], 'Missing gradient_norm!'
    print('All expected fields present!')
    rc = data[0]['reaction_coordinate']
    gn = data[0]['gradient_norm']
    print(f'reaction_coordinate: {rc}')
    print(f'gradient_norm: {gn}')

r2 = client.get(f'/api/v1/tasks/{task_id}/logs?limit=5', headers=headers)
print('\nLogs:')
logs = r2.json()['data']
print(f'Logs count: {len(logs)}')
if logs:
    print('First log keys:', list(logs[0].keys()))
    assert 'log_type' in logs[0], 'Missing log_type!'
    assert 'message' in logs[0], 'Missing message!'
    assert 'metrics' in logs[0], 'Missing metrics!'
    print('All expected fields present!')
    print(f'log_type: {logs[0]["log_type"]}')
    print(f'message: {logs[0]["message"]}')
