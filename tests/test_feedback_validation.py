"""Validation of feedback payloads."""

import re
from datetime import timezone

import pytest

from fcv_feedback import FeedbackError, build_record


def _rating(**over):
    payload = {
        "kind": "rating", "source": "results_strip", "page": "output", "rating": 4,
        "suggestion": " More country detail ", "contact": False,
        "run_context": {"mode": "express", "doc_type": "PAD", "file_name": "x.pdf"},
    }
    payload.update(over)
    return payload


def _problem(**over):
    payload = {
        "kind": "problem", "source": "button", "page": "home",
        "problem_types": ["Other"], "description": "It broke", "contact": False,
    }
    payload.update(over)
    return payload


def test_rating_record():
    rec = build_record(_rating(), user="jdoe", build="abc123")
    assert rec["rating"] == 4
    assert rec["rating_label"] == "Very"
    assert rec["suggestion"] == "More country detail"
    assert rec["user"] is None
    assert rec["run_context"] == {"mode": "express", "doc_type": "PAD"}
    assert rec["problem_types"] == []
    assert rec["build"] == "abc123"
    assert re.fullmatch(r"[0-9a-f-]{36}", rec["id"])
    assert rec["timestamp"].endswith("+00:00")


def test_problem_with_rating_rejected():
    with pytest.raises(FeedbackError):
        build_record(_problem(rating=3), user=None, build="b")


@pytest.mark.parametrize("bad", [None, 0, 6, "5", True, 4.0])
def test_bad_rating_values(bad):
    payload = _rating()
    if bad is None:
        del payload["rating"]
    else:
        payload["rating"] = bad
    with pytest.raises(FeedbackError):
        build_record(payload, user=None, build="b")


def test_rating_with_problem_fields_rejected():
    with pytest.raises(FeedbackError):
        build_record(_rating(problem_types=["Other"]), user=None, build="b")
    with pytest.raises(FeedbackError):
        build_record(_rating(description="x"), user=None, build="b")


def test_problem_types():
    with pytest.raises(FeedbackError):
        build_record(_problem(problem_types=["Other", "Bogus"]), user=None, build="b")
    rec = build_record(_problem(contact=True), user="jdoe", build="b")
    assert rec["user"] == "jdoe"
    assert rec["rating"] is None
    assert rec["rating_label"] is None


@pytest.mark.parametrize("field,value", [("kind", "other"), ("source", "x"), ("page", "x")])
def test_unknown_values(field, value):
    with pytest.raises(FeedbackError):
        build_record(_rating(**{field: value}), user=None, build="b")


def test_non_dict_payload():
    for payload in ([], "x", None, 5):
        with pytest.raises(FeedbackError):
            build_record(payload, user=None, build="b")


def test_long_text_truncated():
    rec = build_record(_problem(description="x" * 5000), user=None, build="b")
    assert len(rec["description"]) == 2000


def test_problem_needs_description_or_type():
    with pytest.raises(FeedbackError):
        build_record(_problem(problem_types=[], description="  "), user=None, build="b")
    rec = build_record(_problem(problem_types=["Other"], description=""), user=None, build="b")
    assert rec["description"] == ""


def test_run_context_values_capped_and_typed():
    rec = build_record(
        _rating(run_context={"mode": "m" * 500, "stage": 3, "run_id": "r1"}),
        user=None, build="b",
    )
    assert len(rec["run_context"]["mode"]) == 120
    assert "stage" not in rec["run_context"]
    assert rec["run_context"]["run_id"] == "r1"


def test_timestamp_injectable():
    from datetime import datetime
    now = datetime(2026, 12, 3, 1, 2, 3, tzinfo=timezone.utc)
    rec = build_record(_rating(), user=None, build="b", now=now)
    assert rec["timestamp"] == "2026-12-03T01:02:03+00:00"
