"""_stream_stage keeps per-call state, so concurrent requests never share it.

On Posit Connect every user shares one process, so a stage helper must not
park its result, stop reason or fallback notice on a function attribute.
"""

import anthropic
import httpx

import app as app_module


def _rate_limit():
    req = httpx.Request("POST", "https://example.invalid/v1/messages")
    return anthropic.RateLimitError(
        "rate limited", response=httpx.Response(429, request=req), body=None
    )


class _Final:
    def __init__(self, stop_reason, tokens):
        self.stop_reason = stop_reason
        self.usage = type("U", (), {"output_tokens": tokens})()


class _Stream:
    def __init__(self, chunks, stop_reason, tokens):
        self.text_stream = iter(chunks)
        self._final = _Final(stop_reason, tokens)

    def get_final_message(self):
        return self._final


class _Ctx:
    def __init__(self, stream=None, fail=False):
        self.stream, self.fail = stream, fail

    def __enter__(self):
        if self.fail:
            raise _rate_limit()
        return self.stream

    def __exit__(self, *a):
        return False


def test_interleaved_stream_stage_calls_do_not_cross_talk(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    opus = app_module.MODEL_REASONING

    def stream(model, messages=None, **_kw):
        user = messages[0]["content"]
        if user == "A":
            # User A: Opus rate-limited, falls back to Sonnet, hits max_tokens.
            if model == opus:
                return _Ctx(fail=True)
            return _Ctx(_Stream(["a1", "a2"], "max_tokens", 111))
        return _Ctx(_Stream(["b1", "b2"], "end_turn", 222))

    client = type("C", (), {})()
    client.messages = type("M", (), {})()
    client.messages.stream = stream
    client.messages.create = lambda **kw: None
    monkeypatch.setattr(app_module, "get_client", lambda: client)

    state_a = app_module.StageRunState()
    state_b = app_module.StageRunState()
    gen_a = app_module._stream_stage(
        [{"role": "user", "content": "A"}], 10, 2, max_seconds=30, run_state=state_a
    )
    gen_b = app_module._stream_stage(
        [{"role": "user", "content": "B"}], 10, 2, max_seconds=30, run_state=state_b
    )
    # Interleave: start A, run B to completion, then finish A.
    first_a = next(gen_a)
    events_b = list(gen_b)
    events_a = [first_a] + list(gen_a)

    assert any('"b1"' in e for e in events_b)
    assert any('"a1"' in e for e in events_a)
    assert state_a.result == "a1a2"
    assert state_b.result == "b1b2"
    assert state_a.stop_reason == "max_tokens" and state_a.output_tokens == 111
    assert state_b.stop_reason == "end_turn" and state_b.output_tokens == 222
    assert state_a.model_notice == app_module.MODEL_FALLBACK_NOTICE
    assert state_b.model_notice is None
    # No module-wide leftovers on the helper itself.
    for attr in ("_last_result", "_last_stop_reason", "_last_model_notice", "_last_output_tokens"):
        assert not hasattr(app_module._stream_stage, attr)


def test_stream_stage_without_holder_still_streams(monkeypatch):
    client = type("C", (), {})()
    client.messages = type("M", (), {})()
    client.messages.stream = lambda model, **kw: _Ctx(_Stream(["x"], "end_turn", 1))
    monkeypatch.setattr(app_module, "get_client", lambda: client)
    events = list(app_module._stream_stage([{"role": "user", "content": "Z"}], 10, 1, max_seconds=30))
    assert any('"x"' in e for e in events)
