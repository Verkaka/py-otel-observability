"""
Flask demo with pure OpenTelemetry.

Run:
    OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317 \
    flask --app examples.flask_app run --port 8000
"""
from flask import Flask, jsonify

from py_otel_observability import OtelConfig, setup_observability
from py_otel_observability.middleware.flask import instrument_flask


cfg = OtelConfig(
    service_name="flask-demo",
    namespace="backend",
    otlp_endpoint="http://localhost:4317",
)

obs = setup_observability(cfg)

app = Flask(__name__)
instrument_flask(app, cfg)


@app.get("/")
def root():
    return jsonify({"status": "ok", "service": cfg.service_name})


@app.get("/orders/<int:order_id>")
def get_order(order_id: int):
    import time
    time.sleep(0.02)
    return jsonify({"order_id": order_id, "status": "shipped"})


@app.get("/health")
def health():
    return jsonify({"healthy": True})
