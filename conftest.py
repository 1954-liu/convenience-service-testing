"""pytest 公共 fixture。

放在项目根目录，保证根目录在 sys.path 中，并向后继实验提供可复用的
app / client fixture。
"""
import pytest

from app import create_app


@pytest.fixture
def app():
    """创建测试环境应用实例（内存 SQLite，关闭 CSRF）。"""
    application = create_app("testing")
    yield application


@pytest.fixture
def client(app):
    """Flask 测试客户端。"""
    return app.test_client()
