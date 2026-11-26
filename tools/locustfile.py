# -*- coding: utf-8 -*-
"""Locust 负载测试脚本（测试实验四 · 性能测试）。

用法：
    1. 先启动服务（项目根目录）：flask --app run.py run --no-reload --port 5097
    2. 执行：
        python -m locust -f tools/locustfile.py --headless -u 200 -r 20 \
            --run-time 20s --host http://127.0.0.1:5097 --csv reports/测试/locust_200

权重说明：服务列表查询是用户最高频操作（权重 3），服务详情次之（2），关键词搜索（1）。
"""
from locust import HttpUser, between, task


class ReadOnlyUser(HttpUser):
    """只读负载用户：模拟浏览服务目录的匿名访客。

    思考时间取 1–3 秒（真实用户浏览节奏）。
    若把思考时间压到 0.1–0.3 秒，200 并发会达到 1000+ req/s，
    Windows 客户端会因临时端口耗尽报 WinError 10048，那不是服务端问题。
    """

    wait_time = between(1.0, 3.0)

    @task(3)
    def service_list(self):
        self.client.get("/services/", name="服务列表查询")

    @task(2)
    def service_detail(self):
        self.client.get("/services/1", name="服务详情查询")

    @task(1)
    def service_search(self):
        self.client.get("/services/", params={"q": "身份"}, name="关键词搜索")
