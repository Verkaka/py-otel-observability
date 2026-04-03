"""
Python runtime metrics using OpenTelemetry.

Metrics:
- process.cpu.usage (percent)
- process.memory.rss (bytes)
- process.memory.virtual (bytes)
- process.threads.count
- process.fds.count
- process.uptime (seconds)
"""
from __future__ import annotations

import logging
import threading
import time
from typing import TYPE_CHECKING, Optional

from opentelemetry import metrics

if TYPE_CHECKING:
    from py_otel_observability.config import OtelConfig

logger = logging.getLogger(__name__)


class RuntimeMetrics:
    """
    Runtime metrics collector using OTel Observable Gauges.

    Metrics are exported via OTLP to the collector.
    """

    def __init__(self, config: "OtelConfig", meter: metrics.Meter) -> None:
        self._config = config
        self._meter = meter
        self._running = False
        self._thread: Optional[threading.Thread] = None

        self._create_metrics()

    def _create_metrics(self) -> None:
        """Create Observable Gauges for runtime metrics."""

        # CPU Usage
        self._meter.create_observable_gauge(
            name="process.cpu.usage",
            description="CPU usage percentage",
            unit="%",
            callbacks=[self._get_cpu_usage],
        )

        # Memory RSS
        self._meter.create_observable_gauge(
            name="process.memory.rss",
            description="Resident set memory size",
            unit="By",
            callbacks=[self._get_memory_rss],
        )

        # Memory Virtual
        self._meter.create_observable_gauge(
            name="process.memory.virtual",
            description="Virtual memory size",
            unit="By",
            callbacks=[self._get_memory_virtual],
        )

        # Thread Count
        self._meter.create_observable_gauge(
            name="process.threads.count",
            description="Number of threads",
            unit="{thread}",
            callbacks=[self._get_thread_count],
        )

        # File Descriptors
        self._meter.create_observable_gauge(
            name="process.fds.count",
            description="Number of open file descriptors",
            unit="{fd}",
            callbacks=[self._get_fds_count],
        )

        # Uptime
        self._start_time = time.time()
        self._meter.create_observable_gauge(
            name="process.uptime",
            description="Process uptime in seconds",
            unit="s",
            callbacks=[self._get_uptime],
        )

    def _get_attributes(self):
        """Get standard attributes for all metrics."""
        return {
            "service.name": self._config.service_name,
            "service.namespace": self._config.namespace,
            "deployment.environment": self._config.environment,
            "service.version": self._config.version,
        }

    def _get_cpu_usage(self, options: metrics.CallbackOptions):
        import psutil
        cpu = psutil.Process().cpu_percent(interval=None)
        return [metrics.NumberDataPoint(
            value=cpu,
            attributes=self._get_attributes(),
        )]

    def _get_memory_rss(self, options: metrics.CallbackOptions):
        import psutil
        mem = psutil.Process().memory_info().rss
        return [metrics.NumberDataPoint(
            value=mem,
            attributes=self._get_attributes(),
        )]

    def _get_memory_virtual(self, options: metrics.CallbackOptions):
        import psutil
        mem = psutil.Process().memory_info().vms
        return [metrics.NumberDataPoint(
            value=mem,
            attributes=self._get_attributes(),
        )]

    def _get_thread_count(self, options: metrics.CallbackOptions):
        import psutil
        threads = psutil.Process().num_threads()
        return [metrics.NumberDataPoint(
            value=threads,
            attributes=self._get_attributes(),
        )]

    def _get_fds_count(self, options: metrics.CallbackOptions):
        import psutil
        try:
            fds = psutil.Process().num_fds()
        except AttributeError:
            fds = -1  # Windows
        return [metrics.NumberDataPoint(
            value=fds,
            attributes=self._get_attributes(),
        )]

    def _get_uptime(self, options: metrics.CallbackOptions):
        uptime = time.time() - self._start_time
        return [metrics.NumberDataPoint(
            value=uptime,
            attributes=self._get_attributes(),
        )]

    def start(self) -> None:
        """Start background collection (for warmup)."""
        if self._running:
            return
        self._running = True
        logger.info("Runtime metrics started (interval=%ds)", self._config.runtime_metrics_interval)

    def stop(self) -> None:
        self._running = False
