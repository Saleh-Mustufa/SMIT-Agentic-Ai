# Bugs Log

Found these while building `hello_agent.py`. I'm writing down exactly what happened and what I did, so I remember it for the viva.

---

## Bug 1 — wrong keyword argument for OpenAIChatCompletionsModel

**Exact error (pasted from terminal):**

```
Traceback (most recent call last):
  File "...\hello_agent.py", line 21, in <module>
    model = OpenAIChatCompletionsModel(
        model_name=GEMINI_MODEL,
        openai_client=client,
    )
TypeError: OpenAIChatCompletionsModel.__init__() got an unexpected keyword argument 'model_name'
```

**Root cause:** I copied the constructor from an old tutorial / example that used `model_name=` for the model string. The version installed in this project (openai-agents 0.20.0) renamed that parameter — it's now just `model=`. I checked with `inspect.signature(OpenAIChatCompletionsModel.__init__)` and the first parameter is `model`, not `model_name`.

**Fix:** changed the line to `model=GEMINI_MODEL` instead of `model_name=GEMINI_MODEL`.

**How I figured it out:** the traceback literally says "unexpected keyword argument 'model_name'", so I printed the constructor signature from the installed package to see what the actual parameter names are.

---

## Bug 2 — sync client "can't be awaited"

**Exact error (pasted from terminal):**

```
Traceback (most recent call last):
  ...
  File "...\agents\models\openai_chatcompletions.py", line 734, in _fetch_response
    ret = await self._get_client().chat.completions.create(**create_kwargs)
          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
TypeError: 'ChatCompletion' object can't be awaited
```

**Root cause:** I switched from `AsyncOpenAI` to the plain sync `OpenAI` client, thinking it would avoid hitting the Gemini free-tier rate limit (5 requests/minute). But the Agents SDK's `OpenAIChatCompletionsModel` is written async-only — it literally does `await client.chat.completions.create(...)`. A sync `OpenAI` client returns a finished `ChatCompletion` object immediately, and `await` has nothing to wait on, so Python throws "can't be awaited". The two clients look the same but behave differently: `AsyncOpenAI` returns a coroutine you await; `OpenAI` returns the result directly.

**Fix:** reverted back to `AsyncOpenAI`. You can't use the sync client with this SDK version. For the rate limit I just keep the script to one request per run — the SDK also retries automatically with backoff on 429s, so async doesn't really fire a burst of parallel calls unless you launch many runs yourself.

**How I figured it out:** I recognized that `await` was being applied to a non-coroutine. Then I read the installed source (`openai_chatcompletions.py`, line 734) and saw the SDK always awaits the call, so a sync client can never work.

---

## Bug 3 — global config hit the Responses API (404 from Gemini)

**Exact error (pasted from terminal):**

```
Error getting response
Traceback (most recent call last):
  ...
  File "...\agents\models\openai_responses.py", line 748, in _fetch_response
    response = await client.responses.create(**create_kwargs)
openai.NotFoundError: Error code: 404
```

**Root cause:** in `config_global_level.py` I set the default client with `set_default_openai_client(client)` and the default model name, then ran a bare agent with no `RunConfig`. The SDK's *default provider* uses the newer Responses API by default, so it called `client.responses.create(...)`. Gemini's OpenAI-compatible endpoint doesn't implement the Responses API — it only speaks the older Chat Completions API — so Google answered 404. The explicit files never hit this because `OpenAIChatCompletionsModel` always uses Chat Completions; the global default path does not.

**Fix:** force the global default back onto Chat Completions with `set_default_openai_api("chat_completions")` (a public function exported from `agents`), alongside the client + model name. So real global config for Gemini needs THREE lines: `set_default_openai_client(client)`, `set_default_openai_api("chat_completions")`, and `os.environ["OPENAI_DEFAULT_MODEL"] = GEMINI_MODEL`.

