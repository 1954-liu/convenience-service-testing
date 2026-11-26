"""表驱动编程：预约状态流转与服务分类映射。

对应实验三要求 6：「尝试运用表驱动编程的思想，对系统中重复性的条件判断逻辑进行简化。
例如，预约状态流转、服务分类映射等场景可考虑采用表驱动方式实现。」

把「状态 + 动作 → 新状态」的规则集中到 TRANSITIONS 一张表里：
新增状态或调整流转规则时只改表，不需要改任何 if/elif 分支，
避免了散落在多个函数里的散弹式修改。
"""
from app.constants import APPOINTMENT_STATUS
from app.services.errors import ServiceError


class TransitionError(ServiceError):
    """非法的状态迁移。"""


# 可执行的动作
APPOINTMENT_ACTIONS = ("confirm", "cancel", "complete")

# ★ 表驱动核心：{ (当前状态, 动作): 目标状态 }
TRANSITIONS = {
    ("pending", "confirm"): "confirmed",
    ("pending", "cancel"): "cancelled",
    ("confirmed", "complete"): "completed",
    ("confirmed", "cancel"): "cancelled",
}

# 状态显示名（避免在模板里写 if/elif 映射）
STATUS_LABELS = {
    "pending": "待确认",
    "confirmed": "已确认",
    "cancelled": "已取消",
    "completed": "已完成",
}

# 服务分类映射（同样用表驱动，前台展示与后台维护共用一份数据）
SERVICE_CATEGORIES = {
    "life": "生活服务",
    "medical": "医疗健康",
    "government": "政务办事",
    "community": "社区服务",
    "other": "其他",
}


def assert_status(status):
    """校验状态取值是否合法。"""
    if status not in APPOINTMENT_STATUS:
        raise TransitionError(f"非法的预约状态：{status}", field="status")
    return status


def can_transition(current, action):
    """判断在当前状态下是否允许执行某动作。"""
    return (current, action) in TRANSITIONS


def next_status(current, action):
    """返回执行动作后的新状态；非法迁移抛 TransitionError。"""
    assert_status(current)
    try:
        return TRANSITIONS[(current, action)]
    except KeyError:
        raise TransitionError(
            f"预约状态「{STATUS_LABELS.get(current, current)}」不允许执行动作「{action}」。",
            field="status",
        ) from None


def category_label(code):
    """分类代码 → 中文名；未知代码归入「其他」。"""
    return SERVICE_CATEGORIES.get(code, SERVICE_CATEGORIES["other"])
