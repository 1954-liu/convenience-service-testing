# 便民服务系统 · 生产镜像
# 构建：docker build -t convenience-service:1.0 .
# 运行：docker run -p 8000:8000 convenience-service:1.0
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Asia/Shanghai

WORKDIR /app

# 先装依赖，利用镜像层缓存
COPY requirements.txt .
RUN pip install --no-cache-dir -i https://mirrors.aliyun.com/pypi/simple/ -r requirements.txt

COPY . .

# 容器内使用 SQLite 文件库（若要接 MySQL，由 docker-compose 注入 DATABASE_URL）
ENV FLASK_APP=wsgi.py \
    DATABASE_URL=sqlite:////app/data/convenience.db
RUN mkdir -p /app/data

EXPOSE 8000
ENTRYPOINT ["sh", "/app/docker/entrypoint.sh"]
CMD ["waitress-serve", "--listen=0.0.0.0:8000", "--threads=16", "wsgi:app"]
