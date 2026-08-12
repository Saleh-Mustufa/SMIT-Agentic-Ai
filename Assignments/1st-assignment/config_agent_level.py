from agents import Agent, Runner, OpenAIChatCompletionsModel, RunConfig, set_tracing_disabled, set_default_openai_client
from openai import AsyncOpenAI
from dotenv import load_dotenv
import os

# Stop the SDK from uploading trace logs to OpenAI (we don't use OpenAI, so no key to auth with)
set_tracing_disabled(True)

# Pull GEMINI_API_KEY and GEMINI_MODEL out of .env so secrets stay out of the code
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")

# Build an OpenAI-compatible client that actually points at Google's Gemini endpoint
client = AsyncOpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)

# Wrap the client + model name into a Model object the Agents SDK can call
model = OpenAIChatCompletionsModel(
    model=GEMINI_MODEL,
    openai_client=client,
)

# AGENT-LEVEL configuration: the model is baked INTO the Agent itself
agent = Agent(
    name="StudyAssistant",
    instructions="You are a helpful study assistant. Answer questions clearly and concisely.",
    model=model,
)

# Run the agent with its own built-in model and print just the final answer
result = Runner.run_sync(agent, "What is agent-level model configuration?")
print(result.final_output)
