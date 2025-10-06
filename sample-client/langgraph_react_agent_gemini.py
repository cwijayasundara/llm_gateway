#!/usr/bin/env python3
"""
LangGraph React Agent with Gemini 2.5 Flash Lite

This example demonstrates using LangGraph's prebuilt create_react_agent()
framework with Google Gemini 2.5 Flash Lite through the LLM Gateway.

The React Agent pattern enables:
- Automatic reasoning and tool selection
- Multi-step problem solving
- Conversation memory and context
- Fast, cost-effective responses with Gemini Flash Lite
"""

import os
from datetime import datetime
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

# Load environment variables
load_dotenv()


# Define tools for the agent
@tool
def calculator(expression: str) -> str:
    """
    Calculate a mathematical expression.

    Args:
        expression: A mathematical expression to evaluate (e.g., "2 + 2", "10 * 5")

    Returns:
        The result of the calculation
    """
    try:
        # Safe evaluation - only allow basic math operators
        result = eval(expression, {"__builtins__": {}}, {})
        return f"The result is: {result}"
    except Exception as e:
        return f"Error calculating: {str(e)}"


@tool
def get_current_time() -> str:
    """
    Get the current date and time.

    Returns:
        Current date and time in a readable format
    """
    now = datetime.now()
    return now.strftime("%Y-%m-%d %H:%M:%S")


@tool
def get_weather(city: str) -> str:
    """
    Get the current weather for a city.

    Args:
        city: The name of the city

    Returns:
        Weather information for the city
    """
    # Mock weather data - in production, you'd call a real weather API
    weather_data = {
        "san francisco": "Sunny, 68°F (20°C)",
        "new york": "Cloudy, 55°F (13°C)",
        "london": "Rainy, 52°F (11°C)",
        "tokyo": "Clear, 72°F (22°C)",
        "paris": "Partly cloudy, 60°F (16°C)",
    }

    city_lower = city.lower()
    if city_lower in weather_data:
        return f"Weather in {city}: {weather_data[city_lower]}"
    else:
        return f"Weather data not available for {city}. Try: San Francisco, New York, London, Tokyo, or Paris."


@tool
def search_docs(query: str) -> str:
    """
    Search documentation for information.

    Args:
        query: The search query

    Returns:
        Relevant documentation snippets
    """
    # Mock documentation search - in production, you'd search a real knowledge base
    docs = {
        "langgraph": "LangGraph is a library for building stateful, multi-actor applications with LLMs.",
        "react agent": "React agents follow a reasoning loop: Thought -> Action -> Observation -> repeat until answer found.",
        "gemini": "Gemini is Google's family of multimodal AI models with various sizes and capabilities.",
        "llm gateway": "An LLM Gateway provides a unified API for accessing multiple LLM providers.",
    }

    query_lower = query.lower()
    for key, value in docs.items():
        if key in query_lower:
            return f"Documentation: {value}"

    return f"No documentation found for '{query}'. Try searching for: langgraph, react agent, gemini, or llm gateway."


def create_gemini_agent():
    """Create a React agent using Gemini 2.5 Flash Lite."""

    # Initialize Gemini 2.5 Flash Lite via LLM Gateway
    # Flash Lite is optimized for speed and cost-efficiency
    llm = ChatOpenAI(
        base_url=os.getenv("GATEWAY_BASE_URL", "http://localhost:8000/v1"),
        api_key=os.getenv("GATEWAY_API_KEY"),
        model="gemini/gemini-2.5-flash-lite",  # Fast, low-cost Gemini model
        temperature=0.7
    )

    # Define available tools
    tools = [calculator, get_current_time, get_weather, search_docs]

    # Create memory for conversation persistence
    memory = MemorySaver()

    # System prompt for the agent
    system_prompt = (
        "You are a helpful AI assistant powered by Google Gemini 2.5 Flash Lite. "
        "You have access to tools for calculations, time lookup, weather information, "
        "and documentation search. Use these tools when needed to provide accurate answers."
    )

    # Create the React agent using LangGraph's prebuilt framework
    # This automatically handles:
    # - Tool calling and execution
    # - Reasoning loops
    # - Response generation
    # - State management
    agent = create_react_agent(
        model=llm,
        tools=tools,
        checkpointer=memory,
        prompt=system_prompt
    )

    return agent


