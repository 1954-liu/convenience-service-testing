"""用户管理模块核心业务单元测试（TDD：先写测试，再写实现）。

模块：用户管理（注册校验、唯一性、密码哈希、登录认证）。
"""
import pytest
from werkzeug.security import check_password_hash

from app.services.errors import ConflictError, ValidationErrors
from app.services.repositories import InMemoryUserRepository
from app.services.user_service import UserService

VALID = {
    "username": "zhangsan",
    "password": "abc123",
    "email": "zs@example.com",
    "phone": "13800138000",
}


@pytest.fixture
def repo():
    return InMemoryUserRepository()


@pytest.fixture
def service(repo):
    return UserService(repo)


# ---------------- 注册：TC-REG-01 ~ TC-REG-06 ----------------

def test_register_creates_account(service, repo):
    account = service.register(dict(VALID))
    assert account.id == 1
    assert account.username == "zhangsan"
    assert account.email == "zs@example.com"
    assert account.phone == "13800138000"
    assert account.is_active is True
    assert repo.count() == 1
    assert account.password_hash != VALID["password"]
    assert check_password_hash(account.password_hash, VALID["password"])


def test_register_rejects_duplicate_username(service):
    service.register(dict(VALID))
    with pytest.raises(ConflictError) as exc:
        service.register(dict(VALID, email="other@example.com"))
    assert exc.value.field == "username"


def test_register_rejects_duplicate_email_case_insensitive(service):
    service.register(dict(VALID))
    with pytest.raises(ConflictError) as exc:
        service.register(dict(VALID, username="lisi", email="ZS@Example.COM"))
    assert exc.value.field == "email"


def test_register_aggregates_validation_errors(service):
    with pytest.raises(ValidationErrors) as exc:
        service.register({"username": "1", "password": "1", "email": "bad", "phone": "123"})
    fields = {e.field for e in exc.value.errors}
    assert {"username", "password", "email", "phone"} <= fields


def test_register_trims_and_lowercases(service):
    account = service.register(
        dict(VALID, username="  zhangsan  ", email="  ZS@Example.com  ")
    )
    assert account.username == "zhangsan"
    assert account.email == "zs@example.com"


def test_register_does_not_persist_on_validation_error(service, repo):
    with pytest.raises(ValidationErrors):
        service.register(dict(VALID, password="1"))
    assert repo.count() == 0


def test_register_does_not_persist_on_conflict(service, repo):
    service.register(dict(VALID))
    with pytest.raises(ConflictError):
        service.register(dict(VALID))
    assert repo.count() == 1


# ---------------- 登录认证：TC-AUTH-01 ~ TC-AUTH-04 ----------------

def test_authenticate_success(service):
    service.register(dict(VALID))
    account = service.authenticate("zhangsan", "abc123")
    assert account is not None
    assert account.username == "zhangsan"


def test_authenticate_wrong_password(service):
    service.register(dict(VALID))
    assert service.authenticate("zhangsan", "wrong1") is None


def test_authenticate_unknown_user(service):
    assert service.authenticate("nobody", "abc123") is None


def test_authenticate_inactive_user(service):
    account = service.register(dict(VALID))
    account.is_active = False
    assert service.authenticate("zhangsan", "abc123") is None


# ---------------- 仓储接口可替换性 ----------------

def test_service_depends_on_repository_abstraction(repo):
    """业务代码只依赖 UserRepository 抽象，可注入任意实现（实验三将换 SqlAlchemy 实现）。"""
    from app.services.repositories import UserRepository

    assert isinstance(repo, UserRepository)
