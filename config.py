"""应用配置。

对应三个环境：开发 development / 测试 testing / 生产 production。
测试环境使用独立的内存 SQLite，与开发/生产数据隔离（见质量保证与测试实验要求）。
"""
import os

from sqlalchemy.pool import StaticPool

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class BaseConfig:
    """公共配置。"""

    # 会话签名密钥：生产环境务必通过环境变量覆盖
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

    # 数据库：默认 SQLite，后续实验可切换 MySQL 8.0（SQLAlchemy 连接串）
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(BASE_DIR, "convenience.db"),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class DevelopmentConfig(BaseConfig):
    """开发环境。"""

    DEBUG = True
    TESTING = False


class TestingConfig(BaseConfig):
    """测试环境：默认内存数据库 + 关闭 CSRF（仅用于功能/单元测试）。

    可通过环境变量 TEST_DATABASE_URL 指定文件数据库（性能/并发测试需要多连接）：
        TEST_DATABASE_URL=sqlite:///perf.db
    注意：安全性测试时应单独开启 CSRF（见测试实验四），此处关闭仅服务自动化用例。
    """

    TESTING = True
    DEBUG = False

    _TEST_URI = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_DATABASE_URI = _TEST_URI
    # 连接参数按数据库类型区分：
    # - 内存 SQLite 必须复用同一连接（否则每个连接都是独立空库）；
    # - 文件 SQLite / MySQL 用默认连接池，MySQL 额外开启连接前探活。
    if _TEST_URI == "sqlite:///:memory:":
        SQLALCHEMY_ENGINE_OPTIONS = {
            "poolclass": StaticPool,
            "connect_args": {"check_same_thread": False},
        }
    elif _TEST_URI.startswith("sqlite"):
        SQLALCHEMY_ENGINE_OPTIONS = {"connect_args": {"check_same_thread": False}}
    else:
        SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    WTF_CSRF_ENABLED = False


class ProductionConfig(BaseConfig):
    """生产环境。"""

    DEBUG = False
    TESTING = False


config_map = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
