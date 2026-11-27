"""数据访问层：SQLAlchemy 仓储实现（实验三）。

职责边界：
- 业务层只看到 dataclass DTO（UserAccount / ServiceRecord / AppointmentRecord）；
- ORM 模型、会话、查询、提交全部收敛在本文件，业务层不 import SQLAlchemy。

对应实验三要求 5：「实现至少两个模块的数据持久化操作（用户数据增删改查、
预约记录的创建与查询），说明 ORM 映射关系和数据访问层的设计。」
"""
import os
from datetime import timedelta

from sqlalchemy import func, select, text
from sqlalchemy.exc import OperationalError

from app.extensions import db
from app.models import Appointment, Review, Service, User
from app.services.repositories import (
    AppointmentRecord,
    AppointmentRepository,
    ReviewRecord,
    ReviewRepository,
    ServiceRecord,
    ServiceRepository,
    UserAccount,
    UserRepository,
)

# 视为「占用时段容量」的状态：待确认、已确认
ACTIVE_STATUSES = ("pending", "confirmed")


# ---------------- ORM 行 → DTO 映射 ----------------

def _to_account(row):
    """users 行 → UserAccount。"""
    return UserAccount(
        username=row.username,
        email=row.email,
        phone=row.phone,
        password_hash=row.password_hash,
        id=row.id,
        is_active=row.is_active,
        is_admin=row.is_admin,
        created_at=row.created_at,
    )


def _to_service(row):
    """services 行 → ServiceRecord。"""
    return ServiceRecord(
        name=row.name,
        category=row.category,
        description=row.description,
        capacity_per_slot=row.capacity_per_slot,
        duration_minutes=row.duration_minutes,
        is_active=row.is_active,
        id=row.id,
        created_at=row.created_at,
    )


def _to_appointment(row):
    """appointments 行 → AppointmentRecord（slot_end 由服务时长推导）。"""
    return AppointmentRecord(
        user_id=row.user_id,
        service_id=row.service_id,
        slot_start=row.slot_start,
        status=row.status,
        remark=row.remark,
        id=row.id,
        slot_end=row.slot_end,
        service_name=row.service.name if row.service is not None else "",
        user_name=row.user.username if row.user is not None else "",
        created_at=row.created_at,
    )


def _to_review(row):
    """reviews 行 → ReviewRecord（服务与评价人由预约关联推导）。"""
    appointment = row.appointment
    return ReviewRecord(
        appointment_id=row.appointment_id,
        rating=row.rating,
        content=row.content,
        id=row.id,
        service_id=appointment.service_id if appointment is not None else None,
        username=(
            appointment.user.username
            if appointment is not None and appointment.user is not None
            else ""
        ),
        created_at=row.created_at,
    )


# ---------------- 用户仓储 ----------------

class SqlAlchemyUserRepository(UserRepository):
    """用户仓储的 SQLAlchemy 实现。"""

    def find_by_username(self, username):
        if not username:
            return None
        row = User.query.filter(func.lower(User.username) == username.lower()).first()
        return _to_account(row) if row else None

    def find_by_email(self, email):
        if not email:
            return None
        row = User.query.filter(func.lower(User.email) == email.lower()).first()
        return _to_account(row) if row else None

    def get(self, user_id):
        row = db.session.get(User, user_id)
        return _to_account(row) if row else None

    def add(self, account):
        row = User(
            username=account.username,
            email=account.email,
            phone=account.phone,
            password_hash=account.password_hash,
            is_active=account.is_active,
            is_admin=account.is_admin,
        )
        db.session.add(row)
        db.session.commit()
        return _to_account(row)

    def update(self, account):
        row = db.session.get(User, account.id) if account.id is not None else None
        if row is None:
            return None
        row.username = account.username
        row.email = account.email
        row.phone = account.phone
        row.password_hash = account.password_hash
        row.is_active = account.is_active
        row.is_admin = account.is_admin
        db.session.commit()
        return _to_account(row)

    def delete(self, user_id):
        row = db.session.get(User, user_id)
        if row is None:
            return False
        db.session.delete(row)
        db.session.commit()
        return True

    def list_all(self):
        return [_to_account(row) for row in User.query.order_by(User.id).all()]

    def count(self):
        return User.query.count()


# ---------------- 服务项目仓储 ----------------

class SqlAlchemyServiceRepository(ServiceRepository):
    """服务项目仓储的 SQLAlchemy 实现。"""

    def get(self, service_id):
        row = db.session.get(Service, service_id)
        return _to_service(row) if row else None

    def add(self, record):
        row = Service(
            name=record.name,
            category=record.category,
            description=record.description,
            capacity_per_slot=record.capacity_per_slot,
            duration_minutes=record.duration_minutes,
            is_active=record.is_active,
        )
        db.session.add(row)
        db.session.commit()
        return _to_service(row)

    def list_all(self):
        return [_to_service(row) for row in Service.query.order_by(Service.id).all()]

    def search(self, keyword=""):
        query = Service.query.filter_by(is_active=True)
        if keyword:
            query = query.filter(Service.name.contains(keyword))
        return [_to_service(row) for row in query.order_by(Service.id).all()]


