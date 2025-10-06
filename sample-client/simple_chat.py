#!/usr/bin/env python3
"""
Simple Chat Example using LLM Gateway

This example demonstrates basic chat completion using the OpenAI SDK
with the LLM Gateway.
"""

import os
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

def main():
    """Simple Hello World chat completion example."""

    # Initialize OpenAI client with LLM Gateway
    client = OpenAI(
        base_url=os.getenv("GATEWAY_BASE_URL", "http://localhost:8000/v1"),
        api_key=os.getenv("GATEWAY_API_KEY")
    )

    model = os.getenv("MODEL_NAME", "gpt-4o-mini")

    print("=" * 60)
    print("Simple Chat Example - LLM Gateway")
    print("=" * 60)
    print(f"Base URL: {os.getenv('GATEWAY_BASE_URL', 'http://localhost:8000/v1')}")
    print(f"Model: {model}")
    print("=" * 60)
    print()

    # Example 1: Simple "Hello World"
    print("Example 1: Simple Hello World")
    print("-" * 60)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "user", "content": "Hello, world! Please introduce yourself."}
        ]
    )

    print(f"User: Hello, world! Please introduce yourself.")
    print(f"Assistant: {response.choices[0].message.content}")
    print(f"Tokens used: {response.usage.total_tokens}")
    print()

    # Example 2: System message
    print("Example 2: With System Message")
    print("-" * 60)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a helpful assistant that speaks like a pirate."},
            {"role": "user", "content": "Tell me about the weather."}
        ]
    )

    print(f"System: You are a helpful assistant that speaks like a pirate.")
    print(f"User: Tell me about the weather.")
    print(f"Assistant: {response.choices[0].message.content}")
    print(f"Tokens used: {response.usage.total_tokens}")
    print()

    # Example 3: Multi-turn conversation
    print("Example 3: Multi-turn Conversation")
    print("-" * 60)

    conversation = [
        {"role": "system", "content": "You are a helpful AI assistant."},
        {"role": "user", "content": "What is 2 + 2?"},
    ]

    # First turn
    response = client.chat.completions.create(
        model=model,
        messages=conversation
    )

    assistant_response = response.choices[0].message.content
    conversation.append({"role": "assistant", "content": assistant_response})

    print(f"User: What is 2 + 2?")
    print(f"Assistant: {assistant_response}")

    # Second turn
    conversation.append({"role": "user", "content": "What about 3 + 3?"})

    response = client.chat.completions.create(
        model=model,
        messages=conversation
    )

    print(f"User: What about 3 + 3?")
    print(f"Assistant: {response.choices[0].message.content}")
    print(f"Total tokens used: {response.usage.total_tokens}")
    print()

    # Example 4: Streaming response
    print("Example 4: Streaming Response")
    print("-" * 60)

    print("User: Write a haiku about coding.")
    print("Assistant: ", end="", flush=True)

    stream = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "user", "content": "Write a haiku about coding."}
        ],
        stream=True
    )

    for chunk in stream:
        if chunk.choices[0].delta.content:
            print(chunk.choices[0].delta.content, end="", flush=True)

    print("\n")
    print("=" * 60)
    print("Examples completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure the LLM Gateway is running at http://localhost:8000")
        print("2. Check your .env file has the correct GATEWAY_API_KEY")
        print("3. Verify your API key is active in the gateway")
