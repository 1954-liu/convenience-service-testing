"""业务逻辑层（Service Layer）。

实验二实现「用户管理模块」核心业务；实验三在此基础上补充数据持久化、
预约管理与数据访问层实现。

- errors             : 业务异常（ValidationError / ValidationErrors / ConflictError / TransitionError）
- contracts          : 契约式设计运行支持（require / ensure / check_invariant）
- validators         : 字段校验规则（纯函数，覆盖等价类 / 边界值）
- state_machine      : 表驱动编程（预约状态迁移表、服务分类映射）
- repositories       : 仓储抽象接口 + 跨层 DTO + 内存实现
- sql_repositories   : 仓储的 SQLAlchemy 实现（实验三）
- user_service       : 用户注册、认证与资料维护
- appointment_service: 预约创建（容量校验）、状态流转、契约与不变量

设计原则：
1. 业务层不依赖 Flask 请求上下文；SQL 细节只在 sql_repositories 中出现；
2. 依赖抽象仓储接口（依赖倒置），持久化实现可替换而不改业务代码。
"""
