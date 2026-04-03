"""
py-otel-observability
=====================
Pure OpenTelemetry observability for Python services.

All metrics and traces are exported via OTLP/gRPC to an OTel Collector.

Quickstart (FastAPI)
--------------------
    from contextlib import asynccontextmanager
    from fastapi import FastAPI
    from py_otel_observability import OtelConfig, setup_observability
    from py_otel_observability.middleware.fastapi import instrument_fastapi

    cfg = OtelConfig(
        service_name="my-svc",
        namespace="team-a",
        otlp_endpoint="http://otel-collector:4317",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        obs = setup_observability(cfg)
        yield

    app = FastAPI(lifespan=lifespan)
    instrument_fastapi(app, cfg)

Quickstart (Flask)
------------------
    from flask import Flask
    from py_otel_observability import OtelConfig, setup_observability
    from py_otel_observability.middleware.flask import instrument_flask

    cfg = OtelConfig(
        service_name="my-svc",
        namespace="team-a",
        otlp_endpoint="http://otel-collector:4317",
    )
    obs = setup_observability(cfg)

    app = Flask(__name__)
    instrument_flask(app, cfg)
"""

from py_otel_observability.config import OtelConfig
from py_otel_observability.core import ObservabilityManager, setup_observability
from py_otel_observability.tracing.setup import get_tracer
from py_otel_observability.metrics.setup import get_meter

__all__ = [
    "OtelConfig",
    "ObservabilityManager",
    "setup_observability",
    "get_tracer",
    "get_meter",
]

__version__ = "0.1.0"
