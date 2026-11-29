# 便民服务系统 · 项目文档（构造实验五产出）

> 本文件是交付文档主体：项目概述、系统架构、模块说明、数据库设计、部署与运行说明、重构记录、交付清单。

## 1. 项目概述

便民服务系统是一个基于 Flask 的网页版服务预约平台，支持普通用户注册登录、查询便民服务、在线预约、
提交评价，以及管理员对服务项目、用户与预约的后台管理。

| 项 | 内容 |
|---|---|
| 项目定位 | 《软件构造》与《软件质量保证与测试》两门课程共用的被测系统 |
| 开发方式 | 增量迭代，五个构造实验逐步交付可运行增量 |
| 代码规模 | 应用代码约 1500 行（含模型、服务、蓝图、模板），测试代码约 1100 行 |
| 技术栈 | Python 3.12 / Flask 3.1 / Jinja2 / Flask-SQLAlchemy / Flask-Login / Flask-WTF / Bootstrap 5 |
| 数据库 | SQLite 3（单元/集成测试）+ MySQL 8.0.46（系统测试与生产形态）；切换只改 `DATABASE_URL`，时间字段用方言变体保证微秒精度 |
| 测试 | pytest（164 条自动化测试）+ 功能测试脚本 + 覆盖率统计 |

## 2. 系统架构

系统采用**四层结构**，依赖方向单向向下：

```
┌────────────────────────────────────────────────────────────────┐
│ 表现层  app/blueprints（main / auth / services / appointments   │
│         / reviews / admin） + Jinja2 模板                        │
└───────────────────────────┬────────────────────────────────────┘
                            │ 只传参数、DTO；业务异常翻译成页面提示
┌───────────────────────────▼────────────────────────────────────┐
│ 业务逻辑层  app/services：user_service / appointment_service     │
│            / review_service / validators / state_machine         │
│            contracts（契约式设计） / factory（服务工厂）          │
└───────────────────────────┬────────────────────────────────────┘
                            │ 只依赖抽象接口（依赖倒置）
┌───────────────────────────▼────────────────────────────────────┐
│ 数据访问层  app/services/repositories（ABC + DTO）               │
│            app/services/sql_repositories（SQLAlchemy 实现）      │
└───────────────────────────┬────────────────────────────────────┘
                            │ ORM 映射
┌───────────────────────────▼────────────────────────────────────┐
│ 数据模型层  app/models：User / Service / Appointment            │
│            / Notice / Review                                     │
└────────────────────────────────────────────────────────────────┘
```

**设计原则**

1. **业务层不依赖 Web 与数据库**：services 层不 import Flask、不 import SQLAlchemy，
   可用假仓储在 0.04 秒内跑完核心逻辑的单元测试。
2. **依赖倒置**：业务层只依赖 `UserRepository` 等抽象接口；实验二用内存实现，实验三换 SQL 实现，业务代码零修改。
3. **契约式设计**：关键方法用 require / ensure / check_invariant 校验前置条件、后置条件与不变量。
4. **表驱动**：预约状态迁移、状态中文名、服务分类映射都用表描述，替代散落的 if/elif。
5. **单一校验来源**：业务规则只写在 services 层，表单只做必填与基础长度，页面错误由异常回填。

## 3. 模块说明

| 模块 | 蓝图 | 业务服务 | 主要功能 |
|---|---|---|---|
| 用户管理 | `auth` | `UserService` | 注册（字段校验/唯一性/密码哈希）、登录认证、会话、资料维护、启停用 |
| 服务查询 | `services` | `ServiceRepository` | 关键词搜索、列表、详情 |
| 在线预约 | `appointments` | `AppointmentService` | 创建（容量校验/时段校验）、我的预约、取消、状态流转 |
| 反馈评价 | `reviews` | `ReviewService` | 评价资格校验、提交评价、按服务展示评价 |
| 后台管理 | `admin` | `UserService` / `AppointmentService` | 服务维护、用户启停、预约确认/完成/取消 |
| 公告资讯 | —（P2，未实现页面） | — | 表结构已建，页面留待后续增量 |

配套基础设施：

| 文件 | 作用 |
|---|---|
| `app/seed.py` | 演示数据（管理员账号、5 个服务项目、3 条公告） |
| `app/services/factory.py` | 服务工厂，收敛仓储与服务的创建 |
| `app/forms.py` | 6 个 Flask-WTF 表单 |
| `app/auth_user.py` | 业务 DTO → Flask-Login 当前用户的适配 |

## 4. 数据库设计

5 张表，满足第三范式（详见 `docs/domain-model.md`）：

| 表 | 说明 | 关键约束 |
|---|---|---|
| users | 用户 | username / email 唯一，手机号 11 位 |
| services | 服务项目 | name 唯一，容量 > 0、时长 > 0 |
| appointments | 预约记录 | 外键 user/service，status 枚举，复合索引 (service_id, slot_start, status) |
| notices | 公告 | 标题长度 1–100 |
| reviews | 评价 | appointment_id 唯一，评分 1–5 |

建表方式二选一：

```bash
# 方式 1：由 ORM 模型建表（推荐）
flask --app run.py init-db

# 方式 2：执行导出的 SQL 脚本
sqlite3 convenience.db < scripts/schema.sql
```

`scripts/schema.sql` 由 `tools/export_schema.py` 从模型生成，保证脚本与模型一致。

## 5. 部署与运行说明

### 5.1 环境要求

- Python 3.8 及以上（开发使用 3.12）
- 开发模式无需额外数据库服务（默认 SQLite）；生产/演示可用 `docker compose` 一键起 Web + MySQL（见 docs/docker-deployment.md）

