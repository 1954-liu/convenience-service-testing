"""Flask 扩展单例。

将扩展实例集中定义于此，避免循环导入：
应用工厂（app/__init__.py）、数据模型（app/models）、蓝图（app/blueprints）
均可从这里导入同一个实例。

另外在此启用 SQLite 的外键约束（测试实验三发现的 BUG-03）：
SQLite 默认不校验外键，若不开启，服务层未校验的用户 ID 也能插入预约，
产生「孤儿预约」。通过 connect 事件对每条连接执行 PRAGMA foreign_keys=ON。
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf import CSRFProtect
from sqlalchemy import event
from sqlalchemy.engine import Engine

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    """SQLite 连接建立时开启外键约束。"""
    module = type(dbapi_connection).__module__
    if "sqlite" not in module.lower():
        return
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")   # 文件库开启 WAL，提升并发读性能
    cursor.close()

from sqlalchemy import DateTime  # noqa: E402
from sqlalchemy.dialects import mysql  # noqa: E402

# MySQL 的 DATETIME 默认精度为 0（不存微秒），会让「同一份代码换库后行为不同」；
# 这里用方言变体统一成 6 位微秒，SQLite/其它数据库仍用标准 DateTime。
TimestampType = DateTime().with_variant(mysql.DATETIME(fsp=6), "mysql")
