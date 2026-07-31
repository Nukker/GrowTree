from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.enums import (
    ChannelType,
    ContentType,
    DeliveryStatus,
    Mastery,
    ProgressStatus,
    ReminderType,
    Scope,
)


class Parent(Base):
    """A parent/user account. The sole interactive user of the app."""

    __tablename__ = "parent"

    id: Mapped[int] = mapped_column(primary_key=True)
    account: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    nickname: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    children: Mapped[list["Child"]] = relationship(
        back_populates="parent", cascade="all, delete-orphan"
    )


class Child(Base):
    """A child managed by a parent. Records and progress hang off a child."""

    __tablename__ = "child"

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("parent.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(64))
    birthday: Mapped[date | None] = mapped_column(Date, nullable=True)
    avatar: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    parent: Mapped["Parent"] = relationship(back_populates="children")
    records: Mapped[list["Record"]] = relationship(
        back_populates="child", cascade="all, delete-orphan"
    )


class Subject(Base):
    """A fixed, platform-seeded top-level subject (语文/数学/英语/科学)."""

    __tablename__ = "subject"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(32), unique=True)
    sort: Mapped[int] = mapped_column(Integer, default=0)

    categories: Mapped[list["Category"]] = relationship(back_populates="subject")


class Category(Base):
    """A learning product/大类 under a subject (RazABC, Lingumi, …).

    Platform presets have scope=public and owner_id=None. User extensions have
    scope=private and owner_id set to the creating parent.
    """

    __tablename__ = "category"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subject.id"), index=True)
    name: Mapped[str] = mapped_column(String(128))
    scope: Mapped[Scope] = mapped_column(Enum(Scope), default=Scope.private)
    owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("parent.id", ondelete="CASCADE"), nullable=True, index=True
    )
    sort: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    subject: Mapped["Subject"] = relationship(back_populates="categories")
    units: Mapped[list["Unit"]] = relationship(
        back_populates="category", cascade="all, delete-orphan"
    )


