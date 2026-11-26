"""Flask 扩展单例。

将扩展实例集中定义于此，避免循环导入：
应用工厂（app/__init__.py）、数据模型（app/models）、蓝图（app/blueprints）
均可从这里导入同一个实例。
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf import CSRFProtect

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
