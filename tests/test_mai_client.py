
import anthropic
import httpx
import pytest

import mai_client


FAKE_BASE = "https://mai.example.worldbank.org/maifactory"
FAKE_TEAM = "TEAM-TEST"
FAKE_GUID = "00000000-0000-0000-0000-000000000000"
MAI_VARS = ("MAI_BASE_URL", "MAI_TEAM_NAME", "MAI_OAUTH_INTEGRATION_GUID")


def _mai_env(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    monkeypatch.setenv("MAI_BASE_URL", FAKE_BASE)
    monkeypatch.setenv("MAI_TEAM_NAME", FAKE_TEAM)
    monkeypatch.setenv("MAI_OAUTH_INTEGRATION_GUID", FAKE_GUID)


def _install_transport(monkeypatch, tokens, seen):
    """Route the factory's httpx.Client through a MockTransport."""
    real_client = httpx.Client

    class MockedClient(real_client):
        def __init__(self, *args, **kwargs):
            kwargs["transport"] = httpx.MockTransport(handler)
            super().__init__(*args, **kwargs)
    token_iter = iter(tokens)
    monkeypatch.setattr(mai_client, "mai_token_provider", lambda: (lambda: next(token_iter)))

    def handler(request):
        seen.append(request)
        return httpx.Response(
            200,
            json={
                "id": "msg_1",
                "type": "message",
                "role": "assistant",
                "model": "m",
                "content": [{"type": "text", "text": "ok"}],
                "stop_reason": "end_turn",
                "stop_sequence": None,
                "usage": {"input_tokens": 1, "output_tokens": 1},
            },
        )

    monkeypatch.setattr(mai_client.httpx, "Client", MockedClient)


def _call(client, model="claude-haiku-5-5"):
    return client.messages.create(
        model=model, max_tokens=5, messages=[{"role": "user", "content": "hi"}]
    )


def test_provider_defaults_to_anthropic(monkeypatch):
    monkeypatch.delenv("FCV_LLM_PROVIDER", raising=False)
    assert mai_client.llm_provider() == "anthropic"


def test_provider_rejects_unknown_value(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "bogus")
    with pytest.raises(ValueError):
        mai_client.llm_provider()


def test_bedrock_model_id():
    assert mai_client.bedrock_model_id("claude-opus-5-5") == "us.anthropic.claude-opus-5-5"
    assert (
        mai_client.bedrock_model_id("us.anthropic.claude-opus-5-5")
        == "us.anthropic.claude-opus-5-5"
    )


def test_mai_request_uses_bearer_and_team_headers(monkeypatch):
    _mai_env(monkeypatch)
    seen = []
    _install_transport(monkeypatch, ["tok-1"], seen)
    client = mai_client.make_anthropic_client(timeout=httpx.Timeout(10.0))
    _call(client)
    req = seen[0]
    assert req.headers["Authorization"] == "Bearer tok-1"
    assert req.headers["x-team-name"] == FAKE_TEAM
    assert req.headers["x-source-type"] == "job"
    assert not [h for h in req.headers if h.lower().startswith("x-amz")]


def test_mai_request_rewrites_model_path(monkeypatch):
    _mai_env(monkeypatch)
    seen = []
    _install_transport(monkeypatch, ["tok-1"], seen)
    client = mai_client.make_anthropic_client(timeout=httpx.Timeout(10.0))
    _call(client)
    url = str(seen[0].url)
    assert url.startswith(FAKE_BASE + "/bedrock/")
    assert url.endswith("/bedrock/model/us.anthropic.claude-haiku-5-5/invoke")


def test_token_fetched_per_request(monkeypatch):
    _mai_env(monkeypatch)
    seen = []
    _install_transport(monkeypatch, ["tok-1", "tok-2"], seen)
    client = mai_client.make_anthropic_client(timeout=httpx.Timeout(10.0))
    _call(client)
    _call(client)
    assert [r.headers["Authorization"] for r in seen] == ["Bearer tok-1", "Bearer tok-2"]


def test_token_provider_unavailable_without_posit_or_desktop(monkeypatch):
    _mai_env(monkeypatch)
    monkeypatch.delenv("MAI_LOCAL_DESKTOP_TOKEN", raising=False)
    monkeypatch.delenv("CONNECT_SERVER", raising=False)
    provider = mai_client.mai_token_provider()
    with pytest.raises(mai_client.MaiUnavailable) as exc:
        provider()
    assert "tok" not in str(exc.value).lower().replace("token", "")


def test_anthropic_provider_unchanged(monkeypatch):
    monkeypatch.delenv("FCV_LLM_PROVIDER", raising=False)
    monkeypatch.delenv("FCV_PILOT_BUDGET_MICROUSD", raising=False)
    monkeypatch.delenv("FCV_PILOT_BUDGET_DB", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    client = mai_client.make_anthropic_client(timeout=httpx.Timeout(10.0), max_retries=0)
    assert type(client) is anthropic.Anthropic
    assert client.max_retries == 0


def test_anthropic_provider_applies_pilot_http_client(monkeypatch, tmp_path):
    monkeypatch.delenv("FCV_LLM_PROVIDER", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("FCV_PILOT_BUDGET_MICROUSD", "1000000")
    monkeypatch.setenv("FCV_PILOT_BUDGET_DB", str(tmp_path / "b.db"))
    client = mai_client.make_anthropic_client(timeout=httpx.Timeout(10.0))
    assert client._client.event_hooks["request"]


def test_pilot_http_client_empty_under_mai(monkeypatch, tmp_path):
    from pilot_spend_guard import pilot_http_client

    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    monkeypatch.setenv("FCV_PILOT_BUDGET_MICROUSD", "1000000")
    monkeypatch.setenv("FCV_PILOT_BUDGET_DB", str(tmp_path / "b.db"))
    assert pilot_http_client() == {}


def test_posit_token_failure_logs_cause_without_secrets(monkeypatch, caplog):
    import sys
    import types

    class Boom(Exception):
        pass

    class FakeClient:
        def __init__(self):
            raise Boom("Invalid value for 'CONNECT_API_KEY': Must be a non-empty string.")

    fake_connect = types.ModuleType("posit.connect")
    fake_connect.Client = FakeClient
    monkeypatch.setitem(sys.modules, "posit", types.ModuleType("posit"))
    monkeypatch.setitem(sys.modules, "posit.connect", fake_connect)
    monkeypatch.setenv("CONNECT_CONTENT_SESSION_TOKEN", "session-secret-value")
    monkeypatch.delenv("CONNECT_API_KEY", raising=False)
    with caplog.at_level("WARNING", logger="mai_client"), pytest.raises(mai_client.MaiUnavailable):
        mai_client._posit_token("guid-1")
    text = caplog.text
    assert "Boom" in text
    assert "http_status=None" in text
    assert "api_key_set=False" in text
    assert "session_token_set=True" in text
    assert "session-secret-value" not in text


def test_posit_token_keeps_client_alive_for_weakref_oauth(monkeypatch):
    """posit-sdk's oauth resource holds only a weak reference to its Client."""
    import sys
    import types
    import weakref

    class FakeOAuth:
        def __init__(self, client):
            self._client = weakref.proxy(client)

        def get_content_credentials(self, audience=None):
            return {"access_token": self._client.token_for(audience)}

    class FakeClient:
        def token_for(self, audience):
            return f"tok-{audience}"

        @property
        def oauth(self):
            return FakeOAuth(self)

    fake_connect = types.ModuleType("posit.connect")
    fake_connect.Client = FakeClient
    monkeypatch.setitem(sys.modules, "posit", types.ModuleType("posit"))
    monkeypatch.setitem(sys.modules, "posit.connect", fake_connect)
    assert mai_client._posit_token("guid-1") == "tok-guid-1"


def test_posit_token_failure_masks_token_shaped_text(monkeypatch, caplog):
    import sys
    import types

    secret = "eyJhbGciOiJSUzI1NiJ9" + "x" * 60

    class ClientError(Exception):
        http_status = 401

    class FakeClient:
        def __init__(self):
            raise ClientError(f"exchange rejected for subject {secret} at audience")

    fake_connect = types.ModuleType("posit.connect")
    fake_connect.Client = FakeClient
    monkeypatch.setitem(sys.modules, "posit", types.ModuleType("posit"))
    monkeypatch.setitem(sys.modules, "posit.connect", fake_connect)
    with caplog.at_level("DEBUG", logger="mai_client"), pytest.raises(mai_client.MaiUnavailable):
        mai_client._posit_token("guid-1")
    warnings = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    debug = [r.getMessage() for r in caplog.records if r.levelname == "DEBUG"]
    assert warnings and "ClientError" in warnings[0] and "http_status=401" in warnings[0]
    assert all(secret not in m and "exchange rejected" not in m for m in warnings)
    assert debug and "exchange rejected" in debug[0] and "[masked]" in debug[0]
    assert secret not in caplog.text


def test_with_options_keeps_mai_auth_and_model_path(monkeypatch):
    # AnthropicBedrock.copy() passes http_client=None, which dropped the mAI
    # request hook: the climate verified pipeline (with_options per call) then
    # sent no bearer and a bare model path, and mAI answered 401.
    _mai_env(monkeypatch)
    seen = []
    _install_transport(monkeypatch, ["tok-1", "tok-2"], seen)
    client = mai_client.make_anthropic_client(timeout=httpx.Timeout(10.0))
    configured = client.with_options(timeout=5, max_retries=0)
    _call(configured, model="claude-sonnet-5-5")
    assert len(seen) == 1
    req = seen[0]
    assert req.headers["Authorization"] == "Bearer tok-1"
    assert str(req.url).endswith("/bedrock/model/us.anthropic.claude-sonnet-5-5/invoke")
    assert configured.timeout == 5
    assert configured.max_retries == 0


def test_no_internal_mai_identifiers_hardcoded():
    for name in ("DEFAULT_MAI_BASE_URL", "DEFAULT_TEAM_NAME", "DEFAULT_OAUTH_GUID"):
        assert not hasattr(mai_client, name)


@pytest.mark.parametrize("missing", MAI_VARS)
def test_mai_client_requires_each_setting_from_env(monkeypatch, missing):
    _mai_env(monkeypatch)
    monkeypatch.delenv(missing)
    with pytest.raises(mai_client.MaiUnavailable) as exc:
        mai_client.make_anthropic_client(timeout=httpx.Timeout(10.0))
    message = str(exc.value)
    assert missing in message
    for value in (FAKE_BASE, FAKE_TEAM, FAKE_GUID):
        assert value not in message


def test_mai_client_names_all_missing_settings(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    for name in MAI_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("MAI_TEAM_NAME", "   ")
    with pytest.raises(mai_client.MaiUnavailable) as exc:
        mai_client.mai_settings()
    assert all(name in str(exc.value) for name in MAI_VARS)


def test_anthropic_provider_ignores_missing_mai_settings(monkeypatch):
    monkeypatch.delenv("FCV_LLM_PROVIDER", raising=False)
    for name in MAI_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    client = mai_client.make_anthropic_client(timeout=httpx.Timeout(10.0), max_retries=0)
    assert type(client) is anthropic.Anthropic
