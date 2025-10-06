#!/usr/bin/env python3
"""
LangGraph Workflow Example using LLM Gateway

This example demonstrates an advanced LangGraph workflow with:
- Multi-node state graph
- Conditional routing
- State management
- Complex decision-making
"""

import os
from typing import TypedDict, Literal
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END

# Load environment variables
load_dotenv()


# Define the state structure
class WorkflowState(TypedDict):
    """State structure for the workflow."""
    user_input: str
    query_type: str
    llm_response: str
    formatted_output: str
    steps_taken: list[str]


def create_workflow():
    """Create an advanced LangGraph workflow with multiple nodes and routing."""

    # Initialize LLM with LLM Gateway
    llm = ChatOpenAI(
        base_url=os.getenv("GATEWAY_BASE_URL", "http://localhost:8000/v1"),
        api_key=os.getenv("GATEWAY_API_KEY"),
        model=os.getenv("MODEL_NAME", "gpt-4o-mini"),
        temperature=0.7
    )

    # Node 1: Classify the user input
    def classify_input(state: WorkflowState) -> WorkflowState:
        """Classify the type of user query."""
        print("  → Step 1: Classifying input...")

        user_input = state["user_input"]

        # Use LLM to classify
        messages = [
            SystemMessage(content="""Classify the user query into one of these categories:
            - greeting: User is greeting or saying hello
            - question: User is asking a question
            - calculation: User wants to perform a calculation
            - other: Anything else

            Respond with ONLY the category name, nothing else."""),
            HumanMessage(content=user_input)
        ]

        response = llm.invoke(messages)
        query_type = response.content.strip().lower()

        state["query_type"] = query_type
        state["steps_taken"].append(f"Classified as: {query_type}")

        return state

    # Node 2a: Handle greetings
    def handle_greeting(state: WorkflowState) -> WorkflowState:
        """Handle greeting queries."""
        print("  → Step 2a: Handling greeting...")

        messages = [
            SystemMessage(content="You are a friendly assistant. Generate a warm, welcoming greeting."),
            HumanMessage(content=state["user_input"])
        ]

        response = llm.invoke(messages)
        state["llm_response"] = response.content
        state["steps_taken"].append("Generated greeting response")

        return state

    # Node 2b: Handle questions
    def handle_question(state: WorkflowState) -> WorkflowState:
        """Handle question queries."""
        print("  → Step 2b: Answering question...")

        messages = [
            SystemMessage(content="You are a knowledgeable assistant. Provide accurate, helpful answers."),
            HumanMessage(content=state["user_input"])
        ]

        response = llm.invoke(messages)
        state["llm_response"] = response.content
        state["steps_taken"].append("Generated answer to question")

        return state

    # Node 2c: Handle calculations
    def handle_calculation(state: WorkflowState) -> WorkflowState:
        """Handle calculation queries."""
        print("  → Step 2c: Performing calculation...")

        messages = [
            SystemMessage(content="""You are a mathematical assistant.
            Extract the calculation from the user's request and provide the result.
            Show your work step by step."""),
            HumanMessage(content=state["user_input"])
        ]

        response = llm.invoke(messages)
        state["llm_response"] = response.content
        state["steps_taken"].append("Performed calculation")

        return state

    # Node 2d: Handle other queries
    def handle_other(state: WorkflowState) -> WorkflowState:
        """Handle other types of queries."""
        print("  → Step 2d: Handling general query...")

        messages = [
            SystemMessage(content="You are a helpful AI assistant."),
            HumanMessage(content=state["user_input"])
        ]

        response = llm.invoke(messages)
        state["llm_response"] = response.content
        state["steps_taken"].append("Generated general response")

        return state

    # Node 3: Format the output
    def format_output(state: WorkflowState) -> WorkflowState:
        """Format the final output nicely."""
        print("  → Step 3: Formatting output...")

        formatted = f"""
╔══════════════════════════════════════════════════════════╗
║ Response ({state['query_type']})
╚══════════════════════════════════════════════════════════╝

{state['llm_response']}

───────────────────────────────────────────────────────────
Workflow Steps:
"""
        for i, step in enumerate(state["steps_taken"], 1):
            formatted += f"  {i}. {step}\n"

        state["formatted_output"] = formatted
        state["steps_taken"].append("Formatted output")

        return state

    # Routing function
    def route_query(state: WorkflowState) -> Literal["greeting", "question", "calculation", "other"]:
        """Route to the appropriate handler based on query type."""
        query_type = state["query_type"]

        if "greeting" in query_type:
            return "greeting"
        elif "question" in query_type:
            return "question"
        elif "calculation" in query_type:
            return "calculation"
        else:
            return "other"

    # Build the graph
    workflow = StateGraph(WorkflowState)

    # Add nodes
    workflow.add_node("classify", classify_input)
    workflow.add_node("greeting", handle_greeting)
    workflow.add_node("question", handle_question)
    workflow.add_node("calculation", handle_calculation)
    workflow.add_node("other", handle_other)
    workflow.add_node("format", format_output)

    # Set entry point
    workflow.set_entry_point("classify")

    # Add conditional routing from classify to handlers
    workflow.add_conditional_edges(
        "classify",
        route_query,
        {
            "greeting": "greeting",
            "question": "question",
            "calculation": "calculation",
            "other": "other",
        }
    )

    # All handlers go to format
    workflow.add_edge("greeting", "format")
    workflow.add_edge("question", "format")
    workflow.add_edge("calculation", "format")
    workflow.add_edge("other", "format")

    # Format goes to end
    workflow.add_edge("format", END)

    # Compile the graph
    app = workflow.compile()

    return app


