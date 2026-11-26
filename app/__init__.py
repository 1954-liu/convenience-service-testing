"""便民服务系统 —— Flask 应用工厂。

采用应用工厂模式 + 蓝图组织，按功能模块增量交付：
实验一搭骨架，实验二/三实现业务与数据层，实验四实现页面与交互。

启动：`python run.py` 或 `flask --app run.py run`。
"""
from flask import Flask

from config import config_map
from app.extensions import csrf, db, login_manager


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

    # 注册数据模型（确保 db.metadata 包含全部表定义）
    from app import models  # noqa: F401

    # Flask-Login 配置
    login_manager.login_view = "auth.login"
    login_manager.login_message = "请先登录后再访问该页面。"
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id):
        """从会话中的 user_id 加载登录用户（实验四）。

        业务层返回 UserAccount，这里适配成 Flask-Login 需要的 LoginUser。
        """
        from app.auth_user import LoginUser
        from app.services.sql_repositories import SqlAlchemyUserRepository

        try:
            uid = int(user_id)
        except (TypeError, ValueError):
            return None
        account = SqlAlchemyUserRepository().get(uid)
        if account is None or not account.is_active:
            return None
        return LoginUser(account)

    # 注册蓝图
    from app.blueprints.main import main_bp
    from app.blueprints.auth import auth_bp
    from app.blueprints.services import services_bp
    from app.blueprints.appointments import appointments_bp
    from app.blueprints.reviews import reviews_bp
    from app.blueprints.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(services_bp, url_prefix="/services")
    app.register_blueprint(appointments_bp, url_prefix="/appointments")
    app.register_blueprint(reviews_bp, url_prefix="/reviews")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    # 模板全局变量：状态中文名、服务分类（避免在每个视图里重复传递）
    @app.context_processor
    def inject_globals():
        from app.services.state_machine import SERVICE_CATEGORIES, STATUS_LABELS

        return {"STATUS_LABELS": STATUS_LABELS, "SERVICE_CATEGORIES": SERVICE_CATEGORIES}

    # ---------------- CLI 命令 ----------------

    @app.cli.command("init-db")
    def init_db_command():
        """创建全部数据库表：flask --app run.py init-db"""
        db.create_all()
        print("数据库表已创建。")

    @app.cli.command("seed-db")
    def seed_db_command():
        """写入演示数据（服务项目、公告、管理员账号）：flask --app run.py seed-db"""
        from app.seed import seed_demo_data

        seed_demo_data()
        print("演示数据已写入。")

    return app
