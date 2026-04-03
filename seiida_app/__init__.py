from __future__ import annotations

import os
from pathlib import Path

from flask import Flask

from .auth import auth_bp
from .main import main_bp
from .models import db


def create_app() -> Flask:
    base_dir = Path(__file__).resolve().parent.parent
    app = Flask(
        __name__,
        instance_path=str(base_dir / "instance"),
        template_folder=str(base_dir / "templates"),
        static_folder=str(base_dir / "static"),
        instance_relative_config=False,
    )

    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-secret-change-me"),
        SQLALCHEMY_DATABASE_URI=os.getenv(
            "DATABASE_URL", f"sqlite:///{base_dir / 'instance' / 'seiida.db'}"
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        APP_TITLE="SEIIDA Evaluación Docente",
        ADMIN_EMAIL=os.getenv("ADMIN_EMAIL", "admin@seiida.local"),
        ADMIN_PASSWORD=os.getenv("ADMIN_PASSWORD", "Admin12345!"),
        UPLOAD_FOLDER=os.getenv("UPLOAD_FOLDER", str(base_dir / "instance" / "uploads")),
        PASSWORD_EXPORT_PATH=os.getenv(
            "PASSWORD_EXPORT_PATH",
            str(base_dir / "instance" / "exports" / "teacher_passwords_latest.csv"),
        ),
        MAX_CONTENT_LENGTH=16 * 1024 * 1024,
    )

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["PASSWORD_EXPORT_PATH"]).parent.mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    with app.app_context():
        db.create_all()

    return app
