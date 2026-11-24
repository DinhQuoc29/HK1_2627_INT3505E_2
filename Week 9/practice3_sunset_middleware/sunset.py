"""Reusable decorator for announcing and enforcing an API sunset."""

from datetime import datetime, timezone
from email.utils import format_datetime
from functools import wraps
import logging

from flask import jsonify, make_response, request


log = logging.getLogger("sunset")


def http_date(value):
    """Format an aware datetime as an RFC-compatible HTTP-date in GMT."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("sunset_date must be timezone-aware")
    return format_datetime(value.astimezone(timezone.utc), usegmt=True)


def _now_utc():
    return datetime.now(timezone.utc)


def deprecate_at(sunset_date, replacement=None):
    """Add deprecation headers before sunset and return 410 afterward.

    The decorated view should return a JSON-compatible value or a
    ``(JSON-compatible value, status_code)`` tuple.
    """
    if sunset_date.tzinfo is None or sunset_date.utcoffset() is None:
        raise ValueError("sunset_date must be timezone-aware")
    sunset_utc = sunset_date.astimezone(timezone.utc)
    sunset_header = http_date(sunset_utc)

    def decorate(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            now = _now_utc()
            is_gone = now >= sunset_utc
            log.warning(
                "deprecated_call phase=%s method=%s path=%s remote_addr=%s",
                "gone" if is_gone else "deprecated",
                request.method,
                request.path,
                request.remote_addr or "-",
            )

            if is_gone:
                response = make_response(
                    jsonify({
                        "error": "gone",
                        "sunset": sunset_header,
                        "use_instead": replacement,
                    }),
                    410,
                )
                response.headers["Sunset"] = sunset_header
                if replacement:
                    response.headers["Link"] = (
                        f'<{replacement}>; rel="successor-version"'
                    )
                return response

            result = fn(*args, **kwargs)
            if isinstance(result, tuple):
                body, status = result
            else:
                body, status = result, 200

            response = make_response(jsonify(body), status)
            response.headers["Sunset"] = sunset_header
            response.headers["Deprecation"] = "true"
            if replacement:
                response.headers["Link"] = (
                    f'<{replacement}>; rel="successor-version"'
                )
            return response

        return wrapper

    return decorate
