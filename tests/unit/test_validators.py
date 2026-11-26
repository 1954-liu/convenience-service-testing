"""字段校验规则单元测试（TDD：先写测试，再写实现）。

用例按「等价类划分 + 边界值分析」组织，编号与 docs/test-cases.md 对应。
"""
import pytest

from app.services.errors import ValidationError, ValidationErrors
from app.services.validators import (
    validate_email,
    validate_keyword,
    validate_password,
    validate_phone,
    validate_registration,
    validate_username,
)


def assert_field_error(field, func, value, keyword=None):
    """断言校验函数抛出指定字段的 ValidationError。"""
    with pytest.raises(ValidationError) as exc:
        func(value)
    assert exc.value.field == field
    if keyword:
        assert keyword in exc.value.message


# ---------------- 用户名：TC-UN-01 ~ TC-UN-09 ----------------

@pytest.mark.parametrize("value", ["abc", "user_01", "ZhangSan", "a" * 20])
def test_username_accepts_valid(value):
    assert validate_username(value) == value


@pytest.mark.parametrize(
    "value, keyword",
    [
        ("", "不能为空"),
        ("   ", "不能为空"),
        ("ab", "不能少于"),          # 边界 2，低于下界 3
        ("a" * 21, "不能超过"),      # 边界 21，高于上界 20
        ("1abc", "字母开头"),
        ("ab-c", "只能包含"),        # 非法字符
        ("张三abc", "只能包含"),
    ],
)
def test_username_rejects_invalid(value, keyword):
    assert_field_error("username", validate_username, value, keyword)


def test_username_strips_whitespace():
    assert validate_username("  zhangsan  ") == "zhangsan"


# ---------------- 密码：TC-PW-01 ~ TC-PW-08 ----------------

@pytest.mark.parametrize("value", ["abc123", "a1" + "b" * 4, "Abc123def456"])
def test_password_accepts_valid(value):
    assert validate_password(value) == value


@pytest.mark.parametrize(
    "value, keyword",
    [
        ("", "不能为空"),
        ("abc12", "不能少于"),       # 边界 5
        ("a1" + "b" * 19, "不能超过"),  # 边界 21
        ("abcdef", "必须包含数字"),
        ("123456", "必须包含字母"),
    ],
)
def test_password_rejects_invalid(value, keyword):
    assert_field_error("password", validate_password, value, keyword)


def test_password_min_and_max_boundary_accepted():
    assert validate_password("abc123") == "abc123"
    assert validate_password("a1" + "b" * 18) == "a1" + "b" * 18


# ---------------- 邮箱：TC-EM-01 ~ TC-EM-05 ----------------

@pytest.mark.parametrize("value", ["user@example.com", "a.b+c@qiye.cn"])
def test_email_accepts_valid(value):
    assert validate_email(value) == value.lower()


@pytest.mark.parametrize(
    "value, keyword",
    [
        ("", "不能为空"),
        ("userexample.com", "格式不正确"),
        ("user@example", "格式不正确"),
        ("user @example.com", "格式不正确"),
    ],
)
def test_email_rejects_invalid(value, keyword):
    assert_field_error("email", validate_email, value, keyword)


def test_email_too_long_rejected():
    assert_field_error("email", validate_email, "a" * 120 + "@example.com", "过长")


@pytest.mark.parametrize("length, accepted", [(108, True), (109, False)])
def test_email_length_boundary(length, accepted):
    """邮箱长度边界：120 字符（108 + 12）有效，121 字符无效。"""
    value = "a" * length + "@example.com"
    assert len(value) == length + 12
    if accepted:
        assert validate_email(value) == value
    else:
        assert_field_error("email", validate_email, value, "过长")


# ---------------- 手机号：TC-PH-01 ~ TC-PH-06 ----------------

def test_phone_accepts_valid():
    assert validate_phone("13800138000") == "13800138000"


@pytest.mark.parametrize(
    "value, keyword",
    [
        ("", "不能为空"),
        ("1380013800", "格式不正确"),     # 边界 10 位
        ("138001380001", "格式不正确"),   # 边界 12 位
        ("12800138000", "格式不正确"),    # 第二位非 3-9
        ("23800138000", "格式不正确"),    # 非 1 开头
    ],
)
def test_phone_rejects_invalid(value, keyword):
    assert_field_error("phone", validate_phone, value, keyword)


# ---------------- 关键词：TC-KW-01 ~ TC-KW-05 ----------------

@pytest.mark.parametrize("value", ["", "a", "k" * 50, "特殊#字符"])
def test_keyword_accepts(value):
    assert validate_keyword(value) == value.strip()


def test_keyword_too_long_rejected():
    assert_field_error("keyword", validate_keyword, "k" * 51, "不能超过")


# ---------------- 注册表单聚合校验 ----------------

def test_registration_returns_clean_data():
    clean = validate_registration(
        {"username": " zhangsan ", "password": "abc123", "email": "ZS@Example.com", "phone": "13800138000"}
    )
    assert clean == {
        "username": "zhangsan",
        "password": "abc123",
        "email": "zs@example.com",
        "phone": "13800138000",
    }


def test_registration_aggregates_multiple_errors():
    with pytest.raises(ValidationErrors) as exc:
        validate_registration({"username": "1", "password": "1", "email": "bad", "phone": "123"})
    fields = {e.field for e in exc.value.errors}
    assert fields == {"username", "password", "email", "phone"}
    assert set(exc.value.as_dict()) == fields


def test_registration_detects_confirm_password_mismatch():
    with pytest.raises(ValidationErrors) as exc:
        validate_registration(
            {
                "username": "zhangsan",
                "password": "abc123",
                "confirm_password": "abc124",
                "email": "zs@example.com",
                "phone": "13800138000",
            }
        )
    assert [e.field for e in exc.value.errors] == ["confirm_password"]
