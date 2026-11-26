# 便民服务系统 · 领域模型、契约式设计与数据持久化（实验三产出）

> 对应实验三「数据处理与面向对象的软件构造」：
> 领域对象与类关系 → 契约式设计 → 预约模块数据结构 → 数据库表结构（3NF）→ ORM 映射 → 数据访问层 → 表驱动编程。

## 1. 领域类模型

### 1.1 领域对象识别

| 领域对象 | 说明 | 主要属性 |
|---|---|---|
| User 用户 | 系统的账户主体，普通用户与管理员共用一个实体（`is_admin` 区分角色） | 用户名、邮箱、手机号、密码哈希、是否启用、是否管理员 |
| Service 服务项目 | 可被预约的便民服务，定义分类、时段容量与服务时长 | 名称、分类、容量、时长、是否上架 |
| Appointment 预约记录 | 用户对某服务某时段的预约，带状态生命周期 | 用户、服务、时段起点、状态、备注 |
| Review 评价 | 用户对已完成预约的评价，一条预约最多一条评价 | 评分、内容 |
| Notice 公告 | 独立发布的资讯，不与其他实体关联 | 标题、正文、是否发布 |

### 1.2 类图

```
                 ┌─────────────────┐
                 │      User       │
                 ├─────────────────┤
                 │ id              │
                 │ username  UQ    │
                 │ email     UQ    │
                 │ phone           │
                 │ password_hash   │
                 │ is_active       │
                 │ is_admin        │
                 └────────┬────────┘
                          │ 1
                          │           关联：一个用户可有多条预约
                          │ N
                 ┌────────▼─────────┐        N      1   ┌─────────────────┐
                 │   Appointment    ├──────────────────►│     Service     │
                 ├──────────────────┤    关联：服务可被  ├─────────────────┤
                 │ id               │    多次预约         │ id              │
                 │ user_id     FK   │                     │ name      UQ    │
                 │ service_id  FK   │                     │ category        │
                 │ slot_start       │                     │ capacity_per_slot│
                 │ status           │                     │ duration_minutes│
                 │ remark           │                     │ is_active       │
                 └────────┬─────────┘                     └─────────────────┘
                          │ 1
                          │           组合：删预约级联删评价
                          │ 0..1
                 ┌────────▼─────────┐        ┌─────────────────┐
                 │      Review      │        │     Notice      │
                 ├──────────────────┤        ├─────────────────┤
                 │ appointment_id UQ│        │ id              │
                 │ rating  1..5     │        │ title           │
                 │ content          │        │ content         │
                 └──────────────────┘        │ is_published    │
                                             └─────────────────┘
                                             （独立实体，无外键）
```

### 1.3 类之间的关系

| 关系 | 参与者 | 类型 | 说明 |
|---|---|---|---|
| 用户 — 预约 | User 1 : N Appointment | **关联**（带组合特性） | `User.appointments` 配置 `cascade="all, delete-orphan"`，删除用户时其预约一并删除 |
| 服务 — 预约 | Service 1 : N Appointment | **关联** | 服务不可随意删除（实验四后台需先校验是否已被预约），避免破坏历史记录 |
| 预约 — 评价 | Appointment 1 : 0..1 Review | **组合** | 评价依附于预约，`appointment_id` 唯一；删预约时评价级联删除 |
| 公告 | 无关联 | 独立实体 | 与用户/预约/服务均无外键，可独立开发和测试 |
| 继承 | 无 | — | 领域对象保持扁平；角色差异用 `is_admin` 字段表达，避免为两个角色做类继承导致表结构复杂化 |

## 2. 契约式设计（Design by Contract）

### 2.1 契约如何落地

- 每个关键方法的 docstring 写明 **Pre（前置条件）/ Post（后置条件）**；
- 方法开头 `require(...)` 检查前置条件；
- 方法返回前 `ensure(...)` 检查后置条件；
- 对象状态用 `check_invariant(...)` 检查不变量（`AppointmentService._assert_invariants`）。

契约违反抛出独立异常（`PreconditionError` / `PostconditionError` / `InvariantError`），
便于区分「调用方违反约定」与「实现自身有缺陷」，也便于测试精确断言。

