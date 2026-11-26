"""便民服务系统 —— Flask 应用工厂。

采用应用工厂模式 + 蓝图组织，便于按功能模块增量扩展：
实验二引入模块化蓝图，实验三引入数据模型，实验四引入页面交互。

启动方式：`python run.py` 或 `flask --app run.py run`。
"""
from flask import Flask

from config import config_map
from app.extensions import db, login_manager, csrf


def create_app(config_name="development"):
    """创建并配置 Flask 应用实例。

    Args:
        config_name: 配置名称，取值见 config.config_map
                     （development / testing / production）。

    Returns:
        配置完成的 Flask 应用实例。
    """
    app = Flask(__name__)
    app.config.from_object(config_map[config_name])

    # 初始化扩展（数据库 / 登录 / CSRF）
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # 注册数据模型（实验三）：确保 db.metadata 包含全部表定义，
    # 使 db.create_all()、CLI 建表命令与测试建表都能生效。
    from app import models  # noqa: F401

    # Flask-Login 基础配置（实验四实现登录时使用）
    login_manager.login_view = "auth.login"
    login_manager.login_message = "请先登录后再访问该页面。"

    @login_manager.user_loader
    def load_user(user_id):
        """实验一尚未建立用户模型，暂返回 None（匿名用户）。

        实验三/四引入 User 模型后，改为按 user_id 查询数据库并返回用户对象。
        """
        return None

    # 注册蓝图：实验一仅注册主蓝图，其余蓝图随实验二~四增量注册
    from app.blueprints.main import main_bp
    app.register_blueprint(main_bp)

    # 后续实验增量注册点（保持结构清晰，便于扩展）：
    # from app.blueprints.auth import auth_bp
    # from app.blueprints.services import services_bp
    # from app.blueprints.appointments import appointments_bp
    # from app.blueprints.notices import notices_bp
    # from app.blueprints.reviews import reviews_bp
    # from app.blueprints.admin import admin_bp
    # app.register_blueprint(auth_bp, url_prefix="/auth")
    # ...

    @app.cli.command("init-db")
    def init_db_command():
        """创建全部数据库表：flask --app run.py init-db"""
        db.create_all()
        print("数据库表已创建。")

    return app
