import sys
import requests
import json

BASE_URL = "http://localhost:8000/api/v1"

def run_tests():
    print("=" * 60)
    print("快速API测试")
    print("=" * 60)

    try:
        print("\n[1] 测试健康检查...")
        r = requests.get(f"{BASE_URL}/health")
        print(f"  状态码: {r.status_code}")
        print(f"  响应: {json.dumps(r.json(), ensure_ascii=False, indent=2)}")
        assert r.status_code == 200
        print("  PASSED")
    except Exception as e:
        print(f"  FAILED: {e}")

    try:
        print("\n[2] 测试登录...")
        r = requests.post(
            f"{BASE_URL}/auth/login",
            json={"username": "demo", "password": "demo123"}
        )
        print(f"  状态码: {r.status_code}")
        data = r.json()
        print(f"  登录成功: {data.get('success', False)}")
        token = data["data"]["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("  PASSED")
    except Exception as e:
        print(f"  FAILED: {e}")
        return

    try:
        print("\n[3] 测试获取统计数据...")
        r = requests.get(f"{BASE_URL}/stats/dashboard", headers=headers)
        print(f"  状态码: {r.status_code}")
        data = r.json()
        print(f"  数据: {json.dumps(data['data'], ensure_ascii=False, indent=4)}")
        assert r.status_code == 200
        assert "completion_rate" in data["data"]
        assert "avg_reaction_barrier" in data["data"]
        assert "avg_computation_time" in data["data"]
        print("  PASSED - 包含完成率、平均势垒、计算耗时")
    except Exception as e:
        print(f"  FAILED: {e}")

    try:
        print("\n[4] 测试每日统计数据...")
        r = requests.get(f"{BASE_URL}/stats/daily?days=7", headers=headers)
        print(f"  状态码: {r.status_code}")
        data = r.json()
        print(f"  数据条数: {len(data['data'])}")
        if len(data["data"]) > 0:
            print(f"  最新数据: {json.dumps(data['data'][-1], ensure_ascii=False, indent=4)}")
        assert r.status_code == 200
        print("  PASSED")
    except Exception as e:
        print(f"  FAILED: {e}")

    try:
        print("\n[5] 测试获取任务列表...")
        r = requests.get(f"{BASE_URL}/tasks?page=1&page_size=5", headers=headers)
        print(f"  状态码: {r.status_code}")
        data = r.json()
        print(f"  任务总数: {data['data']['total']}")
        print(f"  当前页任务数: {len(data['data']['items'])}")
        assert r.status_code == 200
        print("  PASSED")
    except Exception as e:
        print(f"  FAILED: {e}")

    try:
        print("\n[6] 测试导出数据接口...")
        r = requests.get(
            f"{BASE_URL}/tasks/export/data?export_format=json",
            headers=headers
        )
        print(f"  状态码: {r.status_code}")
        print(f"  Content-Type: {r.headers.get('Content-Type')}")
        content_disposition = r.headers.get('Content-Disposition', '')
        print(f"  Content-Disposition: {content_disposition}")
        if r.status_code == 200:
            try:
                data = r.json()
                print(f"  导出数据条数: {len(data) if isinstance(data, list) else 'N/A'}")
            except:
                print(f"  响应长度: {len(r.content)} bytes")
        assert r.status_code == 200
        print("  PASSED")
    except Exception as e:
        print(f"  FAILED: {e}")

    try:
        print("\n[7] 测试待审批列表...")
        r = requests.get(
            f"{BASE_URL}/approvals/pending?page=1&page_size=10",
            headers=headers
        )
        print(f"  状态码: {r.status_code}")
        data = r.json()
        print(f"  待审批总数: {data['data']['total']}")
        assert r.status_code == 200
        print("  PASSED")
    except Exception as e:
        print(f"  FAILED: {e}")

    try:
        print("\n[8] 测试已发布结果...")
        r = requests.get(
            f"{BASE_URL}/approvals/published?page=1&page_size=10",
            headers=headers
        )
        print(f"  状态码: {r.status_code}")
        data = r.json()
        print(f"  已发布总数: {data['data']['total']}")
        assert r.status_code == 200
        print("  PASSED")
    except Exception as e:
        print(f"  FAILED: {e}")

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)

if __name__ == "__main__":
    run_tests()
