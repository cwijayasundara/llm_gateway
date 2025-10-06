# LLM Gateway - Quick Start Guide

## 🚀 5-Minute Setup

### Option 1: Automated Setup (Recommended)

```bash
# Run the setup script
./scripts/setup.sh
```

This will:
- Create `.env` file
- Set up Python virtual environment
- Install dependencies
- Start Docker services (PostgreSQL, Redis, Jaeger, etc.)
- Run database migrations
- Create an admin API key

### Option 2: Manual Setup

1. **Copy environment file**
   ```bash
   cp .env.example .env
   ```

2. **Update `.env` with your LLM API keys**
   ```bash
   # Required for OpenAI models
   OPENAI_API_KEY=sk-...

   # Required for Anthropic models
   ANTHROPIC_API_KEY=sk-ant-...

   # Required for AWS Bedrock models
   AWS_ACCESS_KEY_ID=...
   AWS_SECRET_ACCESS_KEY=...
   ```

3. **Install dependencies**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

4. **Start Docker services**
   ```bash
   docker-compose up -d
   ```

5. **Run database migrations**
   ```bash
   alembic upgrade head
   ```

6. **Create admin API key**
   ```bash
   python scripts/create_admin_key.py
   ```
   **⚠️ Save the generated API key - you'll need it!**

7. **Start the gateway**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

---

## 📝 First API Call

### 1. Test Health Check
```bash
curl http://localhost:8000/health
```

### 2. Create a Regular API Key (using admin key)
```bash
curl -X POST http://localhost:8000/v1/admin/keys \
  -H "Authorization: Bearer llmgw_your-admin-key" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My App Key",
    "rate_limit_rpm": 100,
    "rate_limit_tpm": 200000,
    "budget_limit": 50.0
  }'
```

### 3. Chat Completion (OpenAI)
```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Authorization: Bearer llmgw_your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [
      {"role": "user", "content": "Hello! Tell me a joke."}
    ],
    "temperature": 0.7
  }'
```

### 4. Chat Completion (Anthropic)
```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Authorization: Bearer llmgw_your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "claude-3-sonnet-20240229",
    "messages": [
      {"role": "user", "content": "Explain quantum computing in simple terms"}
    ],
    "max_tokens": 500
  }'
```

### 5. Streaming Response
```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Authorization: Bearer llmgw_your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [
      {"role": "user", "content": "Write a short story"}
    ],
    "stream": true
  }'
```

### 6. Embeddings
```bash
curl -X POST http://localhost:8000/v1/embeddings \
  -H "Authorization: Bearer llmgw_your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "text-embedding-3-small",
    "input": "The quick brown fox jumps over the lazy dog"
  }'
```

### 7. List Models
```bash
curl http://localhost:8000/v1/models \
  -H "Authorization: Bearer llmgw_your-api-key"
```

### 8. Get Usage Statistics
```bash
curl http://localhost:8000/v1/admin/usage \
  -H "Authorization: Bearer llmgw_your-api-key"
```

---

## 🐍 Python Client Example

```python
import openai

# Configure OpenAI client to use your gateway
client = openai.OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="llmgw_your-api-key"
)

# Use any model through the gateway
response = client.chat.completions.create(
    model="gpt-4",  # or "claude-3-sonnet-20240229", etc.
    messages=[
        {"role": "user", "content": "Hello!"}
    ]
)

print(response.choices[0].message.content)

# Streaming
stream = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Tell me a story"}],
    stream=True
)

for chunk in stream:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="")
```

---

## 📊 Monitoring & Observability

### Access Dashboards

1. **API Documentation**: http://localhost:8000/docs
2. **Jaeger (Tracing)**: http://localhost:16686
3. **Prometheus (Metrics)**: http://localhost:9090
4. **Grafana (Dashboards)**: http://localhost:3000
   - Username: `admin`
   - Password: `admin`

### View Traces in Jaeger
1. Open http://localhost:16686
2. Select service: `llm-gateway`
3. Click "Find Traces"
4. View detailed request traces with:
   - Latency breakdown
   - LLM provider calls
   - Database queries
   - Cache hits/misses

### Prometheus Metrics
Available at http://localhost:8000/metrics

Key metrics:
- `http_requests_total` - Total HTTP requests
- `http_request_duration_seconds` - Request latency
- Custom metrics from gateway

---

## 🔑 Admin Operations

### List All API Keys
```bash
curl http://localhost:8000/v1/admin/keys \
  -H "Authorization: Bearer llmgw_your-admin-key"
```

### Revoke an API Key
```bash
curl -X DELETE http://localhost:8000/v1/admin/keys/{key_id} \
  -H "Authorization: Bearer llmgw_your-admin-key"
```

### Create User
```bash
curl -X POST http://localhost:8000/v1/admin/users \
  -H "Authorization: Bearer llmgw_your-admin-key" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "name": "John Doe"
  }'
```

---

## 🧪 Testing Rate Limits

Rate limits are enforced at two levels:
- **RPM** (Requests Per Minute)
- **TPM** (Tokens Per Minute)

```bash
# This will fail after hitting rate limit
for i in {1..150}; do
  curl -X POST http://localhost:8000/v1/chat/completions \
    -H "Authorization: Bearer llmgw_your-api-key" \
    -H "Content-Type: application/json" \
    -d '{"model":"gpt-3.5-turbo","messages":[{"role":"user","content":"Hi"}]}'
done
```

Expected response when rate limited:
```json
{
  "error": {
    "message": "Rate limit exceeded: 100 requests per minute",
    "type": "rate_limit_error",
    "code": "rate_limit_exceeded"
  }
}
```

---

## 🚨 Troubleshooting

### Database connection failed
```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# View logs
docker-compose logs postgres

# Restart
docker-compose restart postgres
```

### Redis connection failed
```bash
# Check Redis
docker-compose ps redis
docker-compose logs redis
docker-compose restart redis
```

### LLM API call failed
- Verify API keys in `.env`
- Check model name is correct
- Review provider-specific requirements

### View gateway logs
```bash
# If running with uvicorn
# Logs will appear in terminal

# If running with Docker
docker-compose logs gateway -f
```

---

## 🎯 Next Steps

1. **Production Deployment**: See [README.md](README.md#deployment) for Kubernetes setup
2. **Custom Models**: Add more models to `llm_service.py:list_models()`
3. **Advanced Features**:
   - Response caching (already implemented)
   - Custom routing logic
   - Cost optimization strategies
4. **Integration**: Use with LangChain, LlamaIndex, or other frameworks

---

## 📚 Resources

- **API Docs**: http://localhost:8000/docs
- **LiteLLM Docs**: https://docs.litellm.ai
- **Full README**: [README.md](README.md)
