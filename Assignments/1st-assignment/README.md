# OpenAI Agents SDK Assignment

## What This Project Does

This project explores the **OpenAI Agents SDK** (`openai-agents` v0.20.0) while running the model calls against **Google Gemini** through the OpenAI-compatible endpoint. It is the deliverable for the SMIT Agentic AI bootcamp assignment.

It demonstrates:

- **A hello-world agent** (`hello_agent.py`) — the smallest possible single-turn agent.
- **Three ways to configure the model** — at the agent level (`config_agent_level.py`), at the run level (`config_run_level.py`), and globally (`config_global_level.py`).
- **The Runner** (`runner_lab.py`) — synchronous (`run_sync`), asynchronous (`run`), and streamed (`run_streamed`) execution.
- **Multi-turn chat with memory** (`chat_loop.py`) — a conversational loop that builds conversation history across turns.
- **Agent handoffs** (`handoff_agent.py`) — a general assistant that delegates technical questions to a `TechSpecialist` agent.
- **Provider switching** (`main.py`) — one identical `Agent(...)` definition run on two different Gemini models, chosen by a single line in `.env` (`MODEL_PROVIDER`).

## Model Choice

**Model used:** `gemini-3.6-flash` is the primary model, and `gemini-3.5-flash` is the second provider.

- **Why Gemini?** The OpenAI Agents SDK works out of the box with any OpenAI-compatible API. Google's Gemini exposes such an endpoint (`https://generativelanguage.googleapis.com/v1beta/openai/`), it has a **free tier** (no paid OpenAI key required), and it gives us a realistic look at swapping providers without changing agent code.
- **Why these model names?** The names that appeared in the original tutorial/brief (`gemini-2.0-flash`, `gemini-2.5-flash`) are **retired** — Google returns a `404 Not Found` for them (see `doc/evidence/bugs.md`, Bug 4). I verified the current stable names against Google's live model list before setting them in `.env`. `gemini-3.6-flash` is the current fast, stable, free-tier model; `gemini-3.5-flash` is used as the second provider.
- **Why two models?** To prove the provider-switching requirement: the same `Agent` object runs on two different models with zero code changes, which is the whole point of run-level configuration.

## Project Structure

```
1st-assignment/
├── .env                        # Secrets + model config (NOT committed)
├── .env.example                # Template to copy — commit this instead
├── .gitignore
├── README.md                   # You are here
├── pyproject.toml              # uv project (deps: openai-agents, openai, python-dotenv)
├── uv.lock
├── hello_agent.py              # Single-turn hello-world agent
├── config_agent_level.py       # Model configured on the Agent
├── config_run_level.py         # Model configured via RunConfig per run
├── config_global_level.py      # Model configured process-wide (global defaults)
├── runner_lab.py               # Runner: sync, async, and streamed execution
├── chat_loop.py                # Multi-turn chat with conversation memory
├── handoff_agent.py            # General assistant that hands off to a specialist
├── main.py                     # ONE agent, two providers, switched by .env
├── src/
│   └── 1st_assignment/
│       └── __init__.py         # uv package scaffold
└── doc/
    ├── instruction.txt         # The assignment brief
    ├── DECISIONS.md            # Why agent- vs run- vs global-level config
    └── evidence/
        ├── bugs.md             # 9 real bugs found & fixed (with exact errors)
        ├── output.log          # REAL captured output of every script
        └── provider_comparison.md
```

## Setup

1. **Install dependencies** (this project uses [uv](https://docs.astral.sh/uv/)):

   ```bash
   uv sync
   ```

   (or `pip install -r requirements.txt` / `pip install .` if you prefer pip).

2. **Create your `.env`** from the template and fill in your API key:

   ```bash
   cp .env.example .env
   ```

   Add your Gemini API key (`GEMINI_API_KEY=...`) and optionally change the model names. `MODEL_PROVIDER` picks which model `main.py` uses (`gemini` or `gemini2`).

3. **Run the scripts:**

   ```bash
   uv run python hello_agent.py
   uv run python runner_lab.py
   uv run python chat_loop.py        # interactive; type 'exit' to quit
   uv run python handoff_agent.py
   uv run python main.py             # provider chosen by MODEL_PROVIDER in .env
   ```

## Key Concepts

- **Agent** — a definition: a name, instructions, an optional model, and optional handoffs. It holds no state across runs.
- **Model wrapping** — Gemini is used through `OpenAIChatCompletionsModel(model=..., openai_client=client)` because the SDK's default provider talks to the Responses API, which Gemini does not implement (see Bug 3).
- **Runner** — the SDK's engine. `Runner.run_sync()` (blocking), `Runner.run()` (async, awaited), and `Runner.run_streamed()` (token-by-token via `stream_events()`).
- **Configuration levels** — the model can be set on the agent, per run via `RunConfig(model=...)`, or globally. `main.py` uses run-level configuration so one agent can run on two providers unchanged (details in `doc/DECISIONS.md`).
- **Conversation memory** — memory is *you*, not the agent: append each new user message before running, then store `result.to_input_list()` for the next turn.
- **Handoffs** — an agent can transfer control to another agent (`handoffs=[...]`); `result.last_agent.name` tells you who actually answered.

## Important Notes

- **Never commit `.env`** — it holds your real API key. It is git-ignored; commit `.env.example` instead.
- **Gemini free-tier quota** is limited (20 requests/day per model). The `.env` models can get exhausted during a long test session — see Bug 5. The captured `doc/evidence/output.log` was produced with alternate quota-safe models (`gemini-flash-lite-latest` / `gemini-3.1-flash-lite`), and that is noted inside the log.
- **Model names go stale** — Google retires models, so always confirm the current name against Google's docs before re-running (Bug 4).
- **Windows quirks fixed in code:** selector event loop to avoid the proactor shutdown warning (Bug 7) and `sys.stdout.reconfigure(encoding="utf-8")` so emoji prints don't crash the console (Bug 9).
- **Gemini rejects inputs ending with a model turn** — every multi-turn request must end with the user's latest message (Bug 8).
- All nine real bugs (with exact pasted errors and fixes) are documented in `doc/evidence/bugs.md`.
