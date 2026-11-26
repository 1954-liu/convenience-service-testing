# 便民服务系统 · 模块结构与核心模块详细设计（实验二产出）

> 对应实验二「模块化软件构造」：功能分解 → 模块结构图 → 耦合分析 → 核心模块详细设计 → TDD 构造。

## 1. 功能分解

### 1.1 分解原则

- **高内聚**：一个模块内部只处理同一类职责（如用户管理只负责账户相关操作）。
- **低耦合**：模块之间通过明确的接口/数据传递交互，不共享内部实现细节。
- **边界清晰**：每个模块有唯一的职责归属，同一功能不重复出现在两个模块。
- **可增量交付**：每个模块都能独立构造与测试，便于按实验推进。

### 1.2 功能分解树

```
便民服务系统
├── M1 用户管理
│   ├── 注册（字段校验、唯一性检查、密码哈希）
│   ├── 登录认证（用户名 + 密码）
│   ├── 退出登录（会话清理）
│   └── 个人信息维护
├── M2 服务查询
│   ├── 关键词搜索（1–50 字符）
│   ├── 分类浏览
│   └── 服务详情查看
├── M3 在线预约
│   ├── 预约创建（时段容量校验）
│   ├── 预约查询
│   └── 预约状态流转（pending/confirmed/cancelled/completed）
├── M4 公告资讯
│   ├── 公告列表 / 详情
│   └── 关键词搜索
├── M5 反馈评价
│   ├── 提交评价（评分 + 内容）
│   └── 历史评价查看
└── M6 后台管理
    ├── 服务管理（增删改查）
    ├── 用户管理（查看、禁用）
    └── 预约管理（查看、确认、取消）
```

## 2. 模块结构图（分层）

系统采用**三层结构**：表现层（蓝图/路由）→ 业务逻辑层 → 数据访问层。实验二实现业务逻辑层的用户管理模块。

```
┌─────────────────── 表现层：app/blueprints（实验四实现）───────────────────┐
│  main  │  auth  │  services  │  appointments  │  notices  │  reviews  │ admin │
└────┬───────┬──────────┬──────────────┬─────────────┬──────────┬─────────┬──────┘
     │       │          │              │             │          │         │
     └───────┴──────────┴──────┬───────┴─────────────┴──────────┴─────────┘
                               │  调用（数据耦合：传参 / DTO）
┌──────────────────────────────▼──────────────────────────────────────────────┐
│                      业务逻辑层：app/services（实验二 / 三）                  │
│  user_service（实验二）  appointment_service（实验三）  service_service（实验三）│
│  review_service（实验四）                                                    │
│  validators：字段校验纯函数（等价类 / 边界值）                                 │
└──────────────────────────────┬──────────────────────────────────────────────┘
                               │  依赖抽象接口（依赖倒置，数据耦合）
┌──────────────────────────────▼──────────────────────────────────────────────┐
│              数据访问层：app/services/repositories + app/models（实验三）      │
│  UserRepository（抽象接口）                                                  │
│    ├── InMemoryUserRepository（实验二，TDD 用）                               │
│    └── SqlAlchemyUserRepository（实验三，替换实现，业务代码不改）             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 3. 模块职责边界

| 模块 | 职责 | 明确不负责 |
|---|---|---|
| M1 用户管理 | 账户注册校验、唯一性、密码哈希、登录认证 | 不负责页面渲染、不负责预约业务 |
| M2 服务查询 | 服务搜索、分类、详情数据获取 | 不负责预约容量判断 |
| M3 在线预约 | 预约创建、容量校验、状态流转 | 不负责用户注册、不直接操作页面 |
| M4 公告资讯 | 公告存取与搜索 | 不涉及用户与预约 |
| M5 反馈评价 | 评价提交与查询，校验评价资格 | 不负责预约状态变更 |
| M6 后台管理 | 服务/用户/预约的管理动作 | 不重复实现业务规则，调用下层 service |
| 业务逻辑层 | 承载可复用的业务规则，可脱离 Web/DB 单测 | 不依赖 Flask 请求上下文 |
| 数据访问层 | 统一封装持久化，屏蔽 SQL/ORM 细节 | 不包含业务判断 |

## 4. 依赖关系与耦合分析

### 4.1 依赖关系

| 依赖对 | 依赖强度 | 耦合类型 | 说明 |
|---|---|---|---|
| 蓝图 → service 层 | 强 | **数据耦合** | 只传参数/DTO，不共享内部状态 |
| user_service → validators | 强 | **数据耦合** | 传字段值，返回规范值或异常对象 |
| user_service → UserRepository | 强（依赖抽象） | **数据耦合 + 依赖倒置** | 只依赖接口，可注入内存/ORM 实现 |
| appointments → services | 强 | **数据耦合** | 需服务项目信息（id/名称/容量） |
| reviews → appointments | 强 | **数据耦合** | 评价必须关联已完成的预约记录 |
| auth ↔ appointments | 强 | **控制耦合** | 登录态/权限决定是否允许预约（实验四） |
| reviews → auth | 强 | **控制耦合** | 未登录不可评价 |
| admin → auth | 强 | **控制耦合** | 管理员身份校验后才能进入后台 |
| appointments → admin | 弱 | **数据耦合** | 单向提交预约记录，无反向依赖 |
| services ↔ notices | 无 | **无耦合** | 两个独立模块，可并行开发 |
| 各模块 → 数据库连接 | 强 | **公共耦合** | 共享数据库，实验三通过仓储层收口，禁止业务层直接写 SQL |

### 4.2 耦合控制结论

1. **用户管理模块与全系统耦合度最低**：只被「登录态」引用，几乎不被业务数据依赖，是最适合作为第一个核心模块独立构造的对象。
2. **最大的耦合风险在 auth ↔ appointments 与 reviews ↔ appointments 的控制耦合**：实验四实现时必须以「登录态 + 权限服务」统一收口，避免在每个路由里重复写判断。
3. **`repositories` 抽象层把「公共耦合」限制在数据访问层**，业务层不感知数据库，这是本实验最重要的解耦手段。

## 5. 核心模块选择：用户管理模块

**选择理由：**

1. 用户管理是系统的**入口模块**，其余模块都依赖登录态，先构造它收益最大；
2. 其业务规则（用户名、密码、邮箱、手机号）**天然适合等价类划分与边界值分析**，便于满足实验要求 5；
3. 预约模块的数据结构与状态机在指导书实验三中另有专门要求（「分析预约管理模块涉及的数据结构」），故本实验不提前实现，避免与实验三重复。

## 6. 用户管理模块详细设计

### 6.1 模块内部分层

| 层 | 文件 | 类 / 函数 | 职责 |
|---|---|---|---|
| 异常模型 | `services/errors.py` | `ServiceError` / `ValidationError` / `ValidationErrors` / `ConflictError` | 统一业务错误，便于表现层转换提示 |
| 校验规则 | `services/validators.py` | `validate_username` / `validate_password` / `validate_email` / `validate_phone` / `validate_keyword` / `validate_registration` | 纯函数，单字段规则与多字段聚合 |
| 领域对象 | `services/repositories.py` | `UserAccount` | 账户数据结构（dataclass） |
| 数据访问 | `services/repositories.py` | `UserRepository`（ABC）/ `InMemoryUserRepository` | 仓储接口 + 内存实现 |
| 业务服务 | `services/user_service.py` | `UserService.register` / `authenticate` / `_ensure_unique` | 注册与认证流程编排 |

### 6.2 数据结构选择

| 数据结构 | 选择 | 理由 |
|---|---|---|
| 账户表示 | `@dataclass UserAccount` | 字段固定、无复杂行为，用 dataclass 消除样板代码；`password_hash` 保证不落明文 |
| 错误聚合 | `ValidationErrors.errors: list[ValidationError]` | 一次注册可返回多个字段错误，页面可逐字段回显（`as_dict()`） |
| 用户名索引 | `dict[str, UserAccount]`（keys 小写） | 唯一性检查 O(1)；大小写不敏感由 key 归一化实现 |
| 邮箱查询 | 线性遍历 | 数据量小；实验三改用数据库 `UNIQUE` 索引 + 条件查询 |
| 主键生成 | `itertools.count(1)` | 内存实现模拟自增主键，测试可预期（首个 id=1） |

### 6.3 关键算法

**（1）注册流程（四步，先校验后写库）**

```
输入 data
  ↓
