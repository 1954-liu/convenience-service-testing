"""表驱动状态机单元测试。"""
import pytest

from app.services.state_machine import (
    APPOINTMENT_STATUS,
    SERVICE_CATEGORIES,
    STATUS_LABELS,
    TransitionError,
    assert_status,
    can_transition,
    category_label,
    next_status,
)


@pytest.mark.parametrize(
    "current, action, expected",
    [
        ("pending", "confirm", "confirmed"),
        ("pending", "cancel", "cancelled"),
        ("confirmed", "complete", "completed"),
        ("confirmed", "cancel", "cancelled"),
    ],
)
def test_valid_transition(current, action, expected):
    assert can_transition(current, action) is True
    assert next_status(current, action) == expected


@pytest.mark.parametrize(
    "current, action",
    [
        ("cancelled", "cancel"),
        ("cancelled", "confirm"),
        ("completed", "complete"),
        ("completed", "cancel"),
        ("pending", "complete"),
        ("pending", "unknown"),
    ],
)
def test_invalid_transition(current, action):
    assert can_transition(current, action) is False
    with pytest.raises(TransitionError):
        next_status(current, action)


def test_status_labels_cover_all_statuses():
    assert set(STATUS_LABELS) == set(APPOINTMENT_STATUS)


def test_assert_status_rejects_unknown():
    with pytest.raises(TransitionError):
        assert_status("closed")


def test_assert_status_accepts_known():
    assert assert_status("pending") == "pending"


def test_category_label_known_and_unknown():
    assert category_label("medical") == "医疗健康"
    assert category_label("不存在的分类") == SERVICE_CATEGORIES["other"]
