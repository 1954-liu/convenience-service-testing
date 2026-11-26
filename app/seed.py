"""演示数据初始化。

用于开发环境与功能测试：写入管理员账号、服务项目与公告。
仅通过 CLI 命令 `flask --app run.py seed-db` 触发，不会在应用启动时自动执行。
"""
from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models import Notice
from app.services.repositories import ServiceRecord, UserAccount
from app.services.sql_repositories import SqlAlchemyServiceRepository, SqlAlchemyUserRepository

DEMO_SERVICES = [
    {
        "name": "身份证办理",
        "category": "government",
        "description": "居民身份证首次申领、换领、补领，需携带户口簿。",
        "capacity_per_slot": 10,
        "duration_minutes": 30,
    },
    {
        "name": "社保卡服务",
        "category": "government",
        "description": "社会保障卡申领、激活与挂失。",
        "capacity_per_slot": 8,
        "duration_minutes": 30,
    },
    {
        "name": "社区体检预约",
        "category": "medical",
        "description": "社区居民年度健康体检，空腹前往。",
        "capacity_per_slot": 20,
        "duration_minutes": 45,
    },
    {
        "name": "家政保洁",
        "category": "life",
        "description": "上门保洁服务，按小时计费。",
        "capacity_per_slot": 5,
        "duration_minutes": 60,
    },
    {
        "name": "社区图书借阅",
        "category": "community",
        "description": "社区图书室借阅证办理与图书借还。",
        "capacity_per_slot": 15,
        "duration_minutes": 15,
    },
]

DEMO_NOTICES = [
    {
        "title": "便民服务中心开放时间调整通知",
        "content": "自本月起，便民服务中心工作时间调整为周一至周五 8:30-17:30，周六 9:00-12:00。",
    },
    {
        "title": "社区体检预约开始啦",
        "content": "本年度社区居民免费体检已开放预约，请通过在线预约功能选择体检时段。",
    },
    {
        "title": "系统使用说明",
        "content": "首次使用请先注册账号，登录后即可在线预约服务、查看公告与提交评价。",
    },
]

ADMIN_ACCOUNT = {
    "username": "admin",
    "email": "admin@example.com",
    "phone": "13800000000",
    "password": "admin123",
}


def seed_demo_data():
    """幂等写入演示数据：已存在的数据不重复插入。"""
    user_repo = SqlAlchemyUserRepository()
    if user_repo.find_by_username(ADMIN_ACCOUNT["username"]) is None:
        user_repo.add(
            UserAccount(
                username=ADMIN_ACCOUNT["username"],
                email=ADMIN_ACCOUNT["email"],
                phone=ADMIN_ACCOUNT["phone"],
                password_hash=generate_password_hash(ADMIN_ACCOUNT["password"]),
                is_admin=True,
            )
        )

    service_repo = SqlAlchemyServiceRepository()
    existing_names = {item.name for item in service_repo.list_all()}
    for item in DEMO_SERVICES:
        if item["name"] not in existing_names:
            service_repo.add(ServiceRecord(**item))

    if Notice.query.count() == 0:
        for item in DEMO_NOTICES:
            db.session.add(Notice(**item))
        db.session.commit()
