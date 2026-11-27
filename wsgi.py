# -*- coding: utf-8 -*-
"""WSGI 入口（生产/容器部署用）。

与 run.py 的区别：使用 production 配置（DEBUG=False），供 waitress / gunicorn 加载。
"""
from app import create_app

app = create_app("production")
