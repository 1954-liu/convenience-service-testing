# -*- coding: utf-8 -*-
"""黑盒功能测试执行脚本（测试实验一）。

做法：
1. 用测试配置（内存 SQLite + 关闭 CSRF）创建应用并写入演示数据；
2. 用 werkzeug make_server 在本地端口启动真实 WSGI 服务；
3. 用 requests 按用例逐条发请求，记录 HTTP 状态码、跳转地址、页面提示、数据库写入结果；
4. 结果输出为 JSON 与控制台表格，供实验报告引用。

用法：python tools/run_functional_tests.py
"""
import json
import os
import sys
import threading
from datetime import datetime, timedelta
from pathlib import Path

import requests
from werkzeug.serving import make_server
from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.seed import seed_demo_data  # noqa: E402
from app.services.repositories import AppointmentRecord, ServiceRecord, UserAccount  # noqa: E402
from app.services.sql_repositories import (  # noqa: E402
    SqlAlchemyAppointmentRepository,
    SqlAlchemyServiceRepository,
    SqlAlchemyUserRepository,
)

PORT = 5099
BASE = f"http://127.0.0.1:{PORT}"
OUT_DIR = ROOT / "reports" / "测试"
RESULTS = []


def case(cid, module, precondition, action, expected, actual, ok, note=""):
    RESULTS.append(
        {
            "id": cid,
            "module": module,
            "precondition": precondition,
            "action": action,
            "expected": expected,
            "actual": actual,
            "ok": ok,
            "note": note,
        }
    )
    print(f"{'PASS' if ok else 'FAIL'} {cid} {module} | {action[:40]}")


