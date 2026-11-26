"""集成测试：模块接口与协作（测试实验三）。

按《软件质量保证与测试》实验三要求的四个集成点组织：
1. 用户管理 → 在线预约：登录态传递
2. 服务查询 → 在线预约：服务项目信息传递
3. 在线预约 → 后台管理：预约记录提交与状态回传
4. 后台管理 → 反馈评价：完成预约后触发评价资格
另覆盖参数缺失、数据不存在、权限不足、CSRF 校验等异常接口分支。
"""
from datetime import datetime, timedelta

import pytest
from werkzeug.security import generate_password_hash

from app.services.repositories import AppointmentRecord, ServiceRecord, UserAccount
from app.services.sql_repositories import (
    SqlAlchemyAppointmentRepository,
    SqlAlchemyReviewRepository,
    SqlAlchemyServiceRepository,
    SqlAlchemyUserRepository,
)

SLOT_FORMAT = "%Y-%m-%dT%H:%M"


@pytest.fixture
def app_with_data(app):
    user_repo = SqlAlchemyUserRepository()
    user_repo.add(
        UserAccount(username="zhangsan", email="zs@example.com", phone="13800138000",
                    password_hash=generate_password_hash("abc123"))
    )
    user_repo.add(
        UserAccount(username="lisi", email="ls@example.com", phone="13900139000",
                    password_hash=generate_password_hash("abc123"))
    )
    user_repo.add(
        UserAccount(username="admin", email="admin@example.com", phone="13800000000",
                    password_hash=generate_password_hash("admin123"), is_admin=True)
    )
    service_repo = SqlAlchemyServiceRepository()
    service_repo.add(ServiceRecord(name="身份证办理", category="government",
                                   capacity_per_slot=10, duration_minutes=30))
    service_repo.add(ServiceRecord(name="社区体检", category="medical",
                                   capacity_per_slot=2, duration_minutes=45))
    service_repo.add(ServiceRecord(name="已下架服务", category="other", is_active=False))
    return app


@pytest.fixture
def client(app_with_data):
    return app_with_data.test_client()


def login(client, username="zhangsan", password="abc123"):
    return client.post("/auth/login", data={"username": username, "password": password})


def logout(client):
    client.get("/auth/logout")


def future(hours=24):
    return datetime.now() + timedelta(hours=hours)


def slot_text(moment):
    return moment.strftime(SLOT_FORMAT)


def service_by_name(name):
    return next(item for item in SqlAlchemyServiceRepository().search("") if item.name == name)


def account(username):
    return SqlAlchemyUserRepository().find_by_username(username)


def create_appointment_at(user_id, service_id, slot, status="pending"):
    return SqlAlchemyAppointmentRepository().add(
        AppointmentRecord(user_id=user_id, service_id=service_id, slot_start=slot, status=status)
    )


def create_appointment(user_id, service_id, status="pending", hours=24):
    return create_appointment_at(user_id, service_id, future(hours), status)


# =========================================================
# 集成点 1：用户管理 → 在线预约（登录态传递）
# =========================================================

def test_i1_anonymous_cannot_reach_appointment(client):
    resp = client.get("/appointments/")
    assert resp.status_code == 302
    assert "/auth/login" in resp.headers["Location"]
    assert "next=" in resp.headers["Location"]


def test_i1_login_state_passed_to_appointment(client):
    login(client)
    resp = client.post(
        "/appointments/new",
        data={"service_id": service_by_name("身份证办理").id, "slot_start": slot_text(future())},
    )
    assert resp.status_code == 302
    records = SqlAlchemyAppointmentRepository().list_by_user(account("zhangsan").id)
    assert len(records) == 1
    assert records[0].user_id == account("zhangsan").id


