"""Regression tests for the feedback review fixes (2026-12-03)."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import openpyxl
import pytest

import app as app_module
from fcv_feedback import build_record
from feedback_store import FeedbackStore, spreadsheet_safe
from tests.test_posit_bundle import dp

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "20261203_feedback_report.py"
_spec = importlib.util.spec_from_file_location("feedback_report_fixes", SCRIPT)
report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(report)


def _problem(description):
    return {"kind": "problem", "source": "button", "page": "home",
            "description": description, "contact": False}


def test_control_characters_are_stripped():
    rec = build_record(_problem("Stage 2\x0bstuck\x00 here\nnext line"), user=None, build="b")
    assert rec["description"] == "Stage 2stuck here\nnext line"


def test_spreadsheet_safe_prefixes_formula_text():
    assert spreadsheet_safe('=HYPERLINK("http://x")') == '\'=HYPERLINK("http://x")'
    for lead in ("+1", "-1", "@x", "\tx", "\rx"):
        assert spreadsheet_safe(lead).startswith("'")
    assert spreadsheet_safe("plain text") == "plain text"
    assert spreadsheet_safe(4) == 4


def test_csv_export_neutralises_formulas(tmp_path):
    store = FeedbackStore(tmp_path / "f.jsonl")
    store.append(build_record(_problem("=WEBSERVICE(\"http://x\")"), user=None, build="b"))
    assert "'=WEBSERVICE" in store.export_csv()


def test_report_survives_illegal_characters_and_formulas(tmp_path):
    archive = tmp_path / "archive"
    archive.mkdir()
    rec = {"id": "r1", "timestamp": "2026-12-03T00:00:00+00:00", "build": "b",
           "kind": "problem", "source": "button", "page": "home", "rating": None,
           "rating_label": None, "problem_types": ["Other"],
           "description": "=1+1\x0b", "suggestion": "", "contact": False,
           "user": None, "run_context": {}}
    (archive / "a.jsonl").write_text(json.dumps(rec) + "\n", encoding="utf-8")
    out = tmp_path / "r.xlsx"
    report.build_report(archive, out)
    ws = openpyxl.load_workbook(out)["Problems"]
    values = [c.value for c in ws[2]]
    assert "'=1+1" in values


def test_deeply_nested_json_is_a_400(monkeypatch, tmp_path):
    monkeypatch.setenv("FCV_FEEDBACK_DIR", str(tmp_path))
    monkeypatch.setenv("FCV_FEEDBACK_ENABLED", "1")
    app_module._FEEDBACK_HITS.clear()
    monkeypatch.setattr(
        app_module, "load_verified_climate_runtime", lambda: SimpleNamespace(mode="test")
    )
    body = "[" * 100000 + "]" * 100000
    resp = app_module.app.test_client().post(
        "/api/feedback", data=body, content_type="application/json")
    assert resp.status_code == 400
    app_module._FEEDBACK_HITS.clear()


def test_deploy_refuses_without_feedback_admins(monkeypatch):
    monkeypatch.setattr(dp, "_registry_value", lambda name: "")
    monkeypatch.delenv("FCV_FEEDBACK_ADMINS", raising=False)
    monkeypatch.setattr(dp, "dirty_bundled_files", list)
    monkeypatch.setattr(dp, "resolve_server", lambda flag: "https://connect.example")
    monkeypatch.setattr(dp, "mai_environment", dict)
    monkeypatch.setattr(dp, "stage_bundle", lambda out: pytest.fail("must not stage"))
    with pytest.raises(dp.DeployError, match="FCV_FEEDBACK_ADMINS"):
        dp.main(["--deploy"])


def test_harvest_403_explains_admins(tmp_path):
    def send(method, url, *, headers, **kw):
        return SimpleNamespace(status_code=403, text="denied")

    with pytest.raises(dp.DeployError, match="FCV_FEEDBACK_ADMINS"):
        dp.harvest_feedback(send, "k", "https://c.example/app/", tmp_path,
                            now=__import__("datetime").datetime(2026, 12, 3))
