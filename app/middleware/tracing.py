"""OpenTelemetry tracing setup."""

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.core import get_settings

settings = get_settings()


def setup_tracing(app) -> None:
    """
    Setup OpenTelemetry tracing for the application.

    Args:
        app: FastAPI application instance
    """
    if not settings.otel_enabled:
        print("OpenTelemetry tracing is disabled")
        return

    # Create resource with service information
    resource = Resource.create({
        "service.name": settings.otel_service_name,
        "service.version": "0.1.0",
        "deployment.environment": settings.app_env,
    })

    # Create tracer provider
    tracer_provider = TracerProvider(resource=resource)

    # Create OTLP exporter
    otlp_exporter = OTLPSpanExporter(
        endpoint=settings.otel_exporter_otlp_endpoint,
        insecure=True,  # Use insecure for local development
    )

    # Add span processor
    span_processor = BatchSpanProcessor(otlp_exporter)
    tracer_provider.add_span_processor(span_processor)

    # Set global tracer provider
    trace.set_tracer_provider(tracer_provider)

    # Instrument FastAPI
    FastAPIInstrumentor.instrument_app(app)

    # Instrument SQLAlchemy
    from app.db.session import engine
    SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine)

    # Instrument Redis
    RedisInstrumentor().instrument()

    print(f"OpenTelemetry tracing initialized for {settings.otel_service_name}")


def get_tracer(name: str = __name__):
    """
    Get a tracer instance.

    Args:
        name: Name of the tracer

    Returns:
        Tracer instance
    """
    return trace.get_tracer(name)


def add_span_attributes(**attributes):
    """
    Add attributes to the current span.

    Args:
        **attributes: Key-value pairs to add to span
    """
    span = trace.get_current_span()
    if span:
        for key, value in attributes.items():
            span.set_attribute(key, value)
