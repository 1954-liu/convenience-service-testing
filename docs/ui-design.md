# 便民服务系统 · 用户交互设计说明（实验四产出）

> 对应构造实验四「用户交互的软件构造」：
> 角色与场景 → 页面结构与导航 → 页面实现 → 表单处理 → 会话与权限 → 反馈机制 → 集成测试。

## 1. 用户角色与典型场景

### 1.1 角色

| 角色 | 权限范围 |
|---|---|
| 游客（未登录） | 浏览服务列表、搜索、查看服务详情与评价；不能预约、不能评价 |
| 普通用户 | 注册、登录、维护个人信息、查询服务、在线预约、取消预约、对已完成预约评价 |
| 管理员 | 普通用户全部权限 + 后台管理（服务维护、用户启停、预约确认/完成/取消） |

### 1.2 典型场景与操作流程

**场景 A：普通用户首次预约**

```
首页 → 服务查询（输入关键词/浏览列表）→ 服务详情
     → 点击「预约该服务」→ 未登录则跳转登录页（记录 next）
     → 登录成功回到预约页 → 选择服务与时段、填写备注
     → 提交 → 校验通过则写入数据库 → 跳转「我的预约」并提示成功
```

**场景 B：用户取消预约**

```
我的预约 → 找到 pending/confirmed 的记录 → 点击「取消预约」
        → 浏览器二次确认 → 后端校验状态机与时段 → 状态变为 cancelled → 提示已取消
```

**场景 C：完成后评价**

```
我的预约（completed）→ 点击「评价」→ 5 星单选 + 评价内容（1–200 字）
                    → 提交 → 提示成功 → 跳转服务详情页，评价出现在列表中
```

**场景 D：管理员处理预约**

```
登录（管理员）→ 后台首页（统计卡片）→ 预约管理
              → pending：确认 / 取消；confirmed：完成 / 取消
              → 操作后回到列表，状态徽章实时更新
```

## 2. 页面结构设计

### 2.1 站点地图

```
首页 /
├── 服务查询 /services/
│   └── 服务详情 /services/<id>
│       └── 在线预约 /appointments/new?service_id=<id>（需登录）
├── 用户管理
│   ├── 注册 /auth/register
│   ├── 登录 /auth/login
│   ├── 退出 /auth/logout（需登录）
│   └── 个人信息 /auth/profile（需登录）
├── 我的预约 /appointments/（需登录）
│   └── 提交评价 /reviews/new/<appointment_id>（需登录，已完成预约）
└── 后台管理 /admin/（需管理员）
    ├── 服务管理 /admin/services
    ├── 用户管理 /admin/users
    └── 预约管理 /admin/appointments
```

### 2.2 导航设计

- 顶部固定导航栏，左侧为品牌与主功能入口（服务查询 / 我的预约 / 后台管理），右侧为账户区（登录/注册 或 用户名/退出）。
- 导航项**按角色与登录态动态显示**：未登录不显示「我的预约」「后台管理」；非管理员不显示「后台管理」。
- 全局只有一层导航，避免多层菜单带来的迷失感；页面内部通过面包屑式返回按钮（如「← 返回服务列表」）回到上一级。

### 2.3 页面跳转逻辑

| 操作 | 成功跳转 | 失败处理 |
|---|---|---|
| 注册 | `/auth/login`，提示「注册成功，请登录」 | 停留注册页，字段级错误提示 |
| 登录 | 原访问页（`next`）或首页，提示「欢迎回来」 | 停留登录页，提示「用户名或密码错误」 |
| 退出 | 首页，提示「已退出登录」 | — |
| 提交预约 | `/appointments/`，提示成功 | 停留预约页，字段错误或容量不足提示 |
| 取消预约 | `/appointments/`，提示已取消 | 提示业务原因（如已开始无法取消） |
| 提交评价 | 服务详情页，评价出现在列表 | 停留评价页，字段错误提示 |
| 后台确认/完成/取消 | `/admin/appointments`，提示操作成功 | 提示业务原因（如状态不允许） |

### 2.4 交互设计原则的落地

| 原则 | 具体做法 |
|---|---|
| 一致性 | 所有页面继承 `base.html`；按钮样式、表单布局、错误提示位置统一；状态统一用徽章表达（待确认/已确认/已取消/已完成） |
| 简洁性 | 每页只保留一个主操作（主按钮），次要操作使用 outline 样式；列表页只展示关键列，详情放二级页 |
| 可反馈性 | 每个写操作都有 flash 提示（成功/警告/错误）；危险操作（取消预约）有浏览器二次确认；表单错误就近显示在字段下方 |
| 可预判性 | 预约页展示「时段容量有限」提示；未登录点击预约会先登录再回到原页面，不丢失操作意图 |

## 3. 页面实现清单

