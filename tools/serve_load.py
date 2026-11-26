# -*- coding: utf-8 -*-
"""用生产级 WSGI 服务器（waitress，支持 HTTP keep-alive）启动应用，供 Locust 压测。

对比说明：
- `flask run` 使用的 Werkzeug 开发服务器每个响应都带 `Connection: close`，
  客户端每次请求都要新建 TCP 连接，高并发下 Windows 会因临时端口耗尽报 WinError 10048；
- waitress 复用连接（keep-alive），更接近生产部署（gunicorn/uwsgi 的行为）。

用法：python tools/serve_load.py [port]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from waitress import serve  # noqa: E402

from app import create_app  # noqa: E402

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5097

if __name__ == "__main__":
    app = create_app("production")
    print(f"waitress serving on http://127.0.0.1:{PORT} (threads=32, keep-alive)")
    serve(app, host="127.0.0.1", port=PORT, threads=32, connection_limit=1000, ident="convenience-service")
