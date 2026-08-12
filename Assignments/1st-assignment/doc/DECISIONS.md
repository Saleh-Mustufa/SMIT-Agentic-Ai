# DECISIONS — Three ways to configure the model

## Agent-Level Configuration

**What it does:** the model is passed directly into the `Agent(...)` constructor, so the agent permanently carries its own brain (`Agent(model=...)`).

**Realistic use case:** a support bot with three specialized agents — a cheap fast model for the FAQ agent, a bigger reasoning model for the refunds agent. Each agent is a fixed piece of the product, so pinning its model at definition time is clean and self-documenting.

**Drawback:** the model is locked to the agent. Switching providers or models means editing the `Agent(...)` definition — and if you have several agents, every one needs a separate edit. Not a good fit for "swap providers without touching code".

## Run-Level Configuration

**What it does:** the `Agent` is created without a model, and the model is injected per run through a `RunConfig(model=...)` passed to `Runner.run_sync(..., run_config=config)`.

**Realistic use case:** one assistant that routes each request at call time — cheap model for quick questions, premium model for hard ones. Same agent, model chosen per request.

**Drawback:** you must remember to pass the `RunConfig` on every single run. If you forget, the agent falls back to the process default model (gpt-5.6-luna with this SDK) — an easy silent misconfiguration.

## Global-Level Configuration

**What it does:** `set_default_openai_client(client)` (plus, for non-OpenAI providers, `set_default_openai_api("chat_completions")` and `os.environ["OPENAI_DEFAULT_MODEL"]`) set process-wide defaults, so bare agents with no model and no RunConfig use them automatically.

**Realistic use case:** a single-model personal script or small service where every agent should use the same model — one place to configure, no repetition.

**Drawback:** hidden shared state. The wiring is invisible at every call site, anything in the process can silently override the global, and it's the hardest level to debug when things go wrong. It also has the most hidden machinery for non-OpenAI providers (the Responses-API trap cost me a 404 — see evidence/bugs.md).

---

## Which approach did I use in main.py and why?

I used **run-level configuration** (`RunConfig(model=...)`). The assignment's core requirement is that one `Agent(...)` definition runs on two different providers without its code ever changing. That is only possible if the model is *not* part of the Agent — so I keep the Agent byte-identical and deliver the provider's model through `RunConfig` at run time. The provider is then chosen by a single line in `.env` (`MODEL_PROVIDER`), which is exactly the "make the provider a config value, don't hard-code it" instruction. Agent-level would have forced me to edit the Agent per provider, and global-level would hide the switch in process state; run-level keeps the decision explicit, per run, and in one place.
