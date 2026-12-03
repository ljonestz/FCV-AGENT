"""Feedback report builder."""

import importlib.util
import json
from pathlib import Path

import openpyxl

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "20261203_feedback_report.py"
spec = importlib.util.spec_from_file_location("feedback_report", SCRIPT)
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


def _rec(rid, **over):
    rec = {
        "id": rid, "timestamp": "2026-12-03T00:00:00+00:00", "build": "b",
        "kind": "rating", "source": "button", "page": "home", "rating": 4,
        "rating_label": "Very", "problem_types": [], "description": "",
        "suggestion": "", "contact": False, "user": None, "run_context": {"mode": "express"},
    }
    rec.update(over)
    return rec


def _write(path, records, extra=""):
    path.write_text("".join(json.dumps(r) + "\n" for r in records) + extra, encoding="utf-8")


def test_build_report(tmp_path):
    arch = tmp_path / "arch"
    arch.mkdir()
    _write(arch / "20261201-000000_feedback.jsonl", [_rec("a"), _rec("b", rating=5, rating_label="Extremely")])
    _write(arch / "20261202-000000_feedback.jsonl", [
        _rec("b", rating=5, rating_label="Extremely"),
        _rec("c", kind="problem", rating=None, rating_label=None,
             problem_types=["Other", "Slow or stuck"], description="stuck"),
    ], extra="{broken\n")
    out = tmp_path / "out.xlsx"
    result = report.build_report(arch, out)
    assert result == {"responses": 3, "ratings": 2, "mean_rating": 4.5, "problems": 1}
    wb = openpyxl.load_workbook(out)
    assert wb.sheetnames == ["Responses", "Ratings", "Problems"]
    assert wb["Responses"].max_row == 4
    assert wb["Responses"].freeze_panes == "A2"
    assert wb["Responses"]["A1"].font.name == "Arial"
    assert wb["Problems"].max_row == 2
    ratings = {row[0].value: row[2].value for row in wb["Ratings"].iter_rows(min_row=2, max_row=6)}
    assert ratings == {1: 0, 2: 0, 3: 0, 4: 1, 5: 1}


def test_empty_archive(tmp_path):
    result = report.build_report(tmp_path, tmp_path / "o.xlsx")
    assert result == {"responses": 0, "ratings": 0, "mean_rating": None, "problems": 0}
    assert (tmp_path / "o.xlsx").exists()
