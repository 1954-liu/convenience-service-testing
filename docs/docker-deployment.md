# 容器化部署（Docker + MySQL）

> 目标：一条命令把「Web 应用 + MySQL 8.0」整套环境跑起来，不依赖本机 Python 环境。

## 前置条件

| 组件 | 要求 | 本机实测 |
|---|---|---|
| Docker Desktop | 4.x+，WSL 2 后端 | 29.9.3（WSL 3.0.5，默认版本 2）|
| 磁盘 | 镜像约 2 GB | 已构建 `convenience-service-web` 592 MB + `mysql:8.0` 1.1 GB |

> 国内网络提示：Docker Hub 直连会超时，需在 `C:\Users\<用户名>\.docker\daemon.json` 配置镜像加速：
>
> ```json
> { "registry-mirrors": ["https://docker.m.daocloud.io", "https://docker.1ms.run"] }
> ```
>
> 配置后重启 Docker Desktop，`docker info` 的 `RegistryConfig.Mirrors` 应能看到镜像地址。

## 快速启动

```bash
cd convenience-service

# 1. 准备本地变量文件（含密码，已在 .gitignore 中排除）
#    可复制 .env.example 为 deploy/local.conf 并填写
#    MYSQL_ROOT_PASSWORD / MYSQL_USER / MYSQL_PASSWORD / SECRET_KEY

# 2. 构建并启动
docker compose --env-file deploy/local.conf up -d --build

# 3. 查看状态与日志
docker compose ps
docker compose logs -f web

# 4. 访问
#    http://localhost:8000
```

停止与清理：

```bash
docker compose down          # 停止并删除容器（保留数据卷）
docker compose down -v       # 连同 MySQL 数据卷一起删除
```

## 结构

```
┌──────────────┐   HTTP :8000   ┌──────────────┐   TCP :3306   ┌──────────────┐
│   浏览器      │ ──────────────▶│  conv-app     │ ────────────▶ │  conv-mysql  │
└──────────────┘                │ python:3.12-  │               │  mysql:8.0   │
                                │ slim+waitress │               │  (utf8mb4)   │
                                └──────────────┘               └──────────────┘
                                  ▲ 端口映射 8000:8000            ▲ 端口映射 3307:3306
```

- `web` 等待 `db` 健康检查通过后启动（`depends_on.condition: service_healthy`）
- `docker/entrypoint.sh` 启动前幂等执行建表（`flask init-db`）和演示数据（`flask seed-db`）
- 数据库密码与 `SECRET_KEY` 通过 `--env-file` 注入，不入库、不进镜像

## 验证

```bash
# 容器状态
docker compose ps
# conv-app     Up           0.0.0.0:8000->8000/tcp
# conv-mysql   Up (healthy) 0.0.0.0:3307->3306/tcp

# 端到端链路（注册 → 登录 → 预约 → 后台）
python tools/verify_container.py http://127.0.0.1:8000
```

实测结果：**10/10 通过**，明细见 `reports/测试证据/docker-verify.json`；
页面截图见 `reports/测试证据/docker-app-home.png`、`docker-app-services.png`。

## 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `failed to connect to the docker API` | Docker Desktop 引擎未启动 | 启动 Docker Desktop，等托盘图标变绿 |
| 拉镜像超时 `dial tcp ... 199.59.148.7` | Docker Hub 不可达 | 配置镜像加速（见上）后重启 Docker |
| `bind: address already in use` (3306) | 本机已装 MySQL | compose 已把数据库映射到 **3307**，不要改成 3306 |
| `请在 .env 中设置 MYSQL_PASSWORD` | 未传 `--env-file` | 启动命令加上 `--env-file deploy/local.conf` |
| 容器内数据要重置 | 数据卷保留 | `docker compose down -v` 后重新启动 |
