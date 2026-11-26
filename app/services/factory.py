"""服务工厂：集中创建业务服务与仓储（实验五重构新增）。

重构动机：实验四中每个路由函数都重复写一遍
`UserService(SqlAlchemyUserRepository())` 之类的构造，
既重复，又让蓝图层直接知道了仓储的具体实现（违反依赖倒置）。

现在蓝图只调用本模块暴露的工厂函数，仓储实现被收敛到一处；
将来换成别的持久化实现（例如演示用的内存库），只改这个文件即可。
"""
from app.services.appointment_service import AppointmentService
from app.services.review_service import ReviewService
from app.services.sql_repositories import (
    SqlAlchemyAppointmentRepository,
    SqlAlchemyReviewRepository,
    SqlAlchemyServiceRepository,
    SqlAlchemyUserRepository,
)
from app.services.user_service import UserService


# ---------------- 业务服务 ----------------

def user_service():
    return UserService(SqlAlchemyUserRepository())


def appointment_service():
    return AppointmentService(SqlAlchemyAppointmentRepository(), SqlAlchemyServiceRepository())


def review_service():
    return ReviewService(SqlAlchemyReviewRepository(), SqlAlchemyAppointmentRepository())


# ---------------- 只读仓储（页面列表查询用） ----------------

def user_repository():
    return SqlAlchemyUserRepository()


def service_repository():
    return SqlAlchemyServiceRepository()


def appointment_repository():
    return SqlAlchemyAppointmentRepository()
