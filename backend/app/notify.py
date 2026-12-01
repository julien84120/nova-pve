"""Canaux de notification : e-mail (SMTP), Discord, Telegram, ntfy, webhook JSON générique."""

from __future__ import annotations

import ipaddress
import logging
import re
import smtplib
import socket
import ssl
from email.message import EmailMessage
from urllib.parse import urlparse

import requests

log = logging.getLogger("novapve.notify")

CHANNEL_TYPES = {"email", "discord", "telegram", "ntfy", "webhook"}
# Champs sensibles : jamais renvoyés au navigateur
SECRET_FIELDS = {
    "email": {"password"},
    "discord": {"url"},
    "telegram": {"bot_token"},
    "ntfy": {"token"},
    "webhook": {"url", "secret"},
}
SEVERITY_RANK = {"info": 0, "warning": 1, "critical": 2}
ICONS = {"info": "ℹ️", "warning": "⚠️", "critical": "🔴", "resolved": "✅"}
DISCORD_COLORS = {"info": 0x3B82F6, "warning": 0xF59E0B, "critical": 0xEF4444, "resolved": 0x22C55E}
TIMEOUT = 10

_TELEGRAM_TOKEN_RE = re.compile(r"^[0-9]{5,20}:[A-Za-z0-9_-]{20,80}$")
_TELEGRAM_CHAT_RE = re.compile(r"^-?[0-9A-Za-z_@]{1,64}$")
_NTFY_TOPIC_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_SMTP_SECURITY = {"starttls", "ssl", "none"}
_CTRL_RE = re.compile(r"[\r\n\x00]")


class NotifyError(Exception):
    pass


def _is_forbidden_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """Bloque loopback, link-local / métadonnées cloud (169.254.x.x), multicast et adresses réservées.
    Les adresses privées RFC1918 (LAN) restent autorisées pour les webhooks locaux (Home Assistant, n8n, Gotify…)."""
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_multicast or ip.is_reserved


def _check_host_not_forbidden(hostname: str) -> None:
    host = hostname.strip().lower().rstrip(".")
    if not host or _CTRL_RE.search(host) or host == "localhost" or host.endswith(".localhost"):
        raise NotifyError("unsafe_host")
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        ip = None
    if ip is not None:
        if _is_forbidden_ip(ip):
            raise NotifyError("unsafe_host")
        return
    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except OSError:
        return
    for info in infos:
        addr = info[4][0]
        try:
            resolved = ipaddress.ip_address(addr.split("%")[0])
        except ValueError:
            continue
        if _is_forbidden_ip(resolved):
            raise NotifyError("unsafe_host")


def validate_http_url(url: str, *, require_https: bool = False, check_ssrf: bool = True) -> str:
    raw = (url or "").strip()
    if not raw or _CTRL_RE.search(raw):
        raise NotifyError("invalid_url")
    parsed = urlparse(raw)
    allowed_schemes = ("https",) if require_https else ("http", "https")
    if parsed.scheme not in allowed_schemes or not parsed.hostname:
        raise NotifyError("invalid_url")
    if parsed.port is not None and not (1 <= parsed.port <= 65535):
        raise NotifyError("invalid_url")
    if check_ssrf:
        _check_host_not_forbidden(parsed.hostname)
    return raw


def _clean_header(value: str) -> str:
    if _CTRL_RE.search(value):
        raise NotifyError("invalid_header")
    return value.strip()


def validate_channel_config(kind: str, cfg: dict) -> None:
    """Validation syntaxique lors de l'enregistrement (sans résolution DNS bloquante)."""
    if kind == "discord":
        if cfg.get("url"):
            validate_http_url(cfg["url"], require_https=True, check_ssrf=False)
    elif kind == "webhook":
        if cfg.get("url"):
            validate_http_url(cfg["url"], require_https=False, check_ssrf=False)
    elif kind == "ntfy":
        if cfg.get("server"):
            validate_http_url(cfg["server"], require_https=False, check_ssrf=False)
        topic = (cfg.get("topic") or "").strip()
        if topic and (not _NTFY_TOPIC_RE.match(topic) or topic in (".", "..") or ".." in topic):
            raise NotifyError("invalid_ntfy_topic")
    elif kind == "telegram":
        tok = (cfg.get("bot_token") or "").strip()
        if tok and not _TELEGRAM_TOKEN_RE.match(tok):
            raise NotifyError("invalid_telegram_token")
        cid = (cfg.get("chat_id") or "").strip()
        if cid and not _TELEGRAM_CHAT_RE.match(cid):
            raise NotifyError("invalid_telegram_chat_id")
    elif kind == "email":
        if cfg.get("port"):
            try:
                port = int(cfg["port"])
            except ValueError as exc:
                raise NotifyError("invalid_smtp_port") from exc
            if not (1 <= port <= 65535):
                raise NotifyError("invalid_smtp_port")
        sec = cfg.get("security") or "starttls"
        if sec not in _SMTP_SECURITY:
            raise NotifyError("invalid_smtp_security")
        for field in ("host", "sender", "to"):
            if cfg.get(field) and _CTRL_RE.search(cfg[field]):
                raise NotifyError("invalid_header")


