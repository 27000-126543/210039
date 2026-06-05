import requests
import json
import time

BASE_URL = "http://localhost:8000/api/v1"

def test_full_simulation_flow():
    print("="*60)
    print("QM/MM平台完整流程测试")
    print("="*60)
    
    print("\n1. 登录系统...")
    login_data = {"username": "demo", "password": "demo123"}
    response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
    result = response.json()
    token = result["data"]["access_token"]
    user_id = result["data"]["user"]["id"]
    print(f"   ✓ 登录成功: {result['data']['user']['full_name']}")
    headers = {"Authorization": f"Bearer {token}"}
    
    print("\n2. 获取任务列表...")
    response = requests.get(f"{BASE_URL}/tasks", headers=headers)
    result = response.json()
    tasks = result["data"]["items"]
    print(f"   ✓ 共 {len(tasks)} 个任务")
    
    if tasks:
        task_id = tasks[0]["id"]
        task_status = tasks[0]["status"]
        print(f"   - 最新任务: {tasks[0]['name']} ({task_id})")
        print(f"   - 当前状态: {task_status}")
        print(f"   - 进度: {tasks[0]['progress']}%")
        
        print(f"\n3. 获取任务详情...")
        response = requests.get(f"{BASE_URL}/tasks/{task_id}", headers=headers)
        result = response.json()
        task_detail = result["data"]
        print(f"   ✓ 酶名称: {task_detail.get('enzyme_name', 'N/A')}")
        print(f"   ✓ QM方法: {task_detail.get('qm_method', 'N/A')}")
        print(f"   ✓ 基组: {task_detail.get('basis_set', 'N/A')}")
        print(f"   ✓ 活性位点残基: {task_detail.get('active_site_residues', [])}")
        if task_detail.get('reaction_barrier'):
            print(f"   ✓ 反应势垒: {task_detail['reaction_barrier']:.2f} kcal/mol")
        
        print(f"\n4. 获取计算日志...")
        response = requests.get(f"{BASE_URL}/tasks/{task_id}/logs", headers=headers)
        result = response.json()
        logs = result["data"]
        print(f"   ✓ 共 {len(logs)} 条日志")
        for log in logs[:3]:
            print(f"   - [{log['log_type']}] {log['message'][:50]}...")
        
        print(f"\n5. 获取参数调整记录...")
        response = requests.get(f"{BASE_URL}/tasks/{task_id}/adjustments", headers=headers)
        result = response.json()
        adjustments = result["data"]
        print(f"   ✓ 共 {len(adjustments)} 次参数调整")
        
        print(f"\n6. 获取能量剖面...")
        response = requests.get(f"{BASE_URL}/tasks/{task_id}/energy-profile", headers=headers)
        result = response.json()
        energy_profile = result["data"]
        print(f"   ✓ 共 {len(energy_profile)} 个能量点")
        
        print(f"\n7. 获取突变推荐...")
        response = requests.get(f"{BASE_URL}/tasks/{task_id}/mutations", headers=headers)
        result = response.json()
        mutations = result["data"]
        print(f"   ✓ 共 {len(mutations)} 个突变推荐")
        if mutations:
            for m in mutations[:3]:
                print(f"   - {m['original_residue']}{m['sequence']}{m['mutated_residue']} "
                      f"(ΔΔG: -{m['predicted_barrier_reduction']:.2f} kcal/mol, "
                      f"置信度: {m['confidence_score']*100:.0f}%)")
    
    print("\n8. 获取统计数据...")
    response = requests.get(f"{BASE_URL}/stats/dashboard", headers=headers)
    result = response.json()
    stats = result["data"]
    print(f"   ✓ 总任务数: {stats.get('total_tasks', 0)}")
    print(f"   ✓ 完成率: {stats.get('completion_rate', 0):.1f}%")
    print(f"   ✓ 平均势垒: {stats.get('average_reaction_barrier', 0):.1f} kcal/mol")
    print(f"   ✓ 平均计算时长: {stats.get('average_computation_time', 0):.1f} 小时")
    
    print("\n" + "="*60)
    print("✓ 完整流程测试通过！")
    print("="*60)
    print("\n系统访问地址:")
    print("  - 后端API: http://localhost:8000")
    print("  - API文档: http://localhost:8000/docs")
    print("  - 前端界面: http://localhost:3000")
    print("\n演示账号:")
    print("  - 用户名: demo")
    print("  - 密码: demo123")

if __name__ == "__main__":
    test_full_simulation_flow()
