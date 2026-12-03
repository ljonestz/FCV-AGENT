"""JSONL feedback store."""

import csv
import io
import threading

from feedback_store import FeedbackStore, default_store


def _rec(i, **over):
    rec = {
        "id": f"id{i}", "timestamp": "2026-12-03T00:00:00+00:00", "build": "b",
        "kind": "rating", "source": "button", "page": "home", "rating": 4,
        "rating_label": "Very", "problem_types": [], "description": "",
        "suggestion": "", "contact": False, "user": None,
        "run_context": {"mode": "express"},
    }
    rec.update(over)
    return rec


def test_round_trip(tmp_path):
    store = FeedbackStore(tmp_path / "sub" / "f.jsonl")
    store.append(_rec(1))
    store.append(_rec(2))
    assert [r["id"] for r in store.read_all()] == ["id1", "id2"]


def test_read_all_missing_file(tmp_path):
    assert FeedbackStore(tmp_path / "none.jsonl").read_all() == []


def test_malformed_lines_skipped(tmp_path):
    path = tmp_path / "f.jsonl"
    store = FeedbackStore(path)
    store.append(_rec(1))
    with path.open("a", encoding="utf-8") as fh:
        fh.write("{not json\n\n")
    store.append(_rec(2))
    assert len(store.read_all()) == 2


def test_concurrent_appends(tmp_path):
    store = FeedbackStore(tmp_path / "f.jsonl")

    def work(t):
        for i in range(25):
            store.append(_rec(f"{t}-{i}", description="d" * 500))

    threads = [threading.Thread(target=work, args=(t,)) for t in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    lines = (tmp_path / "f.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 200
    assert len(store.read_all()) == 200


def test_export_csv(tmp_path):
    store = FeedbackStore(tmp_path / "f.jsonl")
    store.append(_rec(1))
    store.append(_rec(2, kind="problem", rating=None, rating_label=None,
                      problem_types=["Other", "Slow or stuck"]))
    rows = list(csv.DictReader(io.StringIO(store.export_csv())))
    assert len(rows) == 2
    assert "rating_label" in rows[0] and "run_mode" in rows[0]
    assert rows[0]["run_mode"] == "express"
    assert rows[1]["problem_types"] == "Other; Slow or stuck"


def test_export_csv_empty(tmp_path):
    out = FeedbackStore(tmp_path / "f.jsonl").export_csv()
    assert "rating_label" in out.splitlines()[0]


def test_default_store_env(tmp_path, monkeypatch):
    monkeypatch.setenv("FCV_FEEDBACK_DIR", str(tmp_path))
    assert default_store().path == tmp_path / "feedback.jsonl"
