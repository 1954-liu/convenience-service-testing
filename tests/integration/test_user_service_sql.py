"""验证「持久化实现可替换」：UserService 换成 SQLAlchemy 仓储后业务代码零修改。

实验二使用 InMemoryUserRepository，实验三新增 SqlAlchemyUserRepository 实现同一抽象接口；
本文件用完全相同的业务调用方式跑一遍，证明开闭原则（对扩展开放、对修改关闭）。
"""
import pytest

from app.services.errors import ConflictError
from app.services.sql_repositories import SqlAlchemyUserRepository
from app.services.user_service import UserService

VALID = {
    "username": "zhangsan",
    "password": "abc123",
    "email": "zs@example.com",
    "phone": "13800138000",
}


@pytest.fixture
def service(app):
    return UserService(SqlAlchemyUserRepository())


# ---------------- 注册与认证 ----------------

def test_register_and_authenticate_with_sql_repository(service):
    account = service.register(dict(VALID))
    assert account.id is not None
    assert account.password_hash != VALID["password"]

    assert service.authenticate("zhangsan", "abc123") is not None
    assert service.authenticate("zhangsan", "wrong1") is None
    assert service.authenticate("nobody", "abc123") is None


def test_register_rejects_duplicate_username_with_sql_repository(service):
    service.register(dict(VALID))
    with pytest.raises(ConflictError):
        service.register(dict(VALID, email="other@example.com"))


def test_register_rejects_duplicate_email_with_sql_repository(service):
    service.register(dict(VALID))
    with pytest.raises(ConflictError):
        service.register(dict(VALID, username="lisi", phone="13900139000"))


# ---------------- 资料维护与删除 ----------------

def test_update_profile(service):
    account = service.register(dict(VALID))
    updated = service.update_profile(account.id, {"phone": "13900139000"})
    assert updated.phone == "13900139000"


def test_update_profile_rejects_taken_email(service):
    service.register(dict(VALID))
    second = service.register(
        dict(VALID, username="lisi", email="ls@example.com", phone="13900139000")
    )
    with pytest.raises(ConflictError):
        service.update_profile(second.id, {"email": "zs@example.com"})


def test_deactivate_then_authenticate_fails(service):
    account = service.register(dict(VALID))
    assert service.deactivate(account.id).is_active is False
    assert service.authenticate("zhangsan", "abc123") is None


def test_delete_user(service):
    account = service.register(dict(VALID))
    assert service.delete(account.id) is True
    assert service.get(account.id) is None


def test_list_all_users(service):
    service.register(dict(VALID))
    service.register(dict(VALID, username="lisi", email="ls@example.com", phone="13900139000"))
    assert [u.username for u in service.list_all()] == ["zhangsan", "lisi"]
