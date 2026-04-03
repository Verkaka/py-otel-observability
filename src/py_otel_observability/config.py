"""
Configuration for OpenTelemetry observability.

Usage:
    from py_otel_observability import OtelConfig, setup_observability

    cfg = OtelConfig(
        service_name="payment-service",
        namespace="finance",
        otlp_endpoint="http://otel-collector:4317",
    )
"""
from __future__ import annotations

import os
import socket
from dataclasses import dataclass, field
from typing import Dict, Optional


def _get_service_name() -> str:
    """Get service name from process file name or env."""
    if os.getenv("SERVICE_NAME"):
        return os.getenv("SERVICE_NAME", "unknown")
    import sys
    import pathlib
    if len(sys.argv) > 0:
        main_file = pathlib.Path(sys.argv[0]).name
        if main_file.endswith('.py'):
            return main_file[:-3]
    return "unknown"


def _get_environment() -> str:
    """Get environment from ENV or STRATEGY_ENV."""
    namespace = os.getenv("NAMESPACE", "")
    if namespace == "strategy":
        return os.getenv("STRATEGY_ENV", "unknown")
    return os.getenv("ENV", "unknown")


@dataclass
class OtelConfig:
    """
    OpenTelemetry configuration.

    All metrics and traces carry these standard attributes:
      - service.name (application)
      - service.namespace (namespace)
      - deployment.environment (environment)
      - service.version (version)
    """

    # Required
    namespace: str

    # Optional (auto-populated)
    service_name: str = field(default_factory=_get_service_name)
    environment: str = field(default_factory=_get_environment)
    version: str = field(default_factory=lambda: os.getenv("APP_VERSION", "unknown"))
    instance: str = field(default_factory=lambda: os.getenv("HOSTNAME", socket.gethostname()))

    # OTLP Collector
    otlp_endpoint: str = field(default_factory=lambda: os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317"))
    otlp_protocol: str = "grpc"  # grpc or http

    # Trace sampling (adaptive)
    trace_sample_rate: float = field(default_factory=lambda: float(os.getenv("OTEL_TRACE_SAMPLE_RATE", "0.1")))
    trace_max_queue_size: int = field(default_factory=lambda: int(os.getenv("OTEL_MAX_QUEUE_SIZE", "2048")))

    # Metrics (15s interval)
    metrics_export_interval: int = field(default_factory=lambda: int(os.getenv("OTEL_METRICS_EXPORT_INTERVAL", "15000")))  # ms

    # Runtime metrics
    runtime_metrics_enabled: bool = True
    runtime_metrics_interval: int = 15  # seconds

    def get_resource_attributes(self) -> Dict[str, str]:
        """Return standard OTel resource attributes."""
        return {
            "service.name": self.service_name,
            "service.namespace": self.namespace,
            "service.version": self.version,
            "deployment.environment": self.environment,
            "host.name": self.instance,
        }

    def validate(self) -> None:
        if not self.service_name:
            raise ValueError("OtelConfig.service_name must not be empty")
        if not self.namespace:
            raise ValueError("OtelConfig.namespace must not be empty")
