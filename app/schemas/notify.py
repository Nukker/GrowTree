from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import ChannelType, DeliveryStatus


# ---- channel config ----
class EmailConfig(BaseModel):
    """SMTP settings the user supplies to send mail from their own mailbox."""

    smtp_host: str
    smtp_port: int = 465
    use_ssl: bool = True
    username: str
    password: str  # SMTP auth code / password — stored encrypted
    from_addr: str | None = None  # defaults to username if omitted
    to_addr: str  # where reminders/reports are delivered


class WecomConfig(BaseModel):
    """企业微信群机器人 webhook."""

    webhook_url: str


class ChannelConfigIn(BaseModel):
    """Upsert a channel. `config` shape depends on channel_type; in_app needs none."""

    channel_type: ChannelType
    enabled: bool = True
    config: dict | None = None


class ChannelOut(BaseModel):
    """Channel state returned to the client — secrets are masked, never raw."""

    channel_type: ChannelType
    enabled: bool
    configured: bool
    # Non-secret hints so the UI can show what's set without exposing secrets.
    summary: dict = Field(default_factory=dict)


# ---- in-app messages ----
class NotificationOut(BaseModel):
    id: int
    title: str
    content: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ---- test send ----
class TestSendIn(BaseModel):
    channel_type: ChannelType


class DeliveryLogOut(BaseModel):
    id: int
    channel_type: ChannelType
    title: str
    status: DeliveryStatus
    detail: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
