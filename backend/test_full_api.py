import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def run_tests():
    print("=" * 70)
    print("QM/MM平台完整API测试")
    print("=" * 70)
    passed = 0
    failed = 0
    
    try:
        print("\n[1] 健康检查")
        r = client.get("/health")
        assert r.status_code == 200
        print(f"  状态码: {r.status_code} - PASSED")
        passed += 1
    except Exception as e:
        print(f"  FAILED: {e}")
        failed += 1
    
    try:
        print("\n[2] 用户登录")
        r = client.post("/api/v1/auth/login", json={"username": "demo", "password": "demo123"})
        assert r.status_code == 200
        data = r.json()
        assert data["success"] == True
        token = data["data"]["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print(f"  登录成功，获取token - PASSED")
        passed += 1
    except Exception as e:
        print(f"  FAILED: {e}")
        failed += 1
        return
    
    try:
        print("\n[3] 获取统计面板数据")
        r = client.get("/api/v1/stats/dashboard", headers=headers)
        assert r.status_code == 200
        data = r.json()
        stats = data["data"]
        assert "completion_rate" in stats
        assert "avg_reaction_barrier" in stats
        assert "avg_computation_time" in stats
        print(f"  完成率: {stats['completion_rate']}%")
        print(f"  平均势垒: {stats['avg_reaction_barrier']} kcal/mol")
        print(f"  平均耗时: {stats['avg_computation_time']} h")
        print(f"  PASSED")
        passed += 1
    except Exception as e:
        print(f"  FAILED: {e}")
        failed += 1
    
    try:
        print("\n[4] 获取每日统计数据")
        r = client.get("/api/v1/stats/daily?days=7", headers=headers)
        assert r.status_code == 200
        data = r.json()
        print(f"  返回 {len(data['data'])} 天数据 - PASSED")
        passed += 1
    except Exception as e:
        print(f"  FAILED: {e}")
        failed += 1
    
    try:
        print("\n[5] 获取任务列表")
        r = client.get("/api/v1/tasks?page=1&page_size=5", headers=headers)
        assert r.status_code == 200
        data = r.json()
        tasks = data["data"]["items"]
        total = data["data"]["total"]
        print(f"  总任务数: {total}")
        assert len(tasks) > 0
        task_id = tasks[0]["id"]
        print(f"  第一个任务ID: {task_id}")
        print(f"  PASSED")
        passed += 1
    except Exception as e:
        print(f"  FAILED: {e}")
        failed += 1
        return
    
    try:
        print("\n[6] 获取任务详情")
        r = client.get(f"/api/v1/tasks/{task_id}", headers=headers)
        assert r.status_code == 200
        data = r.json()
        task = data["data"]
        print(f"  任务名称: {task['name']}")
        print(f"  任务状态: {task['status']}")
        print(f"  PASSED")
        passed += 1
    except Exception as e:
        print(f"  FAILED: {e}")
        failed += 1
    
    try:
        print("\n[7] 获取计算日志 (验证字段映射)")
        r = client.get(f"/api/v1/tasks/{task_id}/logs?limit=10", headers=headers)
        assert r.status_code == 200
        data = r.json()
        logs = data["data"]
        print(f"  返回 {len(logs)} 条日志")
        if len(logs) > 0:
            log = logs[0]
            assert "log_type" in log
            assert "message" in log
            assert "metrics" in log
            print(f"  第一条日志:")
            print(f"    log_type: {log['log_type']}")
            print(f"    message: {log['message']}")
            print(f"    metrics: {json.dumps(log['metrics'], ensure_ascii=False)}")
        print(f"  PASSED - 字段映射正确(log_type/message/metrics)")
        passed += 1
    except Exception as e:
        print(f"  FAILED: {e}")
        failed += 1
    
    try:
        print("\n[8] 获取能量曲线 (验证字段映射)")
        r = client.get(f"/api/v1/tasks/{task_id}/energy-profile", headers=headers)
        assert r.status_code == 200
        data = r.json()
        profile = data["data"]
        print(f"  返回 {len(profile)} 个能量点")
        if len(profile) > 0:
            point = profile[0]
            assert "reaction_coordinate" in point
            assert "energy" in point
            assert "gradient_norm" in point
            print(f"  第一个点: reaction_coordinate={point['reaction_coordinate']:.3f}, energy={point['energy']:.3f}")
        print(f"  PASSED - 字段映射正确(reaction_coordinate/energy)")
        passed += 1
    except Exception as e:
        print(f"  FAILED: {e}")
        failed += 1
    
    try:
        print("\n[9] 获取待审批列表")
        r = client.get("/api/v1/approvals/pending?page=1&page_size=10", headers=headers)
        assert r.status_code == 200
        data = r.json()
        print(f"  待审批总数: {data['data']['total']}")
        print(f"  PASSED")
        passed += 1
    except Exception as e:
        print(f"  FAILED: {e}")
        failed += 1
    
    try:
        print("\n[10] 获取审批历史")
        r = client.get(f"/api/v1/approvals/{task_id}/history", headers=headers)
        assert r.status_code == 200
        data = r.json()
        print(f"  审批历史记录数: {len(data['data'])}")
        print(f"  PASSED")
        passed += 1
    except Exception as e:
        print(f"  FAILED: {e}")
        failed += 1
    
    try:
        print("\n[11] 获取已发布结果")
        r = client.get("/api/v1/approvals/published?page=1&page_size=10", headers=headers)
        assert r.status_code == 200
        data = r.json()
        print(f"  已发布总数: {data['data']['total']}")
        print(f"  PASSED")
        passed += 1
    except Exception as e:
        print(f"  FAILED: {e}")
        failed += 1
    
    try:
        print("\n[12] 导出JSON数据")
        r = client.get("/api/v1/tasks/export/data?export_format=json", headers=headers)
        assert r.status_code == 200
        data = r.json()
        print(f"  导出 {len(data)} 条任务数据 - PASSED")
        passed += 1
    except Exception as e:
        print(f"  FAILED: {e}")
        failed += 1
    
    try:
        print("\n[13] 导出CSV数据")
        r = client.get("/api/v1/tasks/export/data?export_format=csv", headers=headers)
        assert r.status_code == 200
        content = r.text
        assert "Task ID" in content
        assert "Reaction Barrier" in content
        print(f"  CSV导出成功，内容长度: {len(content)} bytes - PASSED")
        passed += 1
    except Exception as e:
        print(f"  FAILED: {e}")
        failed += 1
    
    print("\n" + "=" * 70)
    print(f"测试完成: 通过 {passed} / {passed + failed}")
    if failed == 0:
        print("所有测试通过!")
    else:
        print(f"{failed} 个测试失败")
    print("=" * 70)

if __name__ == "__main__":
    import json
    run_tests()
