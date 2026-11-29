# 便民服务系统（Convenience Service）

基于 Flask 的网页版便民服务软件，作为「软件构造」与「软件质量保证与测试」两门课程共用的被测系统，
通过增量迭代方式逐步构造与测试。

## 技术栈

| 类别 | 选型 |
|---|---|
| 开发语言 | Python 3.12（要求 3.8+） |
| Web 框架 | Flask 3.x |
| 模板引擎 | Jinja2 |
| ORM | Flask-SQLAlchemy |
| 数据库 | SQLite 3（单元/集成测试）+ MySQL 8.0.46（系统测试/生产形态），切换只改 `DATABASE_URL` |
| 用户认证 | Flask-Login |
| 表单处理 | Flask-WTF |
| 前端 | HTML/CSS/JavaScript + Bootstrap 5 |
| 版本管理 | Git |
| 测试 | pytest、coverage.py（实验二起） |

## 容器化部署（可选）

```bash
# 准备 deploy/local.conf（数据库密码等，已在 .gitignore 中排除）
docker compose --env-file deploy/local.conf up -d --build
# 访问 http://localhost:8000
```

详见 [docs/docker-deployment.md](docs/docker-deployment.md)（Docker Desktop + WSL 2，镜像约 2 GB）。

## 快速开始

```bash
# 1. 创建并激活虚拟环境（假定已在项目根目录）
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

# 2. 安装依赖
pip install -r requirements.txt

# 3. 初始化数据库并写入演示数据
flask --app run.py init-db
flask --app run.py seed-db

# 4. 启动开发服务器
python run.py
# 浏览器访问 http://127.0.0.1:5000
# 演示账号：管理员 admin / admin123

# 5. 运行测试
python -m pytest -q
```

## 目录结构

```
convenience-service/
├── app/
│   ├── __init__.py            # 应用工厂 create_app()
│   ├── extensions.py          # db / login_manager / csrf 单例
│   ├── blueprints/            # 按功能模块划分的蓝图（增量扩展点）
│   │   ├── main/              # 首页、健康检查（实验一已实现）
│   │   ├── auth/              # 用户管理（实验四）
│   │   ├── services/          # 服务查询（实验二/四）
│   │   ├── appointments/      # 在线预约（实验二/四）
│   │   ├── notices/           # 公告资讯（实验四）
│   │   ├── reviews/           # 反馈评价（实验四）
│   │   └── admin/             # 后台管理（实验四）
│   ├── models/                # 数据模型（实验三）
│   ├── services/              # 业务逻辑层，可纯单测（实验二/三）
│   ├── templates/             # base.html + 各模块模板（模板继承）
│   └── static/                # CSS / JS / 图片
├── config.py                  # 开发/测试/生产三套配置
├── run.py                     # 开发服务器入口
├── conftest.py                # pytest 公共 fixture
├── tests/                     # 测试用例（实验一冒烟，实验二起扩充）
├── docs/                      # 需求文档、用户故事、过程论证
├── reports/                   # 十个实验报告
├── requirements.txt
└── .gitignore
```

## 实验进度

| 实验 | 主题 | 状态 |
|---|---|---|
| 构造实验一 | 软件开发概述与项目初始化 | ✅ 已完成（tag `lab01`） |
| 构造实验二 | 模块化软件构造 | ✅ 已完成（tag `lab02`） |
| 构造实验三 | 面向对象与数据处理 | ✅ 已完成（tag `lab03`） |
| 构造实验四 | 用户交互的软件构造 | ✅ 已完成（tag `lab04`） |
| 构造实验五 | 软件重构与交付 | ✅ 已完成（tag `lab07`） |
| 测试实验一 | 黑盒测试与功能测试 | ✅ 已完成（tag `lab05`） |
| 测试实验二 | 白盒测试与单元测试 | ✅ 已完成（tag `lab06`） |
| 测试实验三 | 集成测试 | ✅ 已完成（tag `lab08`） |
| 测试实验四 | 系统测试 | ✅ 已完成（tag `lab09`） |
| 测试实验五 | 测试管理与测试报告 | ✅ 已完成（tag `lab10`） |