| 页面 | 路由 | 方法 | 模板 | 权限 |
|---|---|---|---|---|
| 首页 | `/` | GET | `main/index.html` | 公开 |
| 服务查询 | `/services/` | GET | `services/index.html` | 公开 |
| 服务详情 | `/services/<id>` | GET | `services/detail.html` | 公开 |
| 注册 | `/auth/register` | GET/POST | `auth/register.html` | 公开 |
| 登录 | `/auth/login` | GET/POST | `auth/login.html` | 公开 |
| 退出 | `/auth/logout` | GET | — | 登录 |
| 个人信息 | `/auth/profile` | GET/POST | `auth/profile.html` | 登录 |
| 我的预约 | `/appointments/` | GET | `appointments/index.html` | 登录 |
| 新建预约 | `/appointments/new` | GET/POST | `appointments/create.html` | 登录 |
| 取消预约 | `/appointments/<id>/cancel` | POST | — | 登录（本人） |
| 提交评价 | `/reviews/new/<appointment_id>` | GET/POST | `reviews/create.html` | 登录（本人、已完成） |
| 后台首页 | `/admin/` | GET | `admin/index.html` | 管理员 |
| 服务管理 | `/admin/services` | GET/POST | `admin/services.html` | 管理员 |
| 用户管理 | `/admin/users` | GET | `admin/users.html` | 管理员 |
| 启停用户 | `/admin/users/<id>/toggle` | POST | — | 管理员 |
| 预约管理 | `/admin/appointments` | GET | `admin/appointments.html` | 管理员 |
| 预约状态流转 | `/admin/appointments/<id>/<action>` | POST | — | 管理员 |

模板组织：`base.html` 提供导航、flash 区域、页脚与内容块；`_macros.html` 提供表单字段渲染宏与状态徽章宏，
所有子模板通过 `{% extends %}` / `{% from ... import ... %}` 复用，避免重复 HTML。

## 4. 表单处理

| 表单 | 字段 | 校验来源 | 错误展示 |
|---|---|---|---|
| RegisterForm | 用户名、密码、确认密码、邮箱、手机号 | services 层 `validate_registration` | 字段下方红色提示 |
| LoginForm | 用户名、密码 | 认证结果 | flash 顶部提示 |
| ProfileForm | 邮箱、手机号 | `validate_email` / `validate_phone` | 字段下方提示 |
| AppointmentForm | 服务、时段、备注 | `AppointmentService.create` 前置条件 | 字段下方 / flash |
| ReviewForm | 评分、内容 | WTForms 基础约束（1–5、≤200） | 字段下方提示 |
| ServiceForm | 名称、分类、容量、时长、简介、上下架 | WTForms 范围约束 + 数据库唯一约束 | 字段下方 / flash |

**关键设计：前后端只有一套校验规则。**
WTForms 只做「必填、基础长度」，真正的业务规则（用户名规则、密码强度、手机号格式、唯一性、时段容量）
全部在 services 层实现；视图捕获 `ServiceError` 后调用 `handle_service_error()`，
按异常里的 `field` 把消息回填到对应表单字段——因此同一个规则不会出现「前端通过、后端拒绝」或两处提示不一致。

## 5. 会话与权限

- 使用 **Flask-Login** 管理登录状态：登录成功 `login_user()` 写入会话，退出 `logout_user()` 清理。
- 业务层的 `UserAccount` 不依赖 Web 框架，通过 `app/auth_user.py` 的 `LoginUser(UserMixin)` 适配为当前用户对象。
- `user_loader` 每次请求按会话中的 user_id 重新查询用户，**用户被停用后立即失效**（测试 `test_admin_denies_normal_user` 相关场景）。
- 未登录访问受保护路由：`login_required` 自动重定向到 `/auth/login?next=...`，登录成功后回到原页面。
- 管理员路由使用自定义 `admin_required`：未登录跳转登录页，已登录但非管理员返回 403。

**权限矩阵**

| 路由 | 游客 | 普通用户 | 管理员 |
|---|---|---|---|
| `/`、`/services/*` | ✅ | ✅ | ✅ |
| `/auth/register`、`/auth/login` | ✅ | 重定向首页 | 重定向首页 |
| `/appointments/*`、`/reviews/*` | 重定向登录 | ✅（仅本人数据） | ✅ |
| `/admin/*` | 重定向登录 | 403 | ✅ |

## 6. 反馈机制

| 反馈类型 | 实现 |
|---|---|
| 操作成功 | flash `success`（绿色），如「预约提交成功」「评价提交成功」 |
| 业务拒绝 | flash `danger`（红色），如「该时段已满」「预约时段已开始，无法取消」 |
| 需要注意 | flash `warning`（黄色），如「只有已完成的预约才能评价」 |
| 字段错误 | 表单控件加 `is-invalid` 并在下方显示具体原因 |
| 状态可视 | 预约状态用彩色徽章（待确认=黄、已确认=蓝、已取消=灰、已完成=绿） |
| 危险操作 | 取消预约前浏览器 `confirm()` 二次确认 |

## 7. 集成测试

`tests/integration/test_ui_flows.py`，共 19 条：

| 类别 | 用例 |
|---|---|
| 页面渲染（3） | 首页、服务列表与详情、关键词搜索过滤与超长关键词提示 |
| 注册登录（3） | 注册成功→登录流程、注册字段错误提示、错误密码提示 |
| 会话控制（2） | 未登录访问预约页重定向、退出后会话失效 |
| 在线预约（4） | 创建预约成功、过去时段被拒绝、取消预约、越权取消返回 404 |
| 评价（2） | 未完成预约不能评价、完成后评价出现在服务详情 |
| 后台（5） | 未登录跳登录、普通用户 403、管理员首页、确认预约、管理员操作生效 |

执行结果：`pytest tests/integration/test_ui_flows.py -q` → **19 passed**；全量 `pytest -q` → **130 passed**。

## 8. 未完成项与后续

1. **公告资讯模块（P2）**：数据表已在实验三建好，页面与路由留到后续增量；
2. 预约时段为自由选择，尚未提供「可选时段列表」的下拉选择；
3. 加载状态提示（按钮 loading）未实现，当前仅用 flash 与页面跳转反馈。