### 2.2 用户管理模块契约

| 方法 | 前置条件 Pre | 后置条件 Post |
|---|---|---|
| `UserService.register` | 用户名/密码/邮箱/手机号合法；用户名、邮箱未被占用 | 返回账户已持久化（有 id）；`password_hash` 为哈希而非明文 |
| `UserService.update_profile` | 用户存在；邮箱（若修改）合法且未被他人占用 | 返回账户的邮箱/手机号已更新 |
| `UserService.deactivate` | 用户存在 | 账户 `is_active == False`，后续认证失败 |
| `UserService.delete` | 用户存在 | 删除后按 id 查询返回 None |

### 2.3 预约管理模块契约

| 方法 | 前置条件 Pre | 后置条件 Post |
|---|---|---|
| `AppointmentService.create` | user_id 为正整数；slot_start 为合法 datetime 且晚于当前时间；服务存在且启用；该时段有效预约数 < 容量 | 记录已持久化（有主键）且状态为 `pending`；该时段占用数 = 创建前 + 1 |
| `AppointmentService.cancel` | 预约存在；当前状态允许 `cancel`；时段尚未开始 | 状态变为 `cancelled`；占用数相应减少 |
| `AppointmentService.confirm` | 预约存在；当前状态允许 `confirm` | 状态变为 `confirmed` |
| `AppointmentService.complete` | 预约存在；当前状态允许 `complete` | 状态变为 `completed` |

**不变量（Invariant）**：任何已持久化的预约记录都必须满足
① id 非空；② status 属于 `{pending, confirmed, cancelled, completed}`；③ slot_start 非空。
每次创建/流转后都会调用 `_assert_invariants` 校验。

### 2.4 代码示例（预约创建）

```python
def create(self, user_id, service_id, slot_start, remark=""):
    """Pre: user_id>0；slot_start 晚于当前时间；服务存在且启用；时段未满。
       Post: 状态 pending、已持久化、占用数 +1。"""
    require(isinstance(user_id, int) and user_id > 0, "用户 ID 非法。", field="user_id")
    require(slot_start > datetime.now(), "预约时段必须晚于当前时间。", field="slot_start")
    service = self._services.get(service_id)
    require(service is not None, "服务项目不存在。", field="service_id")
    require(service.is_active, "服务项目已下架，无法预约。", field="service_id")
    before = self._appointments.count_active_in_slot(service_id, slot_start)
    require(before < service.capacity_per_slot, "该时段已满……", field="slot_start")

    record = self._appointments.add(AppointmentRecord(...))

    after = self._appointments.count_active_in_slot(service_id, slot_start)
    ensure(after == before + 1, "预约创建后，该时段占用数未正确增加。")
    ensure(record.id is not None, "预约未能持久化（缺少主键）。")
    self._assert_invariants(record)
    return record
```

## 3. 预约管理模块的数据结构分析

| 数据 | 数据结构 | 选择理由 |
|---|---|---|
| 预约时段 | `slot_start: datetime` + 由 `service.duration_minutes` 推导的 `slot_end` | 时段结束时间可由服务时长推导，落库会造成传递依赖（违反 3NF）；用「起点 + 时长」表达也更灵活 |
| 预约状态 | 字符串字典值 + 表驱动迁移表 `TRANSITIONS` | 取值有限且状态机规则集中；新增状态只改一张表，不改任何分支 |
| 用户—预约 | 外键 `user_id`（一对多） | 关系清晰、引用完整性由数据库保证 |
| 服务—预约 | 外键 `service_id`（一对多） | 同上，且便于按服务统计 |
| 时段占用统计 | 复合索引 `(service_id, slot_start, status)` + `COUNT` 查询 | 容量校验是高频操作，索引把统计从全表扫描降为索引范围扫描 |
| 用户预约列表 | `user_id` 索引 + 按 `slot_start` 排序 | 个人中心列表查询 |
| 重复/超量防护 | 业务层容量校验（`pending` + `confirmed` 计入占用） | 语义正确：取消后可重新预约；被取消的记录不占容量 |

## 4. 数据库表结构（满足第三范式）

### 4.1 表定义

**users 用户表**

