"""反馈评价模块蓝图：对已完成的预约提交评价。

路由只做协议层转换（取参数、调服务、回显错误），业务规则在 ReviewService。
"""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.blueprints.helpers import handle_service_error
from app.forms import ReviewForm
from app.services.errors import ServiceError
from app.services.factory import appointment_repository, review_service

reviews_bp = Blueprint("reviews", __name__)


@reviews_bp.route("/new/<int:appointment_id>", methods=["GET", "POST"])
@login_required
def create(appointment_id):
    appointment = appointment_repository().get(appointment_id)
    if appointment is None or appointment.user_id != current_user.id:
        abort(404)

    service = review_service()
    form = ReviewForm()

    if request.method == "POST" and form.validate_on_submit():
        try:
            service.submit(current_user.id, appointment_id, form.rating.data, form.content.data)
        except ServiceError as exc:
            handle_service_error(form, exc)
        else:
            flash("评价提交成功，感谢反馈！", "success")
            return redirect(url_for("services.detail", service_id=appointment.service_id))
    elif request.method == "GET":
        # GET 时提前校验资格，不合格直接给出原因，避免用户填完才被拒
        try:
            service.ensure_submittable(current_user.id, appointment_id)
        except ServiceError as exc:
            flash(exc.message, "warning")
            return redirect(url_for("services.detail", service_id=appointment.service_id))

    return render_template("reviews/create.html", form=form, appointment=appointment)
