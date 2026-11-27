"""反馈评价数据模型（表 reviews）。"""
from datetime import datetime

from app.extensions import TimestampType, db


class Review(db.Model):
    """评价表。

    按第三范式设计：评价者与所属服务由 appointment 关联推导，
    本表不重复存储 user_id / service_id，避免传递依赖。
    一条预约最多一条评价（appointment_id 唯一）。
    """

    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(
        db.Integer,
        db.ForeignKey("appointments.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    rating = db.Column(db.Integer, nullable=False)
    content = db.Column(db.String(200), nullable=False, default="")
    created_at = db.Column(TimestampType, nullable=False, default=datetime.now)

    appointment = db.relationship("Appointment", back_populates="review")

    __table_args__ = (
        db.CheckConstraint("rating BETWEEN 1 AND 5", name="ck_reviews_rating"),
        db.CheckConstraint("length(content) <= 200", name="ck_reviews_content_len"),
    )

    def __repr__(self):
        return f"<Review {self.id} appt={self.appointment_id} rating={self.rating}>"
