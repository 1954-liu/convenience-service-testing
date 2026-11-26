"""登录用户代理。

业务层返回的是 UserAccount 数据对象（不依赖 Web 框架），
而 Flask-Login 需要实现了 UserMixin 的对象。本模块做这层适配，
使业务层与模型层都不需要引入 flask_login。
"""
from flask_login import UserMixin


class LoginUser(UserMixin):
    """供 Flask-Login 使用的当前登录用户。"""

    def __init__(self, account):
        self._account = account
        self.id = account.id
        self.username = account.username
        self.email = account.email
        self.phone = account.phone
        self.is_admin = account.is_admin

    @property
    def account(self):
        return self._account

    def __repr__(self):
        return f"<LoginUser {self.username}>"
