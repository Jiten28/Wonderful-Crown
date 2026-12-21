from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, BooleanField
from wtforms.validators import DataRequired, Email, Length, EqualTo


def _strip(value):
    return value.strip() if isinstance(value, str) else value


class RegisterForm(FlaskForm):

    name = StringField(
        "Full Name",
        filters=[_strip],
        validators=[DataRequired(), Length(min=3, max=100)]
    )

    email = StringField(
        "Email",
        filters=[_strip],
        validators=[DataRequired(), Email()]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(min=6)]
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match.")
        ]
    )

    submit = SubmitField("Create Account")


class LoginForm(FlaskForm):

    email = StringField(
        "Email",
        filters=[_strip],
        validators=[DataRequired(), Email()]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired()]
    )
    remember = BooleanField("Remember Me")
    submit = SubmitField("Login")


class ForgotPasswordForm(FlaskForm):

    email = StringField(
        "Email",
        filters=[_strip],
        validators=[DataRequired(), Email()]
    )
    submit = SubmitField("Send Reset Link")


class ResetPasswordForm(FlaskForm):

    password = PasswordField(
        "New Password",
        validators=[DataRequired(), Length(min=6)]
    )

    confirm_password = PasswordField(
        "Confirm New Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match.")
        ]
    )
    submit = SubmitField("Update Password")
