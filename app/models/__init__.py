"""数据模型包。

对应实验三：面向对象的软件构造 + 数据处理的软件构造。

表结构（满足第三范式）：
- users        用户（username / email 唯一）
- services     服务项目（含时段容量、服务时长）
- appointments 预约记录（只存 slot_start，结束时间由 service.duration_minutes 推导）
- notices      公告资讯
- reviews      反馈评价（只存 appointment_id，评价者与服务由预约推导）

导入顺序：先导入无外键依赖的表，避免 SQLAlchemy 关系解析失败。
"""
from app.models.user import User
from app.models.service import Service
from app.models.notice import Notice
from app.models.appointment import Appointment
from app.models.review import Review

__all__ = ["User", "Service", "Notice", "Appointment", "Review"]
