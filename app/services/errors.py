"""业务异常定义。

统一异常类型，便于表现层（实验四的蓝图）捕获并转换为用户可读提示；
业务层不依赖 Flask 请求上下文，保证可独立单元测试。
"""


class ServiceError(Exception):
    """业务异常基类。"""

    def __init__(self, message, field=None, code=None):
        super().__init__(message)
        self.message = message
        self.field = field
        self.code = code


class ValidationError(ServiceError):
    """单个字段校验失败。"""


class ValidationErrors(ServiceError):
    """多个字段校验失败的聚合（页面可一次性提示所有错误）。"""

    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__("；".join(e.message for e in self.errors), code="validation")

    def as_dict(self):
        """返回 {字段名: 错误信息}，便于表单逐字段回显。"""
        return {e.field: e.message for e in self.errors}


class ConflictError(ServiceError):
    """唯一性冲突（用户名 / 邮箱重复）。"""

    def __init__(self, message, field=None):
        super().__init__(message, field=field, code="conflict")
