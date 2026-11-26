# 便民服务系统 · 缺陷清单与生命周期（测试实验五产出）

> 对应实验五要求 2、3：缺陷管理与生命周期跟踪。
>
> **工具说明**：缺陷用**自建 Gitea 1.22.6 issue tracker** 管理（http://127.0.0.1:3300/qa/convenience-service）。
>
> 为什么是 Gitea：实验指导书点名的 Jira / Bugzilla / GitHub Issues 在本机都不可用——
> Jira 需要 Atlassian 账号与许可、Bugzilla 依赖 Perl 环境、GitHub Issues 需要远程仓库与账号凭据。
> Gitea 是单文件二进制 + SQLite 的自托管 issue tracker，API 与工作流同构于 GitHub Issues，
> 可完全离线运行，字段（标签）与 Jira 对齐，因此用它承担缺陷管理职责。
>
> 缺陷编号 ↔ issue 编号：**BUG-01 → #1、BUG-02 → #2、BUG-03 → #3**，全部走完
> `新建 → confirmed → fixed → verified → closed` 生命周期，每个状态迁移都有评论记录与标签。
> 证据：`reports/测试证据/issues/`（issue JSON 快照、映射表、页面截图）。

## 1. 缺陷字段定义

| 字段 | 含义 | 本清单取值 |
|---|---|---|
| 编号 | 唯一标识 | BUG-01 … BUG-03 |
| 标题 | 一句话描述 | — |
| 所属模块 | 缺陷所在模块 | 服务查询 / 后台管理 / 在线预约接口 |
| 严重程度 | 对系统的影响 | 阻断 / 严重 / 一般 / 轻微 |
| 优先级 | 修复优先顺序 | P0（立即）/ P1（本迭代）/ P2（计划）/ P3（可延后） |
| 状态 | 生命周期状态 | 新建 / 确认 / 修复中 / 已修复 / 已验证 / 关闭 |
| 重现步骤 | 复现路径 | — |
| 预期 / 实际 | 期望行为与实际行为 | — |
| 发现来源 | 哪个测试活动发现 | 黑盒功能测试 / 集成测试 |
| 关联提交 | 修复与验证的 Git 提交 | 见下表 |

## 2. 缺陷清单

### BUG-01 超长关键词提示后输入被清空

| 项 | 内容 |
|---|---|
| 编号 | BUG-01 |
| 所属模块 | 服务查询 |
| 严重程度 / 优先级 | 轻微 / P3 |
| 发现来源 | 黑盒功能测试（测试实验一，TC-QUERY-04） |
| 重现步骤 | 1. 进入服务查询页；2. 输入 51 个字符；3. 点击搜索 |
| 预期结果 | 提示「关键词长度不能超过 50 个字符」，输入框保留原输入 |
| 实际结果 | 提示正常，但输入框被清空 |
| 根因 | `services/routes.py` 校验失败后把 keyword 置为空串 |
| 修复提交 | `45586a9`（构造实验五 R3） |
| 验证 | 重跑黑盒脚本，TC-QUERY-04 通过；回归用例 `test_service_search_rejects_too_long_keyword` 通过 |
| 状态 | **已关闭** |

### BUG-02 后台预约列表只显示 user_id

| 项 | 内容 |
|---|---|
| 编号 | BUG-02 |
| 所属模块 | 后台管理 |
| 严重程度 / 优先级 | 一般 / P2 |
| 发现来源 | 黑盒功能测试（测试实验一，TC-ADMIN-05） |
| 重现步骤 | 1. 以管理员登录；2. 进入「预约管理」 |
| 预期结果 | 「用户」列显示预约人用户名 |
| 实际结果 | 只显示数字 user_id |
| 根因 | `AppointmentRecord` 未携带用户名，模板只能渲染 ID |
| 修复提交 | `45586a9`（构造实验五 R4） |
| 验证 | 重跑黑盒脚本，TC-ADMIN-05 通过；集成用例 `test_i3_new_appointment_visible_in_admin` 断言用户名可见 |
| 状态 | **已关闭** |

### BUG-03 预约服务未校验用户存在性

