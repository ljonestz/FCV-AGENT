"""Feedback routes: gating, validation, rate limit, export permissions."""

import json
import logging
from types import SimpleNamespace

import pytest

import app as app_module

RATING = {"kind": "rating", "source": "results_strip", "page": "output", "rating": 5}


def _hdr(user):
    return {"RStudio-Connect-Credentials": json.dumps({"user": user})}


@pytest.fixture(autouse=True)
def _clean(monkeypatch, tmp_path):
    monkeypatch.setenv("FCV_FEEDBACK_DIR", str(tmp_path))
    monkeypatch.delenv("FCV_FEEDBACK_ENABLED", raising=False)
    monkeypatch.delenv("CONNECT_SERVER", raising=False)
    monkeypatch.delenv("FCV_FEEDBACK_ADMINS", raising=False)
    app_module._FEEDBACK_HITS.clear()
    monkeypatch.setattr(
        app_module, "load_verified_climate_runtime", lambda: SimpleNamespace(mode="test")
    )
    yield
    app_module._FEEDBACK_HITS.clear()


@pytest.fixture
def client():
    return app_module.app.test_client()


@pytest.fixture
def enabled(monkeypatch):
    monkeypatch.setenv("FCV_FEEDBACK_ENABLED", "1")


def test_disabled(client):
    assert client.get("/api/feedback/status").get_json() == {"enabled": False}
    assert client.post("/api/feedback", json=RATING).status_code == 404
    assert client.get("/api/feedback/export").status_code == 404


@pytest.mark.parametrize("value", ["1", "true", "YES", " Yes "])
def test_enabled_values(client, monkeypatch, value):
    monkeypatch.setenv("FCV_FEEDBACK_ENABLED", value)
    assert client.get("/api/feedback/status").get_json() == {"enabled": True}


def test_valid_rating_stored_and_logged(client, enabled, tmp_path, caplog):
    with caplog.at_level(logging.INFO, logger=app_module.app.logger.name):
        resp = client.post("/api/feedback", json={**RATING, "contact": True}, headers=_hdr("jdoe"))
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["ok"] is True and body["id"]
    lines = (tmp_path / "feedback.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    stored = json.loads(lines[0])
    assert stored["build"] == app_module.BUILD_MARKER
    assert stored["user"] == "jdoe"
    logged = [r.getMessage() for r in caplog.records if "[Feedback]" in r.getMessage()]
    assert len(logged) == 1
    assert "jdoe" not in logged[0]
    assert '"user"' not in logged[0]


def test_bad_payloads(client, enabled):
    bad = {"kind": "problem", "source": "button", "page": "home", "rating": 3,
           "description": "x"}
    resp = client.post("/api/feedback", json=bad)
    assert resp.status_code == 400
    assert resp.get_json()["ok"] is False
    assert client.post("/api/feedback", data="nope",
                       content_type="text/plain").status_code == 400
    assert client.post("/api/feedback", json=[1, 2]).status_code == 400


def test_store_failure_still_201(client, enabled, monkeypatch, caplog):
    class Broken:
        def append(self, record):
            raise OSError("disk full")

    monkeypatch.setattr(app_module, "default_feedback_store", lambda: Broken())
    with caplog.at_level(logging.INFO, logger=app_module.app.logger.name):
        resp = client.post("/api/feedback", json=RATING)
    assert resp.status_code == 201
    assert any("[Feedback]" in r.getMessage() for r in caplog.records)


def test_rate_limit(client, enabled):
    for _ in range(20):
        assert client.post("/api/feedback", json=RATING, headers=_hdr("u1")).status_code == 201
    resp = client.post("/api/feedback", json=RATING, headers=_hdr("u1"))
    assert resp.status_code == 429
    assert resp.get_json() == {
        "ok": False, "error": "Too many submissions. Please try again later."}
    assert client.post("/api/feedback", json=RATING, headers=_hdr("u2")).status_code == 201


def test_export_forbidden_without_connect(client, enabled, monkeypatch):
    monkeypatch.setenv("FCV_FEEDBACK_ADMINS", "owner1")
    assert client.get("/api/feedback/export", headers=_hdr("owner1")).status_code == 403


def test_export_permissions_on_connect(client, enabled, monkeypatch):
    monkeypatch.setenv("CONNECT_SERVER", "https://connect.invalid/")
    monkeypatch.setenv("FCV_FEEDBACK_ADMINS", "owner1, owner2")
    client.post("/api/feedback", json=RATING)
    ok = client.get("/api/feedback/export?format=csv", headers=_hdr("owner2"))
    assert ok.status_code == 200
    assert ok.mimetype == "text/csv"
    assert "feedback.csv" in ok.headers["Content-Disposition"]
    assert "Extremely" in ok.get_data(as_text=True)
    nd = client.get("/api/feedback/export?format=jsonl", headers=_hdr("owner1"))
    assert nd.status_code == 200 and nd.mimetype == "application/x-ndjson"
    assert client.get("/api/feedback/export", headers=_hdr("someone")).status_code == 403
    assert client.get("/api/feedback/export").status_code == 403
    bad = {"RStudio-Connect-Credentials": "not json"}
    assert client.get("/api/feedback/export", headers=bad).status_code == 403


def test_export_empty_store_is_200(client, enabled, monkeypatch):
    monkeypatch.setenv("CONNECT_SERVER", "https://connect.invalid/")
    monkeypatch.setenv("FCV_FEEDBACK_ADMINS", "owner1")
    resp = client.get("/api/feedback/export", headers=_hdr("owner1"))
    assert resp.status_code == 200
    assert resp.get_data(as_text=True) == ""


def test_health_reports_feedback_enabled(client, enabled):
    assert client.get("/health").get_json()["feedback_enabled"] is True
