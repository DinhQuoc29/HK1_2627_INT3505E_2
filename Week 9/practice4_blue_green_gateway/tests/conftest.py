import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from practice4_blue_green_gateway.app import create_app


@pytest.fixture
def app():
    return create_app({"TESTING": True, "V2_PERCENT": 5})


@pytest.fixture
def client(app):
    return app.test_client()
