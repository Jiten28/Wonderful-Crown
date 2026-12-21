from urllib.parse import urlsplit

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user

from app import bcrypt, db
from app.forms.auth_forms import LoginForm, RegisterForm
from app.models.user import User

auth_bp = Blueprint("auth", __name__)


def _safe_next(default_endpoint="home.dashboard"):
    """Only follow ?next= when it points back into this site."""
    target = request.args.get("next", "")
    parts = urlsplit(target)
    if target and not parts.scheme and not parts.netloc and target.startswith("/"):
        return target
    return url_for(default_endpoint)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("home.dashboard"))

    form = RegisterForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()

        if User.query.filter(db.func.lower(User.email) == email).first():
            flash("Email already exists. Please login.", "danger")
            return redirect(url_for("auth.login"))

        hashed_password = bcrypt.generate_password_hash(
            form.password.data
        ).decode("utf-8")

        admin_email = current_app.config.get("ADMIN_EMAIL", "")

        user = User(
            name=form.name.data.strip(),
            email=email,
            password=hashed_password,
            is_admin=bool(admin_email) and email == admin_email,
        )

        db.session.add(user)
        db.session.commit()

        flash("Registration successful! Please login.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("home.dashboard"))

    form = LoginForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()
        user = User.query.filter(db.func.lower(User.email) == email).first()

        if user and bcrypt.check_password_hash(user.password, form.password.data):

            # Promote the configured admin account on login as well, so
            # an existing user becomes admin once ADMIN_EMAIL is set.
            admin_email = current_app.config.get("ADMIN_EMAIL", "")
            if admin_email and email == admin_email and not user.is_admin:
                user.is_admin = True
                db.session.commit()

            login_user(user, remember=form.remember.data)
            flash(f"Welcome back, {user.name.split()[0]}!", "success")
            return redirect(_safe_next())

        flash("Invalid email or password.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", "info")
    return redirect(url_for("home.home"))


@auth_bp.route("/forgot-password")
def forgot_password():
    flash("Password reset is coming soon. Please contact support for help.", "info")
    return redirect(url_for("auth.login"))
