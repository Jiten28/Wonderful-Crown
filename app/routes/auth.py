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
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app import bcrypt, db
from app.forms.auth_forms import (
    ForgotPasswordForm,
    LoginForm,
    RegisterForm,
    ResetPasswordForm,
)
from app.models.user import User
from app.utils.mailer import mail_configured, send_email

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


# ==========================
# Password reset
# ==========================

def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="wc-password-reset")


def _password_fingerprint(user):
    # Tied to the current hash: once the password changes, old links die.
    return user.password[-16:]


def make_reset_token(user):
    return _serializer().dumps({"uid": user.id, "fp": _password_fingerprint(user)})


def load_reset_token(token):
    """Return (user, error) for a reset token."""
    try:
        data = _serializer().loads(
            token, max_age=current_app.config.get("RESET_TOKEN_MAX_AGE", 3600)
        )
    except SignatureExpired:
        return None, "expired"
    except BadSignature:
        return None, "invalid"

    user = db.session.get(User, data.get("uid"))
    if not user or data.get("fp") != _password_fingerprint(user):
        return None, "invalid"
    return user, None


def _send_reset_email(user):
    link = url_for("auth.reset_password", token=make_reset_token(user), _external=True)
    minutes = current_app.config.get("RESET_TOKEN_MAX_AGE", 3600) // 60
    first = user.name.split()[0]

    text = (
        f"Hi {first},\n\n"
        "We received a request to reset your Wonderful Crown password.\n"
        f"Open this link to choose a new one (valid for {minutes} minutes):\n\n"
        f"{link}\n\n"
        "If you didn't ask for this, you can ignore this email — your password won't change.\n\n"
        "— Wonderful Crown"
    )
    html = render_template(
        "emails/reset_password.html", name=first, link=link, minutes=minutes
    )
    send_email(user.email, "Reset your Wonderful Crown password", text, html)
    return link


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if current_user.is_authenticated:
        return redirect(url_for("profile.view_profile"))

    form = ForgotPasswordForm()

    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter(db.func.lower(User.email) == email).first()

        dev_link = None
        if user:
            link = _send_reset_email(user)
            # Local development without SMTP: show the link so the flow is testable
            if current_app.debug and not mail_configured():
                dev_link = link

        # Same answer whether or not the account exists (no account probing)
        return render_template(
            "auth/forgot_password.html", form=form, sent_to=email, dev_link=dev_link
        )

    return render_template("auth/forgot_password.html", form=form)


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):

    user, error = load_reset_token(token)
    if error:
        flash(
            "That reset link has expired. Please request a new one."
            if error == "expired"
            else "That reset link is invalid or has already been used.",
            "warning",
        )
        return redirect(url_for("auth.forgot_password"))

    form = ResetPasswordForm()

    if form.validate_on_submit():
        user.password = bcrypt.generate_password_hash(form.password.data).decode("utf-8")
        db.session.commit()
        if current_user.is_authenticated:
            logout_user()
        flash("Your password has been updated. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/reset_password.html", form=form, email=user.email)