class Unit(Base):
    """An optional directory node under a category, self-nesting for multi-level
    structures (RazABC → Level 1 → Unit 3)."""

    __tablename__ = "unit"

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("category.id", ondelete="CASCADE"), index=True
    )
    parent_unit_id: Mapped[int | None] = mapped_column(
        ForeignKey("unit.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(128))
    sort: Mapped[int] = mapped_column(Integer, default=0)
    scope: Mapped[Scope] = mapped_column(Enum(Scope), default=Scope.private)
    owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("parent.id", ondelete="CASCADE"), nullable=True, index=True
    )

    category: Mapped["Category"] = relationship(back_populates="units")


class ContentDetail(Base):
    """Rich, curated detail for a public content-library unit (内容库).

    One row per unit (1:1). `body` is a JSON string whose shape depends on
    `content_type` (poem/character/…) — SQLite has no native JSON, so it is
    stored as Text via json.dumps and parsed back in the service layer.
    """

    __tablename__ = "content_detail"

    id: Mapped[int] = mapped_column(primary_key=True)
    unit_id: Mapped[int] = mapped_column(
        ForeignKey("unit.id", ondelete="CASCADE"), unique=True, index=True
    )
    content_type: Mapped[ContentType] = mapped_column(Enum(ContentType))
    body: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ChildPlan(Base):
    """A child's daily study-plan config (每日学习计划). One row per child (1:1).

    `category_ids` is a JSON string of content-library category ids selected for
    the plan (SQLite has no native JSON — stored as Text via json.dumps).
    Absence of a row means the child has no plan yet (home page shows guidance).
    Age is not stored; it only informs UI defaults. "Learned" is derived from
    Record.unit_id, so no extra progress tracking lives here.
    """

    __tablename__ = "child_plan"

    id: Mapped[int] = mapped_column(primary_key=True)
    child_id: Mapped[int] = mapped_column(
        ForeignKey("child.id", ondelete="CASCADE"), unique=True, index=True
    )
    category_ids: Mapped[str] = mapped_column(Text, default="[]")
    daily_count: Mapped[int] = mapped_column(Integer, default=3)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class ChildCategory(Base):
    """Which categories a given child is actively learning (F2 / 4.4)."""

    __tablename__ = "child_category"
    __table_args__ = (UniqueConstraint("child_id", "category_id", name="uq_child_category"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    child_id: Mapped[int] = mapped_column(ForeignKey("child.id", ondelete="CASCADE"), index=True)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("category.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Record(Base):
    """A single learning record — the core table. Belongs to a child, references
    a category (required) and optionally a specific unit."""

    __tablename__ = "record"

    id: Mapped[int] = mapped_column(primary_key=True)
    child_id: Mapped[int] = mapped_column(ForeignKey("child.id", ondelete="CASCADE"), index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("category.id"), index=True)
    unit_id: Mapped[int | None] = mapped_column(ForeignKey("unit.id"), nullable=True, index=True)
    learn_date: Mapped[date] = mapped_column(Date, index=True)
    duration_min: Mapped[int] = mapped_column(Integer, default=0)
    mastery: Mapped[Mastery] = mapped_column(Enum(Mastery), default=Mastery.normal)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    child: Mapped["Child"] = relationship(back_populates="records")


class ChildUnitProgress(Base):
    """A child's completion status for a unit. Drives the completion percentage."""

    __tablename__ = "child_unit_progress"
    __table_args__ = (UniqueConstraint("child_id", "unit_id", name="uq_child_unit"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    child_id: Mapped[int] = mapped_column(ForeignKey("child.id", ondelete="CASCADE"), index=True)
    unit_id: Mapped[int] = mapped_column(ForeignKey("unit.id", ondelete="CASCADE"), index=True)
    status: Mapped[ProgressStatus] = mapped_column(
        Enum(ProgressStatus), default=ProgressStatus.not_started
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class NotifyChannel(Base):
    """A parent's configuration for one delivery channel (触达模块).

    One row per (parent, channel_type). Channel-specific settings (SMTP host/
    user/password, webhook URL, recipient) live in `config_enc` — an encrypted
    JSON blob (see app/crypto.py), never returned to clients in cleartext.
    The in_app channel needs no config and is always available.
    """

    __tablename__ = "notify_channel"
    __table_args__ = (
        UniqueConstraint("parent_id", "channel_type", name="uq_parent_channel"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(
        ForeignKey("parent.id", ondelete="CASCADE"), index=True
    )
    channel_type: Mapped[ChannelType] = mapped_column(Enum(ChannelType))
    enabled: Mapped[bool] = mapped_column(default=True)
    config_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class Notification(Base):
    """An in-app message delivered to a parent's message center (触达模块)."""

    __tablename__ = "notification"

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(
        ForeignKey("parent.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(128))
    content: Mapped[str] = mapped_column(Text, default="")
    is_read: Mapped[bool] = mapped_column(default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), index=True
    )


class DeliveryLog(Base):
    """One delivery attempt of a message on one channel — for troubleshooting."""

    __tablename__ = "delivery_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(
        ForeignKey("parent.id", ondelete="CASCADE"), index=True
    )
    channel_type: Mapped[ChannelType] = mapped_column(Enum(ChannelType))
    title: Mapped[str] = mapped_column(String(128), default="")
    status: Mapped[DeliveryStatus] = mapped_column(Enum(DeliveryStatus))
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ReminderSetting(Base):
    """A parent's schedule preferences for daily reminders and the weekly report.

    One row per parent. Times are stored as "HH:MM" strings in local time; the
    scheduler ticks every minute and matches on the current wall-clock minute.
    """

    __tablename__ = "reminder_setting"

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(
        ForeignKey("parent.id", ondelete="CASCADE"), unique=True, index=True
    )
    daily_enabled: Mapped[bool] = mapped_column(default=False)
    daily_time: Mapped[str] = mapped_column(String(5), default="20:00")
    weekly_enabled: Mapped[bool] = mapped_column(default=False)
    weekly_weekday: Mapped[int] = mapped_column(Integer, default=0)  # 0=周一 … 6=周日
    weekly_time: Mapped[str] = mapped_column(String(5), default="09:00")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class ReminderRun(Base):
    """Idempotency ledger: records that a reminder of a given type already fired
    for a parent on a given date, so a scheduler restart or a duplicate tick
    within the same minute never double-sends."""

    __tablename__ = "reminder_run"
    __table_args__ = (
        UniqueConstraint(
            "parent_id", "reminder_type", "run_date", name="uq_reminder_run"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(
        ForeignKey("parent.id", ondelete="CASCADE"), index=True
    )
    reminder_type: Mapped[ReminderType] = mapped_column(Enum(ReminderType))
    run_date: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