# ---------------- 预约仓储 ----------------

class SqlAlchemyAppointmentRepository(AppointmentRepository):
    """预约仓储的 SQLAlchemy 实现。"""

    def add(self, record):
        row = Appointment(
            user_id=record.user_id,
            service_id=record.service_id,
            slot_start=record.slot_start,
            status=record.status,
            remark=record.remark,
        )
        db.session.add(row)
        db.session.commit()
        return _to_appointment(row)

    def get(self, appointment_id):
        row = db.session.get(Appointment, appointment_id)
        return _to_appointment(row) if row else None

    def list_by_user(self, user_id):
        rows = (
            Appointment.query.filter_by(user_id=user_id)
            .order_by(Appointment.slot_start)
            .all()
        )
        return [_to_appointment(row) for row in rows]

    def list_by_service(self, service_id):
        rows = (
            Appointment.query.filter_by(service_id=service_id)
            .order_by(Appointment.slot_start)
            .all()
        )
        return [_to_appointment(row) for row in rows]

    def count_active_in_slot(self, service_id, slot_start):
        return (
            Appointment.query.filter(
                Appointment.service_id == service_id,
                Appointment.slot_start == slot_start,
                Appointment.status.in_(ACTIVE_STATUSES),
            ).count()
        )

    def add_within_capacity(self, record, capacity):
        """容量检查 + 插入的原子操作（BUG-04 修复）。

        并发问题：若先普通 COUNT 再 INSERT，多个并发请求会同时通过容量检查而超卖。
        修复方式：把「统计」改成**加锁读**（SELECT ... FOR UPDATE）：
        - 锁定读始终读取最新已提交数据，不受 REPEATABLE READ 旧快照影响；
        - InnoDB 会同时对「该服务该时段」的索引区间加 next-key 锁，
          阻塞其他事务向同一时段插入，从而把「检查 + 插入」串行化。
        统计通过后在同一 session 事务里插入并提交，SQLite 不支持行锁，退化为普通统计。

        返回新记录；容量已满或拿不到锁时返回 None。
        """
        table = Appointment.__table__
        active_ids_stmt = (
            select(table.c.id)
            .where(
                table.c.service_id == record.service_id,
                table.c.slot_start == record.slot_start,
                table.c.status.in_(ACTIVE_STATUSES),
            )
        )
        if db.engine.dialect.name != "sqlite":
            active_ids_stmt = active_ids_stmt.with_for_update()
        for attempt in range(3):
            try:
                active = len(db.session.execute(active_ids_stmt).scalars().all())
                if active >= capacity:
                    db.session.rollback()
                    return None
                row = Appointment(
                    user_id=record.user_id,
                    service_id=record.service_id,
                    slot_start=record.slot_start,
                    status=record.status,
                    remark=record.remark,
                )
                db.session.add(row)
                db.session.commit()
                return _to_appointment(row)
            except OperationalError as exc:
                # 高并发下 InnoDB 可能因 next-key 锁产生死锁（1213），回滚后重试即可。
                db.session.rollback()
                is_deadlock = "1213" in str(exc) or "Deadlock" in str(exc)
                if is_deadlock and attempt < 2:
                    continue
                raise
        return None

    def update_status(self, appointment_id, status):
        row = db.session.get(Appointment, appointment_id)
        if row is None:
            return None
        row.status = status
        db.session.commit()
        return _to_appointment(row)

    def list_all(self):
        rows = Appointment.query.order_by(Appointment.slot_start).all()
        return [_to_appointment(row) for row in rows]


# ---------------- 评价仓储 ----------------

class SqlAlchemyReviewRepository(ReviewRepository):
    """评价仓储的 SQLAlchemy 实现。"""

    def add(self, record):
        row = Review(
            appointment_id=record.appointment_id,
            rating=record.rating,
            content=record.content,
        )
        db.session.add(row)
        db.session.commit()
        return _to_review(row)

    def get_by_appointment(self, appointment_id):
        row = Review.query.filter_by(appointment_id=appointment_id).first()
        return _to_review(row) if row else None

    def list_by_service(self, service_id):
        rows = (
            Review.query.join(Appointment, Review.appointment_id == Appointment.id)
            .filter(Appointment.service_id == service_id)
            .order_by(Review.created_at.desc())
            .all()
        )
        return [_to_review(row) for row in rows]
