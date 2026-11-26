"""系统级常量。

不依赖 Flask / SQLAlchemy，可被模型层与业务层共同引用，
保证「预约状态取值」在数据库 CHECK 约束、表驱动状态机、测试中只有一份定义。
"""

# 预约状态取值（顺序即生命周期顺序）
APPOINTMENT_STATUS = ("pending", "confirmed", "cancelled", "completed")
