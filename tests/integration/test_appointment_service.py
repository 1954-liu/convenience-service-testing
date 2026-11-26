"""预约服务集成测试：容量校验、状态流转与契约式设计。

依赖真实数据库环境（测试用内存 SQLite），验证 SQLAlchemy 仓储 + 业务层协作。
"""
from datetime import datetime, timedelta

import pytest

from app.services.appointment_service import AppointmentService
from app.services.contracts import PreconditionError
from app.services.repositories import AppointmentRecord, ServiceRecord, UserAccount
from app.services.sql_repositories import (
    SqlAlchemyAppointmentRepository,
    SqlAlchemyServiceRepository,
    SqlAlchemyUserRepository,
)


def future(hours=24):
    return datetime.now() + timedelta(hours=hours)


@pytest.fixture
def service_repo(app):
    return SqlAlchemyServiceRepository()


@pytest.fixture
def appointment_repo(app):
    return SqlAlchemyAppointmentRepository()


@pytest.fixture
def user_repo(app):
    return SqlAlchemyUserRepository()


@pytest.fixture
def service(appointment_repo, service_repo):
    return AppointmentService(appointment_repo, service_repo)


@pytest.fixture
def user(user_repo):
    return user_repo.add(
        UserAccount(username="zhangsan", email="zs@example.com", phone="13800138000", password_hash="h")
    )


@pytest.fixture
def service_item(service_repo):
    return service_repo.add(
        ServiceRecord(name="身份证办理", category="government", capacity_per_slot=2, duration_minutes=30)
    )


# ---------------- 创建预约 ----------------

def test_create_appointment_succeeds(service, user, service_item, appointment_repo):
    slot = future()
    record = service.create(user.id, service_item.id, slot, remark="请上午办理")

    assert record.id is not None
    assert record.status == "pending"
    assert record.slot_end == slot + timedelta(minutes=30)
    assert appointment_repo.count_active_in_slot(service_item.id, slot) == 1


def test_create_appears_in_user_list(service, user, service_item):
    slot = future()
    record = service.create(user.id, service_item.id, slot)
    records = service.list_by_user(user.id)
    assert [r.id for r in records] == [record.id]


def test_create_rejects_invalid_user_id(service, service_item):
    with pytest.raises(PreconditionError):
        service.create(0, service_item.id, future())


def test_create_rejects_past_slot(service, user, service_item):
    with pytest.raises(PreconditionError) as exc:
        service.create(user.id, service_item.id, datetime.now() - timedelta(hours=1))
    assert "晚于当前时间" in exc.value.message


def test_create_rejects_unknown_service(service, user):
    with pytest.raises(PreconditionError):
        service.create(user.id, 9999, future())


def test_create_rejects_inactive_service(service, user, service_repo):
    item = service_repo.add(ServiceRecord(name="已下架服务", category="other", is_active=False))
    with pytest.raises(PreconditionError) as exc:
        service.create(user.id, item.id, future())
    assert "下架" in exc.value.message


def test_create_rejects_when_slot_full(service, user, service_repo, user_repo):
    item = service_repo.add(ServiceRecord(name="限流服务", category="life", capacity_per_slot=1))
    slot = future()
    service.create(user.id, item.id, slot)

    other = user_repo.add(
        UserAccount(username="lisi", email="ls@example.com", phone="13900139000", password_hash="h")
    )
    with pytest.raises(PreconditionError) as exc:
        service.create(other.id, item.id, slot)
    assert "已满" in exc.value.message


# ---------------- 状态流转 ----------------

def test_cancel_pending_appointment(service, user, service_item, appointment_repo):
    slot = future()
    record = service.create(user.id, service_item.id, slot)

    cancelled = service.cancel(record.id)
    assert cancelled.status == "cancelled"
    assert appointment_repo.count_active_in_slot(service_item.id, slot) == 0


def test_confirm_then_complete(service, user, service_item):
    record = service.create(user.id, service_item.id, future())

    confirmed = service.confirm(record.id)
    assert confirmed.status == "confirmed"

    completed = service.complete(record.id)
    assert completed.status == "completed"


def test_cannot_complete_pending(service, user, service_item):
    record = service.create(user.id, service_item.id, future())
    with pytest.raises(PreconditionError) as exc:
        service.complete(record.id)
    assert "不允许执行动作" in exc.value.message


def test_cannot_cancel_cancelled_twice(service, user, service_item):
    record = service.create(user.id, service_item.id, future())
    service.cancel(record.id)
    with pytest.raises(PreconditionError):
        service.cancel(record.id)


def test_cannot_cancel_started_appointment(service, user, service_item, appointment_repo):
    record = appointment_repo.add(
        AppointmentRecord(
            user_id=user.id,
            service_id=service_item.id,
            slot_start=datetime.now() - timedelta(hours=1),
            status="pending",
        )
    )
    with pytest.raises(PreconditionError) as exc:
        service.cancel(record.id)
    assert "已开始" in exc.value.message


def test_cancel_missing_appointment(service):
    with pytest.raises(PreconditionError):
        service.cancel(9999)


# ---------------- 不变量 ----------------

def test_created_record_satisfies_invariants(service, user, service_item):
    """不变量：已持久化 + 状态合法 + 时段非空。"""
    record = service.create(user.id, service_item.id, future())
    assert record.id is not None
    assert record.status in ("pending", "confirmed", "cancelled", "completed")
    assert record.slot_start is not None
