import anthropic
import httpx
import pytest

import app as app_module


def _rate_limit():
    req = httpx.Request("POST", "https://example.invalid/v1/messages")
    resp = httpx.Response(429, request=req)
    return anthropic.RateLimitError("rate limited", response=resp, body=None)


def _quota_403():
    req = httpx.Request("POST", "https://example.invalid/v1/messages")
    resp = httpx.Response(403, request=req)
    return anthropic.PermissionDeniedError(
        "Error code: 403 - {'statusCode': 403, 'message': 'Token quota is exceeded.'}",
        response=resp,
        body=None,
    )


def _forbidden_403():
    req = httpx.Request("POST", "https://example.invalid/v1/messages")
    resp = httpx.Response(403, request=req)
    return anthropic.PermissionDeniedError(
        "Error code: 403 - {'statusCode': 403, 'message': 'Team access forbidden.'}",
        response=resp,
        body=None,
    )


class _Ctx:
    def __init__(self, model, fail):
        self.model, self.fail, self.exited = model, fail, False

    def __enter__(self):
        if self.fail:
            raise _rate_limit()
        return f"stream:{self.model}"

    def __exit__(self, *a):
        self.exited = True
        return False


class _Messages:
    def __init__(self, fail_models, fail_at_call=False):
        self.fail_models, self.fail_at_call = fail_models, fail_at_call
        self.calls = []

    def stream(self, model, **kw):
        self.calls.append(model)
        fail = model in self.fail_models
        if fail and self.fail_at_call:
            raise _rate_limit()
        return _Ctx(model, fail)

    def create(self, model, **kw):
        self.calls.append(model)
        if model in self.fail_models:
            raise _rate_limit()
        return f"resp:{model}"


class _Client:
    def __init__(self, fail_models, fail_at_call=False):
        self.messages = _Messages(fail_models, fail_at_call)


OPUS, SONNET = app_module.MODEL_REASONING, app_module.MODEL_STANDARD


@pytest.mark.parametrize("at_call", [False, True])
def test_mai_stream_falls_back_to_sonnet(monkeypatch, at_call):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    client = _Client({OPUS}, fail_at_call=at_call)
    ctx, used = app_module.stream_with_model_fallback(client, model=OPUS, max_tokens=5, messages=[])
    assert used == SONNET
    with ctx as s:
        assert s == f"stream:{SONNET}"
    assert client.messages.calls == [OPUS, SONNET]


