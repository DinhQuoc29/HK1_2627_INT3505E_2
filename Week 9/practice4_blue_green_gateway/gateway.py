"""Blue-green traffic selection for order creation."""

import hashlib
import logging

from flask import request

from .handlers import v1_create_order, v2_create_order


V2_PERCENT = 5
V2_COHORTS = frozenset({"beta", "internal"})
V2_FORCE_ACCOUNTS = frozenset({"acct_42", "acct_99"})

log = logging.getLogger("gateway")


def account_bucket(account_id):
    """Return a stable integer bucket from 0 to 99 for an account ID."""
    digest = hashlib.md5(account_id.encode("utf-8")).hexdigest()
    return int(digest, 16) % 100


def route_to_v2(body, percent=None):
    """Apply cohort, account allow-list, then deterministic percentage routing."""
    percent = V2_PERCENT if percent is None else int(percent)
    if not 0 <= percent <= 100:
        raise ValueError("V2_PERCENT must be between 0 and 100")

    cohort = request.headers.get("X-Cohort", "").strip().lower()
    if cohort in V2_COHORTS:
        log.info("route=v2 reason=cohort cohort=%s", cohort)
        return True

    account_id = body.get("account_id", "")
    if account_id in V2_FORCE_ACCOUNTS:
        log.info("route=v2 reason=allow-list")
        return True

    if percent == 0:
        return False
    if percent == 100:
        return True

    bucket = account_bucket(account_id)
    use_v2 = bucket < percent
    log.info(
        "route=v%s reason=percentage bucket=%s percent=%s",
        "2" if use_v2 else "1",
        bucket,
        percent,
    )
    return use_v2


def dispatch(body, percent=None):
    """Return the selected handler name and its response body."""
    if route_to_v2(body, percent=percent):
        return "v2", v2_create_order(body)
    return "v1", v1_create_order(body)