def send(channel: dict, message: dict) -> None:
    """message : {severity, title, detail, resolved: bool, url}"""
    kind = channel.get("type")
    cfg = channel.get("config") or {}
    state = "resolved" if message.get("resolved") else message["severity"]
    prefix = ICONS[state]
    title = f"{prefix} {message['title']}"
    body = message.get("detail", "")
    try:
        if kind == "email":
            _email(cfg, title, body, message)
        elif kind == "discord":
            url = validate_http_url(cfg["url"], require_https=True, check_ssrf=True)
            r = requests.post(
                url,
                json={
                    "username": "NovaPVE",
                    "embeds": [
                        {
                            "title": title[:250],
                            "description": body[:4000],
                            "color": DISCORD_COLORS[state],
                            "url": message.get("url") or None,
                        }
                    ],
                },
                timeout=TIMEOUT,
                allow_redirects=False,
            )
            r.raise_for_status()
        elif kind == "telegram":
            bot_token = (cfg["bot_token"] or "").strip()
            chat_id = (cfg["chat_id"] or "").strip()
            if not _TELEGRAM_TOKEN_RE.match(bot_token):
                raise NotifyError("invalid_telegram_token")
            if not _TELEGRAM_CHAT_RE.match(chat_id):
                raise NotifyError("invalid_telegram_chat_id")
            text = f"*{_md(title)}*\n{_md(body)}"
            r = requests.post(
                f"https://api.telegram.org/bot{bot_token}/sendMessage",
                json={
                    "chat_id": chat_id,
                    "text": text,
                    "parse_mode": "MarkdownV2",
                    "disable_web_page_preview": True,
                },
                timeout=TIMEOUT,
                allow_redirects=False,
            )
            if not r.ok:
                raise NotifyError(r.json().get("description", r.text)[:200])
        elif kind == "ntfy":
            server = validate_http_url(cfg.get("server") or "https://ntfy.sh", check_ssrf=True).rstrip("/")
            topic = (cfg["topic"] or "").strip()
            if not _NTFY_TOPIC_RE.match(topic) or topic in (".", "..") or ".." in topic:
                raise NotifyError("invalid_ntfy_topic")
            headers = {
                "Title": _clean_header(title).encode("utf-8"),
                "Priority": {"info": "3", "warning": "4", "critical": "5", "resolved": "2"}[state],
                "Tags": {
                    "info": "information_source",
                    "warning": "warning",
                    "critical": "rotating_light",
                    "resolved": "white_check_mark",
                }[state],
            }
            if cfg.get("token"):
                headers["Authorization"] = f"Bearer {_clean_header(cfg['token'])}"
            if message.get("url"):
                headers["Click"] = _clean_header(message["url"])
            r = requests.post(
                f"{server}/{topic}",
                data=body.encode("utf-8"),
                headers=headers,
                timeout=TIMEOUT,
                allow_redirects=False,
            )
            r.raise_for_status()
        elif kind == "webhook":
            url = validate_http_url(cfg["url"], check_ssrf=True)
            headers = {"Content-Type": "application/json", "User-Agent": "NovaPVE"}
            if cfg.get("secret"):
                headers["Authorization"] = f"Bearer {_clean_header(cfg['secret'])}"
            r = requests.post(
                url,
                json={"source": "novapve", "state": state, **message},
                headers=headers,
                timeout=TIMEOUT,
                allow_redirects=False,
            )
            r.raise_for_status()
        else:
            raise NotifyError(f"unknown channel type {kind}")
    except NotifyError:
        raise
    except KeyError as exc:
        raise NotifyError(f"missing setting: {exc.args[0]}") from exc
    except requests.HTTPError as exc:
        # Jamais l'URL dans le message : pour Discord/Telegram/webhook elle contient le secret
        raise NotifyError(f"HTTP {exc.response.status_code if exc.response is not None else '?'}") from None
    except requests.ConnectionError:
        raise NotifyError("connection failed (host unreachable or refused)") from None
    except requests.Timeout:
        raise NotifyError("timeout") from None
    except requests.RequestException as exc:
        raise NotifyError(type(exc).__name__) from None
    except (smtplib.SMTPException, OSError) as exc:
        raise NotifyError(str(exc)[:200]) from exc


def _email(cfg: dict, title: str, body: str, message: dict) -> None:
    host = _clean_header(cfg["host"])
    _check_host_not_forbidden(host)
    port = int(cfg.get("port") or 587)
    if not (1 <= port <= 65535):
        raise NotifyError("invalid_smtp_port")
    security = cfg.get("security", "starttls")
    if security not in _SMTP_SECURITY:
        raise NotifyError("invalid_smtp_security")
    msg = EmailMessage()
    msg["Subject"] = _clean_header(f"[NovaPVE] {title}")
    msg["From"] = _clean_header(cfg.get("sender") or cfg.get("username") or "novapve@localhost")
    msg["To"] = _clean_header(cfg["to"])
    text = body + (f"\n\n{message['url']}" if message.get("url") else "")
    msg.set_content(text)
    ctx = ssl.create_default_context()
    if security == "ssl":
        server = smtplib.SMTP_SSL(host, port, timeout=TIMEOUT, context=ctx)
    else:
        server = smtplib.SMTP(host, port, timeout=TIMEOUT)
    with server:
        if security == "starttls":
            server.starttls(context=ctx)
        if cfg.get("username"):
            server.login(cfg["username"], cfg.get("password", ""))
        server.send_message(msg)


def _md(text: str) -> str:
    """Échappement MarkdownV2 de Telegram."""
    # Un seul passage : chaque caractère réservé (y compris « \ ») est précédé d'un « \ »
    return re.sub(r"([_*\[\]()~`>#+\-=|{}.!\\])", r"\\\1", text)
