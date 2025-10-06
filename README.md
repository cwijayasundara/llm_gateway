# LLM Gateway

A scalable, production-ready LLM Gateway built with FastAPI and LiteLLM SDK. Acts as a unified proxy for multiple LLM providers with rate limiting, authentication, cost tracking, and observability.

## Features

- 🚀 **Multi-Provider Support**: OpenAI, Anthropic, AWS Bedrock, Azure, and 100+ LLMs via LiteLLM
- 🔐 **Authentication**: API key-based authentication with team support
- ⚡ **Rate Limiting**: Token-aware rate limiting (RPM/TPM) using Redis
- 💰 **Cost Tracking**: Real-time cost calculation and budget limits
- 📊 **Observability**: OpenTelemetry tracing, Prometheus metrics, Grafana dashboards
- 🔄 **Retry Logic**: Automatic retries with exponential backoff
- 💾 **Usage Analytics**: PostgreSQL + TimescaleDB for time-series data
- 🐳 **Docker Ready**: Complete Docker Compose setup for local development

## Architecture

```
┌─────────────────────────────────────────┐
│   Consumer Apps (GenAI/Agentic Apps)   │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│           LLM Gateway (FastAPI)         │
│  ├─ Authentication (API Keys)           │
│  ├─ Rate Limiting (Redis)               │
│  ├─ LiteLLM SDK (Multi-Provider)        │
│  ├─ Usage Tracking (PostgreSQL)         │
│  └─ Observability (OpenTelemetry)       │
└─────────────────┬───────────────────────┘
                  │
         ┌────────┴────────┐
         │                 │
         ▼                 ▼
┌─────────────────┐  ┌──────────────────┐
│  LLM Providers  │  │   Observability  │
│  (100+ models)  │  │  (Jaeger, Prom)  │
└─────────────────┘  └──────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- PostgreSQL 16+ (or use Docker)
- Redis 7+ (or use Docker)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repo-url>
   cd llm_gateway
   ```

2. **Set up environment**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Start services with Docker Compose**
   ```bash
   docker-compose up -d
   ```

4. **Initialize database**
   ```bash
   # Run migrations
   docker-compose exec gateway alembic upgrade head
   ```

5. **Access the services**
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - Jaeger UI: http://localhost:16686
   - Prometheus: http://localhost:9090
   - Grafana: http://localhost:3000 (admin/admin)

### Local Development (without Docker)

1. **Install dependencies**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Start PostgreSQL and Redis**
   ```bash
   # Using Docker for databases only
   docker-compose up -d postgres redis
   ```

3. **Run migrations**
   ```bash
   alembic upgrade head
   ```

4. **Start the server**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

## API Usage

### Create API Key (Admin)

```bash
# TODO: Implement admin endpoint
curl -X POST http://localhost:8000/admin/keys \
  -H "Authorization: Bearer <admin-key>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My App Key",
    "rate_limit_rpm": 100,
    "rate_limit_tpm": 200000,
    "budget_limit": 100.0
  }'
```

### Chat Completion

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Authorization: Bearer llmgw_your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [
      {"role": "user", "content": "Hello!"}
    ],
    "temperature": 0.7
  }'
```

### List Models

```bash
curl http://localhost:8000/v1/models \
  -H "Authorization: Bearer llmgw_your-api-key"
```

## Configuration

### Environment Variables

Key environment variables (see `.env.example` for full list):

- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `OPENAI_API_KEY`: OpenAI API key (optional)
- `ANTHROPIC_API_KEY`: Anthropic API key (optional)
- `RATE_LIMIT_ENABLED`: Enable/disable rate limiting
- `OTEL_ENABLED`: Enable/disable OpenTelemetry tracing

### Rate Limiting

Configure default rate limits in `.env`:
- `DEFAULT_RATE_LIMIT_RPM`: Requests per minute (default: 60)
- `DEFAULT_RATE_LIMIT_TPM`: Tokens per minute (default: 100000)

Per-key limits can be set when creating API keys.

### Supported Models

The gateway supports 100+ models via LiteLLM:

**OpenAI:**
- gpt-4, gpt-4-turbo
- gpt-3.5-turbo

**Anthropic:**
- claude-3-opus-20240229
- claude-3-sonnet-20240229
- claude-3-haiku-20240307

**AWS Bedrock, Azure OpenAI, Cohere, and more...**

See [LiteLLM docs](https://docs.litellm.ai/docs/providers) for full provider list.

## Observability

### Tracing (Jaeger)

View distributed traces at http://localhost:16686

- Request latency breakdown
- Provider-specific spans
- Error tracking

### Metrics (Prometheus + Grafana)

1. Access Grafana: http://localhost:3000
2. Default credentials: admin/admin
3. View pre-configured dashboards for:
   - Request rates and latency
   - Token usage by model
   - Cost tracking
   - Error rates

### Logs

Structured JSON logs with correlation IDs for request tracing.

## Database Schema

Key tables:
- `users`: User accounts
- `teams`: Multi-tenant support
- `api_keys`: API key management with rate limits and budgets
- `requests`: Request logs with token usage and costs
- `usage_quotas`: Monthly usage tracking per API key

## Testing

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test
pytest tests/test_chat.py -v
```

## Deployment

### Docker Deployment

1. Build production image:
   ```bash
   docker build -t llm-gateway:latest .
   ```

2. Run with Docker Compose:
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   ```

### Kubernetes Deployment

```bash
# TODO: Add Kubernetes manifests
kubectl apply -f k8s/
```

## Roadmap

- [ ] Streaming support for chat completions
- [ ] Response caching (semantic & exact match)
- [ ] Admin dashboard UI
- [ ] Webhook support for usage alerts
- [ ] Multi-region deployment
- [ ] Advanced routing (cost/latency optimization)
- [ ] Embeddings and image generation endpoints
- [ ] LangGraph workflow integration

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:
- GitHub Issues: <repo-url>/issues
- Documentation: <docs-url>
