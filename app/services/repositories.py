"""数据访问层：仓储（Repository）接口与跨层数据结构。

分层设计：
- 本文件：抽象接口（ABC）+ 业务层可见的数据结构（dataclass DTO）；
- memory 实现：InMemoryUserRepository（实验二引入，用于无数据库 TDD）；
- SQL 实现：app/services/sql_repositories.py（实验三引入，对应真实数据库表）。

业务层只依赖抽象接口。实验二→实验三把内存实现换成 SQL 实现时，
UserService 的代码一行都没改——这就是依赖倒置带来的可替换性（开闭原则）。
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from itertools import count
from typing import Optional


@dataclass
class UserAccount:
    """用户账户领域对象（对应表 users）。"""

    username: str
    email: str
    phone: str
    password_hash: str
    id: Optional[int] = None
    is_active: bool = True
    is_admin: bool = False
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class ServiceRecord:
    """服务项目领域对象（对应表 services）。"""

    name: str
    category: str
    description: str = ""
    capacity_per_slot: int = 10
    duration_minutes: int = 30
    is_active: bool = True
    id: Optional[int] = None
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class AppointmentRecord:
    """预约记录领域对象（对应表 appointments）。

    slot_end 不落库：由 slot_start + service.duration_minutes 推导，
    仓储返回时填好，避免在预约表中冗余存储（满足第三范式）。
    """

    user_id: int
    service_id: int
    slot_start: datetime
    status: str = "pending"
    remark: str = ""
    id: Optional[int] = None
    slot_end: Optional[datetime] = None
    service_name: str = ""
    user_name: str = ""
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class ReviewRecord:
    """评价领域对象（对应表 reviews）。"""

    appointment_id: int
    rating: int
    content: str = ""
    id: Optional[int] = None
    service_id: Optional[int] = None
    username: str = ""
    created_at: datetime = field(default_factory=datetime.now)


class UserRepository(ABC):
    """用户仓储接口。"""

    @abstractmethod
    def find_by_username(self, username):
        """按用户名查询（不区分大小写），不存在返回 None。"""

    @abstractmethod
    def find_by_email(self, email):
        """按邮箱查询（不区分大小写），不存在返回 None。"""

    @abstractmethod
    def get(self, user_id):
        """按主键查询，不存在返回 None。"""

    @abstractmethod
    def add(self, account):
        """新增用户，返回带 id 的账户。"""

    @abstractmethod
    def update(self, account):
        """按 account.id 更新用户，返回更新后的账户；不存在返回 None。"""

    @abstractmethod
    def delete(self, user_id):
        """按主键删除用户，返回是否删除成功。"""

    @abstractmethod
    def list_all(self):
        """返回全部用户（按 id 升序）。"""

    @abstractmethod
    def count(self):
        """返回用户总数。"""


class ServiceRepository(ABC):
    """服务项目仓储接口。"""

    @abstractmethod
    def get(self, service_id):
        """按主键查询服务项目，不存在返回 None。"""

    @abstractmethod
    def add(self, record):
        """新增服务项目，返回带 id 的记录。"""

    @abstractmethod
    def list_all(self):
        """返回全部服务项目。"""

    @abstractmethod
    def search(self, keyword=""):
        """按名称关键词搜索已上架服务；keyword 为空返回全部已上架服务。"""


class AppointmentRepository(ABC):
    """预约仓储接口。"""

    @abstractmethod
    def add(self, record):
        """新增预约，返回带 id 的记录。"""

    @abstractmethod
    def get(self, appointment_id):
        """按主键查询预约，不存在返回 None。"""

    @abstractmethod
    def list_by_user(self, user_id):
        """查询某用户的全部预约（按时段升序）。"""

    @abstractmethod
    def list_by_service(self, service_id):
        """查询某服务的全部预约（按时段升序）。"""

    @abstractmethod
    def count_active_in_slot(self, service_id, slot_start):
        """统计某服务在某时段的有效预约数（pending + confirmed）。"""

    @abstractmethod
    def add_within_capacity(self, record, capacity):
        """原子地「检查容量 + 插入预约」，返回新记录；容量已满返回 None。

        并发安全要求：实现必须在同一事务内先锁住服务（或时段）相关的行，
        再统计并插入，避免多个并发请求同时通过容量检查造成超卖（BUG-04）。
        """

    @abstractmethod
    def update_status(self, appointment_id, status):
        """更新预约状态，返回更新后的记录；不存在返回 None。"""

    @abstractmethod
    def list_all(self):
        """返回全部预约（后台管理用，按时段升序）。"""


class ReviewRepository(ABC):
    """评价仓储接口。"""

    @abstractmethod
    def add(self, record):
        """新增评价，返回带 id 的记录。"""

    @abstractmethod
    def get_by_appointment(self, appointment_id):
        """查询某预约的评价，不存在返回 None。"""

    @abstractmethod
    def list_by_service(self, service_id):
        """查询某服务的全部评价（按时间倒序）。"""


class InMemoryUserRepository(UserRepository):
    """用户仓储的内存实现（实验二 TDD 用，无数据库依赖）。"""

    def __init__(self):
        self._by_id = {}
        self._ids = count(1)

    def _find(self, predicate):
        for account in self._by_id.values():
            if predicate(account):
                return account
        return None

    def find_by_username(self, username):
        if not username:
            return None
        target = username.lower()
        return self._find(lambda a: a.username.lower() == target)

    def find_by_email(self, email):
        if not email:
            return None
        target = email.lower()
        return self._find(lambda a: a.email.lower() == target)

    def get(self, user_id):
        return self._by_id.get(user_id)

    def add(self, account):
        account.id = next(self._ids)
        self._by_id[account.id] = account
        return account

    def update(self, account):
        if account.id is None or account.id not in self._by_id:
            return None
        self._by_id[account.id] = account
        return account

    def delete(self, user_id):
        return self._by_id.pop(user_id, None) is not None

    def list_all(self):
        return [self._by_id[key] for key in sorted(self._by_id)]

    def count(self):
        return len(self._by_id)
