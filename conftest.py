"""pytest 公共 fixture。

- app：测试环境应用（内存 SQLite，自动建表/清库）
- client：Flask 测试客户端
- 各仓储/服务实例由用例自行构造，保持 fixture 精简
"""
import pytest

from app import create_app
from app.extensions import db


@pytest.fixture
def app():
    """创建测试环境应用，并在应用上下文中建表；用例结束后清空。"""
    application = create_app("testing")
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Flask 测试客户端。"""
    return app.test_client()
