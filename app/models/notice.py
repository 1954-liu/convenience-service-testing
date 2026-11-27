"""公告资讯数据模型（表 notices）。"""
from datetime import datetime

from app.extensions import TimestampType, db


class Notice(db.Model):
    """公告资讯表。"""

    __tablename__ = "notices"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False, index=True)
    content = db.Column(db.Text, nullable=False)
    is_published = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(TimestampType, nullable=False, default=datetime.now)

    __table_args__ = (
        db.CheckConstraint("length(title) BETWEEN 1 AND 100", name="ck_notices_title_len"),
    )

    def __repr__(self):
        return f"<Notice {self.id} {self.title}>"
