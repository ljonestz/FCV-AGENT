"""Feedback harvest and flag handling in the Posit deploy script."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from tests.test_posit_bundle import MAI, SHA, FakeTransport, _tiny_bundle, dp

NOW = datetime(2026, 12, 3, 9, 8, 7, tzinfo=timezone.utc)
KEY = "secret-test-key"
CONTENT_URL = "https://x/content/g/"
EXPORT_URL = CONTENT_URL + "api/feedback/export?format=jsonl"


class TextResponse:
    def __init__(self, status, text=""):
        self.status_code = status
        self.text = text


def _sender(status, text="", seen=None):
    def send(method, url, *, headers, **kw):
        if seen is not None:
            seen.append((method, url, headers))
        return TextResponse(status, text)

    return send


def test_harvest_writes_dated_file(tmp_path):
    body = '{"id": "a"}\n{"id": "b"}\n'
    seen = []
    out = dp.harvest_feedback(_sender(200, body, seen), KEY, CONTENT_URL, tmp_path / "arch", now=NOW)
    assert out == tmp_path / "arch" / "20261203-090807_feedback.jsonl"
    assert out.read_bytes() == body.encode("utf-8")
    assert seen == [("GET", EXPORT_URL, {"Authorization": "Key " + KEY})]


def test_harvest_empty_body_writes_nothing(tmp_path):
    assert dp.harvest_feedback(_sender(200, ""), KEY, CONTENT_URL, tmp_path / "arch", now=NOW) is None
    assert not (tmp_path / "arch").exists()


def test_harvest_404_is_skipped(tmp_path):
    assert dp.harvest_feedback(_sender(404, "nope"), KEY, CONTENT_URL, tmp_path, now=NOW) is None
    assert list(tmp_path.iterdir()) == []


def test_harvest_failure_message_has_no_key_or_body(tmp_path):
    with pytest.raises(RuntimeError) as exc:
        dp.harvest_feedback(_sender(500, "body " + KEY), KEY, CONTENT_URL, tmp_path, now=NOW)
    assert str(exc.value) == "feedback harvest failed: HTTP 500"
    assert KEY not in str(exc.value)


class HarvestTransport(FakeTransport):
    def __init__(self, *a, export_status=200, **kw):
        super().__init__(*a, **kw)
        self.export_status = export_status

    def __call__(self, method, url, *, headers, **kw):
        if url == EXPORT_URL:
            self.calls.append((method, "EXPORT", None, None, False))
            return TextResponse(self.export_status, '{"id": "a"}\n')
        return super().__call__(method, url, headers=headers, **kw)


def _deploy(t, tmp_path, **kw):
    return dp.deploy(_tiny_bundle(tmp_path / "b"), server="https://connect.example",
                     api_key=KEY, build_commit=SHA, mai_config=MAI, transport=t,
                     poll_interval=0, **kw)


def _bundle_dir(tmp_path):
    (tmp_path / "b").mkdir(exist_ok=True)


def test_harvest_runs_before_upload_when_content_exists(tmp_path):
    _bundle_dir(tmp_path)
    t = HarvestTransport(existing=[{"guid": "old-guid", "name": "fcv-screener",
                                    "access_type": "logged_in"}])
    _deploy(t, tmp_path, feedback_archive=tmp_path / "arch", now=NOW)
    order = [c[1] for c in t.calls]
    assert "EXPORT" in order
    assert order.index("EXPORT") < order.index("/v1/content/old-guid/bundles")
    assert (tmp_path / "arch" / "20261203-090807_feedback.jsonl").exists()


def test_harvest_not_called_when_content_is_created(tmp_path):
    _bundle_dir(tmp_path)
    t = HarvestTransport()
    _deploy(t, tmp_path, feedback_archive=tmp_path / "arch", now=NOW)
    assert "EXPORT" not in [c[1] for c in t.calls]


def test_harvest_failure_aborts_before_upload(tmp_path):
    _bundle_dir(tmp_path)
    t = HarvestTransport(existing=[{"guid": "old-guid", "name": "fcv-screener",
                                    "access_type": "logged_in"}], export_status=500)
    with pytest.raises(RuntimeError, match="HTTP 500"):
        _deploy(t, tmp_path, feedback_archive=tmp_path / "arch", now=NOW)
    assert not any(c[1].endswith("/bundles") for c in t.calls)


def test_no_archive_means_no_harvest(tmp_path):
    _bundle_dir(tmp_path)
    t = HarvestTransport(existing=[{"guid": "old-guid", "name": "fcv-screener",
                                    "access_type": "logged_in"}])
    _deploy(t, tmp_path)
    assert "EXPORT" not in [c[1] for c in t.calls]


def test_environment_enables_feedback_and_pushes_admins(tmp_path):
    assert dp.ENVIRONMENT["FCV_FEEDBACK_ENABLED"] == "1"
    _bundle_dir(tmp_path)
    t = HarvestTransport()
    _deploy(t, tmp_path, feedback_admins="owner1,owner2")
    env = next(c for c in t.calls if c[0] == "PATCH" and c[1].endswith("/environment"))
    values = {e["name"]: e["value"] for e in env[3]}
    assert values["FCV_FEEDBACK_ENABLED"] == "1"
    assert values["FCV_FEEDBACK_ADMINS"] == "owner1,owner2"


def test_admins_omitted_when_unset(tmp_path):
    _bundle_dir(tmp_path)
    t = HarvestTransport()
    _deploy(t, tmp_path)
    env = next(c for c in t.calls if c[0] == "PATCH" and c[1].endswith("/environment"))
    assert "FCV_FEEDBACK_ADMINS" not in {e["name"] for e in env[3]}


def test_archive_default_and_cli_flags():
    assert dp.FEEDBACK_ARCHIVE_DEFAULT == (
        Path.home() / "OneDrive - WBG" / "fcv-project-screener" / "feedback")


def test_main_passes_archive_and_skip_flag(monkeypatch, tmp_path):
    calls = {}
    monkeypatch.setattr(dp, "_registry_value", lambda name: "")
    monkeypatch.setattr(dp, "dirty_bundled_files", list)
    monkeypatch.setattr(dp, "stage_bundle", lambda out: tmp_path)
    monkeypatch.setattr(dp, "head_commit", lambda: SHA)
    monkeypatch.setattr(dp, "read_api_key", lambda: KEY)
    monkeypatch.setattr(dp, "mai_environment", lambda: MAI)
    monkeypatch.setenv("POSIT_CONNECT_SERVER", "https://connect.example")
    monkeypatch.setenv("FCV_FEEDBACK_ADMINS", "owner1")
    monkeypatch.setattr(dp, "deploy", lambda bundle, **kw: calls.update(kw) or "g")
    dp.main(["--deploy", "--feedback-archive", str(tmp_path / "arch")])
    assert calls["feedback_archive"] == tmp_path / "arch"
    assert calls["feedback_admins"] == "owner1"
    dp.main(["--deploy", "--skip-feedback-harvest"])
    assert calls["feedback_archive"] is None
    dp.main(["--deploy"])
    assert calls["feedback_archive"] == dp.FEEDBACK_ARCHIVE_DEFAULT


def test_main_warns_when_admins_unset(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(dp, "_registry_value", lambda name: "")
    monkeypatch.setattr(dp, "dirty_bundled_files", list)
    monkeypatch.setattr(dp, "stage_bundle", lambda out: tmp_path)
    monkeypatch.setattr(dp, "head_commit", lambda: SHA)
    monkeypatch.setattr(dp, "read_api_key", lambda: KEY)
    monkeypatch.setattr(dp, "mai_environment", lambda: MAI)
    monkeypatch.setenv("POSIT_CONNECT_SERVER", "https://connect.example")
    monkeypatch.delenv("FCV_FEEDBACK_ADMINS", raising=False)
    monkeypatch.setattr(dp, "deploy", lambda bundle, **kw: "g")
    dp.main(["--deploy", "--skip-feedback-harvest"])
    assert "FCV_FEEDBACK_ADMINS" in capsys.readouterr().out
