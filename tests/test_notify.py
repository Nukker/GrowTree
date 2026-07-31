"""Tests for the 触达 module: channel config (encrypted, masked), the unified
notify() fan-out, the in-app message center, and test-send with mocked backends.
"""
from sqlalchemy import select

from app.crypto import decrypt, encrypt
from app.models.entities import DeliveryLog, NotifyChannel
from app.models.enums import ChannelType
from app.services import channels, notify_service


# ---------------- crypto ----------------
def test_crypto_roundtrip():
    token = encrypt("授权码abc123")
    assert token != "授权码abc123"  # actually encrypted
    assert decrypt(token) == "授权码abc123"
    assert decrypt("not-a-valid-token") is None


# ---------------- channel config ----------------
def test_list_channels_defaults(auth_client):
    client, _ = auth_client
    data = client.get("/api/notify/channels").json()["data"]
    by_type = {c["channel_type"]: c for c in data}
    assert set(by_type) == {"in_app", "email", "wecom"}
    # in_app is always on & configured; others start off & unconfigured.
    assert by_type["in_app"]["configured"] and by_type["in_app"]["enabled"]
    assert not by_type["email"]["configured"]
    assert not by_type["wecom"]["configured"]


def test_configure_email_masks_secret(auth_client):
    client, _ = auth_client
    resp = client.put(
        "/api/notify/channels",
        json={
            "channel_type": "email",
            "enabled": True,
            "config": {
                "smtp_host": "smtp.qq.com",
                "smtp_port": 465,
                "username": "dad@qq.com",
                "password": "secretcode",
                "to_addr": "dad@qq.com",
            },
        },
    ).json()
    assert resp["code"] == 0
    ch = resp["data"]
    assert ch["configured"] is True
    # summary exposes only non-secret hints; password must never appear.
    assert ch["summary"]["smtp_host"] == "smtp.qq.com"
    assert "password" not in str(ch)


def test_email_password_stored_encrypted(auth_client, engine):
    client, parent = auth_client
    client.put(
        "/api/notify/channels",
        json={
            "channel_type": "email",
            "config": {
                "smtp_host": "smtp.qq.com",
                "username": "dad@qq.com",
                "password": "secretcode",
                "to_addr": "dad@qq.com",
            },
        },
    )
    # Inspect the raw stored row: the ciphertext must not contain the plaintext.
    from sqlalchemy.orm import sessionmaker

    session = sessionmaker(bind=engine)()
    row = session.scalar(
        select(NotifyChannel).where(NotifyChannel.channel_type == ChannelType.email)
    )
    assert row.config_enc is not None
    assert "secretcode" not in row.config_enc
    session.close()


def test_configure_email_missing_field_rejected(auth_client):
    client, _ = auth_client
    resp = client.put(
        "/api/notify/channels",
        json={"channel_type": "email", "config": {"smtp_host": "smtp.qq.com"}},
    )
    assert resp.json()["code"] == 400


def test_partial_update_preserves_password(auth_client, engine):
    """Toggling enabled without re-sending the password keeps the stored one."""
    client, _ = auth_client
    client.put(
        "/api/notify/channels",
        json={
            "channel_type": "wecom",
            "config": {"webhook_url": "https://qyapi.weixin.qq.com/xxx?key=abc"},
        },
    )
    # Re-send with only enabled flag; config merges over stored value.
    client.put("/api/notify/channels", json={"channel_type": "wecom", "enabled": False})

    from sqlalchemy.orm import sessionmaker

    session = sessionmaker(bind=engine)()
    row = session.scalar(
        select(NotifyChannel).where(NotifyChannel.channel_type == ChannelType.wecom)
    )
    cfg = decrypt(row.config_enc)
    assert "qyapi.weixin.qq.com" in cfg
    assert row.enabled is False
    session.close()


