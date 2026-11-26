"""评价服务：评价提交的前置条件校验与持久化（实验五重构新增）。

重构动机：实验四把「是否已完成、是否已评价、评分范围、内容长度」这些业务判断
写在了 reviews 蓝图的路由里，属于职责错位（路由应只做协议层转换）。
本模块把这些规则下沉到服务层，并用契约式设计表达；
GET 预检查与 POST 提交共用 ensure_submittable()，避免规则写两遍。
"""
from app.services.contracts import check_invariant, ensure, require
from app.services.repositories import (
    AppointmentRepository,
    ReviewRecord,
    ReviewRepository,
)

RATING_MIN, RATING_MAX = 1, 5
CONTENT_MIN, CONTENT_MAX = 1, 200


class ReviewService:
    """反馈评价服务。"""

    def __init__(self, review_repo: ReviewRepository, appointment_repo: AppointmentRepository):
        self._reviews = review_repo
        self._appointments = appointment_repo

    def ensure_submittable(self, user_id, appointment_id):
        """校验「该用户此刻能否评价这条预约」，返回预约记录。

        Pre / 不满足时抛 PreconditionError：
            1. 预约存在且属于该用户；
            2. 预约状态为 completed；
            3. 该预约尚未评价过（一预约一评价）。
        """
        record = self._appointments.get(appointment_id)
        require(record is not None, "预约不存在。", field="appointment_id")
        require(record.user_id == user_id, "只能评价自己的预约。", field="appointment_id")
        require(record.status == "completed", "只有已完成的预约才能评价。", field="status")
        require(
            self._reviews.get_by_appointment(appointment_id) is None,
            "该预约已经评价过了。",
            field="appointment_id",
        )
        return record

    def submit(self, user_id, appointment_id, rating, content):
        """提交一条评价。

        Pre: 满足 ensure_submittable 的全部条件；评分为 1–5；内容长度 1–200。
        Post: 返回的评价已持久化（有主键），内容已去除首尾空白。
        """
        self.ensure_submittable(user_id, appointment_id)

        value = int(rating) if str(rating).lstrip("-").isdigit() else None
        require(
            value is not None and RATING_MIN <= value <= RATING_MAX,
            f"评分必须在 {RATING_MIN}-{RATING_MAX} 之间。",
            field="rating",
        )

        text = (content or "").strip()
        require(
            CONTENT_MIN <= len(text) <= CONTENT_MAX,
            f"评价内容长度必须在 {CONTENT_MIN}-{CONTENT_MAX} 个字符之间。",
            field="content",
        )

        saved = self._reviews.add(
            ReviewRecord(appointment_id=appointment_id, rating=value, content=text)
        )
        ensure(saved.id is not None, "评价未能持久化（缺少主键）。")
        check_invariant(saved.rating in range(RATING_MIN, RATING_MAX + 1), "评价评分越界。")
        return saved

    def list_by_service(self, service_id):
        """查询某服务的全部评价（供服务详情页展示）。"""
        return self._reviews.list_by_service(service_id)
