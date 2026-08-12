import asyncio
import sys
import warnings
from agents import Agent, Runner, OpenAIChatCompletionsModel, set_tracing_disabled
from openai import AsyncOpenAI
from dotenv import load_dotenv
import os

# No OpenAI key to trace with, so stop all trace uploads before anything else
set_tracing_disabled(True)

# Selector event loop on Windows to avoid the harmless proactor shutdown warning
if sys.platform == "win32":
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Windows consoles default to cp1252 and crash on emoji; force UTF-8 output
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

# Load secrets + both model names from .env
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")       # general agent
GEMINI_MODEL_2 = os.getenv("GEMINI_MODEL_2")   # tech specialist

# Client 1 + model 1 — powers the GENERAL agent
client_1 = AsyncOpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)
model_1 = OpenAIChatCompletionsModel(model=GEMINI_MODEL, openai_client=client_1)

# Client 2 + model 2 — powers the TECH SPECIALIST agent
client_2 = AsyncOpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)
model_2 = OpenAIChatCompletionsModel(model=GEMINI_MODEL_2, openai_client=client_2)

# Define the specialist FIRST. The general agent references it in handoffs=[...],
# so tech_agent must already exist as a Python object by the time general_agent is built.
tech_agent = Agent(
    name="TechSpecialist",
    instructions="You are a technical AI specialist. Answer only technical questions about AI, programming, and software. Be precise and detailed.",
    model=model_2,
)

# The general agent CAN hand off to TechSpecialist when the question is technical.
# handoffs=[tech_agent] tells the model it may transfer control to that agent.
general_agent = Agent(
    name="GeneralAssistant",
    instructions="You are a general assistant. For general questions answer directly. For technical AI or programming questions, hand off to TechSpecialist.",
    handoffs=[tech_agent],
    model=model_1,
)

# Two questions to demonstrate both behaviours
questions = [
    "What is the weather like today?",
    "Explain how transformer neural networks work",
]

for q in questions:
    print(f"Question: {q}")
    result = Runner.run_sync(general_agent, q)

    # last_agent.name tells us WHO actually produced the final answer
    print(f"Answered by: {result.last_agent.name}")
    print(f"Answer: {result.final_output}")

    # The handoff verdict
    if result.last_agent.name == tech_agent.name:
        print(">> Handoff happened: GeneralAssistant delegated to TechSpecialist.")
    else:
        print(">> No handoff: GeneralAssistant answered this itself.")
    print()
