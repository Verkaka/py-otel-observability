"""
FastAPI demo with pure OpenTelemetry.

Run:
    OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317 \
    uvicorn examples.fastapi_app:app --port 8000
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from py_otel_observability import OtelConfig, setup_observability
from py_otel_observability.middleware.fastapi import instrument_fastapi


cfg = OtelConfig(
    service_name="fastapi-demo",  # 或通过环境变量 SERVICE_NAME
    namespace="backend",          # 或通过环境变量 NAMESPACE
    otlp_endpoint="http://localhost:4317",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    obs = setup_observability(cfg)
    yield
    # shutdown 是自动的 (atexit)


app = FastAPI(lifespan=lifespan)
instrument_fastapi(app, cfg)


@app.get("/")
async def root():
    return {"status": "ok", "service": cfg.service_name}


@app.get("/pay/{amount}")
async def pay(amount: float):
    import time
    time.sleep(0.01)  # 模拟处理延迟
    return {"status": "paid", "amount": amount}


@app.get("/health")
async def health():
    return {"healthy": True}
