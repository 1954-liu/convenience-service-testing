"""契约式设计（Design by Contract）运行支持。

对应实验三要求 2：「运用契约式设计的思想，明确各类中关键方法的前置条件、
后置条件和不变量，并体现在方法设计中。」

约定：
- 每个关键方法的 docstring 里用 Pre / Post / Invariant 标注契约；
- 方法体开头调用 require() 检查前置条件；
- 方法返回前调用 ensure() 检查后置条件；
- 对象状态用 check_invariant() 在不变量方法中校验。

契约违反抛出独立异常类型，便于测试与上层区分「业务规则不满足」与「程序缺陷」。
"""
from app.services.errors import ServiceError


class ContractError(ServiceError):
    """契约违反基类。"""


class PreconditionError(ContractError):
    """前置条件不满足（调用方传入的参数/状态不合法）。"""


class PostconditionError(ContractError):
    """后置条件不满足（方法自身的输出承诺未兑现，通常意味着实现缺陷）。"""


class InvariantError(ContractError):
    """不变量被破坏（对象处于非法状态）。"""


def require(condition, message, field=None):
    """前置条件断言。"""
    if not condition:
        raise PreconditionError(message, field=field)


def ensure(condition, message, field=None):
    """后置条件断言。"""
    if not condition:
        raise PostconditionError(message, field=field)


def check_invariant(condition, message):
    """不变量断言。"""
    if not condition:
        raise InvariantError(message)
