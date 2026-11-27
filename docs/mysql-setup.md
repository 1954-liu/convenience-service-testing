# MySQL 8.0 切换操作指南

> 目的：把被测系统从 SQLite 切到 MySQL 8.0，重跑测试与压测，验证「并发写预约」在真实数据库下的表现。
>
> 当前状态：MySQL 8.0 已安装并在 `127.0.0.1:3306` 运行（MySQL Workbench 8.0 CE 也已安装），
> Python 驱动 PyMySQL 已在项目虚拟环境中装好。**只差数据库账号密码。**

---

## 第 1 步：建一个专用数据库和账号（推荐，不要用 root）

打开 **MySQL Workbench** → 双击本地连接（Local instance MySQL80）→ 输入 root 密码 → 进入后点
工具栏的 **新建查询标签页**（SQL 图标），粘贴下面整段并点闪电按钮执行：

```sql
-- 1. 建库
CREATE DATABASE IF NOT EXISTS convenience_service
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- 2. 建专用账号（把 '你自己设一个密码' 换成你设的密码，注意记下来）
CREATE USER IF NOT EXISTS 'conv_user'@'localhost' IDENTIFIED BY '你自己设一个密码';

-- 3. 授权
GRANT ALL PRIVILEGES ON convenience_service.* TO 'conv_user'@'localhost';
FLUSH PRIVILEGES;

-- 4. 确认
SHOW DATABASES LIKE 'convenience_service';
```

执行成功后告诉我：**账号 `conv_user` 的密码**（你自己设的那个；不要提交到仓库）。

> 如果你嫌建账号麻烦，也可以直接告诉我 root 的密码，但我建议用专用账号——
> 万一以后要删库重来，不会影响你本地其它库。

---

## 第 2 步：我这边做什么（不用你操作）

你给完密码后，我会依次完成：

1. **改配置**：设置环境变量 `DATABASE_URL=mysql+pymysql://conv_user:密码@127.0.0.1:3306/convenience_service?charset=utf8mb4`
   （代码里 `config.py` 已支持用 `DATABASE_URL` 覆盖，不需要改业务代码）
2. **建表**：用 SQLAlchemy 的 `db.create_all()` 在 MySQL 建 5 张表，并校验索引/约束是否生效
3. **跑测试**：`pytest -q` 全量 187 条，检查有没有 SQLite 方言相关的不兼容
4. **压测对比**：用 Locust 重跑 50/100/200 并发，对比 SQLite 的响应时间
5. **补并发写测试**：多线程同时预约同一时段，验证容量校验在并发下不超卖
   （SQLite 写锁会让这条测试失真，MySQL 才能真正验证）
6. **更新报告**：把测试实验四「数据库：SQLite」改为「MySQL 8.0（SQLite 用于单元测试）」，
   并补一段「跨数据库兼容性」与「并发写」的结论；如有新缺陷，补进缺陷清单

---

## 常见问题

| 现象 | 处理 |
|---|---|
| 连不上 3306 | 服务里确认 `MySQL80` 服务在运行；或用 `net start MySQL80` |
| 忘记 root 密码 | 用 Workbench 里保存的连接直接点进去（Workbench 会记住密码） |
| 提示 `caching_sha2_password` 相关错误 | 我这边会处理：给账号改成 `mysql_native_password` 或升级驱动 |
| 中文乱码 | 建库时已指定 `utf8mb4`，我会在建表时再确认字符集 |

---

## 实际执行结果（2026-11-27）

| 步骤 | 结果 |
|---|---|
| 建库建账号 | `convenience_service`（utf8mb4），账号 `conv_user`（localhost） |
| 建表 | 5 张表 + 全部索引在 MySQL 下创建成功（`tools/mysql_setup.py`） |
| 自动化测试 | **187 passed**（与 SQLite 基线一致） |
| 性能复测 | 50/100/200 并发：0 失败，中位 5 ms，平均 9.11/16.23/22.08 ms |
| 并发写测试 | 20 线程 × 10 轮 → 1 成功 / 19 拒绝 / 0 超卖（修复 BUG-04 后） |
| 结论 | 跨数据库兼容性验证通过；并发超卖缺陷在真实关系库下暴露并修复 |

详细数据见 `docs/system-testing.md` 第 6 节与 `reports/测试证据/locust_mysql_*.csv`。