def test_i1_deactivated_user_cannot_obtain_login_state(client, app_with_data):
    """用户被停用后：不能重新登录，且 user_loader 不再返回该用户。

    说明：测试 fixture 在应用上下文中运行，同一 g 会跨请求复用，
    因此这里不验证「已登录会话立即失效」，而是验证「停用后无法获得登录态」这一接口行为。
    """
    zhangsan = account("zhangsan")
    zhangsan.is_active = False
    SqlAlchemyUserRepository().update(zhangsan)

    fresh = app_with_data.test_client()
    resp = fresh.post("/auth/login", data={"username": "zhangsan", "password": "abc123"})
    assert resp.status_code == 200
    assert "已被停用".encode() in resp.data
    assert app_with_data.login_manager._user_callback(str(zhangsan.id)) is None


def test_i1_cannot_cancel_other_users_appointment(client):
    lisi = account("lisi")
    record = create_appointment(lisi.id, service_by_name("身份证办理").id)
    login(client)
    assert client.post(f"/appointments/{record.id}/cancel").status_code == 404


def test_i1_orphan_appointment_blocked_by_foreign_key(app_with_data):
    """BUG-03 回归：服务层未校验用户存在性，由数据库外键约束兜底。"""
    from sqlalchemy.exc import IntegrityError

    from app.extensions import db

    with pytest.raises(IntegrityError):
        create_appointment_at(99999, service_by_name("身份证办理").id, future())
    db.session.rollback()


# =========================================================
# 集成点 2：服务查询 → 在线预约（服务信息传递）
# =========================================================

def test_i2_service_detail_preselects_service(client):
    login(client)
    service = service_by_name("社区体检")
    resp = client.get(f"/appointments/new?service_id={service.id}")
    assert resp.status_code == 200
    options = [f'selected value="{service.id}"', f'value="{service.id}" selected']
    assert any(mark in resp.text for mark in options)


def test_i2_appointment_uses_service_duration(client):
    login(client)
    service = service_by_name("社区体检")          # 时长 45 分钟
    slot = future()
    client.post("/appointments/new", data={"service_id": service.id, "slot_start": slot_text(slot)})
    record = SqlAlchemyAppointmentRepository().list_by_service(service.id)[0]
    assert record.slot_start == slot.replace(second=0, microsecond=0)
    assert record.slot_end == record.slot_start + timedelta(minutes=45)


def test_i2_inactive_service_not_searchable(client):
    assert "已下架服务".encode() not in client.get("/services/").data


def test_i2_inactive_service_cannot_be_booked(client):
    """已下架服务：既不出现在预约下拉选项中，即使伪造 id 提交也会被表单拦截。"""
    login(client)
    inactive = next(item for item in SqlAlchemyServiceRepository().list_all() if item.name == "已下架服务")
    resp = client.post(
        "/appointments/new", data={"service_id": inactive.id, "slot_start": slot_text(future())}
    )
    assert resp.status_code == 200
    assert "is-invalid".encode() in resp.data


def test_i2_unknown_service_rejected(client):
    """不存在的服务 ID 在表单选择层即被拒绝（不会进入业务服务）。"""
    login(client)
    resp = client.post(
        "/appointments/new", data={"service_id": 99999, "slot_start": slot_text(future())}
    )
    assert resp.status_code == 200
    assert "is-invalid".encode() in resp.data
    assert SqlAlchemyAppointmentRepository().list_by_user(account("zhangsan").id) == []


# =========================================================
# 集成点 3：在线预约 → 后台管理（预约记录提交与状态回传）
# =========================================================

def test_i3_new_appointment_visible_in_admin(client):
    login(client)
    client.post(
        "/appointments/new",
        data={"service_id": service_by_name("身份证办理").id, "slot_start": slot_text(future())},
    )
    logout(client)
    login(client, "admin", "admin123")
    page = client.get("/admin/appointments")
    assert "身份证办理".encode() in page.data
    assert "zhangsan".encode() in page.data        # 修复 BUG-02 后应显示用户名


def test_i3_admin_confirm_reflected_to_user(client):
    login(client)
    client.post(
        "/appointments/new",
        data={"service_id": service_by_name("身份证办理").id, "slot_start": slot_text(future())},
    )
    record = SqlAlchemyAppointmentRepository().list_by_user(account("zhangsan").id)[0]

    logout(client)
    login(client, "admin", "admin123")
    assert client.post(f"/admin/appointments/{record.id}/confirm").status_code == 302

    logout(client)
    login(client)
    assert "已确认".encode() in client.get("/appointments/").data


