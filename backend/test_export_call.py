import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.db.session import get_db
from app.models import User
from app.api.v1.tasks import export_tasks_data
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

try:
    print("Logging in...")
    login_res = client.post("/api/v1/auth/login", json={"username": "demo", "password": "demo123"})
    print(f"Login status: {login_res.status_code}")
    token = login_res.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    print("\nCalling export endpoint...")
    r = client.get("/api/v1/tasks/export/data?export_format=json", headers=headers)
    print(f"Status: {r.status_code}")
    print(f"Response: {r.text[:2000]}")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
