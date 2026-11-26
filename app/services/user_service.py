"""用户管理模块核心业务（Service Layer）。

职责（高内聚）：
1. 注册：字段校验 → 唯一性检查 → 密码哈希 → 保存账户；
2. 登录认证：按用户名取账户 → 校验激活状态 → 校验密码；
3. 资料维护：更新邮箱/手机号、停用账户、删除账户（实验三补充的数据持久化操作）。

依赖（低耦合）：只依赖 UserRepository 抽象接口，不依赖具体数据库。
实验二用 InMemoryUserRepository，实验三换成 SqlAlchemyUserRepository，本文件未做任何修改。
"""
from werkzeug.security import check_password_hash, generate_password_hash

from app.services.contracts import ensure, require
from app.services.errors import ConflictError
from app.services.repositories import UserAccount, UserRepository
from app.services.validators import validate_email, validate_phone, validate_registration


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
        return self._repo.add(account)        # 4. 持久化（内存 / 数据库实现可替换）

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

    # ---------------- 查询与账户维护（实验三：数据持久化） ----------------

    def get(self, user_id):
        """按主键查询用户。Pre: user_id 为正整数。"""
        require(isinstance(user_id, int) and user_id > 0, "用户 ID 非法。", field="user_id")
        return self._repo.get(user_id)

    def list_all(self):
        """返回全部用户。"""
        return self._repo.list_all()

    def update_profile(self, user_id, data):
        """更新个人资料（邮箱 / 手机号）。

        Pre: 用户存在；邮箱/手机号若提供必须合法，且邮箱未被其他用户占用。
        Post: 返回更新后的账户，且邮箱/手机号已生效。
        """
        account = self._repo.get(user_id)
        require(account is not None, "用户不存在。", field="user_id")

        if data.get("email") is not None:
            email = validate_email(data["email"])
            other = self._repo.find_by_email(email)
            if other is not None and other.id != user_id:
                raise ConflictError("邮箱已被注册。", field="email")
            account.email = email
        if data.get("phone") is not None:
            account.phone = validate_phone(data["phone"])

        updated = self._repo.update(account)
        ensure(updated is not None, "资料更新失败。")
        return updated

    def deactivate(self, user_id):
        """停用账户（软删除）。Pre: 用户存在。"""
        return self.set_active(user_id, False)

    def set_active(self, user_id, active):
        """启用/停用账户。Pre: 用户存在。Post: 返回账户的 is_active 与入参一致。"""
        account = self._repo.get(user_id)
        require(account is not None, "用户不存在。", field="user_id")
        account.is_active = bool(active)
        updated = self._repo.update(account)
        ensure(updated is not None and updated.is_active is bool(active), "账户状态更新失败。")
        return updated

    def delete(self, user_id):
        """物理删除用户。Pre: 用户存在。Post: 该用户不可再被查询到。"""
        require(self._repo.get(user_id) is not None, "用户不存在。", field="user_id")
        deleted = self._repo.delete(user_id)
        ensure(deleted is True, "用户删除失败。")
        ensure(self._repo.get(user_id) is None, "用户删除后仍可被查询到。")
        return True