def test_mai_no_fallback_when_opus_ok_or_other_model(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    client = _Client(set())
    _, used = app_module.stream_with_model_fallback(client, model=OPUS)
    assert used == OPUS and client.messages.calls == [OPUS]
    client = _Client({SONNET})
    ctx, used = app_module.stream_with_model_fallback(client, model=SONNET)
    assert used == SONNET
    with pytest.raises(anthropic.RateLimitError):
        ctx.__enter__()


def test_mai_second_rate_limit_propagates_single_retry(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    client = _Client({OPUS, SONNET})
    with pytest.raises(anthropic.RateLimitError):
        app_module.stream_with_model_fallback(client, model=OPUS)
    assert client.messages.calls == [OPUS, SONNET]


def test_anthropic_provider_rate_limit_propagates_unchanged(monkeypatch):
    monkeypatch.delenv("FCV_LLM_PROVIDER", raising=False)
    client = _Client({OPUS})
    ctx, used = app_module.stream_with_model_fallback(client, model=OPUS)
    assert used == OPUS and client.messages.calls == [OPUS]
    with pytest.raises(anthropic.RateLimitError):
        ctx.__enter__()
    with pytest.raises(anthropic.RateLimitError):
        app_module.create_with_model_fallback(client, model=OPUS)
    assert client.messages.calls == [OPUS, OPUS]


def test_create_fallback_on_mai(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    client = _Client({OPUS})
    resp, used = app_module.create_with_model_fallback(client, model=OPUS, max_tokens=1)
    assert (resp, used) == (f"resp:{SONNET}", SONNET)


def test_mai_403_quota_exceeded_falls_back_but_non_quota_403_propagates(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")

    class _QuotaClient:
        def __init__(self, exc_factory):
            self.calls = []
            self._exc = exc_factory
            self.messages = self

        def stream(self, model, **kw):
            self.calls.append(model)
            if model == OPUS:
                raise self._exc()
            return _Ctx(model, False)

        def create(self, model, **kw):
            self.calls.append(model)
            if model == OPUS:
                raise self._exc()
            return f"resp:{model}"

    qc = _QuotaClient(_quota_403)
    ctx, used = app_module.stream_with_model_fallback(qc, model=OPUS)
    assert used == SONNET and qc.calls == [OPUS, SONNET]
    with ctx as s:
        assert s == f"stream:{SONNET}"

    qc2 = _QuotaClient(_quota_403)
    resp, used2 = app_module.create_with_model_fallback(qc2, model=OPUS)
    assert (resp, used2) == (f"resp:{SONNET}", SONNET) and qc2.calls == [OPUS, SONNET]

    fc = _QuotaClient(_forbidden_403)
    with pytest.raises(anthropic.PermissionDeniedError):
        app_module.stream_with_model_fallback(fc, model=OPUS)
    with pytest.raises(anthropic.PermissionDeniedError):
        app_module.create_with_model_fallback(fc, model=OPUS)


def test_stream_stage_surfaces_notice(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")

    class _S:
        text_stream = iter(["a", "b"])

        def get_final_message(self):
            return None

    class _FCtx(_Ctx):
        def __enter__(self):
            if self.fail:
                raise _rate_limit()
            return _S()

    client = _Client({OPUS})
    client.messages.stream = lambda model, **kw: _FCtx(model, model == OPUS)
    monkeypatch.setattr(app_module, "get_client", lambda: client)
    run = app_module.StageRunState()
    events = list(app_module._stream_stage(
        [{"role": "user", "content": "x"}], 10, 2, max_seconds=30, run_state=run))
    assert any('"chunk": "a"' in e for e in events)
    assert run.model_notice == app_module.MODEL_FALLBACK_NOTICE
    assert run.result == "ab"
    # Stage 1 (Sonnet) never gets a notice
    run1 = app_module.StageRunState()
    list(app_module._stream_stage(
        [{"role": "user", "content": "x"}], 10, 1, max_seconds=30, run_state=run1))
    assert run1.model_notice is None


def test_notice_wording():
    assert app_module.MODEL_FALLBACK_NOTICE == (
        "This stage ran on Claude Sonnet 5.5 because Claude Opus 5.5 was at its rate limit."
    )


# ---- carry-forward to the final readout (Stage 2 notice, prose repair, anthropic) ----

from tests.test_concise_stage3_contract import _decode_sse, _payload, _wrapped  # noqa: E402


def _patch_express(monkeypatch, s2_notice, s3_notice=None):
    raw = _wrapped(_payload())

    def fake_stream(_messages, _max_tokens, stage, **_kwargs):
        _kwargs["run_state"].result = (
            "Stage 1 project extraction." if stage == 1
            else "Stage 2 assessment." if stage == 2 else raw
        )
        _kwargs["run_state"].stop_reason = "end_turn"
        _kwargs["run_state"].model_notice = (
            s2_notice if stage == 2 else s3_notice if stage == 3 else None
        )
        yield 'data: {"chunk": "stage"}\n\n'

    def fake_research(*_a, **_k):
        yield {"result": {"core_brief": "Brief.", "climate_research": {},
                          "lens_context_sources": [], "climate_grounding": {}}}

    p = monkeypatch.setattr
    p(app_module, "_stream_stage", fake_stream)
    p(app_module, "_iter_stage1_research", fake_research)
    p(app_module, "extract_country_name", lambda *_a: "Exampleland")
    p(app_module, "extract_sector_name", lambda *_a: "Transport")
    p(app_module, "get_fast_client", lambda: object())
    p(app_module, "extract_instrument_type", lambda _t: "IPF")
    p(app_module, "extract_temporal_context", lambda _t: {})
    p(app_module, "extract_regime_context", lambda _t, _i: {})
    p(app_module, "extract_country_classification", lambda _t: {"category": "General"})
    p(app_module, "extract_context_flags", lambda _t: {})
    p(app_module, "extract_sector_context", lambda _t: {"primary_sector": "Transport"})
    p(app_module, "extract_change_types", lambda _t: [])
    p(app_module, "extract_prior_actions", lambda _t: [])
    p(app_module, "extract_dlis", lambda _t: [])
    p(app_module, "extract_country_set", lambda _t: {"is_multi_country": False})
    p(app_module, "extract_mpa_context", lambda _t: {"is_mpa": False})
    p(app_module, "extract_lens_evidence", lambda *_a: {})


def _run_express():
    response = app_module.app.test_client().post("/api/run-express", json={
        "active_lenses": [], "review_mode": "design", "document_type": "PAD",
        "instrument_type": "IPF",
        "documents": [{"name": "PAD.txt", "type": "text", "docRole": "primary",
                       "content": "Named transport project activities. " * 10}],
    })
    events = _decode_sse(response)
    return (next(e for e in events if e.get("stage_done") == 2),
            next(e for e in events if e.get("stage_done") == 3))


def test_express_stage2_only_fallback_reaches_stage3_payload(monkeypatch):
    _patch_express(monkeypatch, app_module.MODEL_FALLBACK_NOTICE, None)
    s2, s3 = _run_express()
    assert s2["model_fallback_notice"] == app_module.MODEL_FALLBACK_NOTICE
    assert s3["model_fallback_notice"] == app_module.MODEL_FALLBACK_NOTICE


def test_express_both_stages_fell_back_shows_one_sentence(monkeypatch):
    _patch_express(monkeypatch, app_module.MODEL_FALLBACK_NOTICE, app_module.MODEL_FALLBACK_NOTICE)
    _, s3 = _run_express()
    assert s3["model_fallback_notice"] == app_module.MODEL_FALLBACK_NOTICE


def test_anthropic_payloads_have_no_notice_key(monkeypatch):
    _patch_express(monkeypatch, None, None)
    s2, s3 = _run_express()
    assert "model_fallback_notice" not in s2
    assert "model_fallback_notice" not in s3


def _step(monkeypatch, stage, notice):
    def fake_stream(_m, _t, _s, **_k):
        _k["run_state"].result = _wrapped(_payload()) if stage == 3 else "Stage 2 assessment."
        _k["run_state"].stop_reason = "end_turn"
        _k["run_state"].model_notice = notice
        yield 'data: {"chunk": "x"}\n\n'

    monkeypatch.setattr(app_module, "_stream_stage", fake_stream)
    response = app_module.app.test_client().post("/api/run-stage", json={
        "stage": stage, "active_lenses": [], "review_mode": "design",
        "history": [{"role": "assistant", "content": "Prior."}],
        "doc_type": "PAD", "document_type": "PAD", "instrument_type": "IPF",
        "temporal_context": {}, "regime_context": {},
    })
    return next(e for e in _decode_sse(response) if e.get("done"))


def test_step_payload_notice_only_when_fallback(monkeypatch):
    assert _step(monkeypatch, 2, app_module.MODEL_FALLBACK_NOTICE)["model_fallback_notice"] == (
        app_module.MODEL_FALLBACK_NOTICE)
    assert "model_fallback_notice" not in _step(monkeypatch, 2, None)
    assert "model_fallback_notice" not in _step(monkeypatch, 3, None)


def test_step_client_carries_stage2_notice_into_stage3_state():
    html = (app_module.Path(app_module.__file__).parent / "index.html"
            if hasattr(app_module, "Path") else None)
    from pathlib import Path
    src = (Path(app_module.__file__).parent / "index.html").read_text(encoding="utf-8")
    assert "if(stage===2)window.stage2ModelNotice=p.model_fallback_notice||''" in src
    assert "p.model_fallback_notice=window.stage2ModelNotice" in src
    assert html is None or html


def test_prose_repair_fallback_sets_notice(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    monkeypatch.delenv("FCV_STAGE3_PROSE_REPAIR", raising=False)
    client = _Client({OPUS})
    monkeypatch.setattr(app_module, "get_client", lambda: client)
    monkeypatch.setattr(app_module.stage3_prose, "listy_sections", lambda _t: ["x"])

    class _Resp:
        content = [type("B", (), {"text": "rewritten"})()]

    client.messages.create = lambda model, **kw: (
        (_ for _ in ()).throw(_rate_limit()) if model == OPUS else _Resp())
    monkeypatch.setattr(app_module.stage3_prose, "repair",
                        lambda text, call: (call("p"), {"repaired": True}))
    holder = {}
    list(app_module._stage3_prose_repair_events("text", "a1", holder))
    assert holder["text"] == "rewritten"
    assert holder["model_notice"] == app_module.MODEL_FALLBACK_NOTICE
    monkeypatch.setenv("FCV_LLM_PROVIDER", "anthropic")
    client.messages.create = lambda model, **kw: _Resp()
    holder = {}
    list(app_module._stage3_prose_repair_events("text", "a1", holder))
    assert "model_notice" not in holder


def test_reopen_on_opus_clears_notice(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    monkeypatch.setattr(app_module.time, "sleep", lambda _s: None)

    class _S:
        text_stream = iter(["a"])

        def get_final_message(self):
            return None

    calls = {"n": 0}

    def stream(model, **kw):
        calls["n"] += 1
        if calls["n"] == 1:      # Opus limited, Sonnet fallback then overloaded
            return _Ctx(model, model == OPUS)
        if calls["n"] == 2:
            raise anthropic.InternalServerError(
                "overloaded", response=httpx.Response(529, request=httpx.Request("POST", "https://x.invalid")),
                body=None)
        return type("C", (), {"__enter__": lambda self: _S(), "__exit__": lambda self, *a: False})()

    client = _Client(set())
    client.messages.stream = stream
    monkeypatch.setattr(app_module, "get_client", lambda: client)
    run = app_module.StageRunState()
    list(app_module._stream_stage(
        [{"role": "user", "content": "x"}], 10, 2, max_seconds=30, run_state=run))
    assert run.model_notice is None
