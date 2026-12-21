import os

from flask import Flask, flash, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_wtf.csrf import CSRFError, CSRFProtect

from config import Config

db = SQLAlchemy()
bcrypt = Bcrypt()
login_manager = LoginManager()
csrf = CSRFProtect()


def _register_static_cache_busting(app):
    """Append ?v=<mtime> to every static URL so long browser caching
    (SEND_FILE_MAX_AGE_DEFAULT) never serves stale CSS/JS after a deploy."""

    mtimes = {}

    @app.url_defaults
    def _static_version(endpoint, values):
        if endpoint != "static" or "filename" not in values:
            return
        filename = values["filename"]
        if app.debug or filename not in mtimes:
            try:
                path = os.path.join(app.static_folder, filename)
                mtimes[filename] = int(os.stat(path).st_mtime)
            except OSError:
                mtimes[filename] = None
        if mtimes[filename]:
            values["v"] = mtimes[filename]


def _register_error_handlers(app):

    def _render(code, title, message):
        return render_template(
            "errors/error.html", code=code, title=title, message=message
        ), code

    @app.errorhandler(CSRFError)
    def csrf_error(_e):
        flash("Your session expired. Please try that again.", "warning")
        return redirect(request.referrer or url_for("home.home"))

    @app.errorhandler(403)
    def forbidden(_e):
        return _render(403, "Access denied", "You don't have permission to view this page.")

    @app.errorhandler(404)
    def not_found(_e):
        return _render(404, "Page not found", "The page you're looking for doesn't exist or has moved.")

    @app.errorhandler(413)
    def too_large(_e):
        return _render(413, "File too large", "Uploads are limited to 4 MB. Please choose a smaller image.")

    @app.errorhandler(500)
    def server_error(_e):
        db.session.rollback()
        return _render(500, "Something went wrong", "An unexpected error occurred. Please try again.")


def _migrate_user_columns():
    """db.create_all() only creates missing tables; it won't add new
    columns to an existing table. Add any columns the User model
    expects but the existing table is missing."""

    from sqlalchemy import inspect, text

    inspector = inspect(db.engine)
    if "user" not in inspector.get_table_names():
        return

    existing_columns = {col["name"] for col in inspector.get_columns("user")}

    expected_columns = {
        "profile_photo": "VARCHAR(255)",
        "phone": "VARCHAR(30)",
        "bio": "TEXT",
        "language": "VARCHAR(10) DEFAULT 'en'",
    }

    missing = {k: v for k, v in expected_columns.items() if k not in existing_columns}
    if not missing:
        return

    with db.engine.begin() as conn:
        for col_name, col_type in missing.items():
            # "user" is a reserved word in PostgreSQL — always quote it.
            conn.execute(text(f'ALTER TABLE "user" ADD COLUMN {col_name} {col_type}'))


def create_app():

    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to continue."
    login_manager.login_message_category = "info"

    from app.routes.home import home_bp
    from app.routes.auth import auth_bp
    from app.routes.prediction import prediction_bp
    from app.routes.profile import profile_bp

    app.register_blueprint(home_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(prediction_bp)
    app.register_blueprint(profile_bp)

    @app.template_filter("initials")
    def _initials(name):
        parts = (name or "").split()
        if not parts:
            return "?"
        first, last = parts[0][0], parts[-1][0] if len(parts) > 1 else ""
        return (first + last).upper()

    @app.template_filter("disease_name")
    def _disease_name(name):
        """'fungal_infection' -> 'Fungal infection'; keeps 'AIDS', 'GERD'."""
        text = " ".join(str(name or "").replace("_", " ").split())
        return text[:1].upper() + text[1:] if text else "—"

    @app.template_filter("pct")
    def _pct(value):
        """82.61 -> '82.61%', 100.0 -> '100%'."""
        try:
            return f"{float(value):.2f}".rstrip("0").rstrip(".") + "%"
        except (TypeError, ValueError):
            return "—"

    _register_static_cache_busting(app)
    _register_error_handlers(app)

    with app.app_context():
        from app.models.user import User  # noqa: F401
        from app.models.prediction_history import PredictionHistory  # noqa: F401
        from app.models.appointment import Appointment  # noqa: F401

        db.create_all()
        _migrate_user_columns()

    return app