> 实验报告命名格式：`学号+姓名+实验名称`，统一放在 `reports/` 下。

## 十个实验与标签对照

| 标签 | 实验 | 主要产出 |
|---|---|---|
| `lab01` | 构造一 软件开发概述与项目初始化 | 应用工厂 + 蓝图骨架、需求基线、用户故事、提交规范 |
| `lab02` | 构造二 模块化软件构造 | 模块结构图与耦合分析、TDD 核心模块、56 条用例 |
| `lab03` | 构造三 数据处理与面向对象 | 5 张表、SQLAlchemy 仓储、契约式设计、表驱动状态机 |
| `lab04` | 构造四 用户交互 | 五个蓝图与页面、表单、Flask-Login、19 条 UI 集成测试 |
| `lab05` | 测试一 黑盒测试与功能测试 | 27 条功能用例、2 个缺陷（BUG-01/02） |
| `lab06` | 测试二 白盒测试与单元测试 | 13 条独立路径、86% 覆盖率 |
| `lab07` | 构造五 软件重构与交付 | 服务工厂、评价服务下沉、缺陷修复、项目文档与交付清单 |
| `lab08` | 测试三 集成测试 | 4 个集成点 23 条接口用例、接口缺陷 BUG-03 |
| `lab09` | 测试四 系统测试 | 功能/性能/兼容/安全四类结果、发布建议 |
| `lab10` | 测试五 测试管理与测试报告 | 测试计划、缺陷清单、测试报告、质量评价 |

## 文档索引

| 文档 | 内容 |
|---|---|
| `docs/requirements.md` | 需求基线：模块、字段约束、非功能需求 |
| `docs/user-stories.md` | 15 条用户故事 |
| `docs/process-rationale.md` | 增量迭代 vs 瀑布、Scrum 角色活动 |
| `docs/module-design.md` | 模块结构图、耦合分析、核心模块详细设计 |
| `docs/domain-model.md` | 领域类模型、契约式设计、表结构（3NF） |
| `docs/ui-design.md` | 角色场景、页面结构、表单与会话 |
| `docs/architecture.md` | 项目概述、架构、模块、数据库、部署运行、交付清单 |
| `docs/blackbox-testing.md` | 黑盒用例与执行结果、缺陷记录 |
| `docs/whitebox-testing.md` | 流程图、圈复杂度、路径覆盖、覆盖率 |
| `docs/integration-testing.md` | 集成点、接口用例、缺陷归属分析 |
| `docs/system-testing.md` | 功能/性能/兼容/安全结果、发布建议 |
| `docs/test-plan.md` | 测试计划 |
| `docs/defect-list.md` | 缺陷清单与生命周期 |
| `docs/test-report.md` | 测试报告与质量评价 |

## 当前状态

- 自动化测试：**187 passed**（单元 94 + 集成 91 + 冒烟 2）；MySQL 8.0 下同样 187 passed
- 并发测试：20 线程 × 10 轮抢容量 1 的时段 → 1 成功 / 19 拒绝 / 0 超卖（修复 BUG-04 后）
- 覆盖率：全项目 86%，核心业务模块 91%~100%
- 黑盒功能用例：27/27 通过
- 系统测试：功能 10/10；性能 200 并发平均 6.63 ms、错误率 0%（Locust）；兼容 Chrome+Edge+Firefox 9/9（Selenium + Playwright）；安全 7/7
- 缺陷：3 个，全部关闭（GitHub Issues #1~#4，https://github.com/1954-liu/convenience-service-testing）
- 实验报告：10 份（`reports/软件构造实验报告/` 5 份、`reports/软件质量保证与测试实验报告/` 5 份）

