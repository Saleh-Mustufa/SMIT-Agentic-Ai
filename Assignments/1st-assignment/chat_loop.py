import asyncio
import sys
import warnings
from agents import Agent, Runner, OpenAIChatCompletionsModel, set_tracing_disabled
from openai import AsyncOpenAI
from dotenv import load_dotenv
import os

# No OpenAI key to trace with, so stop all trace uploads before anything else
set_tracing_disabled(True)

# Use the selector event loop on Windows to avoid the harmless proactor shutdown warning
if sys.platform == "win32":
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Windows consoles default to cp1252 and crash on emoji; force UTF-8 output
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

# Load secrets + model name from .env
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")

# OpenAI-compatible client pointed at Google's Gemini endpoint
client = AsyncOpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)

# Wrap the client + model name into a Model object the SDK can call
model = OpenAIChatCompletionsModel(
    model=GEMINI_MODEL,
    openai_client=client,
)

# The agent is a definition — it knows nothing across runs on its own
agent = Agent(
    name="ChatAgent",
    instructions="You are a friendly conversational assistant. Remember what the user has told you in this conversation.",
    model=model,
)

# Start with an EMPTY conversation. The agent's memory is built by us, not by the agent.
conversation_history = []

print("Chat started. Type 'exit' to quit.")

turn_count = 0

while True:
    user_input = input("You: ")

    # The only way out of the loop
    if user_input.strip().lower() == "exit":
        print("Goodbye!")
        break

    # Always end the input with the NEW user message — Gemini rejects inputs
    # that end with a model turn. This dict appends it onto any existing history.
    conversation_history.append({"role": "user", "content": user_input})

    # First turn: conversation_history was just [user msg] → effectively the same as
    # passing the raw string. Later turns: it carries the FULL history + this message.
    result = Runner.run_sync(agent, conversation_history)

    # Replace the history with the complete new conversation
    conversation_history = result.to_input_list()

    turn_count += 1
    print(f"Assistant: {result.final_output}")
    print()

print(f"Total turns: {turn_count}")
