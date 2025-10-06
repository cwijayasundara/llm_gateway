#!/usr/bin/env python3
"""
LangGraph Agent Example using LLM Gateway

This example demonstrates how to create a LangGraph agent with tools
that uses the LLM Gateway for LLM calls.
"""

import os
from datetime import datetime
from typing import Annotated
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver

# Load environment variables
load_dotenv()


# Define tools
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
def greeting(name: str) -> str:
    """
    Generate a personalized greeting.

    Args:
        name: The name of the person to greet

    Returns:
        A personalized greeting message
    """
    return f"Hello {name}! Nice to meet you! How can I help you today?"


def create_agent():
    """Create a LangGraph agent with tools."""

    # Initialize LLM with LLM Gateway
    llm = ChatOpenAI(
        base_url=os.getenv("GATEWAY_BASE_URL", "http://localhost:8000/v1"),
        api_key=os.getenv("GATEWAY_API_KEY"),
        model=os.getenv("MODEL_NAME", "gpt-5-mini"),
        temperature=0.7
    )

    # Available tools
    tools = [calculator, get_current_time, greeting]

    # Bind tools to LLM
    llm_with_tools = llm.bind_tools(tools)

    # Define the agent function
    def call_model(state: MessagesState):
        """Call the LLM with the current state."""
        messages = state["messages"]
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    # Build the graph
    graph_builder = StateGraph(MessagesState)

    # Add nodes
    graph_builder.add_node("agent", call_model)
    graph_builder.add_node("tools", ToolNode(tools))

    # Set entry point
    graph_builder.set_entry_point("agent")

    # Add conditional edges
    graph_builder.add_conditional_edges(
        "agent",
        tools_condition,
    )

    # Add edge from tools back to agent
    graph_builder.add_edge("tools", "agent")

    # Compile graph with memory
    memory = MemorySaver()
    graph = graph_builder.compile(checkpointer=memory)

    return graph


def main():
    """Run the LangGraph agent with example queries."""

    print("=" * 60)
    print("LangGraph Agent Example - LLM Gateway")
    print("=" * 60)
    print(f"Base URL: {os.getenv('GATEWAY_BASE_URL', 'http://localhost:8000/v1')}")
    print(f"Model: {os.getenv('MODEL_NAME', 'gpt-4o-mini')}")
    print("=" * 60)
    print()

    # Create the agent
    agent = create_agent()

    # Configuration for thread (conversation session)
    config = {"configurable": {"thread_id": "demo-session-1"}}

    # Example 1: Simple greeting
    print("Example 1: Tool Use - Greeting")
    print("-" * 60)

    user_input = "Please greet me, my name is Alice"
    print(f"User: {user_input}")

    result = agent.invoke(
        {"messages": [HumanMessage(content=user_input)]},
        config=config
    )

    print(f"Agent: {result['messages'][-1].content}")
    print()

    # Example 2: Calculator tool
    print("Example 2: Tool Use - Calculator")
    print("-" * 60)

    user_input = "What is 15 multiplied by 23?"
    print(f"User: {user_input}")

    result = agent.invoke(
        {"messages": [HumanMessage(content=user_input)]},
        config=config
    )

    print(f"Agent: {result['messages'][-1].content}")
    print()

    # Example 3: Time tool
    print("Example 3: Tool Use - Current Time")
    print("-" * 60)

    user_input = "What time is it now?"
    print(f"User: {user_input}")

    result = agent.invoke(
        {"messages": [HumanMessage(content=user_input)]},
        config=config
    )

    print(f"Agent: {result['messages'][-1].content}")
    print()

    # Example 4: Multiple tool calls
    print("Example 4: Multiple Tools in Sequence")
    print("-" * 60)

    user_input = "Calculate 100 + 50, and then tell me what time it is"
    print(f"User: {user_input}")

    result = agent.invoke(
        {"messages": [HumanMessage(content=user_input)]},
        config=config
    )

    print(f"Agent: {result['messages'][-1].content}")
    print()

    # Example 5: Conversation with context
    print("Example 5: Conversational Context")
    print("-" * 60)

    user_input = "Remember I said my name is Alice? What was it?"
    print(f"User: {user_input}")

    result = agent.invoke(
        {"messages": [HumanMessage(content=user_input)]},
        config=config
    )

    print(f"Agent: {result['messages'][-1].content}")
    print()

    # Example 6: Interactive mode
    print("Example 6: Interactive Mode")
    print("-" * 60)
    print("Try asking questions! (Type 'quit' to exit)")
    print("Examples:")
    print("  - What is 25 * 4?")
    print("  - What time is it?")
    print("  - Greet me, my name is Bob")
    print("-" * 60)

    while True:
        try:
            user_input = input("\nYou: ").strip()

            if user_input.lower() in ["quit", "exit", "bye"]:
                print("Agent: Goodbye!")
                break

            if not user_input:
                continue

            result = agent.invoke(
                {"messages": [HumanMessage(content=user_input)]},
                config=config
            )

            print(f"Agent: {result['messages'][-1].content}")

        except KeyboardInterrupt:
            print("\nAgent: Goodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")

    print()
    print("=" * 60)
    print("LangGraph Agent Demo Completed!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure the LLM Gateway is running at http://localhost:8000")
        print("2. Check your .env file has the correct GATEWAY_API_KEY")
        print("3. Verify dependencies: pip install -r requirements.txt")
