"""Concrete delivery backends for the 触达 module. Each function takes the
decrypted channel config plus a message and performs one real delivery,
raising on failure. Kept dependency-light and side-effect-only so the notify
service can treat them uniformly and tests can monkeypatch them.
"""
import smtplib
from email.message import EmailMessage
from email.utils import formataddr

import httpx

_TIMEOUT = 10.0


def send_email(config: dict, title: str, content: str) -> None:
    """Send a plain-text email via the user's own SMTP server.

    config keys: smtp_host, smtp_port, use_ssl, username, password,
    from_addr (optional), to_addr. Raises on any SMTP error.
    """
    from_addr = config.get("from_addr") or config["username"]
    msg = EmailMessage()
    msg["Subject"] = title
    msg["From"] = formataddr(("GrowTree", from_addr))
    msg["To"] = config["to_addr"]
    msg.set_content(content or title)

    host = config["smtp_host"]
    port = int(config.get("smtp_port", 465))
    if config.get("use_ssl", True):
        with smtplib.SMTP_SSL(host, port, timeout=_TIMEOUT) as smtp:
            smtp.login(config["username"], config["password"])
            smtp.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=_TIMEOUT) as smtp:
            smtp.starttls()
            smtp.login(config["username"], config["password"])
            smtp.send_message(msg)


def send_wecom(config: dict, title: str, content: str) -> None:
    """Post a markdown message to a 企业微信 group-robot webhook.

    config keys: webhook_url. Raises on HTTP error or a non-zero errcode
    in the WeCom response body.
    """
    text = f"**{title}**\n{content}" if content else f"**{title}**"
    payload = {"msgtype": "markdown", "markdown": {"content": text}}
    resp = httpx.post(config["webhook_url"], json=payload, timeout=_TIMEOUT)
    resp.raise_for_status()
    body = resp.json()
    if body.get("errcode", 0) != 0:
        raise RuntimeError(f"企微返回错误: {body.get('errmsg', body)}")
