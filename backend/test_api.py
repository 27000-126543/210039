import requests
import json

BASE_URL = "http://localhost:8000/api/v1"

def test_health():
    print("=== 测试健康检查 ===")
    try:
        response = requests.get("http://localhost:8000/health")
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"错误: {e}")
        return False

def test_register():
    print("\n=== 测试用户注册 ===")
    try:
        data = {
            "username": "demo",
            "email": "demo@example.com",
            "password": "demo123",
            "full_name": "演示用户"
        }
        response = requests.post(f"{BASE_URL}/auth/register", json=data)
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"错误: {e}")
        return False

def test_login():
    print("\n=== 测试用户登录 ===")
    try:
        data = {
            "username": "demo",
            "password": "demo123"
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=data)
        print(f"状态码: {response.status_code}")
        result = response.json()
        print(f"响应: {json.dumps(result, ensure_ascii=False, indent=2)}")
        if response.status_code == 200 and result.get("success"):
            return result["data"]["access_token"]
        return None
    except Exception as e:
        print(f"错误: {e}")
        return None

def test_get_tasks(token):
    print("\n=== 测试获取任务列表 ===")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/tasks", headers=headers)
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"错误: {e}")
        return False

def test_get_stats(token):
    print("\n=== 测试获取统计数据 ===")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/stats/dashboard", headers=headers)
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"错误: {e}")
        return False

def test_create_task(token):
    print("\n=== 测试创建任务 ===")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        data = {
            "name": "测试任务 - 胰蛋白酶催化水解",
            "description": "研究胰蛋白酶对肽键的水解反应机理",
            "enzyme_name": "Trypsin",
            "enzyme_ec": "3.4.21.4",
            "reaction_type": "水解反应",
            "qm_method": "B3LYP",
            "basis_set": "6-31G(d)",
            "qm_region_size": 6.0
        }
        response = requests.post(f"{BASE_URL}/tasks", json=data, headers=headers)
        print(f"状态码: {response.status_code}")
        result = response.json()
        print(f"响应: {json.dumps(result, ensure_ascii=False, indent=2)}")
        if response.status_code == 200 and result.get("success"):
            return result["data"]["id"]
        return None
    except Exception as e:
        print(f"错误: {e}")
        return None

def test_submit_task(token, task_id):
    print(f"\n=== 测试提交任务 {task_id} ===")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.post(f"{BASE_URL}/tasks/{task_id}/submit", headers=headers)
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"错误: {e}")
        return False

if __name__ == "__main__":
    print("开始测试QM/MM平台API...\n")
    
    if test_health():
        print("✓ 健康检查通过")
    else:
        print("✗ 健康检查失败")
        exit(1)
    
    if test_register():
        print("✓ 用户注册成功")
    else:
        print("⚠ 用户注册可能已存在，继续测试登录")
    
    token = test_login()
    if token:
        print("✓ 用户登录成功")
    else:
        print("✗ 用户登录失败")
        exit(1)
    
    if test_get_tasks(token):
        print("✓ 获取任务列表成功")
    
    if test_get_stats(token):
        print("✓ 获取统计数据成功")
    
    task_id = test_create_task(token)
    if task_id:
        print(f"✓ 创建任务成功: {task_id}")
        
        if test_submit_task(token, task_id):
            print("✓ 提交任务成功")
    
    print("\n" + "="*50)
    print("API测试完成！")
    print(f"API文档地址: http://localhost:8000/docs")
    print("="*50)