| 项 | 内容 |
|---|---|
| 编号 | BUG-03 |
| 所属模块 | 在线预约（接口协作） |
| 严重程度 / 优先级 | 一般 / P2 |
| 发现来源 | 集成测试（测试实验三，集成点 1） |
| 重现步骤 | 直接调用 `AppointmentService.create(user_id=不存在的 id, ...)` |
| 预期结果 | 拒绝创建，或由数据库外键拦截 |
| 实际结果 | SQLite 默认不校验外键，成功插入「孤儿预约」 |
| 根因 | 模块间契约缺口：用户管理负责身份、预约模块负责预约，无人校验「预约必须属于真实用户」 |
| 修复提交 | `2056f38`（测试实验三）：为 SQLite 连接启用 `PRAGMA foreign_keys=ON` |
| 验证 | 新增回归用例 `test_i1_orphan_appointment_blocked_by_foreign_key`，插入孤儿预约抛 IntegrityError |
| 遗留 | 建议给 `AppointmentService` 注入 `UserRepository` 做业务层显式校验（改进项） |
| 状态 | **已关闭（含遗留改进项）** |

## 3. 生命周期跟踪

| 缺陷 | 新建 | 确认 | 修复 | 验证 | 关闭 |
|---|---|---|---|---|---|
| BUG-01 | 测试一（黑盒脚本） | 复现确认 | 构造五 `45586a9` | 重跑黑盒 27/27 | ✅ |
| BUG-02 | 测试一（黑盒脚本） | 复现确认 | 构造五 `45586a9` | 重跑黑盒 27/27 | ✅ |
| BUG-03 | 测试三（集成测试） | 归属分析为接口协作问题 | 测试三 `2056f38` | 新增外键回归用例 | ✅ |

## 4. 缺陷分布统计

| 维度 | 分布 |
|---|---|
| 按模块 | 服务查询 1、后台管理 1、在线预约接口 1 |
| 按严重程度 | 一般 2、轻微 1、严重/阻断 0 |
| 按发现阶段 | 黑盒功能测试 2、集成测试 1、系统测试 0 |
| 按归属 | 模块内部问题 2、接口协作问题 1 |
| 修复率 | 3/3 = 100% |

## 5. 未按缺陷处理的问题（遗留项）

| 编号 | 问题 | 处理 |
|---|---|---|
| SYS-01 | 真实浏览器布局未验证 | 人工验证（非代码缺陷） |
| SYS-02 | SQLite 写入并发串行 | 生产换 MySQL（设计限制） |
| SYS-03 | 会话超时未配置 | 生产配置会话生命周期 |
| SYS-04 | 公告模块 P2 未实现 | 需求裁剪，后续增量 |

## 6. issue 跟踪证据（自建 Gitea）

| BUG 编号 | Issue | 状态迁移（Gitea 评论 + 标签） | 链接 |
|---|---|---|---|
| BUG-01 | #1 | 新建 → confirmed → fixed → verified → closed | http://127.0.0.1:3300/qa/convenience-service/issues/1 |
| BUG-02 | #2 | 新建 → confirmed → fixed → verified → closed | http://127.0.0.1:3300/qa/convenience-service/issues/2 |
| BUG-03 | #3 | 新建 → confirmed → fixed → verified → closed | http://127.0.0.1:3300/qa/convenience-service/issues/3 |

标签体系：`severity/{blocker,critical,major,minor}`、`priority/{P0..P3}`、`module/{services,admin,appointments}`、
`status/{confirmed,fixed,verified}`、`type/interface`。

证据文件（`reports/测试证据/issues/`）：

- `gitea-issues.json`：API 拉取的 issue 全量快照（状态、标签、评论数）
- `README.md`：BUG 编号 ↔ issue 编号映射
- `gitea-issues-closed.png`：已关闭 issue 列表截图（3 条全部关闭，标签完整）
- `gitea-issue-1-detail.png`：BUG-01 详情页截图（含生命周期评论）
- `gitea_issues.py`（tools/）：可重放的建单脚本（建仓库→建标签→建 issue→加评论与标签→关闭）
