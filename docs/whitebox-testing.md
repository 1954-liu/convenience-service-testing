# 便民服务系统 · 白盒测试与单元测试（测试实验二产出）

> 对应《软件质量保证与测试》实验二：选择核心业务逻辑 → 流程图与圈复杂度 → 语句/判定/条件/路径覆盖 →
> 单元测试执行 → 覆盖率统计（coverage.py / pytest-cov）→ 未覆盖分析。

## 1. 被测单元选择

| 单元 | 位置 | 选择理由 |
|---|---|---|
| `validate_username` | `app/services/validators.py` | 用户注册的第一道关卡，5 个连续判定，是典型的多分支校验函数，适合做判定/路径覆盖 |
| `AppointmentService.create` | `app/services/appointment_service.py` | 系统最核心的业务规则：登录态之外的 6 个前置条件（用户、时段、服务、容量），与「预约容量校验」直接对应 |

两个单元都不依赖 Flask 与数据库（create 通过仓储抽象注入），可以纯单元测试。

## 2. 程序流程图与圈复杂度

### 2.1 `validate_username`

```
[开始]
  D1  用户名是否为空/纯空白？           是 → 抛「不能为空」
  D2  长度 < 3？                        是 → 抛「不能少于 3 个字符」
  D3  长度 > 20？                       是 → 抛「不能超过 20 个字符」
  D4  首字符是字母？                    否 → 抛「必须以字母开头」
  D5  匹配 ^[A-Za-z][A-Za-z0-9_]{2,19}$？ 否 → 抛「只能包含字母、数字和下划线」
[返回去空格后的规范值]
```

**圈复杂度**：V(G) = 判定节点数 + 1 = 5 + 1 = **6**，即 6 条独立路径（5 条异常路径 + 1 条成功路径）。

### 2.2 `AppointmentService.create`

```
[开始]
  D1  user_id 是正整数？            否 → PreconditionError（用户 ID 非法）
  D2  slot_start 是 datetime？      否 → PreconditionError（时段格式非法）
  D3  slot_start 晚于当前时间？     否 → PreconditionError（时段必须晚于当前）
  D4  服务项目存在？                否 → PreconditionError（服务不存在）
  D5  服务处于启用状态？            否 → PreconditionError（服务已下架）
  D6  该时段有效预约数 < 容量？     否 → PreconditionError（该时段已满）
  写入预约（状态 pending）
  E1  后置：占用数 = 创建前 + 1？
  E2  后置：记录已持久化（有主键）？
  I   不变量：状态合法、时段非空
[返回记录]
```

**圈复杂度**：V(G) = 6 + 1 = **7**，即 7 条独立路径（6 条前置条件失败路径 + 1 条成功路径）。
后置条件 E1/E2 与不变量 I 属于契约校验，另用 1 条「仓储未落库」用例覆盖后置条件失败路径。

## 3. 路径覆盖用例设计

### 3.1 `validate_username` 的 6 条路径

| 路径 | 经过判定 | 输入 | 预期结果 | 对应用例 |
|---|---|---|---|---|
| P1 | D1 真 | `""` | 抛「不能为空」 | `test_username_path1_empty` |
| P2 | D1否, D2 真 | `"ab"` | 抛「不能少于 3 个字符」 | `test_username_path2_too_short` |
| P3 | D1-D2否, D3 真 | 21 个 `a` | 抛「不能超过 20 个字符」 | `test_username_path3_too_long` |
| P4 | D1-D3否, D4 真 | `"1abc"` | 抛「必须以字母开头」 | `test_username_path4_not_alpha_start` |
| P5 | D1-D4否, D5 真 | `"ab-c"` | 抛「只能包含字母、数字和下划线」 | `test_username_path5_invalid_charset` |
| P6 | 全部为否 | `"  zhangsan  "` | 返回 `"zhangsan"` | `test_username_path6_all_pass` |

### 3.2 `AppointmentService.create` 的 7 条路径

| 路径 | 经过判定 | 输入条件 | 预期结果 | 对应用例 |
|---|---|---|---|---|
| P1 | D1 真 | `user_id = 0` | PreconditionError（用户 ID 非法） | `test_create_path1_invalid_user_id` |
| P2 | D1否, D2 真 | `slot_start = "2030-01-01 09:00"`（字符串） | PreconditionError（时段格式非法） | `test_create_path2_invalid_slot_type` |
| P3 | D1-D2否, D3 真 | 时段为 1 小时前 | PreconditionError（必须晚于当前） | `test_create_path3_past_slot` |
| P4 | D1-D3否, D4 真 | `service_id = 999` | PreconditionError（服务不存在） | `test_create_path4_service_missing` |
| P5 | D1-D4否, D5 真 | 服务 `is_active=False` | PreconditionError（服务已下架） | `test_create_path5_service_inactive` |
| P6 | D1-D5否, D6 真 | 容量 1 且已有 1 条有效预约 | PreconditionError（该时段已满） | `test_create_path6_slot_full` |
| P7 | 全部为否 | 容量 2、时段在未来 | 创建成功，状态 pending，占用数 +1 | `test_create_path7_success` |