| 列 | 类型 | 约束 |
|---|---|---|
| id | INTEGER | PK, 自增 |
| username | VARCHAR(20) | NOT NULL, UNIQUE, INDEX |
| email | VARCHAR(120) | NOT NULL, UNIQUE, INDEX |
| phone | CHAR(11) | NOT NULL |
| password_hash | VARCHAR(255) | NOT NULL |
| is_active | BOOLEAN | NOT NULL, 默认 TRUE |
| is_admin | BOOLEAN | NOT NULL, 默认 FALSE |
| created_at | DATETIME | NOT NULL |

约束：`CHECK(length(username) BETWEEN 3 AND 20)`、`CHECK(length(phone) = 11)`

**services 服务项目表**

| 列 | 类型 | 约束 |
|---|---|---|
| id | INTEGER | PK |
| name | VARCHAR(50) | NOT NULL, UNIQUE, INDEX |
| category | VARCHAR(20) | NOT NULL, INDEX |
| description | TEXT | 默认 '' |
| capacity_per_slot | INTEGER | NOT NULL, 默认 10, `> 0` |
| duration_minutes | INTEGER | NOT NULL, 默认 30, `> 0` |
| is_active | BOOLEAN | NOT NULL, 默认 TRUE |
| created_at | DATETIME | NOT NULL |

**appointments 预约记录表**

| 列 | 类型 | 约束 |
|---|---|---|
| id | INTEGER | PK |
| user_id | INTEGER | FK → users.id（ON DELETE CASCADE）, INDEX |
| service_id | INTEGER | FK → services.id, INDEX |
| slot_start | DATETIME | NOT NULL |
| status | VARCHAR(12) | NOT NULL, CHECK ∈ 四个状态 |
| remark | VARCHAR(200) | 默认 '' |
| created_at | DATETIME | NOT NULL |

索引：`ix_appointments_slot (service_id, slot_start, status)`

**notices 公告表**

| 列 | 类型 | 约束 |
|---|---|---|
| id | INTEGER | PK |
| title | VARCHAR(100) | NOT NULL, INDEX, `length BETWEEN 1 AND 100` |
| content | TEXT | NOT NULL |
| is_published | BOOLEAN | 默认 TRUE |
| created_at | DATETIME | NOT NULL |

**reviews 评价表**

| 列 | 类型 | 约束 |
|---|---|---|
| id | INTEGER | PK |
| appointment_id | INTEGER | FK → appointments.id, UNIQUE, NOT NULL |
| rating | INTEGER | NOT NULL, `CHECK(rating BETWEEN 1 AND 5)` |
| content | VARCHAR(200) | 默认 '', `CHECK(length ≤ 200)` |
| created_at | DATETIME | NOT NULL |

### 4.2 第三范式论证

| 范式 | 检验 | 结论 |
|---|---|---|
| 1NF | 所有列都是原子值，无重复组 | 满足 |
| 2NF | 所有表都是单列主键，不存在「非主键列只依赖复合主键的一部分」 | 满足 |
| 3NF | 非主键列之间无传递依赖：① `appointments` 不存 `service_name`/`capacity`（可从 `services` 连接得到）；② `appointments` 不存 `slot_end`（可由 `slot_start + duration_minutes` 推导）；③ `reviews` 不存 `user_id`/`service_id`（可由 `appointment_id` 连接得到） | 满足 |

> 取舍说明：`reviews` 每次查询评价者需要 JOIN 预约与用户。这里优先保证范式与一致性（评价者不会因冗余字段与真实数据不一致），
> 若后续查询成为瓶颈，可在实验五用「物化视图 / 缓存」而不是反范式字段来解决。

### 4.3 建表与验证

```bash
flask --app run.py init-db        # 创建全部表
```

验证结果（开发库 SQLite）：

```
TABLES: appointments, notices, reviews, services, users
INDEXES: ix_appointments_service_id, ix_appointments_slot, ix_appointments_user_id,
         ix_notices_title, ix_reviews_appointment_id, ix_services_category,
         ix_services_name, ix_users_email, ix_users_username
```

## 5. ORM 映射关系

