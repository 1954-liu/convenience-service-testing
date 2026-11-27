"""服务项目数据模型（表 services）。"""
from datetime import datetime

from app.extensions import TimestampType, db


class Service(db.Model):
    """服务项目表：便民服务目录。

    capacity_per_slot 为每个预约时段的可预约人数上限（需求基线约定 10 人），
    duration_minutes 为单个预约占用的时长，用于由开始时间推导结束时间，
    避免在预约表中重复存储可从本表推导的数据（满足第三范式）。
    """

    __tablename__ = "services"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False, index=True)
    category = db.Column(db.String(20), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False, default="")
    capacity_per_slot = db.Column(db.Integer, nullable=False, default=10)
    duration_minutes = db.Column(db.Integer, nullable=False, default=30)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(TimestampType, nullable=False, default=datetime.now)

    appointments = db.relationship("Appointment", back_populates="service", lazy="select")

    __table_args__ = (
        db.CheckConstraint("capacity_per_slot > 0", name="ck_services_capacity_positive"),
        db.CheckConstraint("duration_minutes > 0", name="ck_services_duration_positive"),
    )

    def __repr__(self):
        return f"<Service {self.id} {self.name}>"