# ---------------- in-app message center ----------------
def test_notify_creates_in_app_message(client, db):
    reg = client.post(
        "/api/auth/register", json={"account": "n@t.com", "password": "pw123456"}
    ).json()["data"]
    pid = reg["parent"]["id"]
    client.headers.update({"Authorization": f"Bearer {reg['token']}"})

    # Drive the service directly (future reminders/reports call this).
    result = notify_service.notify(db, pid, "每日提醒", "该给小明打卡啦")
    assert result["in_app"] == "success"

    listing = client.get("/api/notify/messages").json()["data"]
    assert listing["total"] == 1
    assert listing["items"][0]["title"] == "每日提醒"
    assert listing["items"][0]["is_read"] is False

    assert client.get("/api/notify/messages/unread_count").json()["data"]["count"] == 1


def test_mark_read_and_read_all(client, db):
    reg = client.post(
        "/api/auth/register", json={"account": "n2@t.com", "password": "pw123456"}
    ).json()["data"]
    pid = reg["parent"]["id"]
    client.headers.update({"Authorization": f"Bearer {reg['token']}"})
    notify_service.notify(db, pid, "消息1")
    notify_service.notify(db, pid, "消息2")

    listing = client.get("/api/notify/messages").json()["data"]
    first_id = listing["items"][0]["id"]
    client.put(f"/api/notify/messages/{first_id}/read")
    assert client.get("/api/notify/messages/unread_count").json()["data"]["count"] == 1

    client.put("/api/notify/messages/read_all")
    assert client.get("/api/notify/messages/unread_count").json()["data"]["count"] == 0


def test_notification_ownership(client, db):
    a = client.post(
        "/api/auth/register", json={"account": "a2@t.com", "password": "pw123456"}
    ).json()["data"]
    notify_service.notify(db, a["parent"]["id"], "A的消息")
    a_msg_id = client.get(
        "/api/notify/messages",
        headers={"Authorization": f"Bearer {a['token']}"},
    ).json()["data"]["items"][0]["id"]

    b = client.post(
        "/api/auth/register", json={"account": "b2@t.com", "password": "pw123456"}
    ).json()["data"]
    # B cannot mark A's message read.
    resp = client.put(
        f"/api/notify/messages/{a_msg_id}/read",
        headers={"Authorization": f"Bearer {b['token']}"},
    )
    assert resp.json()["code"] == 404


# ---------------- unified send / test send ----------------
def test_test_send_email_success(auth_client, db, monkeypatch):
    client, parent = auth_client
    sent = {}

    def fake_send_email(config, title, content):
        sent["config"] = config
        sent["title"] = title

    monkeypatch.setattr(channels, "send_email", fake_send_email)

    client.put(
        "/api/notify/channels",
        json={
            "channel_type": "email",
            "config": {
                "smtp_host": "smtp.qq.com",
                "username": "dad@qq.com",
                "password": "secretcode",
                "to_addr": "dad@qq.com",
            },
        },
    )
    resp = client.post("/api/notify/test", json={"channel_type": "email"}).json()
    assert resp["code"] == 0
    assert resp["data"]["email"] == "success"
    assert sent["config"]["password"] == "secretcode"  # decrypted before send


def test_test_send_unconfigured_rejected(auth_client):
    client, _ = auth_client
    resp = client.post("/api/notify/test", json={"channel_type": "wecom"})
    assert resp.json()["code"] == 400


def test_wecom_failure_logged_not_raised(auth_client, db, engine, monkeypatch):
    client, parent = auth_client
    pid = parent["id"]

    def boom(config, title, content):
        raise RuntimeError("网络错误")

    monkeypatch.setattr(channels, "send_wecom", boom)
    client.put(
        "/api/notify/channels",
        json={
            "channel_type": "wecom",
            "config": {"webhook_url": "https://qyapi.weixin.qq.com/xxx?key=abc"},
        },
    )
    # notify must not raise even though wecom backend fails.
    result = notify_service.notify(db, pid, "测试", "内容")
    assert result["wecom"] == "failed"
    assert result["in_app"] == "success"  # other channels unaffected

    log = db.scalar(
        select(DeliveryLog).where(DeliveryLog.channel_type == ChannelType.wecom)
    )
    assert log.status.value == "failed"
    assert "网络错误" in log.detail
