# -*- coding: utf-8 -*-
"""在 MySQL 中建表并写入演示数据（测试实验四：跨数据库验证）。

用法（先准备好数据库与账号，见 docs/mysql-setup.md）：
    set DATABASE_URL=mysql+pymysql://用户:密码@127.0.0.1:3306/convenience_service?charset=utf8mb4
    python tools/mysql_setup.py
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# 必须在 import app 之前设置：config.py 在导入时读取 DATABASE_URL
os.environ.setdefault(
    "DATABASE_URL",
    "mysql+pymysql://conv_user:Conv2026dev@127.0.0.1:3306/convenience_service?charset=utf8mb4",
)

from sqlalchemy import inspect, text  # noqa: E402

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.seed import seed_demo_data  # noqa: E402

app = create_app("production")
with app.app_context():
    print("配置的数据库 URI:", app.config["SQLALCHEMY_DATABASE_URI"].split("@")[-1])
    db.drop_all()
    db.create_all()
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()
    print("表:", tables)
    for name in tables:
        columns = [col["name"] for col in inspector.get_columns(name)]
        indexes = [idx["name"] for idx in inspector.get_indexes(name)]
        print(f"  {name}: 列={columns}")
        if indexes:
            print(f"      索引={indexes}")
    seed_demo_data()
    with db.engine.connect() as conn:
        for table in ("users", "services", "notices"):
            count = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
            print(f"  {table} 行数 = {count}")
    print("方言:", db.engine.dialect.name)
