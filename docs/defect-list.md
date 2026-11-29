# 便民服务系统 · 缺陷清单与生命周期（测试实验五产出）

> 对应实验五要求 2、3：缺陷管理与生命周期跟踪。
>
> **工具说明**：缺陷用 **GitHub Issues** 管理，仓库 <https://github.com/1954-liu/convenience-service-testing>。
>
> 为什么是 GitHub Issues：实验指导书要求「Jira / Bugzilla / GitHub Issues 三选一」——
> Jira 需 Atlassian 账号与许可（本机注册未成功）、Bugzilla 依赖 Perl 环境，
> 最终采用 GitHub Issues：真实托管、教师可直接打开仓库核验，且 issue 的打开/评论/关闭
> 天然对应缺陷的生命周期。
> （开发过程中还用自建 Gitea 验证过同一套 issue 工作流，作为本地备用方案；最终提交以 GitHub 为准。）
>
> 缺陷编号 ↔ issue 编号：**BUG-01 → #1、BUG-02 → #2、BUG-03 → #3、BUG-04 → #4**；
> 全部以 `Closed as completed` 关闭，每条 issue 含 3 条生命周期评论（确认 / 修复 / 验证），
> 正文记录严重程度、优先级、所属模块、重现步骤、预期结果与实际结果。
> 证据：`reports/测试证据/issues/`（列表页与详情页截图、抓取的结构化快照）。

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

### BUG-04 并发预约超卖（换库后才可见）

| 项 | 内容 |
|---|---|
| 编号 | BUG-04 |
| 严重程度 | 严重 |
| 优先级 | P1 |
| 所属模块 | 在线预约（并发控制） |
| 发现方式 | 数据库由 SQLite 切换为 MySQL 8.0 后，用线程并发压同一时段 |
| 重现步骤 | 服务时段容量=1，20 个线程同时提交同一时段预约；SQLite 下写操作串行未复现，MySQL 下数据库出现 4–5 条有效预约 |
| 预期结果 | 同一时段有效预约数不超过容量（1） |
| 实际结果 | 最多出现 5 条，超卖 4 条 |
| 根因 | 「统计已有预约数」与「插入新预约」是两个独立操作，并发请求同时读到“未满”后各自插入 |
| 修复 | 统计改为加锁读 `SELECT ... FOR UPDATE`（锁定读读取最新已提交数据，并由 InnoDB next-key 锁阻止并发插入同一时段），并对死锁（1213）做最多 3 次回滚重试 |
| 验证 | `tools/run_concurrency_test.py`：20 线程 × 10 轮，每轮 1 成功 / 19 拒绝 / 0 超卖；MySQL 下 187 条自动化测试全部通过 |
| 状态 | ✅ 已关闭 |

> 附带发现：MySQL 的 `DATETIME` 默认精度为 0（不保存微秒），同一份代码换库后行为不一致；
> 已在 `app/extensions.py` 增加 `TimestampType` 方言变体（MySQL 用 `DATETIME(6)`），模型统一使用。

## 3. 生命周期跟踪

| 缺陷 | 新建 | 确认 | 修复 | 验证 | 关闭 |
|---|---|---|---|---|---|
| BUG-01 | 测试一（黑盒脚本） | 复现确认 | 构造五 `45586a9` | 重跑黑盒 27/27 | ✅ |
| BUG-02 | 测试一（黑盒脚本） | 复现确认 | 构造五 `45586a9` | 重跑黑盒 27/27 | ✅ |
| BUG-03 | 测试三（集成测试） | 归属分析为接口协作问题 | 测试三 `2056f38` | 新增外键回归用例 | ✅ |
| BUG-04 (#4) | 测试四（系统/并发） | 换库复测复现（MySQL 下 20 线程超卖） | 测试四 `add_within_capacity` 改造 | 10 轮并发 0 超卖 + 187 条测试通过 | ✅ |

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

## 6. issue 跟踪证据（GitHub Issues）

| BUG 编号 | Issue | 状态 | 链接 |
|---|---|---|---|
| BUG-01 | #1 | ✅ Closed as completed（3 条评论） | https://github.com/1954-liu/convenience-service-testing/issues/1 |
| BUG-02 | #2 | ✅ Closed as completed（3 条评论） | https://github.com/1954-liu/convenience-service-testing/issues/2 |
| BUG-03 | #3 | ✅ Closed as completed（3 条评论） | https://github.com/1954-liu/convenience-service-testing/issues/3 |
| BUG-04 | #4 | ✅ 已修复（issue 待关闭） | https://github.com/1954-liu/convenience-service-testing/issues/4 |

证据文件（`reports/测试证据/issues/`）：

- `github-issues-list.png`：Issues 列表截图（3 条，状态 Closed）
- `github-issue-1.png` / `github-issue-2.png` / `github-issue-3.png` / `github-issue-4.png`：各 issue 详情
  （正文 + 确认/修复/验证 三条评论 + 关闭记录）
- `github-issues-list.json` / `github-issues-detail.json`：抓取的结构化快照
- 操作指南：`docs/github-issue-guide.md`
- （历史）`gitea-issues.json`、`gitea-*.png`：早期用自建 Gitea 验证同一工作流时的记录，已不作为提交依据
