"""用户仓储（Repository）接口与内存实现。

设计意图（实验二的模块化要点）：
业务层只依赖抽象接口 UserRepository，不关心数据存放方式，
从而把「业务规则」与「持久化技术」解耦（低耦合）。

- 实验二：InMemoryUserRepository —— 无需数据库即可完成 TDD；
- 实验三：新增 SqlAlchemyUserRepository 实现同一接口，
  业务代码（UserService）无需任何修改，体现「对扩展开放、对修改关闭」。
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from itertools import count
from typing import Optional


@dataclass
class UserAccount:
    """用户账户领域对象（实验三将映射为数据库表 users）。"""

    username: str
    email: str
    phone: str
    password_hash: str
    id: Optional[int] = None
    is_active: bool = True
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class UserRepository(ABC):
    """用户仓储抽象接口（数据访问层契约）。"""

    @abstractmethod
    def find_by_username(self, username):
        """按用户名查询，不存在返回 None。"""

    @abstractmethod
    def find_by_email(self, email):
        """按邮箱查询，不存在返回 None。"""

    @abstractmethod
    def add(self, account):
        """保存新账户并返回带 id 的账户对象。"""

    @abstractmethod
    def count(self):
        """返回账户总数（测试与统计用）。"""


class InMemoryUserRepository(UserRepository):
    """内存实现：以字典存储，用户名/邮箱比较均不区分大小写。"""

    def __init__(self):
        self._users = {}
        self._ids = count(1)

    def find_by_username(self, username):
        if not username:
            return None
        return self._users.get(username.lower())

    def find_by_email(self, email):
        if not email:
            return None
        target = email.lower()
        for account in self._users.values():
            if account.email.lower() == target:
                return account
        return None

    def add(self, account):
        account.id = next(self._ids)
        self._users[account.username.lower()] = account
        return account

    def count(self):
        return len(self._users)
