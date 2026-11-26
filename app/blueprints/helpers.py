"""蓝图公共工具：业务异常回填、管理员权限校验。"""
from functools import wraps

from flask import abort, flash
from flask_login import current_user

from app.extensions import login_manager
from app.services.errors import ServiceError, ValidationErrors


def _apply_field_error(form, exc):
    field = getattr(form, getattr(exc, "field", None) or "", None)
    if field is not None:
        field.errors.append(exc.message)
    else:
        flash(exc.message, "danger")


def handle_service_error(form, exc):
    """把业务异常转成表单字段错误或 flash 提示。

    ValidationErrors 可能包含多个字段错误，逐个回填；
    其余 ServiceError 只回填一个字段。
    """
    if isinstance(exc, ValidationErrors):
        for error in exc.errors:
            _apply_field_error(form, error)
        return
    if isinstance(exc, ServiceError):
        _apply_field_error(form, exc)
        return
    raise exc


def admin_required(view):
    """要求已登录且为管理员；未登录跳转登录页，非管理员返回 403。"""

    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            return login_manager.unauthorized()
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)

    return wrapper
