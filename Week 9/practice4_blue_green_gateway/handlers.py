"""Version-specific order handlers behind the gateway."""

from copy import deepcopy


def v1_create_order(body):
    return {
        "handler": "v1",
        "accepted": True,
        "order": deepcopy(body),
    }


def v2_create_order(body):
    return {
        "handler": "v2",
        "accepted": True,
        "order": deepcopy(body),
    }
