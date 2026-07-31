"""触达模块服务层. Owns channel configuration, the unified notify() entry
point that fans a message out across a parent's enabled channels, and the
in-app message center. Sensitive channel config is encrypted at rest and
never returned to clients in cleartext.
"""
import json

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.crypto import decrypt, encrypt
from app.models.entities import DeliveryLog, Notification, NotifyChannel
from app.models.enums import ChannelType, DeliveryStatus
from app.response import AppError
from app.schemas.notify import ChannelConfigIn
from app.services import channels

# Config keys that must never be echoed back to the client.
_SECRET_KEYS = {"password"}


# ---------------- channel config ----------------
def _load_config(channel: NotifyChannel) -> dict:
    """Decrypt a channel's stored config JSON into a dict (empty if none)."""
    if not channel.config_enc:
        return {}
    raw = decrypt(channel.config_enc)
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


def _summarize(channel_type: ChannelType, config: dict) -> dict:
    """Non-secret hints for the UI (so it can show what's configured)."""
    if channel_type == ChannelType.email:
        return {
            "smtp_host": config.get("smtp_host", ""),
            "to_addr": config.get("to_addr", ""),
        }
    if channel_type == ChannelType.wecom:
        url = config.get("webhook_url", "")
        # Mask the webhook key; keep only a recognizable tail.
        masked = (url[:32] + "…") if len(url) > 32 else url
        return {"webhook_url": masked}
    return {}


def _channel_out(channel: NotifyChannel) -> dict:
    config = _load_config(channel)
    # in_app is always considered configured; others need a non-empty config.
    configured = channel.channel_type == ChannelType.in_app or bool(config)
    return {
        "channel_type": channel.channel_type.value,
        "enabled": channel.enabled,
        "configured": configured,
        "summary": _summarize(channel.channel_type, config),
    }


def list_channels(db: Session, parent_id: int) -> list[dict]:
    """Return all channel states for a parent, ensuring in_app always exists."""
    rows = {
        c.channel_type: c
        for c in db.scalars(
            select(NotifyChannel).where(NotifyChannel.parent_id == parent_id)
        ).all()
    }
    # in_app is implicit and always available even if never persisted.
    result = []
    for ct in ChannelType:
        if ct in rows:
            result.append(_channel_out(rows[ct]))
        elif ct == ChannelType.in_app:
            result.append(
                {"channel_type": ct.value, "enabled": True, "configured": True, "summary": {}}
            )
        else:
            result.append(
                {"channel_type": ct.value, "enabled": False, "configured": False, "summary": {}}
            )
    return result


def _validate_config(channel_type: ChannelType, config: dict | None) -> dict:
    """Ensure required fields are present for the given channel type."""
    config = config or {}
    if channel_type == ChannelType.email:
        required = ["smtp_host", "username", "password", "to_addr"]
        missing = [k for k in required if not config.get(k)]
        if missing:
            raise AppError(f"邮件配置缺少字段: {', '.join(missing)}", status_code=400, code=400)
    elif channel_type == ChannelType.wecom:
        if not config.get("webhook_url"):
            raise AppError("企微配置缺少 webhook_url", status_code=400, code=400)
    return config


def upsert_channel(db: Session, parent_id: int, data: ChannelConfigIn) -> dict:
    """Create or update a channel config. Secrets are encrypted before storage.

    For non-in_app channels, a partial config update merges over the stored one
    so the client can toggle `enabled` without re-sending the password.
    """
    channel = db.scalar(
        select(NotifyChannel).where(
            NotifyChannel.parent_id == parent_id,
            NotifyChannel.channel_type == data.channel_type,
        )
    )

    if data.channel_type == ChannelType.in_app:
        # in_app carries no config; only its enabled flag is meaningful.
        if channel is None:
            channel = NotifyChannel(
                parent_id=parent_id, channel_type=ChannelType.in_app, enabled=data.enabled
            )
            db.add(channel)
        else:
            channel.enabled = data.enabled
        db.commit()
        db.refresh(channel)
        return _channel_out(channel)

    existing = _load_config(channel) if channel else {}
    incoming = data.config or {}
    merged = {**existing, **incoming}
    merged = _validate_config(data.channel_type, merged)
    config_enc = encrypt(json.dumps(merged, ensure_ascii=False))

    if channel is None:
        channel = NotifyChannel(
            parent_id=parent_id,
            channel_type=data.channel_type,
            enabled=data.enabled,
            config_enc=config_enc,
        )
        db.add(channel)
    else:
        channel.enabled = data.enabled
        channel.config_enc = config_enc
    db.commit()
    db.refresh(channel)
    return _channel_out(channel)


