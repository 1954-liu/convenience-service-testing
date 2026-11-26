"""在线预约模块蓝图：我的预约、创建预约、取消预约。

路由只负责取参数、调服务、把业务异常翻译成提示；业务规则在 AppointmentService。
依赖通过 services.factory 获取，避免直接实例化仓储（实验五重构）。
"""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.blueprints.helpers import handle_service_error
from app.forms import AppointmentForm
from app.services.errors import ServiceError
from app.services.factory import appointment_repository, appointment_service, service_repository

appointments_bp = Blueprint("appointments", __name__)


@appointments_bp.route("/")
@login_required
def index():
    records = appointment_service().list_by_user(current_user.id)
    return render_template("appointments/index.html", appointments=records)


@appointments_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = AppointmentForm()
    services = service_repository().search("")
    form.service_id.choices = [(item.id, item.name) for item in services]

    if request.method == "GET":
        preset = request.args.get("service_id", type=int)
        if preset:
            form.service_id.data = preset

    if form.validate_on_submit():
        try:
            appointment_service().create(
                current_user.id,
                form.service_id.data,
                form.slot_start.data,
                form.remark.data or "",
            )
        except ServiceError as exc:
            handle_service_error(form, exc)
        else:
            flash("预约提交成功，请等待管理员确认。", "success")
            return redirect(url_for("appointments.index"))
    return render_template("appointments/create.html", form=form)


@appointments_bp.route("/<int:appointment_id>/cancel", methods=["POST"])
@login_required
def cancel(appointment_id):
    record = appointment_repository().get(appointment_id)
    if record is None or record.user_id != current_user.id:
        abort(404)
    try:
        appointment_service().cancel(appointment_id)
    except ServiceError as exc:
        flash(exc.message, "danger")
    else:
        flash("预约已取消。", "info")
    return redirect(url_for("appointments.index"))