def run_workflow(app, user_input: str):
    """Run the workflow with user input."""
    print(f"\n{'='*60}")
    print(f"Processing: {user_input}")
    print(f"{'='*60}")

    # Initialize state
    initial_state = {
        "user_input": user_input,
        "query_type": "",
        "llm_response": "",
        "formatted_output": "",
        "steps_taken": []
    }

    # Run the workflow
    result = app.invoke(initial_state)

    # Print the formatted output
    print(result["formatted_output"])

    return result


def main():
    """Run the LangGraph workflow with example queries."""

    print("=" * 60)
    print("LangGraph Workflow Example - LLM Gateway")
    print("=" * 60)
    print(f"Base URL: {os.getenv('GATEWAY_BASE_URL', 'http://localhost:8000/v1')}")
    print(f"Model: {os.getenv('MODEL_NAME', 'gpt-4o-mini')}")
    print("=" * 60)
    print()
    print("This workflow demonstrates:")
    print("  1. Input classification")
    print("  2. Conditional routing")
    print("  3. Specialized handlers")
    print("  4. Output formatting")
    print("  5. State management")
    print()

    # Create the workflow
    app = create_workflow()

    # Example queries
    examples = [
        "Hello! How are you today?",
        "What is the capital of France?",
        "Calculate 25 times 17",
        "Tell me a fun fact about space",
    ]

    # Run each example
    for example in examples:
        run_workflow(app, example)

    # Interactive mode
    print(f"\n{'='*60}")
    print("Interactive Mode")
    print(f"{'='*60}")
    print("Try your own queries! (Type 'quit' to exit)")
    print("Examples:")
    print("  - Hi there!")
    print("  - What is quantum computing?")
    print("  - What is 123 + 456?")
    print(f"{'='*60}")

    while True:
        try:
            user_input = input("\nYour query: ").strip()

            if user_input.lower() in ["quit", "exit", "bye"]:
                print("\nGoodbye!")
                break

            if not user_input:
                continue

            run_workflow(app, user_input)

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")

    print(f"\n{'='*60}")
    print("LangGraph Workflow Demo Completed!")
    print(f"{'='*60}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure the LLM Gateway is running at http://localhost:8000")
        print("2. Check your .env file has the correct GATEWAY_API_KEY")
        print("3. Verify dependencies: pip install -r requirements.txt")