### 5.2 安装与启动

```bash
# 1. 创建并激活虚拟环境
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

# 2. 安装依赖
pip install -r requirements.txt

# 3. 初始化数据库并写入演示数据
flask --app run.py init-db
flask --app run.py seed-db

# 4. 启动
python run.py
# 浏览器访问 http://127.0.0.1:5000
```

演示账号：管理员 `admin / admin123`（普通用户可自行注册）。

### 5.3 测试

```bash
python -m pytest -q                                   # 164 条自动化测试
python -m pytest --cov=app --cov-branch               # 覆盖率
python tools/run_functional_tests.py                  # 黑盒功能测试（真实 HTTP）
```

### 5.4 常见问题

| 现象 | 原因与处理 |
|---|---|
| `no such table: users` | 未初始化数据库，执行 `flask --app run.py init-db` |
| 页面样式错乱 | Bootstrap 走 CDN，离线环境需本地化静态资源 |
| 测试库与开发库互相影响 | 测试用内存 SQLite，开发库为 `convenience.db`，两者隔离 |

## 6. 重构记录（实验五）

| 编号 | 重构手法 | 动机 | 操作 | 效果 |
|---|---|---|---|---|
| R1 | 提取重复代码 + 消除对实现的依赖 | 五个蓝图各自 `new` 仓储再包成 Service，重复且让蓝图知道了具体实现 | 新增 `app/services/factory.py`，蓝图改为调用工厂函数 | 仓储实例化从 12 处收敛到 1 处；更换实现只改一个文件 |
| R2 | 下沉职责（过长路由 → 服务层） | 评价的「仅已完成、仅一次、评分范围、内容长度」写在路由里，路由超过 40 行 | 新增 `ReviewService`，路由缩到 25 行，只做协议转换 | 评价规则可单测；新增 15 条回归测试 |
| R3 | 缺陷修复 BUG-01 | 关键词超长时提示后输入被清空 | 校验失败时保留原始输入，仅提示 | 功能用例 TC-QUERY-04 转为通过 |
| R4 | 缺陷修复 BUG-02 | 后台预约列表只显示 user_id | `AppointmentRecord` 增加 user_name，查询时 join users，模板渲染用户名 | 功能用例 TC-ADMIN-05 转为通过 |

**重构安全性验证**：每次重构后执行全量 `pytest`（149 → 164 条全绿）与功能测试脚本（27/27 通过），
确认「功能不变」。

## 7. 测试资产

| 资产 | 位置 | 规模 |
|---|---|---|
| 单元测试 | `tests/unit/` | 校验规则、用户服务、状态机、契约、白盒路径（71 条） |
| 集成测试 | `tests/integration/` | 仓储 CRUD、预约服务、评价服务、UI 流程、SQL 实现替换（93 条） |
| 冒烟测试 | `tests/test_smoke.py` | 首页与健康检查（2 条） |
| 黑盒功能测试脚本 | `tools/run_functional_tests.py` | 27 条用例，真实 HTTP 执行 |
| 覆盖率 | `reports/测试证据/coverage-report.txt` | 全项目 88%，核心业务 88%–100% |

## 8. 交付清单

| 类别 | 交付物 | 位置 |
|---|---|---|
| 源代码 | 应用代码 | `app/` |
| 源代码 | 配置与入口 | `config.py`、`run.py`、`requirements.txt` |
| 数据库脚本 | 建表脚本 | `scripts/schema.sql` |
| 数据库脚本 | 初始化与演示数据命令 | `flask init-db`、`flask seed-db` |
| 项目文档 | 本文件（概述/架构/模块/数据库/部署） | `docs/architecture.md` |
| 项目文档 | 需求基线、用户故事、过程论证 | `docs/requirements.md`、`docs/user-stories.md`、`docs/process-rationale.md` |
| 项目文档 | 模块设计与耦合分析、领域模型与表结构 | `docs/module-design.md`、`docs/domain-model.md` |
| 项目文档 | 交互设计、黑盒/白盒测试说明 | `docs/ui-design.md`、`docs/blackbox-testing.md`、`docs/whitebox-testing.md` |
| 测试资产 | 自动化测试与功能测试脚本 | `tests/`、`tools/` |
| 实验报告 | 十份实验报告 | `reports/软件构造实验报告/`、`reports/测试证据/` |
| 版本管理 | Git 仓库与实验标签 | `.git`，标签 `lab01`~`lab10` |

## 9. Git 历史与标签

每个实验独立成标签，标签内包含该增量对应的代码、测试与文档提交：

| 标签 | 对应实验 | 主要提交 |
|---|---|---|
| lab01 | 构造一 项目初始化 | 应用工厂 + 需求基线 + 提交规范 |
| lab02 | 构造二 模块化构造 | TDD 红阶段 → 绿阶段 → 测试用例表 |
| lab03 | 构造三 数据处理与面向对象 | 数据模型 → SQLAlchemy 仓储 → 契约与状态机 |
| lab04 | 构造四 用户交互 | 五个蓝图 + 表单 + 会话 + 19 条 UI 集成测试 |
| lab05 | 测试一 黑盒功能测试 | 27 条功能用例执行 + 2 个缺陷记录 |
| lab06 | 测试二 白盒与单元测试 | 13 条独立路径 + 覆盖率统计 |
| lab07 | 构造五 重构与交付 | 服务工厂、评价服务下沉、缺陷修复、交付文档 |

> 标签按**实际执行顺序**编号；README 中的实验进度表给出对应关系。
