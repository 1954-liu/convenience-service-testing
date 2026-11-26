"""契约式设计运行支持单元测试。"""
import pytest

from app.services.contracts import (
    InvariantError,
    PostconditionError,
    PreconditionError,
    check_invariant,
    ensure,
    require,
)


def test_require_passes_when_true():
    require(True, "不应抛出")


def test_require_raises_precondition_with_field():
    with pytest.raises(PreconditionError) as exc:
        require(False, "前置条件不满足", field="username")
    assert exc.value.field == "username"
    assert exc.value.message == "前置条件不满足"


def test_ensure_raises_postcondition():
    with pytest.raises(PostconditionError):
        ensure(False, "后置条件不满足")


def test_check_invariant_raises():
    with pytest.raises(InvariantError):
        check_invariant(False, "不变量被破坏")


def test_all_contract_errors_are_service_errors():
    from app.services.errors import ServiceError

    for exc_type in (PreconditionError, PostconditionError, InvariantError):
        assert issubclass(exc_type, ServiceError)
