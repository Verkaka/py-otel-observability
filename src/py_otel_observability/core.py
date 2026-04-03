"""
Core initialization: one-stop setup for OpenTelemetry observability.

Usage:
    from py_otel_observability import OtelConfig, setup_observability

    cfg = OtelConfig(
        service_name="my-service",
        namespace="team-a",
        otlp_endpoint="http://otel-collector:4317",
    )
    obs = setup_observability(cfg)
    # ... at shutdown:
    obs.shutdown()
"""
from __future__ import annotations

import atexit
import logging
from typing import TYPE_CHECKING

from py_otel_observability.metrics.runtime import RuntimeMetrics
from py_otel_observability.tracing.setup import setup_tracing
from py_otel_observability.metrics.setup import setup_metrics

if TYPE_CHECKING:
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.trace import TracerProvider
    from py_otel_observability.config import OtelConfig

logger = logging.getLogger(__name__)


class ObservabilityManager:
    """Manages lifecycle of OpenTelemetry metrics and tracing."""

    def __init__(self, config: "OtelConfig") -> None:
        self.config = config
        self.config.validate()

        # Initialize metrics
        self._meter_provider: MeterProvider = setup_metrics(config)

        # Initialize tracing
        self._tracer_provider: TracerProvider = setup_tracing(config)

        # Initialize runtime metrics (CPU, memory, etc.)
        self._runtime_metrics: RuntimeMetrics | None = None
        if config.runtime_metrics_enabled:
            meter = self._meter_provider.get_meter("py_otel_observability.runtime")
            self._runtime_metrics = RuntimeMetrics(config, meter)
            self._runtime_metrics.start()

        atexit.register(self.shutdown)

    def shutdown(self) -> None:
        """Shutdown providers and flush pending data."""
        logger.info("Shutting down observability...")

        if self._runtime_metrics:
            self._runtime_metrics.stop()

        # Force flush metrics
        self._meter_provider.force_flush(timeout_millis=5000)

        # Shutdown tracer (flushes pending spans)
        self._tracer_provider.shutdown()

        logger.info("Observability shutdown complete")


def setup_observability(config: "OtelConfig") -> ObservabilityManager:
    """
    Initialize all OpenTelemetry components.

    Args:
        config: Service identity and OTLP configuration

    Returns:
        ObservabilityManager instance (auto-registers atexit handler)

    Example:
        cfg = OtelConfig(service_name="api", namespace="backend")
        obs = setup_observability(cfg)
        # ... application code ...
        # No need to call shutdown() - it's automatic
    """
    return ObservabilityManager(config)
