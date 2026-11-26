# -*- coding: utf-8 -*-
"""从模型定义导出数据库建表脚本（交付物之一）。

用法：python tools/export_schema.py
输出：scripts/schema.sql
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy.schema import CreateIndex, CreateTable  # noqa: E402

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402

OUT = ROOT / "scripts" / "schema.sql"


def main():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        engine = db.engine
        lines = [
            "-- 便民服务系统数据库建表脚本（由 tools/export_schema.py 从 ORM 模型生成）",
            "-- 适用：SQLite 3 / MySQL 8.0（需按方言微调自增与布尔类型）",
            "",
        ]
        for table in db.metadata.sorted_tables:
            lines.append(f"-- 表：{table.name}")
            lines.append(str(CreateTable(table).compile(engine)).strip() + ";")
            for index in sorted(table.indexes, key=lambda item: item.name):
                lines.append(str(CreateIndex(index).compile(engine)).strip() + ";")
            lines.append("")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("已导出：", OUT)


if __name__ == "__main__":
    main()
