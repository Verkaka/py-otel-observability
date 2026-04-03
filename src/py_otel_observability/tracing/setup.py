"""
OpenTelemetry tracing setup with adaptive sampling.
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

if TYPE_CHECKING:
    from py_otel_observability.config import OtelConfig

logger = logging.getLogger(__name__)


def setup_tracing(config: "OtelConfig") -> trace.TracerProvider:
    """
    Initialize OpenTelemetry tracing.

    Features:
    - OTLP/gRPC exporter
    - Parent-based sampling with ratio
    - Logging integration (trace_id injection)
    """
    resource = Resource.create(config.get_resource_attributes())

    # Parent-based sampler with configurable ratio
    from opentelemetry.sdk.trace.sampling import ParentBased, TraceIdRatioBased
    sampler = ParentBased(root=TraceIdRatioBased(config.trace_sample_rate))

    provider = TracerProvider(resource=resource, sampler=sampler)

    # OTLP gRPC exporter
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

    exporter = OTLPSpanExporter(
        endpoint=config.otlp_endpoint,
        insecure=True,  # Set to False for TLS
    )

    span_processor = BatchSpanProcessor(
        exporter,
        max_queue_size=config.trace_max_queue_size,
    )
    provider.add_span_processor(span_processor)

    trace.set_tracer_provider(provider)

    # Inject trace_id into log records
    _setup_logging_integration()

    logger.info("Tracing initialized (endpoint=%s, sample_rate=%.2f)",
                config.otlp_endpoint, config.trace_sample_rate)

    return provider


def _setup_logging_integration() -> None:
    """Inject trace_id and span_id into Python log records."""
    try:
        from opentelemetry.instrumentation.logging import LoggingInstrumentor
        LoggingInstrumentor().instrument(set_logging_format=True)
    except ImportError:
        logger.warning("opentelemetry-instrumentation-logging not installed")


def get_tracer(name: str = None) -> trace.Tracer:
    """Get a tracer instance."""
    return trace.get_tracer(name or "py_otel_observability")
