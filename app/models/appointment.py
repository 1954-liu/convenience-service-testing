"""预约记录数据模型（表 appointments）。"""
from datetime import datetime, timedelta

from app.constants import APPOINTMENT_STATUS
from app.extensions import TimestampType, db

_STATUS_SQL = ", ".join(f"'{status}'" for status in APPOINTMENT_STATUS)


class Appointment(db.Model):
    """预约记录表。

    设计要点（对应实验三要求 3「预约模块数据结构」）：
    - 只存 slot_start，结束时间由服务时长推导（避免冗余，满足 3NF）；
    - status 存字符串字典值，合法取值与迁移规则由表驱动的状态机约束；
    - 复合索引 (service_id, slot_start, status) 支撑「某时段已占用人数」的统计查询。
    """

    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    service_id = db.Column(db.Integer, db.ForeignKey("services.id"), nullable=False, index=True)
    slot_start = db.Column(TimestampType, nullable=False)
    status = db.Column(db.String(12), nullable=False, default="pending")
    remark = db.Column(db.String(200), nullable=False, default="")
    created_at = db.Column(TimestampType, nullable=False, default=datetime.now)

    user = db.relationship("User", back_populates="appointments")
    service = db.relationship("Service", back_populates="appointments")
    review = db.relationship("Review", back_populates="appointment", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (
        db.CheckConstraint(
            f"status IN ({_STATUS_SQL})",
            name="ck_appointments_status",
        ),
        db.Index("ix_appointments_slot", "service_id", "slot_start", "status"),
    )

    @property
    def slot_end(self):
        """预约结束时间 = 开始时间 + 服务时长。"""
        if self.service is None:
            return None
        return self.slot_start + timedelta(minutes=self.service.duration_minutes)

    def __repr__(self):
        return f"<Appointment {self.id} u={self.user_id} s={self.service_id} {self.slot_start}>"