def test_i3_admin_complete_unlocks_review(client):
    zhangsan = account("zhangsan")
    record = create_appointment(zhangsan.id, service_by_name("身份证办理").id, status="confirmed")

    login(client, "admin", "admin123")
    client.post(f"/admin/appointments/{record.id}/complete")
    logout(client)

    login(client)
    resp = client.get(f"/reviews/new/{record.id}")
    assert resp.status_code == 200
    assert "提交评价".encode() in resp.data


def test_i3_admin_cancel_frees_capacity(client):
    service = service_by_name("社区体检")
    slot = future(48)
    record = create_appointment_at(account("zhangsan").id, service.id, slot)
    appointment_repo = SqlAlchemyAppointmentRepository()
    assert appointment_repo.count_active_in_slot(service.id, slot) == 1

    login(client, "admin", "admin123")
    client.post(f"/admin/appointments/{record.id}/cancel")

    assert appointment_repo.count_active_in_slot(service.id, slot) == 0
    assert appointment_repo.get(record.id).status == "cancelled"


# =========================================================
# 集成点 4：后台管理 → 反馈评价（评价资格与回传）
# =========================================================

def test_i4_review_visible_on_service_detail(client):
    zhangsan = account("zhangsan")
    service = service_by_name("身份证办理")
    record = create_appointment(zhangsan.id, service.id, status="completed")

    login(client)
    client.post(f"/reviews/new/{record.id}", data={"rating": 5, "content": "服务很好，效率高"})
    assert "服务很好，效率高".encode() in client.get(f"/services/{service.id}").data


def test_i4_review_requires_completed_status(client):
    zhangsan = account("zhangsan")
    record = create_appointment(zhangsan.id, service_by_name("身份证办理").id, status="pending")
    login(client)
    resp = client.get(f"/reviews/new/{record.id}", follow_redirects=True)
    assert "只有已完成的预约才能评价".encode() in resp.data


def test_i4_duplicate_review_rejected(client):
    zhangsan = account("zhangsan")
    record = create_appointment(zhangsan.id, service_by_name("身份证办理").id, status="completed")
    login(client)
    client.post(f"/reviews/new/{record.id}", data={"rating": 5, "content": "第一次评价"})
    resp = client.post(f"/reviews/new/{record.id}", data={"rating": 3, "content": "第二次评价"})
    assert resp.status_code == 200
    assert "已经评价过了".encode() in resp.data
    assert SqlAlchemyReviewRepository().get_by_appointment(record.id).rating == 5


def test_i4_cannot_review_other_users_appointment(client):
    lisi = account("lisi")
    record = create_appointment(lisi.id, service_by_name("身份证办理").id, status="completed")
    login(client)
    assert client.get(f"/reviews/new/{record.id}").status_code == 404


# =========================================================
# 异常接口分支：参数缺失 / 数据不存在 / 权限不足 / CSRF
# =========================================================

def test_e1_missing_parameter_rejected(client):
    login(client)
    resp = client.post("/appointments/new", data={"slot_start": slot_text(future())})
    assert resp.status_code == 200
    assert "is-invalid".encode() in resp.data


def test_e2_missing_service_returns_404(client):
    assert client.get("/services/99999").status_code == 404


def test_e3_normal_user_forbidden_from_admin(client):
    login(client)
    assert client.get("/admin/").status_code == 403


def test_e4_anonymous_redirected_from_admin(client):
    resp = client.get("/admin/")
    assert resp.status_code == 302
    assert "/auth/login" in resp.headers["Location"]


def test_e5_csrf_required_when_enabled(app_with_data):
    app_with_data.config["WTF_CSRF_ENABLED"] = True
    csrf_client = app_with_data.test_client()
    resp = csrf_client.post("/auth/login", data={"username": "zhangsan", "password": "abc123"})
    assert resp.status_code == 400