① validate_registration(data)  → 聚合所有字段错误，失败则抛 ValidationErrors（不产生任何写入）
  ↓
② _ensure_unique(clean)        → 用户名 / 邮箱唯一性，冲突抛 ConflictError（不产生任何写入）
  ↓
③ 构造 UserAccount，密码 generate_password_hash() 只存哈希
  ↓
④ repository.add(account)      → 返回带 id 的账户
```

先校验后写入的**原子性**保证由测试 `test_register_does_not_persist_on_validation_error` 与
`test_register_does_not_persist_on_conflict` 验证。

**（2）登录认证（三重判定，失败统一返回 None）**

```
account = repository.find_by_username(username)
if account 不存在 or 已禁用: return None        ← 判定 1 / 2
if not check_password_hash(account.password_hash, password): return None  ← 判定 3
return account
```

三个失败分支返回同一结果，**不暴露「用户不存在」与「密码错误」的区别**，避免用户名枚举攻击。

**（3）字段校验分步判定**

以用户名为例，不用单条正则一次判定，而是分步：`空值 → 长度下界 → 长度上界 → 首字符 → 字符集`。
好处：① 用户提示精确；② 为测试二的白盒测试提供清晰的判定/条件分支。

### 6.4 高内聚 / 低耦合的具体体现

| 指标 | 体现 |
|---|---|
| 高内聚 | `validators` 只做校验、`user_service` 只做流程编排、`repositories` 只做存取，三者互不越界 |
| 低耦合 | 业务层**不 import Flask、不 import SQLAlchemy**，测试无需启动 Web 服务与数据库 |
| 依赖倒置 | `UserService` 依赖 `UserRepository` 抽象；实验三新增 SQLAlchemy 实现即可，**业务代码零修改** |
| 可替换性 | `hasher` / `checker` 通过构造函数注入，测试可替换为轻量实现 |

## 7. TDD 构造过程

| 阶段 | 动作 | 提交 |
|---|---|---|
| 红 | 先写 54 条测试用例（`tests/unit/`），此时实现类不存在，pytest 收集失败 | `c3cf746 test(user): 添加用户管理模块失败用例（TDD 红阶段）` |
| 绿 | 实现 `errors / validators / repositories / user_service`，56 条测试全部通过（含实验一冒烟 2 条） | `c6a570f feat(user): 实现用户管理模块核心业务（TDD 绿阶段）` |
| 重构 | 校验规则拆分为独立纯函数、仓储抽为抽象接口；无功能变更 | 随绿阶段一并完成 |

**测试统计**：`pytest -q` → `56 passed`（本实验新增 54 条，其中校验规则 42 条、服务逻辑 12 条）。

## 8. 遗留与下一步

1. 本实验的 `InMemoryUserRepository` 只用于测试；实验三将新增 `SqlAlchemyUserRepository` 并建立数据库表结构。
2. 页面层（注册/登录表单、错误提示）在实验四实现，本模块不涉及 HTML。
3. 服务查询、预约、评价模块的 service 层在实验三/四按同一模式扩展。
