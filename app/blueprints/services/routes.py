"""服务查询模块蓝图：关键词搜索、服务列表、服务详情。

实验五修复 BUG-01：关键词超长时保留用户原始输入，只给出提示，不清空输入框。
"""
from flask import Blueprint, abort, flash, render_template, request

from app.services.errors import ValidationError
from app.services.factory import review_service, service_repository
from app.services.state_machine import SERVICE_CATEGORIES
from app.services.validators import validate_keyword

services_bp = Blueprint("services", __name__)


@services_bp.route("/")
def index():
    raw = request.args.get("q", "")
    try:
        keyword = validate_keyword(raw)
        services = service_repository().search(keyword)
    except ValidationError as exc:
        flash(exc.message, "warning")
        keyword = raw                     # 保留原始输入，便于用户修改（BUG-01 修复）
        services = service_repository().search("")
    return render_template(
        "services/index.html",
        services=services,
        keyword=keyword,
        categories=SERVICE_CATEGORIES,
    )


@services_bp.route("/<int:service_id>")
def detail(service_id):
    service = service_repository().get(service_id)
    if service is None:
        abort(404)
    reviews = review_service().list_by_service(service_id)
    return render_template(
        "services/detail.html",
        service=service,
        reviews=reviews,
        categories=SERVICE_CATEGORIES,
    )
