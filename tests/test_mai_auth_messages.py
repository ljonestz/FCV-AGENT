"""mAI authorisation failures get one clear owner-facing message and no retry."""

import anthropic
import httpx

import app as app_module
from mai_client import MaiUnavailable

MAI_AUTH = "The internal AI service could not authorise this app. Please contact the app owner."
_REQ = httpx.Request("POST", "https://example.invalid/v1/messages")


def _conn_error_from_mai():
    try:
        try:
            raise MaiUnavailable("Posit Connect mAI OAuth credentials are unavailable.")
        except MaiUnavailable as inner:
            raise anthropic.APIConnectionError(request=_REQ) from inner
    except anthropic.APIConnectionError as exc:
        return exc


def _auth_error():
    return anthropic.AuthenticationError(
        "unauthorised", response=httpx.Response(401, request=_REQ), body=None
    )


def test_connection_error_caused_by_mai_unavailable(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    exc = _conn_error_from_mai()
    assert app_module.MAI_AUTH_FAILURE_MESSAGE == MAI_AUTH
    assert app_module._is_transient_stream_error(exc) is False
    assert app_module._transient_stream_user_message(exc) == MAI_AUTH


def test_authentication_error_under_mai(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    exc = _auth_error()
    assert app_module._is_transient_stream_error(exc) is False
    assert app_module._transient_stream_user_message(exc) == MAI_AUTH


def test_anthropic_provider_messages_unchanged(monkeypatch):
    monkeypatch.delenv("FCV_LLM_PROVIDER", raising=False)
    auth = _auth_error()
    assert app_module._transient_stream_user_message(auth) == str(auth)
    plain_conn = anthropic.APIConnectionError(request=_REQ)
    assert app_module._is_transient_stream_error(plain_conn) is True
    assert "temporarily overloaded" in app_module._transient_stream_user_message(plain_conn)


def test_plain_connection_error_under_mai_still_transient(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    plain_conn = anthropic.APIConnectionError(request=_REQ)
    assert app_module._is_transient_stream_error(plain_conn) is True


def test_stream_stage_does_not_retry_mai_auth_failure(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    calls = {"n": 0}

    class _Client:
        class messages:  # noqa: N801
            @staticmethod
            def stream(**_kw):
                calls["n"] += 1
                raise _conn_error_from_mai()

    monkeypatch.setattr(app_module, "get_client", lambda: _Client())
    monkeypatch.setattr(app_module.time, "sleep", lambda *_a: None)
    run = app_module.StageRunState()
    gen = app_module._stream_stage([{"role": "user", "content": "x"}], 10, 1, max_seconds=30, run_state=run)
    try:
        list(gen)
        raise AssertionError("expected failure")
    except Exception as exc:  # noqa: BLE001
        assert str(exc) == MAI_AUTH
    assert calls["n"] == 1


def _followon(client_factory, monkeypatch):
    monkeypatch.setattr(app_module, "get_client", client_factory)
    resp = app_module.app.test_client().post(
        "/api/run-followon", json={"messages": [{"role": "user", "content": "hi"}]}
    )
    return resp.get_data(as_text=True)


def _raising_client(exc):
    class _C:
        class messages:  # noqa: N801
            @staticmethod
            def stream(**_kw):
                raise exc

    return lambda: _C()


def test_route_auth_errors_under_mai_use_owner_message(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    for exc in (_auth_error(), _conn_error_from_mai()):
        body = _followon(_raising_client(exc), monkeypatch)
        assert MAI_AUTH in body and "Invalid API key" not in body


def test_route_auth_error_under_anthropic_unchanged(monkeypatch):
    monkeypatch.delenv("FCV_LLM_PROVIDER", raising=False)
    body = _followon(_raising_client(_auth_error()), monkeypatch)
    assert "Invalid API key." in body and MAI_AUTH not in body
