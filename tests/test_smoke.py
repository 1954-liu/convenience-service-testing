"""实验一冒烟测试：验证应用工厂可创建、首页与健康检查可访问。"""


def test_home_page(client):
    """首页返回 200 且包含系统名称。"""
    resp = client.get("/")
    assert resp.status_code == 200
    assert "便民服务系统".encode("utf-8") in resp.data


def test_health(client):
    """健康检查接口返回 ok。"""
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}
