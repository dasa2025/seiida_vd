#!/usr/bin/env python3
"""Importa el archivo Excel a la base configurada y crea usuarios docentes."""

from __future__ import annotations

import os
from pathlib import Path

from flask import current_app

from seiida_app import create_app
from seiida_app.importer import import_workbook
from seiida_app.models import User, db


SOURCE_XLSX = Path(
    os.getenv(
        "SOURCE_XLSX",
        "/Users/adfurlong/Documents/DASA/SEIIDA/SEIIDA_OTONO2025/SEIIDAOTO25_TOTALES.xlsx",
    )
)
TEMP_PASSWORDS_CSV = Path(
    os.getenv(
        "TEMP_PASSWORDS_CSV",
        "/Users/adfurlong/Documents/Codex/data/teacher_passwords.csv",
    )
)
def ensure_admin() -> None:
    admin_email = current_app.config["ADMIN_EMAIL"]
    admin_password = current_app.config["ADMIN_PASSWORD"]
    admin = db.session.query(User).filter_by(email=admin_email, role="admin").first()
    if admin is None:
        admin = User(email=admin_email, role="admin", is_active=True, must_change_password=True)
        admin.set_password(admin_password)
        db.session.add(admin)
        db.session.commit()


def main() -> None:
    app = create_app()
    with app.app_context():
        db.create_all()
        ensure_admin()
        result = import_workbook(SOURCE_XLSX, TEMP_PASSWORDS_CSV)

        print(f"Registros importados: {result['imported_count']}")
        print(f"Nuevos accesos creados: {result['created_users']}")
        print(f"Admin inicial: {app.config['ADMIN_EMAIL']}")
        if result["password_rows"]:
            print(f"CSV de contraseñas temporales: {TEMP_PASSWORDS_CSV}")


if __name__ == "__main__":
    main()
