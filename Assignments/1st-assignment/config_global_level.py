from agents import Agent, Runner, OpenAIChatCompletionsModel, RunConfig, set_tracing_disabled, set_default_openai_client, set_default_openai_api
from openai import AsyncOpenAI
from dotenv import load_dotenv
import os

# No OpenAI key to trace with, so stop all trace uploads before anything else
set_tracing_disabled(True)

# Load secrets + model name from .env
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")

# OpenAI-compatible client pointed at Google's Gemini endpoint
client = AsyncOpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)

# GLOBAL-LEVEL configuration (part 1): make every agent in this process use this client
set_default_openai_client(client)

# GLOBAL-LEVEL configuration (part 2): force the Chat Completions protocol.
# The SDK's default transport is the newer Responses API, which Gemini's OpenAI-compatible
# endpoint does NOT implement (it answers 404). This line redirects the global default to
# Chat Completions, which Gemini does speak.
set_default_openai_api("chat_completions")

# GLOBAL-LEVEL configuration (part 3): a model-less agent falls back on the default MODEL NAME.
# The SDK reads it from OPENAI_DEFAULT_MODEL (default "gpt-5.6-luna") — we must point it at Gemini
# or the request would ask Gemini for a model called "gpt-5.6-luna".
os.environ["OPENAI_DEFAULT_MODEL"] = GEMINI_MODEL

# Completely bare agent: no model, no RunConfig. It inherits both from global defaults.
agent = Agent(
    name="StudyAssistant",
    instructions="You are a helpful study assistant. Answer questions clearly and concisely.",
)

# Plain run — the runner picks up the global client + global model name automatically
result = Runner.run_sync(agent, "What is agent-level model configuration?")
print(result.final_output)