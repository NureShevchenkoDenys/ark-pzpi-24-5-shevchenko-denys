"""Моделі даних програмної системи CoolBench (об'єктно-реляційне відображення)."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Role(str, Enum):
    """Ролі користувачів у порядку зростання повноважень."""

    OPERATOR = "operator"
    ENGINEER = "engineer"
    ADMINISTRATOR = "administrator"


class ControlMode(str, Enum):
    """Способи керування вентилятором."""

    FIXED = "fixed"
    HYSTERESIS = "hysteresis"
    PID = "pid"


class ProfileStatus(str, Enum):
    """Стани погодження профілю охолодження."""

    DRAFT = "draft"
    APPROVED = "approved"
    ARCHIVED = "archived"


class RunStatus(str, Enum):
    """Стани випробування."""

    PLANNED = "planned"
    RUNNING = "running"
    COMPLETED = "completed"
    ABORTED = "aborted"


class AlertKind(str, Enum):
    """Види сповіщень, що формує серверна частина."""

    OVERHEAT = "overheat"
    CONDENSATION = "condensation"
    FAN_STALL = "fan_stall"


def utc_now() -> datetime:
    """Повертає поточний момент часу в UTC."""
    return datetime.now(timezone.utc)


class UtcDateTime(TypeDecorator):
    """Зберігає час у UTC, бо SQLite не підтримує часових поясів."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Очікувалася дата з часовим поясом")
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value, dialect):
        return None if value is None else value.replace(tzinfo=timezone.utc)


class Base(DeclarativeBase):
    """Спільний базовий клас усіх моделей."""


class User(Base):
    """Обліковий запис користувача системи."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('operator', 'engineer', 'administrator')", name="ck_users_role"
        ),
        CheckConstraint("locale IN ('uk', 'en')", name="ck_users_locale"),
        CheckConstraint(
            "unit_system IN ('metric', 'imperial')", name="ck_users_unit_system"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    full_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(256))
    role: Mapped[str] = mapped_column(String(16), default=Role.OPERATOR.value)
    locale: Mapped[str] = mapped_column(String(2), default="uk")
    unit_system: Mapped[str] = mapped_column(String(8), default="metric")
    time_zone: Mapped[str] = mapped_column(String(64), default="Europe/Kyiv")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    token_version: Mapped[int] = mapped_column(Integer, default=1)
    consent_at: Mapped[datetime] = mapped_column(UtcDateTime)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)


class Stand(Base):
    """Сенсорний вентиляційний стенд із прив'язаним IoT-пристроєм."""

    __tablename__ = "stands"
    __table_args__ = (
        CheckConstraint("supply_voltage > 0", name="ck_stands_voltage"),
        CheckConstraint(
            "max_temperature BETWEEN 30 AND 90", name="ck_stands_max_temperature"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    location: Mapped[str] = mapped_column(String(150), default="")
    serial_number: Mapped[str] = mapped_column(String(40), unique=True)
    supply_voltage: Mapped[float] = mapped_column(Float, default=12.0)
    max_temperature: Mapped[float] = mapped_column(Float, default=60.0)
    device_key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)

    runs: Mapped[list[TestRun]] = relationship(back_populates="stand")


class CoolingProfile(Base):
    """Профіль (режим) охолодження з параметрами регулятора."""

    __tablename__ = "cooling_profiles"
    __table_args__ = (
        CheckConstraint(
            "mode IN ('fixed', 'hysteresis', 'pid')", name="ck_profiles_mode"
        ),
        CheckConstraint(
            "status IN ('draft', 'approved', 'archived')", name="ck_profiles_status"
        ),
        CheckConstraint(
            "min_duty >= 0 AND max_duty <= 100 AND min_duty <= max_duty",
            name="ck_profiles_duty",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    mode: Mapped[str] = mapped_column(String(12))
    target_temperature: Mapped[float] = mapped_column(Float)
    fixed_duty: Mapped[float] = mapped_column(Float, default=100.0)
    hysteresis: Mapped[float] = mapped_column(Float, default=1.0)
    kp: Mapped[float] = mapped_column(Float, default=0.0)
    ki: Mapped[float] = mapped_column(Float, default=0.0)
    kd: Mapped[float] = mapped_column(Float, default=0.0)
    min_duty: Mapped[float] = mapped_column(Float, default=0.0)
    max_duty: Mapped[float] = mapped_column(Float, default=100.0)
    status: Mapped[str] = mapped_column(String(10), default=ProfileStatus.DRAFT.value)
    author_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    approved_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)

    runs: Mapped[list[TestRun]] = relationship(back_populates="profile")


class TestRun(Base):
    """Випробування одного профілю на одному стенді."""

    __tablename__ = "test_runs"
    __test__ = False
    __table_args__ = (
        CheckConstraint(
            "status IN ('planned', 'running', 'completed', 'aborted')",
            name="ck_runs_status",
        ),
        CheckConstraint("duration_seconds > 0", name="ck_runs_duration"),
        Index("ix_runs_stand_status", "stand_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    stand_id: Mapped[int] = mapped_column(ForeignKey("stands.id", ondelete="RESTRICT"))
    profile_id: Mapped[int] = mapped_column(
        ForeignKey("cooling_profiles.id", ondelete="RESTRICT")
    )
    started_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    status: Mapped[str] = mapped_column(String(10), default=RunStatus.PLANNED.value)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=600)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)
    started_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    finished_at: Mapped[datetime | None] = mapped_column(UtcDateTime)

    stand: Mapped[Stand] = relationship(back_populates="runs")
    profile: Mapped[CoolingProfile] = relationship(back_populates="runs")
    measurements: Mapped[list[Measurement]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="Measurement.sequence",
    )


class Measurement(Base):
    """Одне вимірювання, передане IoT-пристроєм."""

    __tablename__ = "measurements"
    __table_args__ = (
        UniqueConstraint("run_id", "sequence", name="uq_measurements_run_sequence"),
        CheckConstraint("humidity BETWEEN 0 AND 100", name="ck_measurements_humidity"),
        CheckConstraint("duty BETWEEN 0 AND 100", name="ck_measurements_duty"),
        CheckConstraint("current >= 0", name="ck_measurements_current"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("test_runs.id", ondelete="CASCADE"))
    sequence: Mapped[int] = mapped_column(Integer)
    elapsed_seconds: Mapped[float] = mapped_column(Float)
    temperature: Mapped[float] = mapped_column(Float)
    humidity: Mapped[float] = mapped_column(Float)
    current: Mapped[float] = mapped_column(Float)
    fan_rpm: Mapped[int] = mapped_column(Integer)
    duty: Mapped[float] = mapped_column(Float)

    run: Mapped[TestRun] = relationship(back_populates="measurements")


class Alert(Base):
    """Сповіщення про небезпечний стан стенда."""

    __tablename__ = "alerts"
    __table_args__ = (
        UniqueConstraint("run_id", "kind", name="uq_alerts_run_kind"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("test_runs.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(16))
    value: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)
    acknowledged_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    acknowledged_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )


class SystemSetting(Base):
    """Числовий параметр системи, який змінює адміністратор."""

    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value: Mapped[float] = mapped_column(Float)


class AuditRecord(Base):
    """Запис журналу дій користувачів."""

    __tablename__ = "audit_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    action: Mapped[str] = mapped_column(String(40))
    entity: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[str] = mapped_column(String(80), default="")
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)
