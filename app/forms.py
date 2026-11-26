"""WTForms 表单定义。

表单只做「必填 / 基础长度」约束，业务规则（用户名规则、密码强度、手机号格式、
唯一性、时段容量等）统一在 services 层实现；视图捕获业务异常后回填到字段错误，
保证前后端只有一份校验规则。
"""
from flask_wtf import FlaskForm
from wtforms import (
    BooleanField,
    IntegerField,
    PasswordField,
    RadioField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.fields.datetime import DateTimeLocalField
from wtforms.validators import DataRequired, Length, NumberRange, Optional

from app.services.state_machine import SERVICE_CATEGORIES


class RegisterForm(FlaskForm):
    """注册表单。"""

    username = StringField("用户名", validators=[DataRequired()])
    password = PasswordField("密码", validators=[DataRequired()])
    confirm_password = PasswordField("确认密码", validators=[DataRequired()])
    email = StringField("邮箱", validators=[DataRequired()])
    phone = StringField("手机号", validators=[DataRequired()])
    submit = SubmitField("注册")


class LoginForm(FlaskForm):
    """登录表单。"""

    username = StringField("用户名", validators=[DataRequired()])
    password = PasswordField("密码", validators=[DataRequired()])
    submit = SubmitField("登录")


class ProfileForm(FlaskForm):
    """个人信息表单。"""

    email = StringField("邮箱", validators=[DataRequired()])
    phone = StringField("手机号", validators=[DataRequired()])
    submit = SubmitField("保存")


class AppointmentForm(FlaskForm):
    """在线预约表单。"""

    service_id = SelectField("服务项目", coerce=int, validators=[DataRequired()])
    slot_start = DateTimeLocalField("预约时段", format="%Y-%m-%dT%H:%M", validators=[DataRequired()])
    remark = TextAreaField("备注", validators=[Optional(), Length(max=200)])
    submit = SubmitField("提交预约")


class ReviewForm(FlaskForm):
    """评价表单。"""

    rating = RadioField(
        "评分",
        coerce=int,
        choices=[(i, f"{i} 星") for i in range(5, 0, -1)],
        validators=[DataRequired()],
    )
    content = TextAreaField("评价内容", validators=[DataRequired(), Length(max=200)])
    submit = SubmitField("提交评价")


class ServiceForm(FlaskForm):
    """后台新增服务表单。"""

    name = StringField("服务名称", validators=[DataRequired(), Length(min=2, max=50)])
    category = SelectField("分类", choices=list(SERVICE_CATEGORIES.items()))
    description = TextAreaField("服务简介", validators=[Optional(), Length(max=500)])
    capacity_per_slot = IntegerField(
        "每时段容量", validators=[DataRequired(), NumberRange(min=1, max=1000)], default=10
    )
    duration_minutes = IntegerField(
        "服务时长（分钟）", validators=[DataRequired(), NumberRange(min=5, max=480)], default=30
    )
    is_active = BooleanField("上架", default=True)
    submit = SubmitField("保存")
