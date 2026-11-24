from practice4_blue_green_gateway.gateway import account_bucket
from practice4_blue_green_gateway.app import create_app


def test_beta_cohort_has_highest_routing_priority(client, app):
    app.config["V2_PERCENT"] = 0
    response = client.post(
        "/orders",
        json={"account_id": "ordinary_beta_user"},
        headers={"X-Cohort": "BeTa"},
    )

    assert response.status_code == 201
    assert response.headers["X-Order-Handler"] == "v2"
    assert response.get_json()["handler"] == "v2"


def test_force_allow_list_routes_account_to_v2(client, app):
    app.config["V2_PERCENT"] = 0
    response = client.post("/orders", json={"account_id": "acct_42"})

    assert response.status_code == 201
    assert response.headers["X-Order-Handler"] == "v2"


def test_percentage_bucket_is_stable_and_routes_both_sides(client, app):
    v2_account = next(
        f"ordinary_{i}" for i in range(1000)
        if account_bucket(f"ordinary_{i}") < 5
    )
    v1_account = next(
        f"ordinary_{i}" for i in range(1000)
        if account_bucket(f"ordinary_{i}") >= 5
    )

    for account_id, expected in ((v2_account, "v2"), (v1_account, "v1")):
        first = client.post("/orders", json={"account_id": account_id})
        second = client.post("/orders", json={"account_id": account_id})
        expected_status = 201 if expected == "v2" else 200
        assert first.status_code == second.status_code == expected_status
        assert first.headers["X-Order-Handler"] == expected
        assert second.headers["X-Order-Handler"] == expected


def test_full_rollout_routes_ordinary_accounts_to_v2(client, app):
    app.config["V2_PERCENT"] = 100
    response = client.post("/orders", json={"account_id": "ordinary_100"})

    assert response.status_code == 201
    assert response.headers["X-Order-Handler"] == "v2"


def test_rollout_percentage_can_be_set_at_startup(monkeypatch):
    monkeypatch.setenv("V2_PERCENT", "100")
    app = create_app({"TESTING": True})
    response = app.test_client().post(
        "/orders", json={"account_id": "ordinary_env_config"}
    )

    assert app.config["V2_PERCENT"] == 100
    assert response.status_code == 201
    assert response.headers["X-Order-Handler"] == "v2"


def test_zero_percent_keeps_v1_available_for_rollback(client, app):
    app.config["V2_PERCENT"] = 0
    response = client.post("/orders", json={"account_id": "ordinary_rollback"})

    assert response.status_code == 200
    assert response.headers["X-Order-Handler"] == "v1"
    assert response.get_json()["handler"] == "v1"


def test_request_requires_a_nonempty_account_id(client):
    response = client.post("/orders", json={"items": ["book"]})

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_account_id"
