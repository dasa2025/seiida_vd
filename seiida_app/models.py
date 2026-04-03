from __future__ import annotations

import os
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, scoped_session, sessionmaker
from werkzeug.security import check_password_hash, generate_password_hash

PASSWORD_HASH_METHOD = os.getenv("PASSWORD_HASH_METHOD", "pbkdf2:sha256:10000")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class TeacherRecord(Base):
    __tablename__ = "teacher_record"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    teacher_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    mean_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    academic_unit: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    performance_category: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    conduct_category: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    user: Mapped["User | None"] = relationship(back_populates="teacher", uselist=False)


class User(Base):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    teacher_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("teacher_record.teacher_id"), unique=True, nullable=True
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="teacher")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    must_change_password: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    teacher: Mapped[TeacherRecord | None] = relationship(back_populates="user")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password, method=PASSWORD_HASH_METHOD)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def display_name(self) -> str:
        if self.role == "admin":
            return self.email or "Administrador"
        return self.teacher_id or self.email or "Docente"


class Database:
    def __init__(self) -> None:
        self.engine = None
        self._session_factory = None

    def init_app(self, app) -> None:
        database_uri = app.config["SQLALCHEMY_DATABASE_URI"]
        connect_args = {"check_same_thread": False} if database_uri.startswith("sqlite") else {}
        self.engine = create_engine(database_uri, future=True, connect_args=connect_args)
        self._session_factory = scoped_session(
            sessionmaker(bind=self.engine, autoflush=False, expire_on_commit=False)
        )

        @app.teardown_appcontext
        def shutdown_session(_exception=None):
            self._session_factory.remove()

    @property
    def session(self):
        return self._session_factory

    def create_all(self) -> None:
        Base.metadata.create_all(self.engine)

    def get(self, model, primary_key):
        return self.session.get(model, primary_key)


db = Database()
