"""Small Flask API with Prometheus HTTP metrics for the RED dashboard."""

import time

from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app, excluded_paths=[r"^/metrics$", r"^/health$"])
metrics.info("week10_api_info", "Week 10 observability API", version="1.0.0")


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/api/hello")
def hello():
    return jsonify(message="Hello from the monitored Flask API")


@app.get("/api/work")
def work():
    """Generate controlled latency and 5xx responses for the lab dashboard."""
    try:
        delay_ms = int(request.args.get("delay_ms", "20"))
    except ValueError:
        return jsonify(error="delay_ms must be an integer"), 400
    if not 0 <= delay_ms <= 500:
        return jsonify(error="delay_ms must be between 0 and 500"), 400
    time.sleep(delay_ms / 1000)
    if request.args.get("fail") == "1":
        return jsonify(error="simulated service failure"), 503
    return jsonify(status="ok", delay_ms=delay_ms)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
