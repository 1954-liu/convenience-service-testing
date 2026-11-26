"""数据访问层测试：用户仓储的增删改查（SQLAlchemy 实现）。"""
import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.services.repositories import UserAccount
from app.services.sql_repositories import SqlAlchemyUserRepository


@pytest.fixture
def repo(app):
    return SqlAlchemyUserRepository()


def make_account(username="zhangsan", email="zs@example.com", phone="13800138000", password_hash="hashed"):
    return UserAccount(username=username, email=email, phone=phone, password_hash=password_hash)


# ---------------- 新增 ----------------

def test_add_assigns_id_and_counts(repo):
    account = repo.add(make_account())
    assert account.id is not None
    assert repo.count() == 1


def test_add_persists_all_fields(repo):
    account = repo.add(make_account())
    stored = repo.get(account.id)
    assert stored.username == "zhangsan"
    assert stored.email == "zs@example.com"
    assert stored.phone == "13800138000"
    assert stored.password_hash == "hashed"
    assert stored.is_active is True


# ---------------- 查询 ----------------

def test_find_by_username_is_case_insensitive(repo):
    repo.add(make_account())
    assert repo.find_by_username("ZhangSan") is not None
    assert repo.find_by_username("nobody") is None


def test_find_by_email_is_case_insensitive(repo):
    repo.add(make_account())
    assert repo.find_by_email("ZS@Example.COM") is not None
    assert repo.find_by_email("nobody@example.com") is None


def test_get_returns_none_for_missing(repo):
    assert repo.get(999) is None


def test_list_all_sorted_by_id(repo):
    repo.add(make_account())
    repo.add(make_account(username="lisi", email="ls@example.com", phone="13900139000"))
    accounts = repo.list_all()
    assert [a.username for a in accounts] == ["zhangsan", "lisi"]


# ---------------- 修改 ----------------

def test_update_changes_fields(repo):
    account = repo.add(make_account())
    account.email = "new@example.com"
    account.phone = "13900139000"
    updated = repo.update(account)
    assert updated.email == "new@example.com"
    assert updated.phone == "13900139000"
    stored = repo.get(account.id)
    assert stored.email == "new@example.com"


def test_update_missing_returns_none(repo):
    account = make_account()
    account.id = 999
    assert repo.update(account) is None


# ---------------- 删除 ----------------

def test_delete_removes_user(repo):
    account = repo.add(make_account())
    assert repo.delete(account.id) is True
    assert repo.get(account.id) is None
    assert repo.count() == 0


def test_delete_missing_returns_false(repo):
    assert repo.delete(999) is False


# ---------------- 约束 ----------------

def test_duplicate_username_violates_unique_constraint(repo):
    repo.add(make_account())
    with pytest.raises(IntegrityError):
        repo.add(make_account(email="other@example.com"))
    db.session.rollback()


def test_duplicate_email_violates_unique_constraint(repo):
    repo.add(make_account())
    with pytest.raises(IntegrityError):
        repo.add(make_account(username="lisi", phone="13900139000"))
    db.session.rollback()
