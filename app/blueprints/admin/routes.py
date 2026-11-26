"""后台管理模块蓝图：服务管理、用户管理、预约管理。

路由只做协议层转换；仓储与服务的创建统一走 services.factory（实验五重构）。
"""
from flask import Blueprint, abort, flash, redirect, render_template, url_for

from app.blueprints.helpers import admin_required
from app.extensions import db
from app.forms import ServiceForm
from app.services.appointment_service import AppointmentService
from app.services.errors import ServiceError
from app.services.factory import (
    appointment_repository,
    appointment_service,
    service_repository,
    user_repository,
    user_service,
)
from app.services.repositories import ServiceRecord

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/")
@admin_required
def index():
    users = user_repository().list_all()
    services = service_repository().list_all()
    appointments = appointment_repository().list_all()
    stats = {
        "users": len(users),
        "services": len(services),
        "appointments": len(appointments),
        "pending": sum(1 for item in appointments if item.status == "pending"),
    }
    return render_template("admin/index.html", stats=stats, recent=appointments[-5:])


@admin_bp.route("/services", methods=["GET", "POST"])
@admin_required
def services():
    repo = service_repository()
    form = ServiceForm()
    if form.validate_on_submit():
        try:
            repo.add(
                ServiceRecord(
                    name=form.name.data.strip(),
                    category=form.category.data,
                    description=form.description.data or "",
                    capacity_per_slot=form.capacity_per_slot.data,
                    duration_minutes=form.duration_minutes.data,
                    is_active=bool(form.is_active.data),
                )
            )
        except Exception:  # 唯一约束等数据库层面错误
            db.session.rollback()
            flash("保存失败：服务名称可能已存在。", "danger")
        else:
            flash("服务项目已保存。", "success")
            return redirect(url_for("admin.services"))
    return render_template("admin/services.html", form=form, services=repo.list_all())


@admin_bp.route("/users")
@admin_required
def users():
    return render_template("admin/users.html", users=user_repository().list_all())


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def toggle_user(user_id):
    service = user_service()
    account = service.get(user_id)
    if account is None:
        abort(404)
    service.set_active(user_id, not account.is_active)
    flash(f"用户 {account.username} 已{'启用' if not account.is_active else '停用'}。", "info")
    return redirect(url_for("admin.users"))


@admin_bp.route("/appointments")
@admin_required
def appointments():
    return render_template("admin/appointments.html", appointments=appointment_repository().list_all())


@admin_bp.route("/appointments/<int:appointment_id>/<action>", methods=["POST"])
@admin_required
def transition(appointment_id, action):
    service = appointment_service()
    handlers = {"confirm": service.confirm, "cancel": service.cancel, "complete": service.complete}
    handler = handlers.get(action)
    if handler is None:
        abort(400)
    try:
        handler(appointment_id)
    except ServiceError as exc:
        flash(exc.message, "danger")
    else:
        flash("操作成功。", "success")
    return redirect(url_for("admin.appointments"))