**How I figured it out:** the traceback showed the call going through `agents/models/openai_responses.py` (not `openai_chatcompletions.py`), which told me the default provider picks the Responses transport. I grepped the SDK for a way to switch it and found `set_default_openai_api()` documented right in the source, plus a private `set_use_responses_by_default()` — the public one is the clean fix.

---

## Bug 4 — model name gone stale (gemini-2.0-flash / gemini-2.5-flash retired)

**Exact error (pasted from terminal):**

```
openai.NotFoundError: Error code: 404 - [{'error': {'code': 404, 'message': 'This model models/gemini-2.0-flash is no longer available. Please update your code to use a newer model for the latest features and improvements. We recommend you to use the Interactions API (https://ai.google.dev/gemini-api/docs/migrate-to-interactions).', 'status': 'NOT_FOUND'}}]
```

(then, after I "fixed" it to gemini-2.5-flash:)

```
openai.NotFoundError: Error code: 404 - [{'error': {'code': 404, 'message': 'This model models/gemini-2.5-flash is no longer available to new users. ...', 'status': 'NOT_FOUND'}}]
```

**Root cause:** the model names in `.env` were from the assignment brief / old tutorials. Google retires old models, and the free tier only gives you access to currently-supported ones. Requesting a retired model name → 404 from Gemini. Not a code bug — a config bug.

**Fix:** I listed the available models by calling the API (`client.models.list()`) and tested a few candidates. `gemini-3.5-flash` works, so I set `GEMINI_MODEL_2=gemini-3.5-flash` in `.env`. The first branch already ran fine on `gemini-3.6-flash`. Lesson: model names are a config value precisely so they can be updated in `.env` without touching code — and you should always confirm the current name against Google's docs.

**How I figured it out:** the traceback wasn't a Python error at all — the JSON payload inside the `NotFoundError` literally told me the model "is no longer available". I probed several candidate models from the live models list to find one that answers.

---

## Bug 5 — Gemini free-tier daily quota hit (429 during testing)

**Exact error (pasted from terminal):**

```
openai.RateLimitError: Error code: 429 - [{'error': {'code': 429, 'message': 'You exceeded your current quota, please check your plan and billing details. ... 
* Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 20, model: gemini-3.6-flash
Please retry in 3.134907129s.', 'status': 'RESOURCE_EXHAUSTED', 'details': [{'@type': 'type.googleapis.com/google.rpc.QuotaFailure', 'violations': [{'quotaMetric': 'generativelanguage.googleapis.com/generate_content_free_tier_requests', 'quotaId': 'GenerateRequestsPerDayPerProjectPerModel-FreeTier', 'quotaValue': '20'}]}]}]
```

**Root cause:** the Gemini free tier allows 20 generate requests per day PER MODEL. After a long session of testing several scripts against gemini-3.6-flash, I burned the whole daily quota and Google started refusing calls. Not a code bug — an account/usage limit.

**Fix (what I did):** no code change was possible — this one is about usage. I switched the test to run against gemini-3.5-flash (a different model, which has its own separate daily quota) so I could finish verifying the scripts, and I made sure the scripts themselves make as few calls as possible (one question per run). The quota resets the next day.

**How I figured it out:** the error was not a traceback from our code at all — the JSON payload inside the `RateLimitError` named the exact metric, the limit (20) and the model. "RESOURCE_EXHAUSTED" + "quotaValue: 20" told me I had run out of free requests for that model, not that my code was broken.

---

## Bug 6 — wrong streaming event type (no tokens printed)

**Exact error (observed):** the streamed section printed the `--- STREAMED RUN ---` header and the final result fields, but NO token-by-token text appeared inline. No exception was raised — it was a silent wrong-output bug.

**Root cause:** I was filtering for `event.data.type == "response.text.delta"`, but in SDK 0.20.0 the chat-completions streaming handler emits text chunks as `response.output_text.delta` (the newer Responses-API naming, defined in `agents/models/chatcmpl_stream_handler.py`). My filter matched nothing, so the inline loop never printed.

