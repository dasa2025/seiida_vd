from __future__ import annotations

import secrets
from pathlib import Path

from flask import Blueprint, current_app, flash, redirect, render_template, request, send_file, url_for
from sqlalchemy import func
from werkzeug.utils import secure_filename

from .auth import admin_required, current_user, login_required
from .importer import import_workbook
from .models import TeacherRecord, User, db

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    if current_user():
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))


@main_bp.route("/healthz")
def healthz():
    db.session.query(func.count(TeacherRecord.id)).scalar()
    return {"status": "ok"}, 200


@main_bp.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    if user is None:
        return redirect(url_for("auth.login"))

    if user.role == "admin":
        summary = {
            "teachers": db.session.query(func.count(TeacherRecord.id)).scalar() or 0,
            "users": db.session.query(func.count(User.id)).filter_by(role="teacher").scalar() or 0,
            "active_users": db.session.query(func.count(User.id))
            .filter_by(role="teacher", is_active=True)
            .scalar()
            or 0,
            "pending_password_change": db.session.query(func.count(User.id))
            .filter_by(role="teacher", must_change_password=True)
            .scalar()
            or 0,
        }
        latest_teachers = db.session.query(TeacherRecord).order_by(TeacherRecord.teacher_id.asc()).limit(12).all()
        return render_template("admin_dashboard.html", summary=summary, teachers=latest_teachers)

    teacher = user.teacher
    if teacher is None:
        flash("Tu usuario no tiene un registro docente vinculado.", "error")
        return render_template("teacher_dashboard.html", teacher=None, percentile=None)

    if teacher.mean_score is None:
        percentile = None
    else:
        total_records = max(
            db.session.query(func.count(TeacherRecord.id))
            .filter(TeacherRecord.mean_score.is_not(None))
            .scalar()
            or 0,
            1,
        )
        lower_scores = (
            db.session.query(func.count(TeacherRecord.id))
            .filter(
                TeacherRecord.mean_score.is_not(None),
                TeacherRecord.mean_score <= teacher.mean_score,
            )
            .scalar()
            or 0
        )
        percentile = round((lower_scores / total_records) * 100)
    return render_template(
        "teacher_dashboard.html",
        teacher=teacher,
        percentile=percentile,
    )


@main_bp.route("/admin/reset-password", methods=["POST"])
@login_required
@admin_required
def reset_password():
    user_id = request.form.get("user_id", type=int)
    user = db.get(User, user_id)
    if user is None or user.role != "teacher":
        flash("No se encontró el usuario seleccionado.", "error")
        return redirect(url_for("main.dashboard"))

    temporary_password = secrets.token_urlsafe(8)
    user.set_password(temporary_password)
    user.must_change_password = True
    db.session.commit()
    flash(
        f"Contraseña temporal actualizada para {user.teacher_id}: {temporary_password}",
        "success",
    )
    return redirect(url_for("main.manage_users"))


@main_bp.route("/admin/users")
@login_required
@admin_required
def manage_users():
    search = request.args.get("q", "").strip()
    query = db.session.query(User).filter_by(role="teacher").order_by(User.teacher_id.asc())
    if search:
        query = query.filter(User.teacher_id.contains(search))
    users = query.limit(200).all()
    return render_template("manage_users.html", users=users, search=search)


@main_bp.route("/admin/import", methods=["GET", "POST"])
@login_required
@admin_required
def import_data():
    if request.method == "POST":
        upload = request.files.get("workbook")
        if upload is None or not upload.filename:
            flash("Selecciona un archivo Excel para importar.", "error")
            return redirect(url_for("main.import_data"))

        filename = secure_filename(upload.filename)
        if not filename.lower().endswith(".xlsx"):
            flash("Solo se admiten archivos .xlsx", "error")
            return redirect(url_for("main.import_data"))

        upload_path = Path(current_app.config["UPLOAD_FOLDER"]) / filename
        upload.save(upload_path)

        try:
            result = import_workbook(upload_path, Path(current_app.config["PASSWORD_EXPORT_PATH"]))
        except Exception as exc:
            flash(f"No se pudo importar el archivo: {exc}", "error")
            return redirect(url_for("main.import_data"))

        flash(
            f"Importación completada. Registros: {result['imported_count']}. "
            f"Nuevos usuarios: {result['created_users']}.",
            "success",
        )
        return redirect(url_for("main.import_data"))

    export_exists = Path(current_app.config["PASSWORD_EXPORT_PATH"]).exists()
    return render_template("import_data.html", export_exists=export_exists)


@main_bp.route("/admin/import/passwords")
@login_required
@admin_required
def download_passwords():
    export_path = Path(current_app.config["PASSWORD_EXPORT_PATH"])
    if not export_path.exists():
        flash("Todavía no existe un archivo de contraseñas para descargar.", "error")
        return redirect(url_for("main.import_data"))
    return send_file(export_path, as_attachment=True, download_name="teacher_passwords_latest.csv")
