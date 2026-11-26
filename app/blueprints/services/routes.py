"""服务查询模块蓝图：关键词搜索、服务列表、服务详情。

对应构造实验四要求 3（服务查询页面）与黑盒测试实验的关键词边界值。
"""
from flask import Blueprint, abort, flash, render_template, request

from app.services.errors import ValidationError
from app.services.sql_repositories import SqlAlchemyReviewRepository, SqlAlchemyServiceRepository
from app.services.state_machine import SERVICE_CATEGORIES
from app.services.validators import validate_keyword

services_bp = Blueprint("services", __name__)


@services_bp.route("/")
def index():
    keyword = request.args.get("q", "")
    try:
        keyword = validate_keyword(keyword)
    except ValidationError as exc:
        flash(exc.message, "warning")
        keyword = ""
    records = SqlAlchemyServiceRepository().search(keyword)
    return render_template(
        "services/index.html",
        services=records,
        keyword=keyword,
        categories=SERVICE_CATEGORIES,
    )


@services_bp.route("/<int:service_id>")
def detail(service_id):
    service = SqlAlchemyServiceRepository().get(service_id)
    if service is None:
        abort(404)
    reviews = SqlAlchemyReviewRepository().list_by_service(service_id)
    return render_template(
        "services/detail.html",
        service=service,
        reviews=reviews,
        categories=SERVICE_CATEGORIES,
    )
