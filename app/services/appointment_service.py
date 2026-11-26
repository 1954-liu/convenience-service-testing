"""预约服务：容量校验、状态流转与契约式设计。

对应实验三要求：
- 3：预约管理模块的数据结构与规则（时段容量、状态流转）；
- 2：契约式设计（前置条件 / 后置条件 / 不变量，见各方法 docstring 与 require/ensure/check_invariant）；
- 6：表驱动编程（状态迁移表见 app/services/state_machine.py）。
"""
from datetime import datetime

from app.services.contracts import check_invariant, ensure, require
from app.services.repositories import (
    AppointmentRecord,
    AppointmentRepository,
    ServiceRepository,
)
from app.services.state_machine import (
    APPOINTMENT_STATUS,
    STATUS_LABELS,
    can_transition,
    next_status,
)


class AppointmentService:
    """预约管理服务。"""

    def __init__(self, appointment_repo: AppointmentRepository, service_repo: ServiceRepository):
        self._appointments = appointment_repo
        self._services = service_repo

    # ---------------- 创建预约 ----------------

    def create(self, user_id, service_id, slot_start, remark=""):
        """创建一条预约。

        Pre:
            1. user_id 为正整数；
            2. slot_start 为 datetime 且晚于当前时间；
            3. 服务项目存在且处于启用状态；
            4. 该时段的有效预约数小于服务容量。

        Post:
            1. 返回记录已持久化（有主键）且状态为 pending；
            2. 该时段有效预约数 = 创建前的数量 + 1。
        """
        require(isinstance(user_id, int) and user_id > 0, "用户 ID 非法。", field="user_id")
        require(isinstance(slot_start, datetime), "预约时段格式非法。", field="slot_start")
        require(slot_start > datetime.now(), "预约时段必须晚于当前时间。", field="slot_start")

        service = self._services.get(service_id)
        require(service is not None, "服务项目不存在。", field="service_id")
        require(service.is_active, "服务项目已下架，无法预约。", field="service_id")

        before = self._appointments.count_active_in_slot(service_id, slot_start)
        require(
            before < service.capacity_per_slot,
            f"该时段已满（{before}/{service.capacity_per_slot}），请选择其他时段。",
            field="slot_start",
        )

        record = self._appointments.add(
            AppointmentRecord(
                user_id=user_id,
                service_id=service_id,
                slot_start=slot_start,
                status="pending",
                remark=remark,
            )
        )

        after = self._appointments.count_active_in_slot(service_id, slot_start)
        ensure(after == before + 1, "预约创建后，该时段占用数未正确增加。")
        ensure(record.id is not None, "预约未能持久化（缺少主键）。")
        self._assert_invariants(record)
        return record

    # ---------------- 状态流转 ----------------

    def cancel(self, appointment_id):
        """取消预约（取消前预约时段不能已开始）。"""
        return self._transit(appointment_id, "cancel", extra_precondition=self._ensure_not_started)

    def confirm(self, appointment_id):
        """确认预约（pending → confirmed）。"""
        return self._transit(appointment_id, "confirm")

    def complete(self, appointment_id):
        """完成预约（confirmed → completed）。"""
        return self._transit(appointment_id, "complete")

    def _transit(self, appointment_id, action, extra_precondition=None):
        """按表驱动状态机执行一次状态迁移（所有迁移动作共用此流程）。"""
        record = self._appointments.get(appointment_id)
        require(record is not None, "预约不存在。", field="appointment_id")
        require(
            can_transition(record.status, action),
            f"预约状态「{STATUS_LABELS.get(record.status, record.status)}」"
            f"不允许执行动作「{action}」。",
            field="status",
        )
        if extra_precondition is not None:
            extra_precondition(record)

        expected = next_status(record.status, action)
        updated = self._appointments.update_status(appointment_id, expected)
        ensure(updated is not None and updated.status == expected, "预约状态更新失败。")
        self._assert_invariants(updated)
        return updated

    @staticmethod
    def _ensure_not_started(record):
        require(record.slot_start > datetime.now(), "预约时段已开始，无法取消。", field="slot_start")

    # ---------------- 不变量 ----------------

    @staticmethod
    def _assert_invariants(record):
        """预约记录不变量：已持久化、状态合法、时段非空。"""
        check_invariant(record.id is not None, "预约记录必须已持久化。")
        check_invariant(record.status in APPOINTMENT_STATUS, f"预约状态非法：{record.status}")
        check_invariant(record.slot_start is not None, "预约时段不能为空。")

    # ---------------- 查询 ----------------

    def list_by_user(self, user_id):
        """查询某用户的全部预约。"""
        require(isinstance(user_id, int) and user_id > 0, "用户 ID 非法。", field="user_id")
        return self._appointments.list_by_user(user_id)
