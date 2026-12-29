"""OpenTelemetry: cada etapa es un span, y los spans salen en lotes hacia Jaeger."""
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from feed import config


def configurar() -> TracerProvider:
    proveedor = TracerProvider(resource=Resource.create({"service.name": "feed-api"}))
    proveedor.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=config.OTLP, timeout=2)))
    trace.set_tracer_provider(proveedor)
    return proveedor
