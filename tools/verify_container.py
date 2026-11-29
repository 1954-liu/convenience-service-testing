# -*- coding: utf-8 -*-
"""容器化部署冒烟验证（Docker + MySQL）。

对已运行的容器（默认 http://127.0.0.1:8000）走一遍真实用户链路：
首页 → 注册 → 登录 → 创建预约 → 我的预约 → 管理员后台。
全部通过说明镜像、数据库、入口脚本、静态资源与模板渲染都正常。

用法：python tools/verify_container.py [base_url]
"""
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "测试证据" / "docker-verify.json"
results = []


def record(step, ok, detail=""):
    results.append({"step": step, "ok": bool(ok), "detail": str(detail)[:200]})
    print(f"[{'PASS' if ok else 'FAIL'}] {step} {detail}")


def csrf(session, url):
    html = session.get(url, timeout=10).text
    match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
    return match.group(1) if match else ""


def main():
    session = requests.Session()
    username = f"docker_{int(datetime.now().timestamp()) % 100000}"

    r = session.get(f"{BASE}/", timeout=10)
    record("首页可访问", r.status_code == 200 and "便民服务" in r.text, f"HTTP {r.status_code}")

    r = session.get(f"{BASE}/services/", timeout=10)
    record("服务列表可访问", r.status_code == 200 and "预约" in r.text, f"HTTP {r.status_code}")

    token = csrf(session, f"{BASE}/auth/register")
    r = session.post(
        f"{BASE}/auth/register",
        data={
            "csrf_token": token,
            "username": username,
            "email": f"{username}@example.com",
            "phone": "13800138000",
            "password": "Docker#2026",
            "confirm_password": "Docker#2026",
        },
        allow_redirects=False,
        timeout=10,
    )
    record("注册新用户", r.status_code in (302, 303), f"HTTP {r.status_code} → {r.headers.get('Location', '')}")

    token = csrf(session, f"{BASE}/auth/login")
    r = session.post(
        f"{BASE}/auth/login",
        data={"csrf_token": token, "username": username, "password": "Docker#2026"},
        allow_redirects=False,
        timeout=10,
    )
    record("用户登录", r.status_code in (302, 303), f"HTTP {r.status_code}")

    r = session.get(f"{BASE}/appointments/new", timeout=10)
    record("预约表单可访问", r.status_code == 200, f"HTTP {r.status_code}")

    slot = (datetime.now() + timedelta(days=2)).replace(hour=10, minute=0, second=0, microsecond=0)
    token = csrf(session, f"{BASE}/appointments/new")
    r = session.post(
        f"{BASE}/appointments/new",
        data={
            "csrf_token": token,
            "service_id": "1",
            "slot_start": slot.strftime("%Y-%m-%dT%H:%M"),
            "remark": "容器化部署验证",
        },
        allow_redirects=False,
        timeout=10,
    )
    record("创建预约", r.status_code in (302, 303), f"HTTP {r.status_code} → {r.headers.get('Location', '')}")

    r = session.get(f"{BASE}/appointments/", timeout=10)
    record("我的预约可见", r.status_code == 200 and ("待确认" in r.text or "pending" in r.text), f"HTTP {r.status_code}")

    admin = requests.Session()
    token = csrf(admin, f"{BASE}/auth/login")
    r = admin.post(
        f"{BASE}/auth/login",
        data={"csrf_token": token, "username": "admin", "password": "admin123"},
        allow_redirects=False,
        timeout=10,
    )
    record("管理员登录", r.status_code in (302, 303), f"HTTP {r.status_code}")

    r = admin.get(f"{BASE}/admin/", timeout=10)
    record("后台首页可访问", r.status_code == 200, f"HTTP {r.status_code}")

    r = admin.get(f"{BASE}/admin/appointments", timeout=10)
    record("后台预约列表含该用户", r.status_code == 200 and username in r.text, f"HTTP {r.status_code}")

    passed = sum(1 for item in results if item["ok"])
    summary = {"base_url": BASE, "passed": passed, "total": len(results), "results": results}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{passed}/{len(results)} 通过，结果已写入 {OUT}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
