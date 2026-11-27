# -*- coding: utf-8 -*-
"""并发预约测试（测试实验四 · 性能/并发）。

场景：某服务每时段容量 = 1，同一时段由 20 个线程同时提交预约。
预期：只有 1 条成功，其余被容量校验拒绝，数据库里该时段有效预约数 == 1（不超卖）。

SQLite 下写操作会串行化（写锁），测不出真正的竞态；切到 MySQL 才能验证
「业务层 先 count 再 insert」在并发下是否安全。

用法：
    python tools/run_concurrency_test.py            # 需先设置 DATABASE_URL 指向 MySQL
"""
import os
import sys
import threading
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# 注意：必须在 import app 之前设置，因为 config.py 在导入时就会读取 DATABASE_URL
URI = os.environ.get(
    "DATABASE_URL",
    "mysql+pymysql://conv_user:Conv2026dev@127.0.0.1:3306/convenience_service?charset=utf8mb4",
)
os.environ["DATABASE_URL"] = URI

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.services.appointment_service import AppointmentService  # noqa: E402
from app.services.errors import ServiceError  # noqa: E402
from app.services.repositories import ServiceRecord, UserAccount  # noqa: E402
from app.services.sql_repositories import (  # noqa: E402
    SqlAlchemyAppointmentRepository,
    SqlAlchemyServiceRepository,
    SqlAlchemyUserRepository,
)

THREADS = 20
ROUNDS = 10
CAPACITY = 1
app = create_app("production")

results = {"success": 0, "rejected": 0, "error": 0}
errors = []
lock = threading.Lock()


def worker(user_id, service_id, slot):
    try:
        with app.app_context():
            AppointmentService(
                SqlAlchemyAppointmentRepository(), SqlAlchemyServiceRepository()
            ).create(user_id, service_id, slot)
        with lock:
            results["success"] += 1
    except ServiceError as exc:
        with lock:
            results["rejected"] += 1
            errors.append(type(exc).__name__)
    except Exception as exc:  # 数据库层异常（死锁/重复等）
        with lock:
            results["error"] += 1
            errors.append(f"{type(exc).__name__}: {str(exc)[:80]}")


def main():
    with app.app_context():
        db.create_all()
        user_repo = SqlAlchemyUserRepository()
        account = user_repo.find_by_username("concurrency_tester")
        if account is None:
            account = user_repo.add(
                UserAccount(
                    username="concurrency_tester",
                    email="concurrency@example.com",
                    phone="13600136000",
                    password_hash="hash",
                )
            )
        service_repo = SqlAlchemyServiceRepository()
        service = next((s for s in service_repo.list_all() if s.name == "并发测试服务"), None)
        if service is None:
            service = service_repo.add(
                ServiceRecord(name="并发测试服务", category="life", capacity_per_slot=CAPACITY)
            )
        slot = (datetime.now() + timedelta(days=3)).replace(minute=0, second=0, microsecond=0)
        user_id, service_id = account.id, service.id

    with app.app_context():
        real_uri = app.config["SQLALCHEMY_DATABASE_URI"]
    print("实际数据库:", real_uri.split("@")[-1] if "@" in real_uri else real_uri)
    print("引擎:", __import__("app.extensions", fromlist=["db"]).db.engine.dialect.name if False else "")
    print(f"服务「并发测试服务」容量 = {CAPACITY}，{THREADS} 线程 × {ROUNDS} 轮，每轮一个独立时段\n")

    oversell_rounds = 0
    for round_no in range(1, ROUNDS + 1):
        slot = (datetime.now() + timedelta(days=3, hours=round_no)).replace(
            minute=0, second=0, microsecond=0
        )
        results["success"] = results["rejected"] = results["error"] = 0
        errors.clear()
        threads = [
            threading.Thread(target=worker, args=(user_id, service_id, slot)) for _ in range(THREADS)
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        with app.app_context():
            active = SqlAlchemyAppointmentRepository().count_active_in_slot(service_id, slot)
        bad = active > CAPACITY
        oversell_rounds += 1 if bad else 0
        detail = ""
        if errors:
            from collections import Counter
            detail = "  " + str(dict(Counter(errors)))
        print(
            f"第 {round_no:2d} 轮：成功 {results['success']:2d} / 被拒 {results['rejected']:2d} / "
            f"异常 {results['error']:2d}，DB 有效预约 {active}  {'❌ 超卖' if bad else '✅ 正常'}{detail}"
        )

    print(f"\n{ROUNDS} 轮中超卖 {oversell_rounds} 轮")
    ok = oversell_rounds == 0
    print("结论：", "✅ 未超卖，容量校验在并发下有效" if ok else "❌ 存在超卖，需要加锁或唯一约束")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
