"""反馈评价模块蓝图：对已完成的预约提交评价。

对应构造实验四要求 3、4、6（页面、表单校验、操作反馈）；
评价列表展示在服务详情页（services/detail.html）。
"""
from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.blueprints.helpers import handle_service_error
from app.forms import ReviewForm
from app.services.errors import ServiceError
from app.services.repositories import ReviewRecord
from app.services.sql_repositories import (
    SqlAlchemyAppointmentRepository,
    SqlAlchemyReviewRepository,
)

reviews_bp = Blueprint("reviews", __name__)


@reviews_bp.route("/new/<int:appointment_id>", methods=["GET", "POST"])
@login_required
def create(appointment_id):
    appointment = SqlAlchemyAppointmentRepository().get(appointment_id)
    if appointment is None or appointment.user_id != current_user.id:
        abort(404)

    repo = SqlAlchemyReviewRepository()
    if appointment.status != "completed":
        flash("只有已完成的预约才能评价。", "warning")
        return redirect(url_for("appointments.index"))
    if repo.get_by_appointment(appointment_id) is not None:
        flash("该预约已经评价过了。", "warning")
        return redirect(url_for("services.detail", service_id=appointment.service_id))

    form = ReviewForm()
    if form.validate_on_submit():
        try:
            repo.add(
                ReviewRecord(
                    appointment_id=appointment_id,
                    rating=form.rating.data,
                    content=form.content.data,
                )
            )
        except ServiceError as exc:
            handle_service_error(form, exc)
        else:
            flash("评价提交成功，感谢反馈！", "success")
            return redirect(url_for("services.detail", service_id=appointment.service_id))
    return render_template("reviews/create.html", form=form, appointment=appointment)
