"""
HTTP metrics middleware for Flask.
"""
from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING

from opentelemetry import metrics

if TYPE_CHECKING:
    from py_otel_observability.config import OtelConfig

logger = logging.getLogger(__name__)


def instrument_flask(app, config: "OtelConfig") -> None:
    """
    Instrument Flask app with HTTP metrics.

    Records:
    - http.server.request.duration
    - http.server.active_requests
    """
    meter = metrics.get_meter("py_otel_observability.http")

    attrs = {
        "service.name": config.service_name,
        "service.namespace": config.namespace,
        "deployment.environment": config.environment,
    }

    duration = meter.create_histogram(
        name="http.server.request.duration",
        description="HTTP server request duration",
        unit="s",
    )

    active = meter.create_gauge(
        name="http.server.active_requests",
        description="Number of active HTTP requests",
        unit="{request}",
    )

    @app.before_request
    def _before_request():
        from flask import g
        g._otel_start = time.perf_counter()
        active.add(1, attributes=attrs)

    @app.after_request
    def _after_request(response):
        from flask import g, request

        elapsed = time.perf_counter() - getattr(g, "_otel_start", time.perf_counter())
        active.add(-1, attributes=attrs)

        route = request.endpoint or request.path
        duration.record(
            elapsed,
            attributes={
                **attrs,
                "http.method": request.method,
                "http.route": route,
                "http.status_code": str(response.status_code),
            },
        )

        return response

    # Optionally enable OTel auto-instrumentation for traces
    try:
        from opentelemetry.instrumentation.flask import FlaskInstrumentor
        FlaskInstrumentor().instrument_app(app)
    except ImportError:
        pass
