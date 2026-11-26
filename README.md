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
| 数据库 | SQLite（开发/测试），可切换 MySQL 8.0 |
| 用户认证 | Flask-Login |
| 表单处理 | Flask-WTF |
| 前端 | HTML/CSS/JavaScript + Bootstrap 5 |
| 版本管理 | Git |
| 测试 | pytest、coverage.py（实验二起） |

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
| 测试实验五 | 测试管理与测试报告 | ⬜ |

> 实验报告命名格式：`学号+姓名+实验名称`，统一放在 `reports/` 下。
