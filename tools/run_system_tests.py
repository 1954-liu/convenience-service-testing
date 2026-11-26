# -*- coding: utf-8 -*-
"""系统测试执行脚本（测试实验四）。

覆盖四类系统级测试：
1. 功能测试：端到端业务流程（注册 → 登录 → 查询 → 预约 → 后台确认/完成 → 评价）；
2. 性能测试：50 / 100 / 200 并发下的平均响应时间、P90 响应时间、吞吐量、错误率；
3. 兼容性测试：不同浏览器 UA 下的服务端渲染一致性（真实布局差异需浏览器验证，本脚本注明）；
4. 安全性测试：SQL 注入、XSS、CSRF、权限越权、会话 Cookie 属性。

用法：python tools/run_system_tests.py
输出：reports/测试/system-results.json 与 system-results.md
"""
import json
import os
import re
import statistics
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

import requests
from werkzeug.serving import make_server
from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# 性能/并发测试使用文件数据库（内存库只能单连接）
_TMP_DIR = tempfile.mkdtemp(prefix="sys_test_")
os.environ["TEST_DATABASE_URL"] = "sqlite:///" + str(Path(_TMP_DIR) / "system.db")

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.seed import seed_demo_data  # noqa: E402
from app.services.repositories import AppointmentRecord, UserAccount  # noqa: E402
from app.services.sql_repositories import (  # noqa: E402
    SqlAlchemyAppointmentRepository,
    SqlAlchemyServiceRepository,
    SqlAlchemyUserRepository,
)

PORT = 5098
BASE = f"http://127.0.0.1:{PORT}"
OUT_DIR = ROOT / "reports" / "测试"
RESULT = {"functional": [], "performance": [], "compatibility": [], "security": []}


