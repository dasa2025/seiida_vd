from __future__ import annotations

import csv
import io
import secrets
from pathlib import Path

from openpyxl import load_workbook

from .models import TeacherRecord, User, db


EXPECTED_HEADERS = [
    "ID docente",
    "Mean Score (50-100)",
    "Unidad académica",
    "Performance Category",
    "Conduct Category",
]


def normalize_record(row: tuple[object, ...]) -> dict[str, object]:
    teacher_id, mean_score, academic_unit, performance_category, conduct_category = row
    return {
        "teacher_id": "" if teacher_id is None else str(teacher_id).strip(),
        "mean_score": None if mean_score is None else round(float(mean_score), 2),
        "academic_unit": "" if academic_unit is None else str(academic_unit).strip(),
        "performance_category": ""
        if performance_category is None
        else str(performance_category).strip(),
        "conduct_category": ""
        if conduct_category is None
        else str(conduct_category).strip(),
    }


def import_workbook(source, password_csv_path: Path | None = None) -> dict[str, object]:
    workbook = load_workbook(source, read_only=True, data_only=True)
    sheet = workbook.active
    headers = [cell.value for cell in sheet[1]]
    if headers != EXPECTED_HEADERS:
        raise ValueError(f"Encabezados inesperados: {headers}")

    exported_passwords: list[tuple[str, str]] = []
    imported_count = 0
    created_users = 0

    for index, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=1):
        if not any(row):
            continue

        data = normalize_record(row)
        teacher_id = data["teacher_id"]
        if not teacher_id:
            continue

        teacher = db.session.query(TeacherRecord).filter_by(teacher_id=teacher_id).first()
        if teacher is None:
            teacher = TeacherRecord(teacher_id=teacher_id)
            db.session.add(teacher)

        teacher.mean_score = data["mean_score"]
        teacher.academic_unit = data["academic_unit"]
        teacher.performance_category = data["performance_category"]
        teacher.conduct_category = data["conduct_category"]

        user = db.session.query(User).filter_by(teacher_id=teacher_id, role="teacher").first()
        if user is None:
            temporary_password = secrets.token_urlsafe(8)
            user = User(teacher_id=teacher_id, role="teacher", is_active=True)
            user.set_password(temporary_password)
            db.session.add(user)
            exported_passwords.append((teacher_id, temporary_password))
            created_users += 1

        imported_count += 1
        if index % 250 == 0:
            db.session.commit()

    db.session.commit()

    csv_bytes = build_password_csv(exported_passwords) if exported_passwords else None
    if password_csv_path and csv_bytes:
        password_csv_path.parent.mkdir(parents=True, exist_ok=True)
        password_csv_path.write_bytes(csv_bytes)

    return {
        "imported_count": imported_count,
        "created_users": created_users,
        "password_rows": len(exported_passwords),
        "password_csv_bytes": csv_bytes,
    }


def build_password_csv(rows: list[tuple[str, str]]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["teacher_id", "temporary_password"])
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")
