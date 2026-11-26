"""用户管理模块蓝图：注册、登录、退出、个人信息。

对应构造实验四要求 3（注册/登录页面）、4（表单校验与提示）、5（会话与访问控制）。
"""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.auth_user import LoginUser
from app.blueprints.helpers import handle_service_error
from app.forms import LoginForm, ProfileForm, RegisterForm
from app.services.errors import ServiceError
from app.services.sql_repositories import SqlAlchemyUserRepository
from app.services.user_service import UserService

auth_bp = Blueprint("auth", __name__)


def _service():
    return UserService(SqlAlchemyUserRepository())


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    form = RegisterForm()
    if form.validate_on_submit():
        try:
            _service().register(
                {
                    "username": form.username.data,
                    "password": form.password.data,
                    "confirm_password": form.confirm_password.data,
                    "email": form.email.data,
                    "phone": form.phone.data,
                }
            )
        except ServiceError as exc:
            handle_service_error(form, exc)
        else:
            flash("注册成功，请登录。", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    form = LoginForm()
    if form.validate_on_submit():
        account = _service().authenticate(form.username.data, form.password.data)
        if account is None:
            flash("用户名或密码错误，或账户已被停用。", "danger")
        else:
            login_user(LoginUser(account))
            flash(f"欢迎回来，{account.username}！", "success")
            next_url = request.args.get("next")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect(url_for("main.index"))
    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("已退出登录。", "info")
    return redirect(url_for("main.index"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm()
    if form.validate_on_submit():
        try:
            _service().update_profile(
                current_user.id, {"email": form.email.data, "phone": form.phone.data}
            )
        except ServiceError as exc:
            handle_service_error(form, exc)
        else:
            flash("资料已更新。", "success")
            return redirect(url_for("auth.profile"))
    elif request.method == "GET":
        form.email.data = current_user.email
        form.phone.data = current_user.phone
    return render_template("auth/profile.html", form=form)