**Fix:** changed the check to `event.data.type == "response.output_text.delta"` and print `event.data.delta`. I confirmed the real event types by dumping the set of `event.data.type` values seen during a streamed run.

**How I figured it out:** there was no error to read — the answer appeared but not the streaming effect. I instrumented the loop to collect and print every event type that arrived, which showed `response.output_text.delta` was the real one.

---

## Bug 7 — Windows proactor "Cancelling an overlapped future failed" warning at exit

**Exact error (observed on stderr after a clean run, exit code still 0):**

```
Cancelling an overlapped future failed
future: <_OverlappedFuture pending cb=[_ProactorReadPipeTransport._loop_reading()]>
Traceback (most recent call last):
  File "...\asyncio\windows_events.py", line 72, in _cancel_overlapped
OSError: [WinError 6] The handle is invalid
```

**Root cause:** on Windows, Python's default event loop is the *proactor* loop. `Runner.run_sync()` keeps its own default loop alive for the whole process (deliberately, so session helpers can reuse it), and that loop has a pending overlapped read on the stdin pipe when the program exits. Cancelling it fails → the warning. Purely cosmetic: exit code 0, all output correct.

**Fix:** switch to the selector event loop on Windows at the top of the script with `asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())` (suppressing the Python 3.14 deprecation warning, same pattern the SDK itself uses). This made the shutdown clean. I first tried closing the SDK's leftover loop manually, which did not fully suppress it.

**How I figured it out:** the warning mentions `_ProactorReadPipeTransport` — that told me it was the proactor loop fighting a pending pipe read at shutdown. I reproduced it with a minimal script, then confirmed the selector policy (no proactor transport) removes it.

---

## Bug 8 — "Requests ending with a model turn are not supported" (multi-turn chat)

**Exact error (pasted from terminal):**

```
openai.BadRequestError: Error code: 400 - [{'error': {'code': 400, 'message': 'Requests ending with a model turn are not supported.', 'status': 'INVALID_ARGUMENT'}}]
```

**Root cause:** on turn 2 I passed `conversation_history` straight into `Runner.run_sync()`. But `result.to_input_list()` returns the whole conversation INCLUDING the assistant's final reply, so the list I passed ended with a *model* turn. Gemini requires the input to end with a *user* turn (the new question). My loop was feeding history without appending the new user message.

**Fix:** append the new user message to the history (as a `{"role": "user", "content": ...}` dict) BEFORE every run, so the input always ends with the user's latest message. `conversation_history = result.to_input_list()` then stores the complete updated conversation for the next turn.

**How I figured it out:** the answer to turn 1 printed fine; the crash happened on turn 2 when I first passed history. The error message itself was the clue — "ending with a model turn" is a statement about how the input list ends, so I checked the shape of `to_input_list()` and realised the assistant reply was the last item.

---

## Bug 9 — UnicodeEncodeError printing emoji on Windows console

**Exact error (pasted from terminal):**

```
  File "...\chat_loop.py", line 69, in <module>
    print(f"Assistant: {result.final_output}")
UnicodeEncodeError: 'charmap' codec can't encode character '\U0001f49c' in position 42: character maps to <undefined>
```

**Root cause:** Windows consoles default to the cp1252 codec. When the model answered and included an emoji (💜), the `print()` could not encode that character → crash. Not an SDK or logic bug — a console-encoding limitation.

**Fix:** force stdout to UTF-8 at the top of the script with `sys.stdout.reconfigure(encoding="utf-8")` on Windows, so any Unicode the model returns prints fine. (A quick alternative is setting `PYTHONIOENCODING=utf-8`, but doing it in code means it works for anyone who clones the repo.)

**How I figured it out:** the traceback pointed straight at the `print` and mentioned the `charmap` codec and a specific character codepoint — that's the classic "console can't show this Unicode" failure. I recognised the Windows codec issue and forced UTF-8 output.

---

*Note: after the fix the script runs and prints the answer. The `.env` also had to contain a real GEMINI_API_KEY — with the placeholder key you get a 401 auth error instead, which is expected and not a code bug.*
