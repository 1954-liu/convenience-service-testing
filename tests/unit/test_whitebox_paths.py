"""白盒测试：按基本路径设计覆盖用例（测试实验二）。

被测单元：
1. `app.services.validators.validate_username` —— 5 个判定节点，圈复杂度 V(G)=6；
2. `app.services.appointment_service.AppointmentService.create` —— 6 个前置判定，圈复杂度 V(G)=7。

设计思路：为两个单元各画出程序流程图，确定判定节点与独立路径，逐条路径设计用例；
对含 `and` 的复合条件再单独做条件覆盖（每个原子条件取真/取假）。
用例前的注释标明覆盖的路径编号，便于与文档中的路径表一一对应。

为了让 create 的路径测试成为真正的单元测试，本文件用两个内存假仓储（Fake）替代数据库，
不依赖 Flask 应用上下文与真实数据库。
"""
from dataclasses import replace
from datetime import datetime, timedelta

import pytest

from app.services.appointment_service import AppointmentService
from app.services.contracts import PostconditionError, PreconditionError
from app.services.errors import ValidationError
from app.services.repositories import (
    AppointmentRecord,
    AppointmentRepository,
    ServiceRecord,
    ServiceRepository,
)
from app.services.validators import validate_username


# ---------------- 单元测试替身 ----------------

class FakeServiceRepository(ServiceRepository):
    """服务项目仓储的内存假实现。"""

    def __init__(self, services):
        self._services = {item.id: item for item in services}

    def get(self, service_id):
        return self._services.get(service_id)

    def add(self, record):
        raise NotImplementedError

    def list_all(self):
        return list(self._services.values())

    def search(self, keyword=""):
        return list(self._services.values())


class FakeAppointmentRepository(AppointmentRepository):
    """预约仓储的内存假实现。"""

    def __init__(self, fail_on_add=False):
        self._rows = {}
        self._next_id = 1
        self._fail_on_add = fail_on_add

    def add(self, record):
        if self._fail_on_add:
            return replace(record, id=None)          # 模拟「未落库」
        saved = replace(record, id=self._next_id)
        self._rows[self._next_id] = saved
        self._next_id += 1
        return saved

    def get(self, appointment_id):
        return self._rows.get(appointment_id)

    def list_by_user(self, user_id):
        return [item for item in self._rows.values() if item.user_id == user_id]

    def list_by_service(self, service_id):
        return [item for item in self._rows.values() if item.service_id == service_id]

    def count_active_in_slot(self, service_id, slot_start):
        return sum(
            1
            for item in self._rows.values()
            if item.service_id == service_id
            and item.slot_start == slot_start
            and item.status in ("pending", "confirmed")
        )

    def add_within_capacity(self, record, capacity):
        """与 SQL 实现语义一致：容量已满返回 None，否则插入。"""
        if self.count_active_in_slot(record.service_id, record.slot_start) >= capacity:
            return None
        return self.add(record)

    def update_status(self, appointment_id, status):
        row = self._rows.get(appointment_id)
        if row is None:
            return None
        updated = replace(row, status=status)
        self._rows[appointment_id] = updated
        return updated

    def list_all(self):
        return list(self._rows.values())


def future(hours=24):
    return datetime.now() + timedelta(hours=hours)


def make_service(capacity=2, active=True, service_id=1):
    return ServiceRecord(
        id=service_id, name="测试服务", category="life", capacity_per_slot=capacity, is_active=active
    )


def make_service_unit(capacity=2, active=True, fail_on_add=False):
    service = make_service(capacity, active)
    appointment_repo = FakeAppointmentRepository(fail_on_add=fail_on_add)
    unit = AppointmentService(appointment_repo, FakeServiceRepository([service]))
    return unit, appointment_repo, service


# =========================================================
# 一、validate_username：V(G) = 5 判定 + 1 = 6，6 条独立路径
# =========================================================

def test_username_path1_empty():
    """路径 1：空值 → 抛「不能为空」。"""
    with pytest.raises(ValidationError) as exc:
        validate_username("")
    assert "不能为空" in exc.value.message


def test_username_path2_too_short():
    """路径 2：长度 < 3 → 抛「不能少于」。"""
    with pytest.raises(ValidationError) as exc:
        validate_username("ab")
    assert "不能少于" in exc.value.message


