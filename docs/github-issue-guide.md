# GitHub Issues 缺陷管理操作指南（给同学看的逐步说明）

> 目的：把测试过程中发现的 3 个缺陷建到 GitHub Issues 上，并走完
> 「新建 → 确认 → 修复 → 验证 → 关闭」的生命周期，满足实验五「使用缺陷管理工具管理缺陷」的要求。
>
> 指导书要求的工具是 **Jira / Bugzilla / GitHub Issues 三选一**，Jira 注册不通没关系，
> 用 GitHub Issues 完全等价。

---

## 路线 A（推荐，全手动，不用给任何人密码）

### 第 1 步：建一个仓库（2 分钟）

1. 浏览器打开 <https://github.com/new>
2. **Repository name** 填：`convenience-service-testing`
3. 下面选 **Public**（老师要能打开看；选 Private 也行，但最后取证要你自己截图）
4. 勾选 **Add a README file**
5. 点绿色按钮 **Create repository**

建好后地址形如：`https://github.com/你的用户名/convenience-service-testing`

### 第 2 步：建 3 个 Issue（每个约 2 分钟）

1. 进入仓库 → 点上方 **Issues** 标签 → 点绿色 **New issue**
2. **Title** 复制下面第一个标题
3. **Add a description** 里粘贴对应的整段正文（含表格与检查项）
4. 右侧 **Labels** 可以先不管（严重度/优先级都写在正文里，报告里会说明）
5. 点右上角绿色按钮 **Create**（旧版叫 `Submit new issue`，新版多数界面显示 `Create` 或 `Create issue`；认位置即可：**右上角绿色按钮**）
6. 回到 Issues 列表，重复 3 次

> 三个 issue 的标题与正文见本文档第 4 节，直接整段复制即可。

### 第 3 步：走完生命周期（每个 issue 2 分钟）

打开每个 issue，在页面底部评论框依次发 3 条评论（每条点 **Comment**）：

| 顺序 | 评论内容 |
|---|---|
| 1 | `确认：已在测试环境复现，判定为【模块内部 / 接口协作】问题` |
| 2 | `修复：见 Git 提交 xxx（构造实验五 R3 / R4 / 测试实验三）` |
| 3 | `验证：重跑黑盒用例 27/27 通过（或：新增回归用例通过）` |

发完 3 条后，点页面右上角 **Close issue** → 选 **Close as completed**。

### 第 4 步：把链接给我

把 **Issues 列表页** 的地址发我，例如：

```
https://github.com/你的用户名/convenience-service-testing/issues?q=is%3Aissue
```

如果是 Public 仓库，我可以直接抓取并把 10 份报告里「缺陷管理工具」的描述改成 GitHub Issues，
再把截图放进 `reports/测试证据/issues/`。

---

## 路线 B（想省事：给我一个受限 token，我全自动建）

如果你不想手动点 30 多次，可以：

1. 打开 <https://github.com/settings/tokens?type=beta>（Fine-grained tokens）
2. **Generate new token** → 名称随便填 `conv-testing` → 有效期 7 天
3. **Repository access** 只勾选刚建的那个仓库
4. **Permissions → Repository permissions → Issues** 设为 **Read and write**
5. 生成后把 `github_pat_...` 开头的 token 发我

我会用 API 一次性建好 3 个 issue、加评论、关闭，并把证据导出。

> ⚠️ 注意：token 等于临时密码，只勾这一个仓库的 Issues 权限，用完在 GitHub 上点 **Delete** 即可。
> 不要把账号密码给我，也不要用 classic token（权限太大）。

---

## 4. 三个 issue 的标题与正文（复制用）

### Issue 1

**Title**

```
[服务查询] 超长关键词提示后输入框被清空
```

**Body**

```
## 基本信息
- 缺陷编号：BUG-01
- 严重程度：轻微
- 优先级：P3
- 所属模块：服务查询
- 发现来源：测试实验一 黑盒功能测试（TC-QUERY-04）

## 重现步骤
1. 进入服务查询页（/services/）
2. 在关键词输入框输入 51 个字符
3. 点击「搜索」

## 预期结果
页面提示「关键词长度不能超过 50 个字符」，输入框保留用户输入，便于修改。

## 实际结果
提示正常出现，但输入框被清空，用户需要重新输入。

## 根因
services/routes.py 校验失败后把 keyword 置为空串，模板据空串渲染输入框。

## 修复
构造实验五 R3：校验失败时保留原始输入，仅给出提示（提交 45586a9）。

## 验证
重跑黑盒脚本，TC-QUERY-04 通过；回归用例 test_service_search_rejects_too_long_keyword 通过。
```

### Issue 2

**Title**

```
[后台管理] 预约列表只显示 user_id，不显示用户名
```

**Body**

```
## 基本信息
- 缺陷编号：BUG-02
- 严重程度：一般
- 优先级：P2
- 所属模块：后台管理
- 发现来源：测试实验一 黑盒功能测试（TC-ADMIN-05）

## 重现步骤
1. 以管理员身份登录
2. 进入「后台管理 → 预约管理」（/admin/appointments）

## 预期结果
「用户」列显示预约人用户名（如 tester），管理员可直接确认预约人。

## 实际结果
只显示数字 user_id（如 2），需要另行查询。

## 根因
AppointmentRecord 未携带用户名，仓储查询没有 join users 表，模板只能渲染 ID。

## 修复
构造实验五 R4：DTO 增加 user_name，仓储查询 join users，模板渲染用户名（提交 45586a9）。

## 验证
重跑黑盒脚本，TC-ADMIN-05 通过；集成用例 test_i3_new_appointment_visible_in_admin 通过。
```

### Issue 3

**Title**

```
[在线预约接口] 预约服务未校验用户存在性，可产生孤儿预约
```

**Body**

```
## 基本信息
- 缺陷编号：BUG-03
- 严重程度：一般
- 优先级：P2
- 所属模块：在线预约（模块接口）
- 发现来源：测试实验三 集成测试（集成点 1：用户管理 → 在线预约）

## 重现步骤
直接调用 AppointmentService.create(user_id=不存在的用户 id, ...) 创建预约。

## 预期结果
拒绝创建，或由数据库外键约束拦截，保证预约一定属于真实用户。

## 实际结果
SQLite 默认不校验外键，成功插入一条「孤儿预约」。

## 根因
接口协作缺口：用户管理负责身份、预约模块负责预约，两个模块单独看都正确，
但「预约必须属于真实用户」这条契约没有任何一方校验。

## 修复
测试实验三：为 SQLite 连接启用 PRAGMA foreign_keys=ON，由数据库外键兜底（提交 2056f38）。

## 验证
新增回归用例 test_i1_orphan_appointment_blocked_by_foreign_key，插入孤儿预约抛 IntegrityError，用例通过。

## 遗留改进
建议给 AppointmentService 注入 UserRepository，在业务层显式校验用户存在性，形成双保险。
```

---

## 5. 建完之后你会得到什么

- 仓库 Issues 列表：3 条 issue，状态 Closed，每条 3 条评论
- 对应关系：BUG-01 → issue #1，BUG-02 → #2，BUG-03 → #3
- 这些正好对上报告里 `docs/defect-list.md` 的缺陷清单，我把链接填进去即可
