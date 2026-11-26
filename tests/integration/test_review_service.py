"""评价服务测试（构造实验五重构后补充）。

重构把「仅已完成可评价、只能评价自己的、一预约一评价、评分与内容范围」
从路由下沉到 ReviewService，本文件为这些规则补上回归测试。
"""
from datetime import datetime, timedelta

import pytest

from app.services.contracts import PreconditionError
from app.services.repositories import AppointmentRecord, ServiceRecord, UserAccount
from app.services.review_service import ReviewService
from app.services.sql_repositories import (
    SqlAlchemyAppointmentRepository,
    SqlAlchemyReviewRepository,
    SqlAlchemyServiceRepository,
    SqlAlchemyUserRepository,
)


@pytest.fixture
def review_service(app):
    return ReviewService(SqlAlchemyReviewRepository(), SqlAlchemyAppointmentRepository())


@pytest.fixture
def user(app):
    return SqlAlchemyUserRepository().add(
        UserAccount(username="zhangsan", email="zs@example.com", phone="13800138000", password_hash="h")
    )


@pytest.fixture
def other_user(app):
    return SqlAlchemyUserRepository().add(
        UserAccount(username="lisi", email="ls@example.com", phone="13900139000", password_hash="h")
    )


@pytest.fixture
def service_item(app):
    return SqlAlchemyServiceRepository().add(
        ServiceRecord(name="身份证办理", category="government")
    )


def make_appointment(user, service_item, status="completed"):
    return SqlAlchemyAppointmentRepository().add(
        AppointmentRecord(
            user_id=user.id,
            service_id=service_item.id,
            slot_start=datetime.now() + timedelta(days=1),
            status=status,
        )
    )


# ---------------- 正常提交 ----------------

def test_submit_success_and_trim_content(review_service, user, service_item):
    appointment = make_appointment(user, service_item)
    saved = review_service.submit(user.id, appointment.id, 5, "  办理很快  ")

    assert saved.id is not None
    assert saved.rating == 5
    assert saved.content == "办理很快"          # 首尾空白被去除
    assert saved.appointment_id == appointment.id


def test_list_by_service(review_service, user, service_item):
    appointment = make_appointment(user, service_item)
    review_service.submit(user.id, appointment.id, 4, "还不错")
    records = review_service.list_by_service(service_item.id)
    assert len(records) == 1
    assert records[0].rating == 4


def test_ensure_submittable_passes_for_valid(review_service, user, service_item):
    appointment = make_appointment(user, service_item)
    assert review_service.ensure_submittable(user.id, appointment.id).id == appointment.id


# ---------------- 前置条件 ----------------

def test_rejects_not_completed(review_service, user, service_item):
    appointment = make_appointment(user, service_item, status="pending")
    with pytest.raises(PreconditionError) as exc:
        review_service.submit(user.id, appointment.id, 5, "很好")
    assert "只有已完成的预约才能评价" in exc.value.message


def test_rejects_other_users_appointment(review_service, other_user, user, service_item):
    appointment = make_appointment(user, service_item)
    with pytest.raises(PreconditionError) as exc:
        review_service.submit(other_user.id, appointment.id, 5, "很好")
    assert "只能评价自己的预约" in exc.value.message


def test_rejects_duplicate_review(review_service, user, service_item):
    appointment = make_appointment(user, service_item)
    review_service.submit(user.id, appointment.id, 5, "很好")
    with pytest.raises(PreconditionError) as exc:
        review_service.submit(user.id, appointment.id, 3, "再评一次")
    assert "已经评价过了" in exc.value.message


def test_rejects_missing_appointment(review_service, user):
    with pytest.raises(PreconditionError):
        review_service.submit(user.id, 9999, 5, "很好")


@pytest.mark.parametrize("rating", [0, 6, -1, "abc", None])
def test_rejects_invalid_rating(review_service, user, service_item, rating):
    appointment = make_appointment(user, service_item)
    with pytest.raises(PreconditionError) as exc:
        review_service.submit(user.id, appointment.id, rating, "很好")
    assert "评分必须在 1-5 之间" in exc.value.message


@pytest.mark.parametrize("content", ["", "   ", "x" * 201])
def test_rejects_invalid_content(review_service, user, service_item, content):
    appointment = make_appointment(user, service_item)
    with pytest.raises(PreconditionError) as exc:
        review_service.submit(user.id, appointment.id, 5, content)
    assert "评价内容长度" in exc.value.message
