"""用户管理模块核心业务（Service Layer）。

职责（高内聚）：
1. 注册：字段校验 → 唯一性检查 → 密码哈希 → 保存账户；
2. 登录认证：按用户名取账户 → 校验激活状态 → 校验密码。

依赖（低耦合）：只依赖 UserRepository 抽象接口，不依赖具体数据库。
"""
from werkzeug.security import check_password_hash, generate_password_hash

from app.services.errors import ConflictError
from app.services.repositories import UserAccount, UserRepository
from app.services.validators import validate_registration


class UserService:
    """用户管理服务。"""

    def __init__(self, repository: UserRepository, hasher=generate_password_hash, checker=check_password_hash):
        self._repo = repository
        self._hasher = hasher
        self._checker = checker

    # ---------------- 注册 ----------------

    def register(self, data):
        """注册新用户。

        Args:
            data: 含 username / password / email / phone（可选 confirm_password）的映射。

        Returns:
            保存后的 UserAccount（含 id 与 password_hash）。

        Raises:
            ValidationErrors: 字段校验失败。
            ConflictError: 用户名或邮箱已存在。
        """
        clean = validate_registration(data)   # 1. 字段规则（聚合错误）
        self._ensure_unique(clean)            # 2. 唯一性检查
        account = UserAccount(                # 3. 密码只存哈希，不存明文
            username=clean["username"],
            email=clean["email"],
            phone=clean["phone"],
            password_hash=self._hasher(clean["password"]),
        )
        return self._repo.add(account)        # 4. 持久化（实验二为内存实现）

    def _ensure_unique(self, clean):
        """用户名、邮箱全局唯一（不区分大小写）。"""
        if self._repo.find_by_username(clean["username"]) is not None:
            raise ConflictError("用户名已被注册。", field="username")
        if self._repo.find_by_email(clean["email"]) is not None:
            raise ConflictError("邮箱已被注册。", field="email")

    # ---------------- 登录认证 ----------------

    def authenticate(self, username, password):
        """校验用户名与密码。

        Returns:
            认证成功返回 UserAccount，失败（用户不存在 / 已禁用 / 密码错误）返回 None。
        """
        account = self._repo.find_by_username(username) if username else None
        if account is None or not account.is_active:
            return None
        if not self._checker(account.password_hash, password or ""):
            return None
        return account