另补充 1 条**后置条件失败**用例：假仓储返回无主键记录时应抛 `PostconditionError`
（`test_create_postcondition_violation_detected`），用于验证契约中的后置条件确实生效。

## 4. 条件覆盖（复合条件）

`create` 的 D1 是复合条件：`isinstance(user_id, int) and user_id > 0`。
为满足条件覆盖，需要让每个原子条件都取到真/假：

| 原子条件 A：`isinstance(user_id,int)` | 原子条件 B：`user_id > 0` | 输入 | 结果 |
|---|---|---|---|
| 真 | 真 | `1` | 通过第 1 关（进入后续判定） |
| 真 | 假 | `0`、`-5` | 抛 PreconditionError |
| 假 | 不求值（短路） | `"5"`、`None` | 抛 PreconditionError |

## 5. 覆盖关系与达成情况

| 覆盖标准 | 要求 | 本项目达成 |
|---|---|---|
| 语句覆盖 | 每条可执行语句至少执行一次 | 两个被测单元 100%（appointment_service 51/51 行，validate_username 全部行） |
| 判定覆盖 | 每个判定的真/假分支都执行 | 两个单元 100%（P1~P6 / P1~P7 覆盖每个判定的两侧） |
| 条件覆盖 | 复合条件中每个原子条件取真/假 | D1 的 A/B 组合已覆盖（见第 4 节） |
| 路径覆盖 | V(G) 条独立路径全部覆盖 | validate_username 6/6，create 7/7（另有 1 条后置条件失败路径） |

`tests/unit/test_whitebox_paths.py` 共 19 条用例（6 + 8 + 6 条条件覆盖参数），全部通过。

## 6. 覆盖率统计

执行：`pytest tests/ -q --cov=app --cov-branch --cov-report=term-missing`，
完整输出见 `reports/测试证据/coverage-report.txt`。

| 模块 | 语句数 | 未覆盖 | 分支数 | 分支未完全覆盖 | 覆盖率 |
|---|---|---|---|---|---|
| app/services/appointment_service.py | 48 | 0 | 2 | 0 | **100%** |
| app/services/validators.py | 72 | 1 | 40 | 1 | **98%** |
| app/services/user_service.py | 61 | 1 | 14 | 2 | **96%** |
| app/services/state_machine.py | 21 | 0 | 2 | 0 | **100%** |
| app/services/contracts.py | 14 | 0 | 6 | 0 | **100%** |
| app/services/sql_repositories.py | 136 | 11 | 20 | 5 | **88%** |
| app/services/repositories.py | 132 | 9 | 10 | 2 | **91%** |
| **全项目** | **1040** | **100** | **160** | **22** | **88%** |

核心业务模块（app/services）全部 ≥ 88%，满足「核心模块语句覆盖率不低于 80%」的要求。
全项目 88% 中，未覆盖部分主要集中在 `app/seed.py`（演示数据脚本，0%）、
后台管理的异常分支与部分路由的成功跳转（由集成测试覆盖，不计入本实验口径）。

## 7. 未覆盖路径分析

| 未覆盖位置 | 内容 | 原因 | 判断 |
|---|---|---|---|
| `validators.py:85` | `validate_keyword(None)` 返回空串 | 页面传入的 query 参数永远是字符串；None 只在程序内部调用时可能出现 | 防御性分支，保留 |
| `sql_repositories.py:216-221` | `AppointmentRepository.list_by_service` | 服务详情页用的是 `ReviewRepository.list_by_service`，该预约方法尚无调用方 | 冗余方法，重构阶段评估删除 |
| `sql_repositories.py:235` | `update_status` 传入不存在 id 时返回 None | 业务层调用前已用 `get()` 校验存在性 | 防御性分支，可补 1 条负向用例 |
| `user_service.py:99-103` | `set_active` 的 `ensure` 失败分支 | 正常仓储不会返回失败结果 | 契约兜底分支，保留 |
| `app/seed.py` | 演示数据脚本 | 由 CLI 手动触发，不属于自动化测试范围 | 不纳入 |

## 8. 结论

两个核心单元共 13 条独立路径全部覆盖，判定覆盖与条件覆盖均达到 100%，后置条件与不变量也有对应用例；
核心业务模块语句覆盖率 88%~100%，满足实验要求的 80%。
未覆盖部分经分析均为**防御性分支或冗余方法**，不构成质量风险；其中 `list_by_service` 已列入重构清单。

全量测试：`pytest -q` → **187 passed**（含本实验 19 条白盒用例；接入 MySQL 与并发修复后仍为 187 条全绿）。
