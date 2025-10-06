# LLM Gateway Sample Client

Sample applications demonstrating how to use the LLM Gateway with LangGraph and OpenAI SDK.

## Prerequisites

- Python 3.10 or higher
- LLM Gateway running at http://localhost:8000
- Valid API key from the LLM Gateway

## Setup

### 1. Use Parent Virtual Environment

The sample client uses the same virtual environment as the main LLM Gateway project:

```bash
cd sample-client
source ../.venv/bin/activate  # On Windows: ..\.venv\Scripts\activate
```

### 2. Ensure Dependencies are Installed

All dependencies are in the parent project's `requirements.txt`. If you haven't installed them yet:

```bash
# From the parent directory
cd ..
pip install -r requirements.txt
cd sample-client
```

The parent `requirements.txt` includes:
- `openai` - For LLM Gateway integration
- `langchain` - LangChain framework
- `langchain-openai` - OpenAI integration for LangChain
- `langgraph` - For building agent workflows
- `python-dotenv` - Environment variable management

### 3. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and set your API key:
```
GATEWAY_API_KEY=llmgw_your_actual_api_key_here
```

## Examples

### 1. Simple Chat Example

Basic "Hello World" chat completion using the OpenAI SDK:

```bash
python simple_chat.py
```

**What it does**:
- Connects to the LLM Gateway
- Sends a simple "Hello, world!" message
- Prints the response from gpt-4o-mini

### 2. LangGraph Agent Example

Conversational agent using LangGraph:

```bash
python langgraph_agent.py
```

**What it does**:
- Creates a LangGraph agent with tools
- Handles multi-turn conversations
- Demonstrates tool calling (calculator, current time)
- Uses the LLM Gateway for all LLM calls

**Features**:
- Tools: Calculator and time lookup
- Memory: Conversation history
- Routing: Automatic tool selection

### 3. LangGraph Workflow Example

Advanced workflow with state management:

```bash
python langgraph_workflow.py
```

**What it does**:
- Creates a multi-node state graph
- Processes user input through multiple stages
- Demonstrates conditional routing
- Shows state management in LangGraph

**Workflow Steps**:
1. **Input Node**: Receives user query
2. **Classify Node**: Classifies query type
3. **Process Node**: Generates response
4. **Format Node**: Formats output
5. **End Node**: Returns final result

### 4. LangGraph React Agent with Gemini (Recommended)

Prebuilt React agent using Google Gemini 2.5 Flash Lite:

```bash
python langgraph_react_agent_gemini.py
```

**What it does**:
- Uses LangGraph's official `create_react_agent()` framework
- Powered by Google Gemini 2.5 Flash Lite (fast, cost-effective)
- Implements the React (Reasoning + Acting) pattern
- Automatic tool selection and multi-step reasoning
- Conversation memory with checkpointing

**Features**:
- **Tools**: Calculator, weather lookup, time, documentation search
- **Streaming**: Real-time response streaming
- **Memory**: Multi-turn conversation support
- **React Pattern**: Automatic Thought → Action → Observation loops
- **Fast & Cheap**: Optimized with Gemini Flash Lite

**Why Gemini Flash Lite?**
- Fastest response times in the Gemini family
- Lowest cost per token
- Excellent for interactive applications
- Great balance of speed, quality, and cost

## Code Examples

### Simple OpenAI SDK Usage

```python
from openai import OpenAI
import os

client = OpenAI(
    base_url=os.getenv("GATEWAY_BASE_URL"),
    api_key=os.getenv("GATEWAY_API_KEY")
)

response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "user", "content": "Hello, world!"}
    ]
)

print(response.choices[0].message.content)
```

### LangGraph Integration

```python
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph

# Configure LLM to use gateway
llm = ChatOpenAI(
    base_url=os.getenv("GATEWAY_BASE_URL"),
    api_key=os.getenv("GATEWAY_API_KEY"),
    model="gpt-4o-mini"
)

# Create graph
graph = StateGraph(...)
```

## Available Models

The LLM Gateway supports multiple models:

- **OpenAI**: `gpt-4`, `gpt-4o-mini`, `gpt-3.5-turbo`
- **Anthropic**: `claude-3-opus-20240229`, `claude-3-sonnet-20240229`, `claude-3-haiku-20240307`
- **Google Gemini**:
  - Latest (2.5): `gemini/gemini-2.5-pro`, `gemini/gemini-2.5-flash`, `gemini/gemini-2.5-flash-lite`
  - Previous (1.5): `gemini/gemini-1.5-pro`, `gemini/gemini-1.5-flash`
  - Legacy: `gemini/gemini-pro`

Update the `MODEL_NAME` in `.env` to use different models.

## Troubleshooting

### Connection Refused

**Problem**: `Connection refused to http://localhost:8000`

**Solution**: Make sure the LLM Gateway is running:
```bash
cd ..
uvicorn app.main:app --reload
```

### Authentication Error

**Problem**: `Invalid API key`

**Solution**:
1. Check your `.env` file has the correct API key
2. Verify the key is active in the gateway
3. Create a new key if needed:
```bash
curl -X POST http://localhost:8000/v1/admin/keys \
  -H "Authorization: Bearer YOUR_ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name": "Sample Client Key"}'
```

### Module Not Found

**Problem**: `ModuleNotFoundError: No module named 'langgraph'`

**Solution**: Make sure you activated the parent virtual environment and installed dependencies:
```bash
# Activate the parent .venv
source ../.venv/bin/activate

# Install dependencies from parent requirements.txt
cd ..
pip install -r requirements.txt
cd sample-client
```

## Next Steps

- **Modify Examples**: Customize the examples for your use case
- **Add Tools**: Extend the agent with additional tools
- **Complex Workflows**: Build multi-step workflows with LangGraph
- **Error Handling**: Add retry logic and error handling
- **Streaming**: Implement streaming responses

## Resources

- [LLM Gateway Documentation](http://localhost:8000/docs)
- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [OpenAI SDK Documentation](https://platform.openai.com/docs)

## License

MIT
