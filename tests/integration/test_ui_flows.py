"""用户交互集成测试（构造实验四要求 7）。

覆盖：页面渲染、表单提交与校验提示、登录态访问控制、预约与评价流程、后台权限。
使用 Flask 测试客户端，不依赖真实浏览器。
"""
from datetime import datetime, timedelta

import pytest
from werkzeug.security import generate_password_hash

from app.services.repositories import AppointmentRecord, ServiceRecord, UserAccount
from app.services.sql_repositories import (
    SqlAlchemyAppointmentRepository,
    SqlAlchemyServiceRepository,
    SqlAlchemyUserRepository,
)

SLOT_FORMAT = "%Y-%m-%dT%H:%M"


@pytest.fixture
def app_with_data(app):
    """准备两个用户（普通/管理员）与一个服务项目。"""
    user_repo = SqlAlchemyUserRepository()
    user_repo.add(
        UserAccount(
            username="zhangsan",
            email="zs@example.com",
            phone="13800138000",
            password_hash=generate_password_hash("abc123"),
        )
    )
    user_repo.add(
        UserAccount(
            username="admin",
            email="admin@example.com",
            phone="13800000000",
            password_hash=generate_password_hash("admin123"),
            is_admin=True,
        )
    )
    SqlAlchemyServiceRepository().add(
        ServiceRecord(name="身份证办理", category="government", capacity_per_slot=10, duration_minutes=30)
    )
    return app


@pytest.fixture
def client(app_with_data):
    return app_with_data.test_client()


def login(client, username="zhangsan", password="abc123"):
    return client.post("/auth/login", data={"username": username, "password": password})


def future(hours=24):
    return datetime.now() + timedelta(hours=hours)


def slot_text(moment):
    return moment.strftime(SLOT_FORMAT)


def service_id():
    return SqlAlchemyServiceRepository().search("")[0].id


def create_appointment(user_id, status="pending", hours=24):
    return SqlAlchemyAppointmentRepository().add(
        AppointmentRecord(
            user_id=user_id,
            service_id=service_id(),
            slot_start=future(hours),
            status=status,
        )
    )


# ---------------- 页面渲染 ----------------

def test_home_page_renders(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "便民服务系统".encode() in resp.data


def test_service_list_and_detail_render(client):
    assert client.get("/services/").status_code == 200
    resp = client.get(f"/services/{service_id()}")
    assert resp.status_code == 200
    assert "身份证办理".encode() in resp.data


def test_service_search_filters_by_keyword(client):
    assert "身份证办理".encode() in client.get("/services/?q=身份").data
    assert "身份证办理".encode() not in client.get("/services/?q=不存在的服务").data


def test_service_search_rejects_too_long_keyword(client):
    resp = client.get("/services/?q=" + "k" * 51)
    assert resp.status_code == 200
    assert "不能超过 50 个字符".encode() in resp.data


# ---------------- 注册与登录 ----------------

def test_register_success_then_login(client):
    resp = client.post(
        "/auth/register",
        data={
            "username": "lisi",
            "password": "abc123",
            "confirm_password": "abc123",
            "email": "ls@example.com",
            "phone": "13900139000",
        },
    )
    assert resp.status_code == 302
    assert "/auth/login" in resp.headers["Location"]

    resp = client.post("/auth/login", data={"username": "lisi", "password": "abc123"})
    assert resp.status_code == 302
    assert "欢迎回来".encode() in client.get("/").data


def test_register_shows_field_errors(client):
    resp = client.post(
        "/auth/register",
        data={
            "username": "1",
            "password": "1",
            "confirm_password": "2",
            "email": "bad",
            "phone": "123",
        },
    )
    assert resp.status_code == 200
    assert "用户名长度不能少于".encode() in resp.data
    assert "密码长度不能少于".encode() in resp.data


def test_login_with_wrong_password_shows_message(client):
    resp = client.post("/auth/login", data={"username": "zhangsan", "password": "wrong1"})
    assert resp.status_code == 200
    assert "用户名或密码错误".encode() in resp.data


# ---------------- 会话与访问控制 ----------------

def test_appointments_requires_login(client):
    resp = client.get("/appointments/")
    assert resp.status_code == 302
    assert "/auth/login" in resp.headers["Location"]


def test_logout_clears_session(client):
    login(client)
    assert client.get("/appointments/").status_code == 200
    client.get("/auth/logout")
    assert client.get("/appointments/").status_code == 302


# ---------------- 在线预约 ----------------

def test_create_appointment_flow(client):
    login(client)
    resp = client.post(
        "/appointments/new",
        data={"service_id": service_id(), "slot_start": slot_text(future()), "remark": "请上午办理"},
    )
    assert resp.status_code == 302
    page = client.get("/appointments/")
    assert "身份证办理".encode() in page.data
    assert "待确认".encode() in page.data


def test_create_appointment_rejects_past_slot(client):
    login(client)
    resp = client.post(
        "/appointments/new",
        data={"service_id": service_id(), "slot_start": slot_text(datetime.now() - timedelta(hours=2))},
    )
    assert resp.status_code == 200
    assert "必须晚于当前时间".encode() in resp.data


def test_cancel_appointment_flow(client):
    login(client)
    account = SqlAlchemyUserRepository().find_by_username("zhangsan")
    record = create_appointment(account.id)

    resp = client.post(f"/appointments/{record.id}/cancel")
    assert resp.status_code == 302
    assert "已取消".encode() in client.get("/appointments/").data


def test_cannot_cancel_other_users_appointment(client, app_with_data):
    other = SqlAlchemyUserRepository().find_by_username("admin")
    record = create_appointment(other.id)
    login(client)
    assert client.post(f"/appointments/{record.id}/cancel").status_code == 404


# ---------------- 评价 ----------------

def test_review_requires_completed_appointment(client):
    login(client)
    account = SqlAlchemyUserRepository().find_by_username("zhangsan")
    record = create_appointment(account.id, status="pending")

    resp = client.get(f"/reviews/new/{record.id}", follow_redirects=True)
    assert "只有已完成的预约才能评价".encode() in resp.data


def test_review_submission_flow(client):
    login(client)
    account = SqlAlchemyUserRepository().find_by_username("zhangsan")
    record = create_appointment(account.id, status="completed")

    resp = client.post(f"/reviews/new/{record.id}", data={"rating": 5, "content": "办理很快，态度好"})
    assert resp.status_code == 302
    assert "办理很快，态度好".encode() in client.get(f"/services/{service_id()}").data


# ---------------- 后台权限与操作 ----------------

def test_admin_requires_login(client):
    resp = client.get("/admin/")
    assert resp.status_code == 302
    assert "/auth/login" in resp.headers["Location"]


def test_admin_denies_normal_user(client):
    login(client)
    assert client.get("/admin/").status_code == 403


def test_admin_dashboard_renders(client):
    login(client, "admin", "admin123")
    resp = client.get("/admin/")
    assert resp.status_code == 200
    assert "后台管理".encode() in resp.data


def test_admin_confirm_appointment(client):
    account = SqlAlchemyUserRepository().find_by_username("zhangsan")
    record = create_appointment(account.id, status="pending")

    login(client, "admin", "admin123")
    assert client.post(f"/admin/appointments/{record.id}/confirm").status_code == 302
    assert SqlAlchemyAppointmentRepository().get(record.id).status == "confirmed"
