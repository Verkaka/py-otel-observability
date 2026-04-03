"""
HTTP metrics middleware for FastAPI/Starlette.

Records:
- http.server.request.duration (Histogram)
- http.server.active_requests (Gauge)
"""
from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING, Callable

from opentelemetry import metrics
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Match

if TYPE_CHECKING:
    from py_otel_observability.config import OtelConfig

logger = logging.getLogger(__name__)


class HTTPMetricsMiddleware(BaseHTTPMiddleware):
    """
    FastAPI/Starlette middleware for HTTP metrics.

    Uses OTel metrics API - data is exported via OTLP.
    """

    def __init__(self, app, config: "OtelConfig") -> None:
        super().__init__(app)
        self._config = config
        self._meter = metrics.get_meter("py_otel_observability.http")
        self._init_metrics()

    def _init_metrics(self) -> None:
        attrs = {
            "service.name": self._config.service_name,
            "service.namespace": self._config.namespace,
            "deployment.environment": self._config.environment,
        }

        # Request duration histogram
        self._duration = self._meter.create_histogram(
            name="http.server.request.duration",
            description="HTTP server request duration",
            unit="s",
        )

        # Active requests gauge
        self._active_requests = self._meter.create_gauge(
            name="http.server.active_requests",
            description="Number of active HTTP requests",
            unit="{request}",
        )

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await super().__call__(scope, receive, send)

        # Track active requests
        self._active_requests.add(1)
        try:
            return await super().__call__(scope, receive, send)
        finally:
            self._active_requests.add(-1)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start = time.perf_counter()
        route = _resolve_route(request)
        method = request.method
        status_code = 500

        try:
            response: Response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration = time.perf_counter() - start

            # Record metrics
            attrs = {
                "service.name": self._config.service_name,
                "service.namespace": self._config.namespace,
                "deployment.environment": self._config.environment,
                "http.method": method,
                "http.route": route,
                "http.status_code": str(status_code),
            }
            self._duration.record(duration, attributes=attrs)


def _resolve_route(request: Request) -> str:
    """Get route pattern (e.g., /users/{id}) instead of full path."""
    if request.app and hasattr(request.app, "routes"):
        for route in request.app.routes:
            match, _ = route.matches(request.scope)
            if match == Match.FULL:
                return getattr(route, "path", request.url.path)
    return request.url.path


def instrument_fastapi(app, config: "OtelConfig") -> None:
    """
    Instrument FastAPI app with HTTP metrics middleware.

    Note: OTel official FastAPI instrumentation can also be used:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        FastAPIInstrumentor.instrument_app(app)
    """
    app.add_middleware(HTTPMetricsMiddleware, config=config)

    # Optionally enable OTel auto-instrumentation for traces
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        FastAPIInstrumentor.instrument_app(app)
    except ImportError:
        pass