| 数据库表 | ORM 模型 | 业务层 DTO | 说明 |
|---|---|---|---|
| users | `User` | `UserAccount` | 仓储负责行 ↔ DTO 映射 |
| services | `Service` | `ServiceRecord` | 同上 |
| appointments | `Appointment` | `AppointmentRecord` | `slot_end` 是模型的计算属性，不落库 |
| notices | `Notice` | —（实验四实现） | — |
| reviews | `Review` | —（实验四实现） | — |

关系映射：`User.appointments ↔ Appointment.user`、`Service.appointments ↔ Appointment.service`、
`Appointment.review ↔ Review.appointment`（一对一，`uselist=False`）。

## 6. 数据访问层设计

```
业务服务层  user_service / appointment_service
      │  只依赖抽象接口，只看到 DTO
      ▼
仓储接口层  UserRepository / ServiceRepository / AppointmentRepository（ABC）
      │
      ├── InMemoryUserRepository        （实验二：无数据库 TDD）
      └── SqlAlchemyUserRepository      （实验三）
          SqlAlchemyServiceRepository
          SqlAlchemyAppointmentRepository
      │  ORM 行 ⇄ DTO 映射、会话提交、查询构建
      ▼
数据模型层  User / Service / Appointment / Notice / Review
```

**设计要点：**

1. **业务层零 SQL、零 ORM import**：`user_service.py` / `appointment_service.py` 只 import 抽象接口与 DTO，
   可用 `grep -r "sqlalchemy" app/services/*.py` 验证（仅 `sql_repositories.py` 命中）。
2. **可替换性**：实验二的 54 条用户用例与实验三的 SQL 实现共用同一份 `UserService` 代码，
   证明「对扩展开放、对修改关闭」。
3. **映射集中**：ORM 行 → DTO 的转换只写在 `sql_repositories.py` 的 `_to_account/_to_service/_to_appointment` 三个函数里，
   表结构变化时只需改一处。

## 7. 表驱动编程

对应实验三要求 6：用表代替重复的条件判断。

**预约状态迁移**（`app/services/state_machine.py`）：

```python
TRANSITIONS = {
    ("pending", "confirm"): "confirmed",
    ("pending", "cancel"): "cancelled",
    ("confirmed", "complete"): "completed",
    ("confirmed", "cancel"): "cancelled",
}
```

调用方统一走 `can_transition()` / `next_status()`，没有一处 if/elif 分支。

**对比：不用表驱动的写法**（反面示例）：

```python
if status == "pending" and action == "confirm":
    return "confirmed"
elif status == "pending" and action == "cancel":
    return "cancelled"
elif status == "confirmed" and action == "complete":
    return "completed"
elif status == "confirmed" and action == "cancel":
    return "cancelled"
else:
    raise ...
```

新增一种状态或一条迁移时，表驱动只需改 `TRANSITIONS` 一行；if/elif 写法要改代码逻辑、重新回归全部迁移路径。

**同样用表驱动的还有：** `STATUS_LABELS`（状态中文名）、`SERVICE_CATEGORIES`（分类代码 → 中文名）。

## 8. 测试与验证

| 测试文件 | 覆盖内容 | 用例数 |
|---|---|---|
| `tests/unit/test_state_machine.py` | 合法/非法迁移、状态字典完整性、分类映射 | 14 |
| `tests/unit/test_contracts.py` | 前置/后置/不变量断言与异常类型 | 5 |
| `tests/integration/test_sql_user_repository.py` | 用户增删改查、大小写不敏感查询、唯一约束 | 12 |
| `tests/integration/test_appointment_service.py` | 创建、容量上限、状态流转、前置条件、不变量 | 14 |
| `tests/integration/test_user_service_sql.py` | 换 SQL 仓储后业务代码零修改、资料维护、删除 | 8 |

全量执行：`pytest -q` → **111 passed**（实验一/二 58 条 + 实验三 53 条）。

## 9. 遗留与下一步

1. 公告、评价模块只用到了表结构，业务与页面在实验四实现；
2. 实验四实现页面与表单后，`PreconditionError` / `ValidationErrors` 需要统一转换成页面提示；
3. 管理员维护服务项目时，删除服务需先校验是否已有预约（当前预留）。
