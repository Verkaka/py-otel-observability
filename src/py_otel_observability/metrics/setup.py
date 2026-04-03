"""
OpenTelemetry metrics setup with OTLP exporter.
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from opentelemetry import metrics
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader

if TYPE_CHECKING:
    from py_otel_observability.config import OtelConfig

logger = logging.getLogger(__name__)


def setup_metrics(config: "OtelConfig") -> metrics.MeterProvider:
    """
    Initialize OpenTelemetry metrics.

    Features:
    - OTLP/gRPC exporter
    - Periodic exporting (default 15s)
    """
    resource = Resource.create(config.get_resource_attributes())

    # OTLP gRPC exporter for metrics
    from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter

    exporter = OTLPMetricExporter(
        endpoint=config.otlp_endpoint,
        insecure=True,
    )

    # Periodic exporting reader
    reader = PeriodicExportingMetricReader(
        exporter,
        export_interval_millis=config.metrics_export_interval,
    )

    provider = MeterProvider(resource=resource, metric_readers=[reader])
    metrics.set_meter_provider(provider)

    logger.info("Metrics initialized (endpoint=%s, interval=%dms)",
                config.otlp_endpoint, config.metrics_export_interval)

    return provider


def get_meter(name: str = None) -> metrics.Meter:
    """Get a meter instance."""
    return metrics.get_meter(name or "py_otel_observability")
