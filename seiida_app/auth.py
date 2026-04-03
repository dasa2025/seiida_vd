from __future__ import annotations

from datetime import datetime, timezone
from functools import wraps

from sqlalchemy import or_
from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .models import User, db

auth_bp = Blueprint("auth", __name__)


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped_view


def admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        user = current_user()
        if not user or user.role != "admin":
            flash("No tienes permisos para acceder a esa sección.", "error")
            return redirect(url_for("main.dashboard"))
        return view(*args, **kwargs)

    return wrapped_view


def current_user() -> User | None:
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.get(User, user_id)


@auth_bp.app_context_processor
def inject_user():
    return {"current_user": current_user()}


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")

        user = db.session.query(User).filter(
            or_(User.email == identifier, User.teacher_id == identifier)
        ).first()

        if not user or not user.is_active or not user.check_password(password):
            flash("Credenciales no válidas.", "error")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user.id
        user.last_login_at = datetime.now(timezone.utc)
        db.session.commit()
        return redirect(url_for("main.dashboard"))

    return render_template("login.html")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("La sesión se cerró correctamente.", "success")
    return redirect(url_for("auth.login"))


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    user = current_user()
    if user is None:
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not user.check_password(current_password):
            flash("La contraseña actual no coincide.", "error")
            return render_template("change_password.html")

        if len(new_password) < 8:
            flash("La nueva contraseña debe tener al menos 8 caracteres.", "error")
            return render_template("change_password.html")

        if new_password != confirm_password:
            flash("La confirmación no coincide.", "error")
            return render_template("change_password.html")

        user.set_password(new_password)
        user.must_change_password = False
        db.session.commit()
        flash("La contraseña se actualizó correctamente.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("change_password.html")
