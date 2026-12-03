"""/health reports which LLM provider is active, and nothing secret."""

from types import SimpleNamespace

import pytest

import app as app_module

EXPECTED_KEYS = {
    "status", "build", "stage1_research_budget_s", "climate_verified_run_mode",
    "climate_research_mode", "fcv_research_model", "llm_provider", "feedback_enabled",
    "allow_internal_docs",
}


@pytest.mark.parametrize(
    ("configured", "expected"),
    [(None, "anthropic"), ("anthropic", "anthropic"), ("mai", "mai"), ("bogus", "invalid")],
)
def test_health_reports_llm_provider(monkeypatch, configured, expected):
    if configured is None:
        monkeypatch.delenv("FCV_LLM_PROVIDER", raising=False)
    else:
        monkeypatch.setenv("FCV_LLM_PROVIDER", configured)
    monkeypatch.setattr(
        app_module, "load_verified_climate_runtime", lambda: SimpleNamespace(mode="test")
    )
    body = app_module.app.test_client().get("/health").get_json()
    assert body["llm_provider"] == expected
    assert set(body) == EXPECTED_KEYS
