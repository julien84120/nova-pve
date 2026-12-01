"""Tests de sécurité : SSRF, validation de canaux, injection SSH, en-têtes HTTP, rate-limiting."""

import pytest
from fastapi.testclient import TestClient

from app.auth import AuthError, RateLimiter
from app.config import Settings
from app.main import app
from app.notify import NotifyError, send, validate_channel_config, validate_http_url
from app.services.docker_host import DockerCollector

H = {"X-Nova-Request": "1"}


@pytest.mark.parametrize(
    "bad_url",
    [
        "http://127.0.0.1:8000/api/health",
        "http://localhost/admin",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]:8000/",
        "http://0.0.0.0/",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "https://example.com\r\nX-Injected: 1",
    ],
)
def test_ssrf_and_unsafe_urls_blocked(bad_url):
    with pytest.raises(NotifyError):
        validate_http_url(bad_url, check_ssrf=True)


def test_lan_webhook_allowed_and_redirects_disabled(monkeypatch):
    captured = {}

    class Resp:
        ok = True

        def raise_for_status(self):
            pass

    def fake_post(url, **kw):
        captured["url"] = url
        captured["kw"] = kw
        return Resp()

    monkeypatch.setattr("app.notify.requests.post", fake_post)
    ch = {"type": "webhook", "config": {"url": "http://192.168.1.50:8123/api/webhook/nova"}}
    send(ch, {"severity": "info", "title": "t", "detail": "d"})
    assert captured["url"] == "http://192.168.1.50:8123/api/webhook/nova"
    assert captured["kw"]["allow_redirects"] is False
    assert captured["kw"]["json"]["source"] == "novapve"


def test_discord_requires_https():
    with pytest.raises(NotifyError):
        validate_channel_config("discord", {"url": "http://discord.com/api/webhooks/1/abc"})


def test_telegram_and_ntfy_injection_blocked():
    with pytest.raises(NotifyError):
        validate_channel_config("telegram", {"bot_token": "../../etc/passwd", "chat_id": "123"})
    with pytest.raises(NotifyError):
        validate_channel_config("ntfy", {"topic": "../admin?x=1"})
    with pytest.raises(NotifyError):
        validate_channel_config("email", {"host": "smtp.example.com\r\nBcc: evil@test", "port": "587"})


def test_docker_ssh_option_injection_blocked():
    s = Settings(docker_ssh_host="-oProxyCommand=id")
    with pytest.raises(ValueError, match="invalid_docker_ssh_host"):
        DockerCollector(s)


def test_rate_limiter_bounded_and_oversized_password_rejected():
    limiter = RateLimiter()
    limiter.MAX_ENTRIES = 20
    for i in range(40):
        limiter.failure(f"10.0.0.{i}", f"user{i}")
    assert len(limiter._fails) <= 25

    with TestClient(app) as c:
        r = c.post("/api/auth/login", json={"username": "admin", "password": "x" * 500}, headers=H)
        assert r.status_code == 401


def test_extended_security_headers_and_multilang_alerts():
    with TestClient(app) as c:
        try:
            app.state.auth.create_user("secadmin", "secadmin-password-1")
        except AuthError:
            pass
        assert c.post(
            "/api/auth/login", json={"username": "secadmin", "password": "secadmin-password-1"}, headers=H
        ).is_success
        r = c.get("/api/auth/status")
        assert r.headers["cross-origin-opener-policy"] == "same-origin"
        assert r.headers["cross-origin-resource-policy"] == "same-origin"

        cfg = c.get("/api/alerts/config").json()
        # Reject javascript: public_url
        assert (
            c.put("/api/alerts/config", json={**cfg, "public_url": "javascript:alert(1)"}, headers=H).status_code == 400
        )
        # Accept Spanish and German alert languages
        for lang in ("fr", "en", "es", "de"):
            saved = c.put("/api/alerts/config", json={**cfg, "lang": lang}, headers=H)
            assert saved.status_code == 200 and saved.json()["lang"] == lang