# ---------------- unified send ----------------
def _deliver_one(db: Session, parent_id: int, channel: NotifyChannel, title: str, content: str):
    """Attempt delivery on a single external channel, logging the outcome.
    in_app is handled separately (persisted as a Notification)."""
    try:
        config = _load_config(channel)
        if channel.channel_type == ChannelType.email:
            channels.send_email(config, title, content)
        elif channel.channel_type == ChannelType.wecom:
            channels.send_wecom(config, title, content)
        status, detail = DeliveryStatus.success, None
    except Exception as e:  # noqa: BLE001 — any backend error is a failed delivery
        status, detail = DeliveryStatus.failed, str(e)[:500]

    db.add(
        DeliveryLog(
            parent_id=parent_id,
            channel_type=channel.channel_type,
            title=title,
            status=status,
            detail=detail,
        )
    )
    return status


def notify(
    db: Session,
    parent_id: int,
    title: str,
    content: str = "",
    channels_filter: list[ChannelType] | None = None,
) -> dict:
    """Fan a message out to a parent's enabled channels.

    - in_app: always delivered (unless explicitly disabled) by persisting a
      Notification row for the message center.
    - email/wecom: delivered if configured and enabled.
    A failure on one channel never blocks the others. Returns per-channel results.
    This is the single entry point future features (reminders, weekly reports)
    call — they don't touch channel internals.
    """
    rows = {
        c.channel_type: c
        for c in db.scalars(
            select(NotifyChannel).where(NotifyChannel.parent_id == parent_id)
        ).all()
    }
    results: dict[str, str] = {}

    # in_app (implicit-on unless a row explicitly disables it)
    want_in_app = channels_filter is None or ChannelType.in_app in channels_filter
    in_app_row = rows.get(ChannelType.in_app)
    if want_in_app and (in_app_row is None or in_app_row.enabled):
        db.add(Notification(parent_id=parent_id, title=title, content=content or ""))
        results["in_app"] = DeliveryStatus.success.value

    # external channels
    for ct in (ChannelType.email, ChannelType.wecom):
        if channels_filter is not None and ct not in channels_filter:
            continue
        channel = rows.get(ct)
        if channel is None or not channel.enabled or not channel.config_enc:
            continue
        status = _deliver_one(db, parent_id, channel, title, content or "")
        results[ct.value] = status.value

    db.commit()
    return results


def test_send(db: Session, parent_id: int, channel_type: ChannelType) -> dict:
    """Send a canned test message on a single channel to validate its config."""
    title = "GrowTree 触达测试"
    content = "这是一条测试消息,收到说明该渠道配置正确 ✅"
    if channel_type != ChannelType.in_app:
        channel = db.scalar(
            select(NotifyChannel).where(
                NotifyChannel.parent_id == parent_id,
                NotifyChannel.channel_type == channel_type,
            )
        )
        if channel is None or not channel.config_enc:
            raise AppError("该渠道尚未配置", status_code=400, code=400)
    return notify(db, parent_id, title, content, channels_filter=[channel_type])


# ---------------- message center ----------------
def list_notifications(
    db: Session, parent_id: int, page: int = 1, page_size: int = 20
) -> tuple[list[Notification], int]:
    stmt = (
        select(Notification)
        .where(Notification.parent_id == parent_id)
        .order_by(desc(Notification.created_at), desc(Notification.id))
    )
    all_rows = list(db.scalars(stmt).all())
    total = len(all_rows)
    start = (page - 1) * page_size
    return all_rows[start : start + page_size], total


def unread_count(db: Session, parent_id: int) -> int:
    return db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(Notification.parent_id == parent_id, Notification.is_read.is_(False))
    )


def mark_read(db: Session, parent_id: int, notification_id: int) -> None:
    n = db.get(Notification, notification_id)
    if n is None or n.parent_id != parent_id:
        raise AppError("消息不存在", status_code=404, code=404)
    n.is_read = True
    db.commit()


def mark_all_read(db: Session, parent_id: int) -> int:
    rows = db.scalars(
        select(Notification).where(
            Notification.parent_id == parent_id, Notification.is_read.is_(False)
        )
    ).all()
    for n in rows:
        n.is_read = True
    db.commit()
    return len(rows)
