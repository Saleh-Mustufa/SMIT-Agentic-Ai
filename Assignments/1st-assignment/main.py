from agents import Agent, Runner, OpenAIChatCompletionsModel, RunConfig, set_tracing_disabled
from openai import AsyncOpenAI
from dotenv import load_dotenv
import os

# No OpenAI key to trace with, so stop all trace uploads before anything else
set_tracing_disabled(True)

# Load the whole provider config from .env — the switch lives here, not in code
load_dotenv()
MODEL_PROVIDER = os.getenv("MODEL_PROVIDER")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")
GEMINI_MODEL_2 = os.getenv("GEMINI_MODEL_2")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Build the client+model pair chosen by MODEL_PROVIDER (one line in .env picks the branch)
if MODEL_PROVIDER == "gemini":
    client = AsyncOpenAI(
        api_key=GEMINI_API_KEY,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    )
    model = OpenAIChatCompletionsModel(model=GEMINI_MODEL, openai_client=client)
elif MODEL_PROVIDER == "gemini2":
    client = AsyncOpenAI(
        api_key=GEMINI_API_KEY,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    )
    model = OpenAIChatCompletionsModel(model=GEMINI_MODEL_2, openai_client=client)
else:
    raise ValueError(f"Unknown provider: {MODEL_PROVIDER}. Use 'gemini' or 'gemini2'.")

# The ONE agent definition — byte-for-byte identical no matter which provider runs it.
# No model here: the agent must stay provider-agnostic.
agent = Agent(
    name="ProviderAgent",
    instructions="You are a helpful assistant. Answer clearly and briefly.",
)

# The chosen model is injected per-run, keeping the Agent definition untouched
run_config = RunConfig(model=model)

result = Runner.run_sync(
    agent,
    "Explain what a large language model is in two sentences.",
    run_config=run_config,
)

print(f"Provider: {MODEL_PROVIDER} | Model: {model.model}")
print(result.final_output)
