import asyncio
import sys
import warnings
from agents import Agent, Runner, OpenAIChatCompletionsModel, set_tracing_disabled
from openai import AsyncOpenAI
from dotenv import load_dotenv
import os

# No OpenAI key to trace with, so stop all trace uploads before anything else
set_tracing_disabled(True)

# On Windows, use the selector event loop instead of the default proactor one.
# The proactor loop leaves a pending stdin read that fails to cancel at interpreter
# exit, producing a scary-looking but harmless "Cancelling an overlapped future failed"
# warning. (DeprecationWarning suppressed for Python 3.14+, same pattern the SDK uses.)
if sys.platform == "win32":
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Load secrets + model name from .env
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")

# ============================================================
# SECTION 1 — Runner.run_sync()  (synchronous)
# ============================================================

# Build an OpenAI-compatible client pointed at Google's Gemini endpoint
client = AsyncOpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)

# Wrap the client + model name into a Model object the SDK can call
model = OpenAIChatCompletionsModel(
    model=GEMINI_MODEL,
    openai_client=client,
)

# A normal agent definition, with the model baked in
agent = Agent(
    name="SyncAgent",
    instructions="You are a helpful assistant. Answer briefly.",
    model=model,
)

# run_sync: blocking call — the script waits here until the whole answer is back
result = Runner.run_sync(agent, "What is synchronous execution in one sentence?")

print("--- SYNC RUN ---")
print(f"final_output: {result.final_output}")
print(f"last_agent.name: {result.last_agent.name}")
print(f"len(new_items): {len(result.new_items)} (number of message items created in this run)")
print()


# ============================================================
# SECTION 2 — Runner.run()  (asynchronous)
# ============================================================

async def run_async():
    # run() is async, so we build everything inside an async function
    client = AsyncOpenAI(
        api_key=GEMINI_API_KEY,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    )
    model = OpenAIChatCompletionsModel(
        model=GEMINI_MODEL,
        openai_client=client,
    )
    agent = Agent(
        name="AsyncAgent",
        instructions="You are a helpful assistant. Answer briefly.",
        model=model,
    )

    # await: suspend this function until the async call finishes, without blocking other tasks
    result = await Runner.run(agent, "What is asynchronous execution in one sentence?")

    print("--- ASYNC RUN ---")
    print(f"final_output: {result.final_output}")
    print(f"last_agent.name: {result.last_agent.name}")
    print(f"len(new_items): {len(result.new_items)} (number of message items created in this run)")
    print()


# asyncio.run() creates an event loop, runs our async function, then closes the loop
asyncio.run(run_async())


# ============================================================
# SECTION 3 — Runner.run_streamed()  (streamed, token by token)
# ============================================================

async def run_streamed():
    client = AsyncOpenAI(
        api_key=GEMINI_API_KEY,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    )
    model = OpenAIChatCompletionsModel(
        model=GEMINI_MODEL,
        openai_client=client,
    )
    agent = Agent(
        name="StreamAgent",
        instructions="You are a helpful assistant. Answer briefly.",
        model=model,
    )

    print("--- STREAMED RUN ---")
    print("Assistant: ", end="")

    # run_streamed returns the streaming result directly (no await — only stream_events is async)
    streamed_result = Runner.run_streamed(
        agent, "What is streaming execution in one sentence?"
    )

    # Each event describes a tiny piece of the response as it is generated
    async for event in streamed_result.stream_events():
        # We only care about raw tokens coming from the model;
        # the chat-completions handler reports text chunks as response.output_text.delta
        if event.type == "raw_response_event" and event.data.type == "response.output_text.delta":
            # end="" stops print() adding a newline; flush=True forces output to appear NOW
            print(event.data.delta, end="", flush=True)

    print()

    # After the loop the streamed result behaves like a normal result
    print(f"final_output: {streamed_result.final_output}")
    print(f"last_agent.name: {streamed_result.last_agent.name}")
    print(f"len(new_items): {len(streamed_result.new_items)} (number of message items created in this run)")

    # Explicitly close the underlying stream so the event loop shuts down cleanly
    streamed_result.cancel()


asyncio.run(run_streamed())
