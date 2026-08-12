from agents import Agent, Runner, OpenAIChatCompletionsModel, set_tracing_disabled
from openai import AsyncOpenAI
from dotenv import load_dotenv
import os

# Disable tracing BEFORE anything else runs
set_tracing_disabled(True)

# 1. Load environment variables from .env
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")

# 2. Create a Gemini client using AsyncOpenAI
client = AsyncOpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)

# 3. Wrap that client in an OpenAIChatCompletionsModel so the Agents SDK can use it
model = OpenAIChatCompletionsModel(
    model=GEMINI_MODEL,
    openai_client=client,
)

# 4. Define the agent
agent = Agent(
    name="StudyAssistant",
    instructions="You are a helpful study assistant. Answer questions clearly and concisely.",
    model=model,
)

# 5. Run the agent synchronously
result = Runner.run_sync(agent, "What is an AI agent in one sentence?")

# 6. Print only the final answer
print(result.final_output)
