#!/bin/sh
# 容器启动脚本：建表（幂等）→ 写入演示数据（幂等）→ 交给 CMD 启动服务
set -e

echo "[entrypoint] 初始化数据库表 ..."
flask --app wsgi.py init-db

echo "[entrypoint] 写入演示数据（已存在则跳过） ..."
flask --app wsgi.py seed-db || echo "[entrypoint] seed 跳过"

echo "[entrypoint] 启动服务：$*"
exec "$@"
