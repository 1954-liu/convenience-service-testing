"""业务逻辑层（Service Layer）。

实验二实现「用户管理模块」核心业务（与 Flask 解耦，可纯单元测试）：

- errors       : 业务异常（ValidationError / ValidationErrors / ConflictError）
- validators   : 字段校验规则（纯函数，覆盖等价类 / 边界值）
- repositories : 用户仓储接口 UserRepository + 内存实现（实验三替换为 ORM 实现）
- user_service : 用户注册、唯一性检查、密码哈希、登录认证

设计原则：
1. 业务层不依赖 Flask 请求上下文与数据库，测试时无需启动 Web 服务；
2. 依赖抽象仓储接口（依赖倒置），使持久化方式可替换而不改业务代码。
"""