def run_example(agent, user_input: str, config: dict):
    """Run a single example query."""
    print(f"\nUser: {user_input}")
    print("Agent: ", end="", flush=True)

    # Stream the response for better UX
    for chunk in agent.stream(
        {"messages": [HumanMessage(content=user_input)]},
        config=config,
        stream_mode="values"
    ):
        if "messages" in chunk:
            last_message = chunk["messages"][-1]
            if hasattr(last_message, "content") and last_message.content:
                # Only print AI messages, not tool calls
                if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
                    print(last_message.content)
                    break


def main():
    """Run the Gemini React Agent with example queries."""

    print("=" * 70)
    print("LangGraph React Agent with Gemini 2.5 Flash Lite")
    print("=" * 70)
    print(f"Gateway: {os.getenv('GATEWAY_BASE_URL', 'http://localhost:8000/v1')}")
    print(f"Model: gemini/gemini-2.5-flash-lite")
    print("=" * 70)
    print()
    print("This example demonstrates the React (Reasoning + Acting) agent pattern:")
    print("  • Automatic tool selection and execution")
    print("  • Multi-step reasoning")
    print("  • Conversation memory")
    print("  • Fast responses with Gemini Flash Lite")
    print()

    # Create the agent
    agent = create_gemini_agent()

    # Configuration for conversation thread
    config = {"configurable": {"thread_id": "gemini-demo-1"}}

    # Example 1: Simple calculation
    print("Example 1: Mathematical Calculation")
    print("-" * 70)
    run_example(agent, "What is 1234 multiplied by 5678?", config)

    # Example 2: Current time
    print("\nExample 2: Time Lookup")
    print("-" * 70)
    run_example(agent, "What time is it right now?", config)

    # Example 3: Weather query
    print("\nExample 3: Weather Information")
    print("-" * 70)
    run_example(agent, "What's the weather like in Tokyo?", config)

    # Example 4: Documentation search
    print("\nExample 4: Documentation Search")
    print("-" * 70)
    run_example(agent, "Tell me about LangGraph", config)

    # Example 5: Multi-step reasoning
    print("\nExample 5: Multi-Step Reasoning")
    print("-" * 70)
    run_example(
        agent,
        "Calculate 100 + 200, then tell me the weather in San Francisco",
        config
    )

    # Example 6: Conversational context
    print("\nExample 6: Conversation Memory")
    print("-" * 70)
    run_example(agent, "What was the first calculation I asked you to do?", config)

    # Example 7: Complex query
    print("\nExample 7: Complex Query with Multiple Tools")
    print("-" * 70)
    run_example(
        agent,
        "Search for information about React agents, then explain it to me. "
        "Also, what's the current time?",
        config
    )

    # Interactive mode
    print("\n" + "=" * 70)
    print("Interactive Mode")
    print("=" * 70)
    print("Try your own queries! (Type 'quit' to exit)")
    print("\nExample queries:")
    print("  • What is 999 * 888?")
    print("  • What's the weather in London?")
    print("  • Tell me about Gemini")
    print("  • Calculate 50 * 20 and show me the time")
    print("=" * 70)

    while True:
        try:
            user_input = input("\nYou: ").strip()

            if user_input.lower() in ["quit", "exit", "bye"]:
                print("\nAgent: Goodbye! Thanks for trying Gemini 2.5 Flash Lite!")
                break

            if not user_input:
                continue

            print("Agent: ", end="", flush=True)

            # Stream the response
            for chunk in agent.stream(
                {"messages": [HumanMessage(content=user_input)]},
                config=config,
                stream_mode="values"
            ):
                if "messages" in chunk:
                    last_message = chunk["messages"][-1]
                    if hasattr(last_message, "content") and last_message.content:
                        if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
                            print(last_message.content)
                            break

        except KeyboardInterrupt:
            print("\n\nAgent: Goodbye!")
            break
        except Exception as e:
            print(f"\nError: {e}")

    print("\n" + "=" * 70)
    print("Demo Completed!")
    print("=" * 70)
    print("\nKey Takeaways:")
    print("  ✓ React agents automatically reason and select tools")
    print("  ✓ Gemini 2.5 Flash Lite provides fast, cost-effective responses")
    print("  ✓ LangGraph's create_react_agent() simplifies agent creation")
    print("  ✓ Memory/checkpointing enables multi-turn conversations")
    print("=" * 70)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure the LLM Gateway is running at http://localhost:8000")
        print("2. Check your .env file has the correct GATEWAY_API_KEY")
        print("3. Verify GOOGLE_API_KEY is set in the main .env file")
        print("4. Verify dependencies: pip install -r requirements.txt")
        print("5. Ensure you're using the parent .venv: source ../.venv/bin/activate")