def future(hours=24):
    return (datetime.now() + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M")


def main():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        seed_demo_data()
        user_repo = SqlAlchemyUserRepository()
        user_repo.add(
            UserAccount(
                username="tester",
                email="tester@example.com",
                phone="13700137000",
                password_hash=generate_password_hash("test123"),
            )
        )
        user_repo.add(
            UserAccount(
                username="tester2",
                email="tester2@example.com",
                phone="13700137001",
                password_hash=generate_password_hash("test123"),
            )
        )
        service_repo = SqlAlchemyServiceRepository()
        service_repo.add(
            ServiceRecord(name="限量服务", category="life", capacity_per_slot=1, duration_minutes=30)
        )

        services = {item.name: item for item in service_repo.list_all()}
        limited_id = services["限量服务"].id
        id_card_id = services["身份证办理"].id

    server = make_server("127.0.0.1", PORT, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        guest = requests.Session()
        user = requests.Session()
        admin = requests.Session()

        def get(session, path, **kwargs):
            return session.get(BASE + path, timeout=15, **kwargs)

        def post(session, path, data=None, **kwargs):
            return session.post(BASE + path, data=data or {}, timeout=15, **kwargs)

        def db_count(model):
            with app.app_context():
                return db.session.query(model).count()

        # ---------- 注册（TC-REG） ----------
        resp = post(
            guest,
            "/auth/register",
            {
                "username": "newuser",
                "password": "abc123",
                "confirm_password": "abc123",
                "email": "newuser@example.com",
                "phone": "13600136000",
            },
            allow_redirects=False,
        )
        exists = True
        with app.app_context():
            exists = SqlAlchemyUserRepository().find_by_username("newuser") is not None
        case("TC-REG-01", "注册", "用户名未占用", "POST /auth/register（合法数据）",
             "302 跳转登录页，数据库新增用户",
             f"{resp.status_code} → {resp.headers.get('Location')}，数据库写入={exists}",
             resp.status_code == 302 and "auth/login" in resp.headers.get("Location", "") and exists)

        resp = post(guest, "/auth/register", {"username": "ab", "password": "abc123",
                                              "confirm_password": "abc123", "email": "ab@example.com",
                                              "phone": "13600136001"})
        case("TC-REG-02", "注册", "无", "用户名长度 2（边界下界-1）",
             "页面提示「用户名长度不能少于 3 个字符」",
             f"{resp.status_code}，提示存在={'用户名长度不能少于' in resp.text}",
             resp.status_code == 200 and "用户名长度不能少于" in resp.text)

        resp = post(guest, "/auth/register", {"username": "alpha01", "password": "abcdef",
                                              "confirm_password": "abcdef", "email": "a1@example.com",
                                              "phone": "13600136002"})
        case("TC-REG-03", "注册", "无", "密码纯字母 abcdef",
             "页面提示「密码必须包含数字」",
             f"{resp.status_code}，提示存在={'密码必须包含数字' in resp.text}",
             "密码必须包含数字" in resp.text)

        resp = post(guest, "/auth/register", {"username": "alpha02", "password": "abc123",
                                              "confirm_password": "abc123", "email": "alpha02example.com",
                                              "phone": "13600136003"})
        case("TC-REG-04", "注册", "无", "邮箱缺少 @",
             "页面提示「邮箱格式不正确」",
             f"{resp.status_code}，提示存在={'邮箱格式不正确' in resp.text}",
             "邮箱格式不正确" in resp.text)

        resp = post(guest, "/auth/register", {"username": "alpha03", "password": "abc123",
                                              "confirm_password": "abc123", "email": "a3@example.com",
                                              "phone": "1360013600"})
        case("TC-REG-05", "注册", "无", "手机号 10 位（边界 11-1）",
             "页面提示「手机号格式不正确」",
             f"{resp.status_code}，提示存在={'手机号格式不正确' in resp.text}",
             "手机号格式不正确" in resp.text)

        resp = post(guest, "/auth/register", {"username": "tester", "password": "abc123",
                                              "confirm_password": "abc123", "email": "other@example.com",
                                              "phone": "13600136004"})
        case("TC-REG-06", "注册", "用户名 tester 已存在", "使用已占用用户名注册",
             "页面提示「用户名已被注册」",
             f"{resp.status_code}，提示存在={'用户名已被注册' in resp.text}",
             "用户名已被注册" in resp.text)

        # ---------- 登录（TC-LOGIN） ----------
        resp = post(user, "/auth/login", {"username": "tester", "password": "test123"},
                    allow_redirects=False)
        session_ok = get(user, "/appointments/").status_code == 200
        case("TC-LOGIN-01", "登录", "账号 tester 已注册", "正确用户名 + 正确密码",
             "302 跳转首页，会话建立",
             f"{resp.status_code} → {resp.headers.get('Location')}，会话有效={session_ok}",
             resp.status_code == 302 and session_ok)

        resp = post(requests.Session(), "/auth/login", {"username": "tester", "password": "wrong1"})
        case("TC-LOGIN-02", "登录", "账号 tester 已注册", "正确用户名 + 错误密码",
             "页面提示「用户名或密码错误」",
             f"{resp.status_code}，提示存在={'用户名或密码错误' in resp.text}",
             "用户名或密码错误" in resp.text)

        resp = post(requests.Session(), "/auth/login", {"username": "nobody", "password": "abc123"})
        case("TC-LOGIN-03", "登录", "无", "未注册用户名",
             "页面提示「用户名或密码错误」（不泄露用户是否存在）",
             f"{resp.status_code}，提示存在={'用户名或密码错误' in resp.text}",
             "用户名或密码错误" in resp.text)

        # ---------- 服务查询（TC-QUERY） ----------
        resp = get(guest, "/services/")
        total = resp.text.count("查看详情")
        case("TC-QUERY-01", "服务查询", "系统有 6 个已上架服务", "关键词为空",
             "200 返回全部服务", f"{resp.status_code}，服务卡片数={total}", resp.status_code == 200 and total == 6)

        resp = get(guest, "/services/", params={"q": "身"})
        case("TC-QUERY-02", "服务查询", "存在「身份证办理」", "关键词长度 1",
             "返回匹配服务", f"{resp.status_code}，命中={'身份证办理' in resp.text}",
             resp.status_code == 200 and "身份证办理" in resp.text)

        resp = get(guest, "/services/", params={"q": "k" * 50})
        case("TC-QUERY-03", "服务查询", "无", "关键词长度 50（边界上界）",
             "200 且提示未找到（无匹配）",
             f"{resp.status_code}，未找到提示={'未找到匹配的服务' in resp.text}",
             resp.status_code == 200 and "未找到匹配的服务" in resp.text)

        resp = get(guest, "/services/", params={"q": "k" * 51})
        preserved = "k" * 51 in resp.text
        case("TC-QUERY-04", "服务查询", "无", "关键词长度 51（边界上界+1）",
             "200 提示「不能超过 50 个字符」，并保留用户输入便于修改",
             f"{resp.status_code}，提示存在={'不能超过 50 个字符' in resp.text}，输入被保留={preserved}",
             "不能超过 50 个字符" in resp.text and preserved,
             note="缺陷 BUG-01：超长关键词提示后输入框被清空，用户需重新输入")

        resp = get(guest, "/services/", params={"q": "#￥%&"})
        case("TC-QUERY-05", "服务查询", "无", "关键词为特殊字符",
             "200 且提示未找到",
             f"{resp.status_code}，未找到提示={'未找到匹配的服务' in resp.text}",
             resp.status_code == 200 and "未找到匹配的服务" in resp.text)

        resp = get(guest, "/services/", params={"q": "不存在的服务"})
        case("TC-QUERY-06", "服务查询", "无", "关键词无任何匹配",
             "200 且提示未找到",
             f"{resp.status_code}，未找到提示={'未找到匹配的服务' in resp.text}",
             "未找到匹配的服务" in resp.text)

        # ---------- 在线预约（TC-APPT） ----------
        resp = get(guest, "/appointments/", allow_redirects=False)
        case("TC-APPT-01", "在线预约", "未登录", "访问 /appointments/",
             "302 跳转登录页并携带 next",
             f"{resp.status_code} → {resp.headers.get('Location')}",
             resp.status_code == 302 and "/auth/login" in resp.headers.get("Location", "")
             and "next=" in resp.headers.get("Location", ""))

        resp = get(guest, "/appointments/new", allow_redirects=False)
        case("TC-APPT-02", "在线预约", "未登录", "访问 /appointments/new",
             "302 跳转登录页",
             f"{resp.status_code} → {resp.headers.get('Location')}",
             resp.status_code == 302 and "/auth/login" in resp.headers.get("Location", ""))

        before = db_count(__import__("app.models", fromlist=["Appointment"]).Appointment)
        resp = post(user, "/appointments/new",
                    {"service_id": id_card_id, "slot_start": future(), "remark": "黑盒测试"},
                    allow_redirects=False)
        after = db_count(__import__("app.models", fromlist=["Appointment"]).Appointment)
        case("TC-APPT-03", "在线预约", "已登录", "选择服务与未来时段提交",
             "302 跳转我的预约，数据库新增 1 条 pending 记录",
             f"{resp.status_code} → {resp.headers.get('Location')}，记录数 {before}→{after}",
             resp.status_code == 302 and after == before + 1)

        resp = post(user, "/appointments/new", {"slot_start": future(), "remark": ""})
        case("TC-APPT-04", "在线预约", "已登录", "未选择服务项目直接提交",
             "200 停留页面并给出表单错误",
             f"{resp.status_code}，出现表单错误={'is-invalid' in resp.text or '请选择' in resp.text}",
             resp.status_code == 200)

        resp = post(user, "/appointments/new",
                    {"service_id": limited_id, "slot_start": future(30)}, allow_redirects=False)
        resp2 = post(requests.Session(), "/auth/login", {"username": "tester2", "password": "test123"})
        second = requests.Session()
        post(second, "/auth/login", {"username": "tester2", "password": "test123"})
        resp3 = post(second, "/appointments/new",
                     {"service_id": limited_id, "slot_start": future(30)})
        case("TC-APPT-05", "在线预约", "限量服务每时段容量 1", "两个用户预约同一时段",
             "第二次预约被拒绝并提示「该时段已满」",
             f"第一次={resp.status_code}，第二次={resp3.status_code}，提示存在={'已满' in resp3.text}",
             resp.status_code == 302 and "已满" in resp3.text)

        resp = post(user, "/appointments/new", {"service_id": id_card_id, "slot_start": "2020-01-01T09:00"})
        case("TC-APPT-06", "在线预约", "已登录", "预约时间早于当前",
             "200 提示「预约时段必须晚于当前时间」",
             f"{resp.status_code}，提示存在={'必须晚于当前时间' in resp.text}",
             "必须晚于当前时间" in resp.text)

        # ---------- 评价（TC-REVIEW） ----------
        with app.app_context():
            account = SqlAlchemyUserRepository().find_by_username("tester")
            appt_repo = SqlAlchemyAppointmentRepository()
            pending = appt_repo.add(
                AppointmentRecord(user_id=account.id, service_id=id_card_id, slot_start=datetime.now() + timedelta(days=3))
            )
        resp = get(user, f"/reviews/new/{pending.id}", allow_redirects=True)
        case("TC-REVIEW-01", "评价", "预约状态为待确认", "对未完成预约提交评价",
             "拒绝评价并提示「只有已完成的预约才能评价」",
             f"{resp.status_code}，提示存在={'只有已完成的预约才能评价' in resp.text}",
             "只有已完成的预约才能评价" in resp.text)

        # ---------- 后台（TC-ADMIN） ----------
        resp = get(guest, "/admin/", allow_redirects=False)
        case("TC-ADMIN-01", "后台管理", "未登录", "访问 /admin/",
             "302 跳转登录页", f"{resp.status_code} → {resp.headers.get('Location')}",
             resp.status_code == 302 and "/auth/login" in resp.headers.get("Location", ""))

        resp = get(user, "/admin/")
        case("TC-ADMIN-02", "后台管理", "普通用户已登录", "访问 /admin/",
             "403 禁止访问", f"{resp.status_code}", resp.status_code == 403)

        post(admin, "/auth/login", {"username": "admin", "password": "admin123"})
        resp = get(admin, "/admin/")
        case("TC-ADMIN-03", "后台管理", "管理员已登录", "访问后台首页",
             "200 展示统计信息", f"{resp.status_code}，含统计={'用户数' in resp.text}",
             resp.status_code == 200 and "用户数" in resp.text)

        resp = post(admin, f"/admin/appointments/{pending.id}/confirm", allow_redirects=False)
        with app.app_context():
            status = SqlAlchemyAppointmentRepository().get(pending.id).status
        case("TC-ADMIN-04", "后台管理", "预约状态待确认", "管理员点击「确认」",
             "302 返回列表，状态更新为 confirmed",
             f"{resp.status_code}，数据库状态={status}",
             resp.status_code == 302 and status == "confirmed")

        resp = get(admin, "/admin/appointments")
        shows_id_only = "用户" in resp.text and "tester" not in resp.text
        case("TC-ADMIN-05", "后台管理", "管理员已登录", "查看预约管理列表",
             "列表应显示预约人用户名，而非数字 ID",
             f"{resp.status_code}，仅显示数字 ID={shows_id_only}",
             not shows_id_only, note="缺陷 BUG-02：预约管理列表用户列只显示 user_id")

        # ---------- 汇总 ----------
        ok_count = sum(1 for item in RESULTS if item["ok"])
        print(f"\n总计 {len(RESULTS)} 条，通过 {ok_count} 条，失败 {len(RESULTS) - ok_count} 条")
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = OUT_DIR / "functional-results.json"
        out.write_text(
            json.dumps(
                {"total": len(RESULTS), "passed": ok_count, "results": RESULTS},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        print("结果已写入", out)

        md = ["| 编号 | 模块 | 前置条件 | 测试操作 | 预期结果 | 实际结果 | 结论 |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
        for item in RESULTS:
            md.append(
                "| {id} | {module} | {precondition} | {action} | {expected} | {actual} | {verdict} |".format(
                    verdict="通过" if item["ok"] else "**不通过（缺陷）**",
                    **item,
                )
            )
        md_path = OUT_DIR / "functional-results.md"
        md_path.write_text("\n".join(md) + "\n", encoding="utf-8")
        print("Markdown 表格已写入", md_path)
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