def test_username_path3_too_long():
    """路径 3：长度 > 20 → 抛「不能超过」。"""
    with pytest.raises(ValidationError) as exc:
        validate_username("a" * 21)
    assert "不能超过" in exc.value.message


def test_username_path4_not_alpha_start():
    """路径 4：首字符非字母 → 抛「必须字母开头」。"""
    with pytest.raises(ValidationError) as exc:
        validate_username("1abc")
    assert "字母开头" in exc.value.message


def test_username_path5_invalid_charset():
    """路径 5：字符集不合法 → 抛「只能包含」。"""
    with pytest.raises(ValidationError) as exc:
        validate_username("ab-c")
    assert "只能包含" in exc.value.message


def test_username_path6_all_pass():
    """路径 6：全部判定为假 → 返回规范值。"""
    assert validate_username("  zhangsan  ") == "zhangsan"


# =========================================================
# 二、AppointmentService.create：V(G) = 6 判定 + 1 = 7，7 条独立路径
# =========================================================

def test_create_path1_invalid_user_id():
    """路径 1：user_id 非法 → PreconditionError（判定 1 为真）。"""
    unit, _, service = make_service_unit()
    with pytest.raises(PreconditionError):
        unit.create(0, service.id, future())


def test_create_path2_invalid_slot_type():
    """路径 2：slot_start 非 datetime → PreconditionError（判定 2 为真）。"""
    unit, _, service = make_service_unit()
    with pytest.raises(PreconditionError):
        unit.create(1, service.id, "2030-01-01 09:00")


def test_create_path3_past_slot():
    """路径 3：时段早于当前时间 → PreconditionError（判定 3 为真）。"""
    unit, _, service = make_service_unit()
    with pytest.raises(PreconditionError) as exc:
        unit.create(1, service.id, datetime.now() - timedelta(hours=1))
    assert "晚于当前时间" in exc.value.message


def test_create_path4_service_missing():
    """路径 4：服务不存在 → PreconditionError（判定 4 为真）。"""
    unit, _, _ = make_service_unit()
    with pytest.raises(PreconditionError) as exc:
        unit.create(1, 999, future())
    assert "服务项目不存在" in exc.value.message


def test_create_path5_service_inactive():
    """路径 5：服务已下架 → PreconditionError（判定 5 为真）。"""
    unit, _, service = make_service_unit(active=False)
    with pytest.raises(PreconditionError) as exc:
        unit.create(1, service.id, future())
    assert "下架" in exc.value.message


def test_create_path6_slot_full():
    """路径 6：时段已满 → PreconditionError（判定 6 为真）。"""
    unit, _, service = make_service_unit(capacity=1)
    slot = future()
    unit.create(1, service.id, slot)
    with pytest.raises(PreconditionError) as exc:
        unit.create(2, service.id, slot)
    assert "已满" in exc.value.message


def test_create_path7_success():
    """路径 7：全部判定为假 → 创建成功并满足后置条件。"""
    unit, repo, service = make_service_unit(capacity=2)
    slot = future()
    record = unit.create(1, service.id, slot, remark="白盒路径 7")

    assert record.id is not None
    assert record.status == "pending"
    assert record.remark == "白盒路径 7"
    assert repo.count_active_in_slot(service.id, slot) == 1


def test_create_postcondition_violation_detected():
    """后置条件覆盖：仓储未真正落库时应触发 PostconditionError。"""
    unit, _, service = make_service_unit(fail_on_add=True)
    with pytest.raises(PostconditionError):
        unit.create(1, service.id, future())


# =========================================================
# 三、条件覆盖：复合条件 (isinstance(user_id, int) and user_id > 0)
# =========================================================

@pytest.mark.parametrize(
    "user_id, describe",
    [
        (0, "整数但不大于 0：条件 1 真、条件 2 假"),
        (-5, "整数但为负数：条件 1 真、条件 2 假"),
        ("5", "字符串：条件 1 假（短路，条件 2 不求值）"),
        (None, "None：条件 1 假（短路）"),
    ],
)
def test_create_condition_coverage_user_id(user_id, describe):
    unit, _, service = make_service_unit()
    with pytest.raises(PreconditionError):
        unit.create(user_id, service.id, future())


def test_create_condition_accepts_valid_user_id():
    """对照：两个原子条件都为真时不再抛前置条件异常。"""
    unit, _, service = make_service_unit()
    assert unit.create(1, service.id, future()).user_id == 1