def future(hours=48):
    return (datetime.now() + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M")


# ============================================================
# 1. 功能测试：端到端流程
# ============================================================

def functional_tests():
    session = requests.Session()
    steps = []

    def step(name, ok, detail):
        steps.append({"name": name, "ok": ok, "detail": detail})
        print(("PASS " if ok else "FAIL ") + name)

    r = session.get(f"{BASE}/services/", timeout=15)
    step("浏览服务列表", r.status_code == 200 and "身份证办理" in r.text, f"{r.status_code}，含服务卡片")

    r = session.post(
        f"{BASE}/auth/register",
        data={"username": "e2euser", "password": "abc123", "confirm_password": "abc123",
              "email": "e2e@example.com", "phone": "13500135000"},
        allow_redirects=False, timeout=15,
    )
    step("注册新用户", r.status_code == 302 and "/auth/login" in r.headers.get("Location", ""),
         f"{r.status_code} → {r.headers.get('Location')}")

    r = session.post(f"{BASE}/auth/login", data={"username": "e2euser", "password": "abc123"},
                     allow_redirects=False, timeout=15)
    step("登录", r.status_code == 302, f"{r.status_code}")

    r = session.get(f"{BASE}/services/", params={"q": "身份"}, timeout=15)
    match = re.search(r"/services/(\d+)", r.text)
    service_id = int(match.group(1)) if match else 1
    step("搜索并进入服务", r.status_code == 200 and "身份证办理" in r.text, f"{r.status_code}，service_id={service_id}")

    r = session.post(f"{BASE}/appointments/new",
                     data={"service_id": service_id, "slot_start": future(), "remark": "端到端"},
                     allow_redirects=False, timeout=15)
    step("提交预约", r.status_code == 302, f"{r.status_code}")

    r = session.get(f"{BASE}/appointments/", timeout=15)
    step("我的预约可见", r.status_code == 200 and "待确认" in r.text, f"{r.status_code}，状态待确认")

    admin = requests.Session()
    admin.post(f"{BASE}/auth/login", data={"username": "admin", "password": "admin123"}, timeout=15)
    r = admin.get(f"{BASE}/admin/appointments", timeout=15)
    step("后台查看预约", r.status_code == 200 and "e2euser" in r.text, f"{r.status_code}，显示预约人")

    appointment_id = None
    found = re.search(r"/admin/appointments/(\d+)/confirm", r.text)
    if found:
        appointment_id = int(found.group(1))
    r = admin.post(f"{BASE}/admin/appointments/{appointment_id}/confirm", allow_redirects=False, timeout=15)
    step("后台确认预约", r.status_code == 302, f"{r.status_code}")

    admin.post(f"{BASE}/admin/appointments/{appointment_id}/complete", allow_redirects=False, timeout=15)
    r = session.post(f"{BASE}/reviews/new/{appointment_id}",
                     data={"rating": 5, "content": "端到端流程很顺畅"}, allow_redirects=False, timeout=15)
    step("完成预约后提交评价", r.status_code == 302, f"{r.status_code}")

    r = session.get(f"{BASE}/services/{service_id}", timeout=15)
    step("评价回显在服务详情", r.status_code == 200 and "端到端流程很顺畅" in r.text, f"{r.status_code}")

    RESULT["functional"] = steps
    return steps


# ============================================================
# 2. 性能测试
# ============================================================

def _load(url, concurrency, per_worker, headers=None):
    latencies = []
    errors = [0]
    lock = threading.Lock()

    def worker():
        local = []
        local_errors = 0
        session = requests.Session()
        for _ in range(per_worker):
            start = time.perf_counter()
            try:
                resp = session.get(url, timeout=60, headers=headers or {})
                ok = resp.status_code == 200
            except Exception:
                ok = False
            elapsed = time.perf_counter() - start
            local.append(elapsed)
            if not ok:
                local_errors += 1
        with lock:
            latencies.extend(local)
            errors[0] += local_errors

    wall_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        list(pool.map(lambda _: worker(), range(concurrency)))
    wall = time.perf_counter() - wall_start

    total = len(latencies)
    ordered = sorted(latencies)
    p90 = ordered[min(int(total * 0.9), total - 1)] if total else 0.0
    return {
        "concurrency": concurrency,
        "requests": total,
        "avg_ms": round(statistics.mean(latencies) * 1000, 1) if total else 0,
        "p90_ms": round(p90 * 1000, 1),
        "max_ms": round(max(latencies) * 1000, 1) if total else 0,
        "throughput": round(total / wall, 1) if wall else 0,
        "error_rate": round(errors[0] / total * 100, 2) if total else 0,
    }


def performance_tests():
    results = []
    with _app.app_context():
        service_id = SqlAlchemyServiceRepository().search("")[0].id
    for concurrency in (50, 100, 200):
        row = _load(f"{BASE}/services/", concurrency, 3)
        row["scenario"] = f"服务列表查询 @ {concurrency} 并发"
        results.append(row)
        print(f"{row['scenario']}: avg={row['avg_ms']}ms p90={row['p90_ms']}ms "
              f"tps={row['throughput']} err={row['error_rate']}%")
    row = _load(f"{BASE}/services/{service_id}", 50, 3)
    row["scenario"] = "服务详情查询 @ 50 并发"
    results.append(row)
    print(f"{row['scenario']}: avg={row['avg_ms']}ms p90={row['p90_ms']}ms tps={row['throughput']} err={row['error_rate']}%")
    RESULT["performance"] = results
    return results


# ============================================================
# 3. 兼容性测试（服务端渲染一致性）
# ============================================================

USER_AGENTS = {
    "Chrome": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Edge": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36 Edg/120.0",
    "Firefox": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mobile(375x667)": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
}


def compatibility_tests():
    results = []
    baseline = None
    for name, ua in USER_AGENTS.items():
        resp = requests.get(f"{BASE}/services/", headers={"User-Agent": ua}, timeout=15)
        checks = {
            "status_200": resp.status_code == 200,
            "viewport_meta": 'name="viewport"' in resp.text,
            "responsive_grid": "row-cols" in resp.text,
            "bootstrap": "bootstrap" in resp.text,
        }
        body_hash = hash(resp.text)
        if baseline is None:
            baseline = body_hash
        results.append({
            "browser": name,
            "status": resp.status_code,
            "checks": checks,
            "server_side_identical": body_hash == baseline,
        })
        print(f"{name}: {resp.status_code} checks={all(checks.values())} identical={body_hash == baseline}")
    RESULT["compatibility"] = results
    return results


# ============================================================
# 4. 安全性测试
# ============================================================

def security_tests():
    app = _app
    results = []

    def record(item_id, name, expected, actual, ok):
        results.append({"id": item_id, "name": name, "expected": expected, "actual": actual, "ok": ok})
        print(("PASS " if ok else "FAIL ") + f"{item_id} {name}")

    # SQL 注入：登录
    s = requests.Session()
    resp = s.post(f"{BASE}/auth/login",
                  data={"username": "' OR '1'='1", "password": "x"}, timeout=15)
    blocked = resp.status_code == 200 and "用户名或密码错误" in resp.text
    record("SEC-01", "登录框 SQL 注入", "认证失败，不绕过", f"{resp.status_code}，提示={'用户名或密码错误' in resp.text}", blocked)

    # SQL 注入：搜索
    resp = requests.get(f"{BASE}/services/", params={"q": "' OR 1=1 --"}, timeout=15)
    record("SEC-02", "搜索关键词 SQL 注入", "200 且无数据库异常", f"{resp.status_code}",
           resp.status_code == 200 and "sqlalchemy" not in resp.text.lower())

    # XSS：评价内容
    with _app.app_context():
        zhangsan = SqlAlchemyUserRepository().find_by_username("e2euser")
        service_id = SqlAlchemyServiceRepository().search("")[0].id
        appointment = SqlAlchemyAppointmentRepository().add(
            AppointmentRecord(user_id=zhangsan.id, service_id=service_id,
                              slot_start=datetime.now() + timedelta(days=5), status="completed")
        )
    xss = requests.Session()
    xss.post(f"{BASE}/auth/login", data={"username": "e2euser", "password": "abc123"}, timeout=15)
    xss.post(f"{BASE}/reviews/new/{appointment.id}",
             data={"rating": 5, "content": "<script>alert('xss')</script>"}, timeout=15)
    page = xss.get(f"{BASE}/services/{service_id}", timeout=15).text
    escaped = "&lt;script&gt;" in page
    raw_absent = "<script>alert('xss')</script>" not in page
    record("SEC-03", "评价内容 XSS", "脚本被转义，页面不执行", f"转义={escaped}，原样输出={not raw_absent}", escaped and raw_absent)

    # CSRF：开启后无 token 提交
    app.config["WTF_CSRF_ENABLED"] = True
    resp = requests.post(f"{BASE}/auth/login", data={"username": "e2euser", "password": "abc123"}, timeout=15)
    app.config["WTF_CSRF_ENABLED"] = False
    record("SEC-04", "CSRF 校验", "缺少 token 被拒绝（400）", f"{resp.status_code}", resp.status_code == 400)

    # 越权：普通用户取消他人预约
    with _app.app_context():
        other = SqlAlchemyUserRepository().find_by_username("admin")
        foreign = SqlAlchemyAppointmentRepository().add(
            AppointmentRecord(user_id=other.id, service_id=service_id,
                              slot_start=datetime.now() + timedelta(days=6), status="pending")
        )
    resp = xss.post(f"{BASE}/appointments/{foreign.id}/cancel", timeout=15)
    record("SEC-05", "越权取消他人预约", "404 拒绝", f"{resp.status_code}", resp.status_code == 404)

    # 权限：普通用户访问后台
    resp = xss.get(f"{BASE}/admin/", timeout=15)
    record("SEC-06", "普通用户访问后台", "403 拒绝", f"{resp.status_code}", resp.status_code == 403)

    # 会话 Cookie 属性
    resp = requests.post(f"{BASE}/auth/login", data={"username": "e2euser", "password": "abc123"}, timeout=15)
    cookie = resp.headers.get("Set-Cookie", "")
    record("SEC-07", "会话 Cookie 属性", "HttpOnly=True；会话型 Cookie（无 Expires）",
           f"Set-Cookie={cookie[:120]}", "HttpOnly" in cookie and "Expires" not in cookie)

    RESULT["security"] = results
    return results


_app = None


def main():
    global _app
    _app = create_app("testing")
    with _app.app_context():
        db.create_all()
        seed_demo_data()

    server = make_server("127.0.0.1", PORT, _app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    time.sleep(1.0)

    try:
        functional_tests()
        performance_tests()
        compatibility_tests()
        security_tests()
    finally:
        server.shutdown()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "system-results.json").write_text(
        json.dumps(RESULT, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    lines = ["## 功能测试（端到端）", "", "| 步骤 | 结果 | 详情 |", "| --- | --- | --- |"]
    for item in RESULT["functional"]:
        lines.append(f"| {item['name']} | {'通过' if item['ok'] else '不通过'} | {item['detail']} |")
    lines += ["", "## 性能测试", "",
              "| 场景 | 并发 | 请求数 | 平均响应(ms) | P90(ms) | 最大(ms) | 吞吐(TPS) | 错误率 |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for row in RESULT["performance"]:
        lines.append(
            f"| {row['scenario']} | {row['concurrency']} | {row['requests']} | {row['avg_ms']} | "
            f"{row['p90_ms']} | {row['max_ms']} | {row['throughput']} | {row['error_rate']}% |"
        )
    lines += ["", "## 兼容性测试", "", "| 浏览器 | 状态码 | 服务端检查 | 与基线一致 |", "| --- | --- | --- | --- |"]
    for row in RESULT["compatibility"]:
        lines.append(
            f"| {row['browser']} | {row['status']} | {'全部通过' if all(row['checks'].values()) else '存在失败'} | "
            f"{'是' if row['server_side_identical'] else '否'} |"
        )
    lines += ["", "## 安全性测试", "", "| 编号 | 测试项 | 预期 | 实际 | 结论 |", "| --- | --- | --- | --- | --- |"]
    for row in RESULT["security"]:
        lines.append(
            f"| {row['id']} | {row['name']} | {row['expected']} | {row['actual']} | "
            f"{'通过' if row['ok'] else '**不通过**'} |"
        )
    (OUT_DIR / "system-results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n结果已写入 reports/测试/system-results.json 与 .md")


if __name__ == "__main__":
    main()
