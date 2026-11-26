"""字段校验规则 —— 纯函数，不依赖 Flask 请求上下文。

规则来源：docs/requirements.md 第 4 节「关键字段与业务约束」。
先做空值 / 长度 / 字符集等分步判断（而非直接匹配正则），
既便于给出精确的用户提示，也为白盒测试提供清晰的判定分支。
"""
import re

from app.services.errors import ValidationError, ValidationErrors

# 用户名：3–20 位，字母开头，只允许字母、数字、下划线
USERNAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_]{2,19}$")
# 邮箱：常见格式即可，最终以 DNS/邮件服务校验为准
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
# 手机号：11 位，以 1 开头，第二位 3–9
PHONE_PATTERN = re.compile(r"^1[3-9]\d{9}$")

USERNAME_MIN, USERNAME_MAX = 3, 20
PASSWORD_MIN, PASSWORD_MAX = 6, 20
EMAIL_MAX = 120
KEYWORD_MAX = 50


def validate_username(value):
    """校验用户名，返回去空格后的规范值，失败抛 ValidationError。"""
    if value is None or str(value).strip() == "":
        raise ValidationError("用户名不能为空。", field="username")
    text = str(value).strip()
    if len(text) < USERNAME_MIN:
        raise ValidationError(f"用户名长度不能少于 {USERNAME_MIN} 个字符。", field="username")
    if len(text) > USERNAME_MAX:
        raise ValidationError(f"用户名长度不能超过 {USERNAME_MAX} 个字符。", field="username")
    if not text[0].isalpha():
        raise ValidationError("用户名必须以字母开头。", field="username")
    if not USERNAME_PATTERN.match(text):
        raise ValidationError("用户名只能包含字母、数字和下划线。", field="username")
    return text


def validate_password(value):
    """校验密码：6–20 位，且同时包含字母与数字。"""
    if value is None or str(value) == "":
        raise ValidationError("密码不能为空。", field="password")
    text = str(value)
    if len(text) < PASSWORD_MIN:
        raise ValidationError(f"密码长度不能少于 {PASSWORD_MIN} 个字符。", field="password")
    if len(text) > PASSWORD_MAX:
        raise ValidationError(f"密码长度不能超过 {PASSWORD_MAX} 个字符。", field="password")
    if not any(ch.isalpha() for ch in text):
        raise ValidationError("密码必须包含字母。", field="password")
    if not any(ch.isdigit() for ch in text):
        raise ValidationError("密码必须包含数字。", field="password")
    return text


def validate_email(value):
    """校验邮箱格式，返回小写规范值。"""
    if value is None or str(value).strip() == "":
        raise ValidationError("邮箱不能为空。", field="email")
    text = str(value).strip()
    if len(text) > EMAIL_MAX:
        raise ValidationError(f"邮箱过长，不能超过 {EMAIL_MAX} 个字符。", field="email")
    if not EMAIL_PATTERN.match(text):
        raise ValidationError("邮箱格式不正确。", field="email")
    return text.lower()


def validate_phone(value):
    """校验手机号格式，返回去空格后的规范值。"""
    if value is None or str(value).strip() == "":
        raise ValidationError("手机号不能为空。", field="phone")
    text = str(value).strip()
    if not PHONE_PATTERN.match(text):
        raise ValidationError("手机号格式不正确（应为 11 位数字，且以 1 开头）。", field="phone")
    return text


def validate_keyword(value):
    """校验服务查询关键词。

    允许为空字符串（表示查询全部，见需求基线中的边界值约定），
    仅限制最大长度 50。
    """
    if value is None:
        return ""
    text = str(value).strip()
    if len(text) > KEYWORD_MAX:
        raise ValidationError(f"关键词长度不能超过 {KEYWORD_MAX} 个字符。", field="keyword")
    return text


FIELD_VALIDATORS = (
    ("username", validate_username),
    ("password", validate_password),
    ("email", validate_email),
    ("phone", validate_phone),
)


def validate_registration(data):
    """校验注册表单，聚合所有字段错误后一次性抛出。

    Args:
        data: 含 username / password / email / phone 的映射。

    Returns:
        规范化后的字段字典 {username, password, email, phone}。

    Raises:
        ValidationErrors: 至少一个字段校验失败。
    """
    errors = []
    clean = {}
    for field, validator in FIELD_VALIDATORS:
        try:
            clean[field] = validator(data.get(field))
        except ValidationError as exc:
            errors.append(exc)

    if "confirm_password" in data and data.get("confirm_password") != data.get("password"):
        errors.append(ValidationError("两次输入的密码不一致。", field="confirm_password"))

    if errors:
        raise ValidationErrors(errors)
    return clean
