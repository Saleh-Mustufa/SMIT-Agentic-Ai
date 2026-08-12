from agents import Agent, Runner, OpenAIChatCompletionsModel, RunConfig, set_tracing_disabled, set_default_openai_client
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

# The Model object the SDK can call
model = OpenAIChatCompletionsModel(
    model=GEMINI_MODEL,
    openai_client=client,
)

# RUN-LEVEL configuration: the Agent is created WITHOUT a model
# It's just a definition — which model powers it is decided later, per run.
agent = Agent(
    name="StudyAssistant",
    instructions="You are a helpful study assistant. Answer questions clearly and concisely.",
)

# The model lives inside a RunConfig object that applies to THIS run only
config = RunConfig(model=model)

# Pass the config into the runner, overriding whatever (or nothing) the agent had
result = Runner.run_sync(
    agent,
    "What is agent-level model configuration?",
    run_config=config,
)
print(result.final_output)
