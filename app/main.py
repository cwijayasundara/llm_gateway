"""Main FastAPI application."""

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import make_asgi_app

from app.api.v1 import admin, chat, embeddings, models
from app.core import get_settings
from app.models.responses import HealthResponse

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    print(f"Starting {settings.app_name} v{app.version}")
    print(f"Environment: {settings.app_env}")

    # Initialize database
    from app.db import init_db
    await init_db()
    print("Database initialized")

    # Initialize Redis
    from app.middleware.rate_limit import init_redis
    from app.services.cache_service import CacheService
    import app.services.cache_service as cache_module

    redis_client = await init_redis()
    print("Redis initialized")

    # Initialize cache service
    cache_module.cache_service = CacheService(redis_client)
    print("Cache service initialized")

    # Initialize OpenTelemetry
    from app.middleware.tracing import setup_tracing
    setup_tracing(app)

    yield

    # Shutdown
    print("Shutting down gracefully...")

    # Close database connections
    from app.db import close_db
    await close_db()
    print("Database connections closed")

    # Close Redis
    from app.middleware.rate_limit import close_redis
    await close_redis()
    print("Redis connections closed")


app = FastAPI(
    title=settings.app_name,
    description="""
## LLM Gateway API

A scalable, OpenAI-compatible API gateway for multiple LLM providers.

### Features

- **OpenAI Compatible**: Drop-in replacement for OpenAI API
- **Multi-Provider**: Support for GPT-4, Claude, Gemini, and more
- **Rate Limiting**: Configurable RPM/TPM limits per API key
- **Usage Tracking**: Monitor tokens, costs, and performance
- **Enterprise Ready**: Multi-tenancy, API key management, observability

### Authentication

All endpoints (except `/health`) require an API key:

```
Authorization: Bearer llmgw_your_api_key_here
```

### Base URL

```
http://localhost:8000
```

### Quick Start

1. Get an API key from your administrator
2. Make requests using OpenAI-compatible format
3. Monitor usage via the admin endpoints
    """,
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    contact={
        "name": "LLM Gateway Support",
        "email": "support@example.com",
    },
    license_info={
        "name": "MIT",
    },
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.debug else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Add X-Process-Time header to all responses."""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


# Exception handlers
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Handle ValueError exceptions."""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": {
                "message": str(exc),
                "type": "invalid_request_error",
                "code": "invalid_value",
            }
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "message": "An internal server error occurred",
                "type": "internal_server_error",
                "code": "internal_error",
            }
        },
    )


# Include routers
app.include_router(chat.router, prefix=settings.api_v1_prefix, tags=["chat"])
app.include_router(embeddings.router, prefix=settings.api_v1_prefix, tags=["embeddings"])
app.include_router(models.router, prefix=settings.api_v1_prefix, tags=["models"])
app.include_router(admin.router, prefix=f"{settings.api_v1_prefix}/admin", tags=["admin"])

# Prometheus metrics endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)


@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check():
    """Health check endpoint."""
    from datetime import datetime

    return HealthResponse(
        status="healthy",
        version="0.1.0",
        timestamp=datetime.utcnow().isoformat(),
        services={
            "api": "healthy",
            # TODO: Add database health check
            # TODO: Add Redis health check
        },
    )


@app.get("/", tags=["root"])
async def root():
    """Root endpoint."""
    return {
        "name": settings.app_name,
        "version": "0.1.0",
        "docs": "/docs" if settings.debug else None,
        "health": "/health",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
