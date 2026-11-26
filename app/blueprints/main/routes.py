"""主蓝图路由。"""
from flask import Blueprint, render_template

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """首页：展示系统名称与已规划的功能模块。"""
    return render_template("main/index.html")


@main_bp.route("/health")
def health():
    """健康检查接口，供冒烟测试与部署探活使用。"""
    return {"status": "ok"}
