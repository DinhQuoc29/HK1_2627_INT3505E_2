from datetime import datetime, timedelta, timezone
import logging

import pytest

from practice3_sunset_middleware import sunset
from practice3_sunset_middleware.sunset import deprecate_at, http_date


SUNSET = datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
SUCCESSOR_LINK = '</api/v2/users>; rel="successor-version"'


def test_before_sunset_serves_v1_and_adds_lifecycle_headers(
    client, monkeypatch, caplog
):
    monkeypatch.setattr(
        sunset,
        "_now_utc",
        lambda: datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc),
    )
    caplog.set_level(logging.WARNING, logger="sunset")

    response = client.get("/api/v1/users/1")

    assert response.status_code == 200
    assert response.get_json() == {"id": 1, "full_name": "Nguyễn Văn A"}
    assert response.headers["Sunset"] == "Thu, 31 Dec 2026 23:59:59 GMT"
    assert response.headers["Deprecation"] == "true"
    assert response.headers["Link"] == SUCCESSOR_LINK
    assert "deprecated_call phase=deprecated" in caplog.text


def test_after_sunset_returns_410_without_calling_view(
    client, monkeypatch, caplog
):
    monkeypatch.setattr(
        sunset,
        "_now_utc",
        lambda: SUNSET + timedelta(seconds=1),
    )
    caplog.set_level(logging.WARNING, logger="sunset")

    response = client.get("/api/v1/users/1")

    assert response.status_code == 410
    assert response.get_json() == {
        "error": "gone",
        "sunset": "Thu, 31 Dec 2026 23:59:59 GMT",
        "use_instead": "/api/v2/users",
    }
    assert response.headers["Sunset"] == "Thu, 31 Dec 2026 23:59:59 GMT"
    assert response.headers["Link"] == SUCCESSOR_LINK
    assert "Deprecation" not in response.headers
    assert "deprecated_call phase=gone" in caplog.text


def test_exact_sunset_boundary_is_gone(client, monkeypatch):
    monkeypatch.setattr(sunset, "_now_utc", lambda: SUNSET)

    response = client.get("/api/v1/users/1")

    assert response.status_code == 410


def test_decorator_preserves_view_status_before_sunset(monkeypatch):
    monkeypatch.setattr(
        sunset,
        "_now_utc",
        lambda: datetime(2026, 12, 1, tzinfo=timezone.utc),
    )
    from flask import Flask

    test_app = Flask(__name__)

    @test_app.get("/accepted")
    @deprecate_at(SUNSET, replacement="/api/v2/users")
    def accepted():
        return {"state": "accepted"}, 202

    response = test_app.test_client().get("/accepted")

    assert response.status_code == 202
    assert response.get_json() == {"state": "accepted"}
    assert response.headers["Deprecation"] == "true"


def test_sunset_date_must_be_timezone_aware():
    with pytest.raises(ValueError, match="timezone-aware"):
        deprecate_at(datetime(2026, 12, 31, 23, 59, 59))


def test_http_date_converts_to_gmt():
    local_time = datetime(
        2027, 1, 1, 6, 59, 59, tzinfo=timezone(timedelta(hours=7))
    )

    assert http_date(local_time) == "Thu, 31 Dec 2026 23:59:59 GMT"
