"""开发服务器入口。

启动：
    python run.py
或：
    flask --app run.py run
"""
from app import create_app

app = create_app("development")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
