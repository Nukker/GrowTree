import re

from pydantic import BaseModel, Field, field_validator

from app.models.enums import ReminderType

_HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class ReminderSettingIn(BaseModel):
    """Partial update of a parent's reminder schedule. All fields optional so
    the client can toggle one thing without resending the rest."""

    daily_enabled: bool | None = None
    daily_time: str | None = None
    weekly_enabled: bool | None = None
    weekly_weekday: int | None = Field(default=None, ge=0, le=6)
    weekly_time: str | None = None

    @field_validator("daily_time", "weekly_time")
    @classmethod
    def _valid_time(cls, v: str | None) -> str | None:
        if v is not None and not _HHMM.match(v):
            raise ValueError("时间格式应为 HH:MM (00:00-23:59)")
        return v


class ReminderSettingOut(BaseModel):
    daily_enabled: bool
    daily_time: str
    weekly_enabled: bool
    weekly_weekday: int
    weekly_time: str

    model_config = {"from_attributes": True}


class ReminderTriggerIn(BaseModel):
    """Manually build & send a reminder right now, ignoring schedule and the
    once-per-day guard (for previewing / testing)."""

    reminder_type: ReminderType
