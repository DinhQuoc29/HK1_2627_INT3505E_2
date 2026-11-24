"""POST /orders endpoint with blue-green handler routing."""

import os

from flask import Flask, current_app, jsonify, request

from .gateway import V2_PERCENT, dispatch


def create_app(test_config=None):
    app = Flask(__name__)
    try:
        configured_percent = int(os.environ.get("V2_PERCENT", V2_PERCENT))
    except ValueError as exc:
        raise ValueError("V2_PERCENT must be an integer from 0 to 100") from exc

    app.config.from_mapping(TESTING=False, V2_PERCENT=configured_percent)
    if test_config:
        app.config.update(test_config)
    if not isinstance(app.config["V2_PERCENT"], int) or not 0 <= app.config["V2_PERCENT"] <= 100:
        raise ValueError("V2_PERCENT must be an integer from 0 to 100")

    @app.post("/orders")
    def create_order():
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return jsonify(error="invalid_json", message="Body must be a JSON object"), 400

        account_id = body.get("account_id")
        if not isinstance(account_id, str) or not account_id.strip():
            return jsonify(
                error="invalid_account_id",
                message="account_id must be a non-empty string",
            ), 400
        body["account_id"] = account_id.strip()

        handler, result = dispatch(body, percent=current_app.config["V2_PERCENT"])
        response = jsonify(result)
        response.headers["X-Order-Handler"] = handler
        response.status_code = 201 if handler == "v2" else 200
        return response

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
