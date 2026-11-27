"""用户数据模型（表 users）。"""
from datetime import datetime

from app.extensions import TimestampType, db


class User(db.Model):
    """用户表：对应实验二的 UserAccount 领域对象。

    约束：username / email 全局唯一；phone 11 位；密码只存哈希。
    """

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(11), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    is_admin = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(TimestampType, nullable=False, default=datetime.now)

    appointments = db.relationship(
        "Appointment", back_populates="user", cascade="all, delete-orphan", lazy="select"
    )

    __table_args__ = (
        db.CheckConstraint("length(username) BETWEEN 3 AND 20", name="ck_users_username_len"),
        db.CheckConstraint("length(phone) = 11", name="ck_users_phone_len"),
    )

    def __repr__(self):
        return f"<User {self.id} {self.username}>"
