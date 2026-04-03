# py-otel-observability

纯 OpenTelemetry Python 可观测性库，通过 OTLP/gRPC 统一导出到 OTel Collector。

## 架构

```
┌──────────────────────────────────────────────────────────────┐
│                    Python Service                            │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  py-otel-observability                                │   │
│  │  - Runtime Metrics (CPU, Memory, Threads, FDs)       │   │
│  │  - HTTP Metrics (duration, active requests)          │   │
│  │  - Tracing (auto-instrumentation)                    │   │
│  └──────────────────────────────────────────────────────┘   │
│                           │                                  │
│                           │ OTLP/gRPC :4317                  │
└───────────────────────────┼──────────────────────────────────┘
                            │
                            ▼
                 ┌─────────────────────────┐
                 │   OTel Collector        │
                 │   - OTLP Receiver       │
                 │   - Prometheus Exporter │
                 └─────────────────────────┘
                            │
                            │ /metrics :8888
                            ▼
                 ┌─────────────────────────┐
                 │    Prometheus           │
                 └─────────────────────────┘
```

## 安装

```bash
pip install "py-otel-observability[fastapi]"  # FastAPI
pip install "py-otel-observability[flask]"    # Flask
pip install "py-otel-observability[all]"      # 全部
```

## 快速开始

### FastAPI

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from py_otel_observability import OtelConfig, setup_observability
from py_otel_observability.middleware.fastapi import instrument_fastapi

cfg = OtelConfig(
    service_name="payment-service",
    namespace="finance",
    otlp_endpoint="http://otel-collector:4317",
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    obs = setup_observability(cfg)
    yield

app = FastAPI(lifespan=lifespan)
instrument_fastapi(app, cfg)
```

### Flask

```python
from flask import Flask
from py_otel_observability import OtelConfig, setup_observability
from py_otel_observability.middleware.flask import instrument_flask

cfg = OtelConfig(
    service_name="order-service",
    namespace="commerce",
    otlp_endpoint="http://otel-collector:4317",
)
obs = setup_observability(cfg)

app = Flask(__name__)
instrument_flask(app, cfg)
```

## 配置参考

| 参数 | 类型 | 环境变量 | 默认值 | 说明 |
|---|---|---|---|---|
| `namespace` | str | `NAMESPACE` | - | 团队/业务域 (必填) |
| `service_name` | str | `SERVICE_NAME` | 进程名 | 服务名 |
| `environment` | str | `ENV` / `STRATEGY_ENV` | unknown | 环境 |
| `version` | str | `APP_VERSION` | unknown | 版本 |
| `otlp_endpoint` | str | `OTEL_EXPORTER_OTLP_ENDPOINT` | localhost:4317 | OTel Collector 地址 |
| `trace_sample_rate` | float | `OTEL_TRACE_SAMPLE_RATE` | 0.1 | Trace 采样率 |
| `metrics_export_interval` | int | `OTEL_METRICS_EXPORT_INTERVAL` | 15000 | 指标导出间隔 (ms) |

## 指标说明

### Runtime 指标 (15s 采集)

| 指标名 | 类型 | 单位 | 说明 |
|---|---|---|---|
| `process.cpu.usage` | Gauge | % | CPU 使用率 |
| `process.memory.rss` | Gauge | Bytes | 常驻内存 |
| `process.memory.virtual` | Gauge | Bytes | 虚拟内存 |
| `process.threads.count` | Gauge | {thread} | 线程数 |
| `process.fds.count` | Gauge | {fd} | 文件描述符 |
| `process.uptime` | Gauge | s | 运行时长 |

### HTTP 指标

| 指标名 | 类型 | 单位 | 说明 |
|---|---|---|---|
| `http.server.request.duration` | Histogram | s | 请求耗时 |
| `http.server.active_requests` | Gauge | {request} | 并发请求数 |

所有指标携带标准 Label：
- `service.name`
- `service.namespace`
- `deployment.environment`
- `service.version`

## OTel Collector 配置

```yaml
# otel-collector-config.yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: :4317

processors:
  batch:
    timeout: 5s
    send_batch_size: 512

exporters:
  prometheus:
    endpoint: :8888
    namespace: py_otel

  otlp:
    endpoint: jaeger:4317
    tls:
      insecure: true

service:
  pipelines:
    metrics:
      receivers: [otlp]
      processors: [batch]
      exporters: [prometheus]
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlp]
```

运行 Collector：

```bash
docker run --rm -it \
  -v $(pwd)/otel-collector-config.yaml:/etc/otel/config.yaml \
  -p 4317:4317 -p 8888:8888 \
  otel/opentelemetry-collector:latest \
  --config /etc/otel/config.yaml
```

## Prometheus 配置

```yaml
scrape_configs:
  - job_name: 'otel-collector'
    static_configs:
      - targets: ['otel-collector:8888']
```

## 与 py-observability 对比

| 特性 | py-observability | py-otel-observability |
|---|---|---|
| 指标格式 | Prometheus 原生 | OTel Metrics |
| 导出方式 | Pull (HTTP) / Push (Pushgateway) | Push (OTLP) |
| 部署模式 | VM / K8s | K8s (推荐) |
| 依赖 | prometheus-client + OTel | 纯 OTel |
| 适用场景 | 虚拟机部署 | 容器化 + OTel Collector |

