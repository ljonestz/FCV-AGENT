"""Tests for the Posit Connect bundle staging and deploy script.

stage_bundle runs against the real repository (allowlist + pinned country
bank). deploy is exercised with a fake HTTP transport: no network.
"""
from __future__ import annotations

import fnmatch
import importlib.util
import io
import json
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "20261202_deploy_posit.py"
BANK_INDEX = "data/climate-fcv-country-bank/releases/current/runtime.json"
SHA = "0123456789abcdef0123456789abcdef01234567"
FAKE_GUID = "00000000-0000-0000-0000-000000000000"
MAI = {
    "MAI_BASE_URL": "https://mai.example.worldbank.org/maifactory",
    "MAI_TEAM_NAME": "TEAM-TEST",
    "MAI_OAUTH_INTEGRATION_GUID": FAKE_GUID,
}


def _load():
    spec = importlib.util.spec_from_file_location("deploy_posit", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


dp = _load()


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    return dp.stage_bundle(tmp_path_factory.mktemp("bundle"))


def _files(bundle_dir: Path) -> list[str]:
    return sorted(
        p.relative_to(bundle_dir).as_posix() for p in bundle_dir.rglob("*") if p.is_file()
    )


def test_bundle_contains_entrypoint_manifest_and_bank(bundle):
    files = _files(bundle)
    for required in (
        "connect_app.py",
        "app.py",
        "country_programme_context.py",
        "mai_client.py",
        "index.html",
        "requirements.txt",
        "manifest.json",
        BANK_INDEX,
        "sector_cards/cards.yaml",
        "sector_lenses/modules/climate/manifest.yaml",
        "static/fcv_readout.js",
        "logo/fcv_screener_mark_white.png",
    ):
        assert required in files, required


def test_bundle_excludes_secrets_scratch_and_documents(bundle):
    files = _files(bundle)
    banned = (
        ".env*", "*/.env*", "*.key", "credentials*", "*/credentials*",
        "*.docx", "*.pdf", ".tmp*", "*/.tmp*", ".task4_*", "*.patch",
    )
    for path in files:
        name = path.rsplit("/", 1)[-1]
        for pattern in banned:
            assert not fnmatch.fnmatch(path, pattern), path
            assert not fnmatch.fnmatch(name, pattern), path
        top = path.split("/", 1)[0]
        assert top not in {
            "tests", "output", "docs", ".superpowers", ".playwright-mcp",
            ".git", ".github", "scripts", "test_documents", "app_feedback",
        }, path
        assert "/.git/" not in f"/{path}" and not path.endswith(".git"), path
    # Only the bank's runtime release, never its tests, scripts or reviews.
    bank_files = [p for p in files if p.startswith("data/")]
    assert bank_files == [BANK_INDEX]


def test_bank_index_matches_pinned_submodule_release(bundle):
    release = json.loads((bundle / BANK_INDEX).read_text(encoding="utf-8"))
    assert release.get("content_version")
    assert release.get("countries")


def test_manifest_shape_checksums_and_no_secret_values(bundle):
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["metadata"]["appmode"] == "python-api"
    assert manifest["metadata"]["entrypoint"] == "connect_app:app"
    assert manifest["python"]["version"] == "3.11.9"
    assert manifest["python"]["package_manager"]["package_file"] == "requirements.txt"
    listed = set(manifest["files"])
    assert listed == set(_files(bundle)) - {"manifest.json"}
    text = json.dumps(manifest).lower()
    for marker in ("api_key", "apikey", "secret", "password", "token", "bearer", "sk-ant"):
        assert marker not in text, marker
    assert "environment" not in manifest


def test_tarball_has_relative_names_only(bundle):
    data = dp.make_tarball(bundle)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        names = tar.getnames()
    assert "manifest.json" in names
    assert all(not n.startswith(("/", "..")) and ":" not in n for n in names)


# ── deploy() with a fake transport ──────────────────────────────────────────


class FakeResponse:
    def __init__(self, status, payload=None):
        self.status_code = status
        self._payload = payload
        self.text = json.dumps(payload) if payload is not None else ""

    def json(self):
        return self._payload


class FakeTransport:
    def __init__(self, existing=None):
        self.calls = []
        self.existing = existing or []
        self.task_polls = 0
        self.active_bundle = None
        self.associations = []
        self.vanity = None
        self.env_names = set()
        self.env_values = {}
        self.env_status = 204
        self.store_env = True

    def __call__(self, method, url, *, headers, params=None, json=None, content=None):
        if "/__api__" not in url:
            assert headers["Authorization"] == "Key secret-test-key"
            assert url == "https://x/content/g/health"
            self.calls.append((method, "HEALTH", None, None, False))
            return FakeResponse(200, {
                "status": "ok",
                "build": self.env_values.get("FCV_BUILD_COMMIT", "dev")[:12],
                "climate_research_mode": self.env_values.get("CLIMATE_RESEARCH_MODE", "live"),
                "llm_provider": self.env_values.get("FCV_LLM_PROVIDER", "anthropic"),
            })
        path = url.split("/__api__", 1)[1]
        self.calls.append((method, path, params, json, content is not None))
        assert headers["Authorization"] == "Key secret-test-key"
        if method == "GET" and path == "/v1/content":
            return FakeResponse(200, self.existing)
        if method == "POST" and path == "/v1/content":
            return FakeResponse(200, {"guid": "new-guid", "name": json["name"]})
        if path.endswith("/environment"):
            if method == "PATCH":
                if self.store_env:
                    self.env_names |= {e["name"] for e in json}
                    self.env_values.update({e["name"]: e["value"] for e in json})
                return FakeResponse(self.env_status)
            return FakeResponse(200, sorted(self.env_names))
        if method == "PATCH" and path.startswith("/v1/content/"):
            return FakeResponse(200, {"guid": path.rsplit("/", 1)[1]})
        if path.endswith("/oauth/integrations/associations"):
            if method == "PUT":
                self.associations = json
                return FakeResponse(204)
            return FakeResponse(200, self.associations)
        if path.endswith("/vanity"):
            if method == "PUT":
                self.vanity = json["path"]
                return FakeResponse(200, {"path": json["path"]})
            return FakeResponse(404, {"code": 17})
        if method == "POST" and path.endswith("/bundles"):
            return FakeResponse(200, {"id": "77"})
        if method == "POST" and path.endswith("/deploy"):
            if json.get("activate", True):
                self.active_bundle = json["bundle_id"]
            return FakeResponse(202, {"task_id": f"task-{len(self.calls)}"})
        if method == "GET" and path.startswith("/v1/tasks/"):
            self.task_polls += 1
            return FakeResponse(200, {"finished": True, "code": 0, "error": "", "output": ["ok"], "last": 1})
        if method == "GET" and path.startswith("/v1/content/"):
            return FakeResponse(200, {"guid": path.rsplit("/", 1)[1], "bundle_id": self.active_bundle,
                                      "content_url": "https://x/content/g/"})
        raise AssertionError(f"unexpected {method} {path}")


def _tiny_bundle(tmp_path):
    (tmp_path / "manifest.json").write_text("{}", encoding="utf-8")
    return tmp_path


def test_deploy_creates_configures_and_activates(tmp_path):
    t = FakeTransport()
    guid = dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key", build_commit=SHA, mai_config=MAI,
                     transport=t, poll_interval=0)
    assert guid == "new-guid"
    methods = [(m, p) for m, p, *_ in t.calls]
    create = next(c for c in t.calls if c[0] == "POST" and c[1] == "/v1/content")
    assert create[3]["name"] == "fcv-screener"
    assert create[3]["access_type"] == "logged_in"
    env = next(c for c in t.calls if c[0] == "PATCH" and c[1].endswith("/environment"))
    env_names = {e["name"]: e["value"] for e in env[3]}
    assert env_names == {
        "FCV_LLM_PROVIDER": "mai",
        "MAI_BASE_URL": "https://mai.example.worldbank.org/maifactory",
        "MAI_OAUTH_INTEGRATION_GUID": FAKE_GUID,
        "MAI_TEAM_NAME": "TEAM-TEST",
        "CLIMATE_RESEARCH_MODE": "live",
        "FCV_APP_ENV": "posit-qa",
        "FCV_FEEDBACK_ENABLED": "1",
        "FCV_ALLOW_INTERNAL_DOCS": "1",
        "FCV_INTERNAL_CONTEXT_ENABLED": "1",
        "SECTOR_CARDS_ENABLED": "1",
        "FCV_BUILD_COMMIT": SHA,
    }
    settings = next(c for c in t.calls if c[0] == "PATCH" and c[1] == "/v1/content/new-guid")
    assert settings[3] == {
        "min_processes": 1, "max_processes": 4, "max_conns_per_process": 2, "load_factor": 0.5,
        "read_timeout": 1200, "connection_timeout": 1200, "idle_timeout": 1800, "init_timeout": 300,
    }
    assert t.associations == [{"oauth_integration_guid": FAKE_GUID}]
    assert t.vanity == "/fcv-screener/"
    deploys = [c[3] for c in t.calls if c[1].endswith("/deploy")]
    assert deploys == [{"bundle_id": "77", "activate": False}, {"bundle_id": "77", "activate": True}]
    assert t.task_polls >= 2
    # upload happens before deploy
    assert methods.index(("POST", "/v1/content/new-guid/bundles")) < methods.index(("POST", "/v1/content/new-guid/deploy"))


def test_deploy_reuses_existing_content_without_changing_access(tmp_path):
    t = FakeTransport(existing=[{"guid": "old-guid", "name": "fcv-screener", "access_type": "logged_in"}])
    guid = dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key", build_commit=SHA, mai_config=MAI,
                     transport=t, poll_interval=0)
    assert guid == "old-guid"
    assert not any(c[0] == "POST" and c[1] == "/v1/content" for c in t.calls)
    patch = next(c for c in t.calls if c[0] == "PATCH" and c[1] == "/v1/content/old-guid")
    assert "access_type" not in patch[3]


def test_deploy_raises_on_failed_task_without_activating(tmp_path):
    t = FakeTransport()

    def failing(method, url, **kw):
        if method == "GET" and "/v1/tasks/" in url:
            return FakeResponse(200, {"finished": True, "code": 1, "error": "build failed", "output": ["x"], "last": 1})
        return t(method, url, **kw)

    with pytest.raises(dp.DeployError, match="build failed"):
        dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key", build_commit=SHA, mai_config=MAI,
                  transport=failing, poll_interval=0)
    assert [c[3]["activate"] for c in t.calls if c[1].endswith("/deploy")] == [False]


def test_association_put_500_is_accepted_when_get_confirms(tmp_path):
    t = FakeTransport()

    def flaky(method, url, **kw):
        if method == "PUT" and url.endswith("/oauth/integrations/associations"):
            t(method, url, **kw)  # stored server-side
            return FakeResponse(500)
        return t(method, url, **kw)

    assert dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key", build_commit=SHA, mai_config=MAI,
                     transport=flaky, poll_interval=0) == "new-guid"


def test_environment_patch_500_accepted_when_names_stored(tmp_path):
    t = FakeTransport()
    t.env_status = 500
    assert dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key", build_commit=SHA, mai_config=MAI,
                     transport=t, poll_interval=0) == "new-guid"


def test_environment_not_stored_raises(tmp_path):
    t = FakeTransport()

    def dropped(method, url, **kw):
        if method == "PATCH" and url.endswith("/environment"):
            return FakeResponse(500)
        return t(method, url, **kw)

    with pytest.raises(dp.DeployError, match="environment not stored"):
        dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key", build_commit=SHA, mai_config=MAI,
                  transport=dropped, poll_interval=0)


def test_association_missing_after_put_raises(tmp_path):
    t = FakeTransport()

    def dropped(method, url, **kw):
        if method == "PUT" and url.endswith("/oauth/integrations/associations"):
            return FakeResponse(500)
        return t(method, url, **kw)

    with pytest.raises(dp.DeployError, match="association"):
        dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key", build_commit=SHA, mai_config=MAI,
                  transport=dropped, poll_interval=0)


def test_api_key_never_in_error_messages(tmp_path):
    def broken(method, url, **kw):
        return FakeResponse(500, {"error": "boom"})

    with pytest.raises(dp.DeployError) as exc:
        dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key", build_commit=SHA, mai_config=MAI,
                  transport=broken, poll_interval=0)
    assert "secret-test-key" not in str(exc.value)


def test_deploy_verifies_live_health_after_activation(tmp_path):
    t = FakeTransport()
    dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key",
              build_commit=SHA, mai_config=MAI, transport=t, poll_interval=0)
    order = [c[1] for c in t.calls]
    assert order[-1] == "HEALTH"


def test_deploy_fails_when_env_500_stored_nothing_on_reused_content(tmp_path):
    """Names pre-exist from an earlier deploy; the new values never land."""
    t = FakeTransport(existing=[{"guid": "old-guid", "name": "fcv-screener", "access_type": "logged_in"}])
    t.env_names = set(dp.ENVIRONMENT) | set(MAI) | {"FCV_BUILD_COMMIT"}
    t.env_values = {**dp.ENVIRONMENT, **MAI, "FCV_BUILD_COMMIT": "f" * 40, "CLIMATE_RESEARCH_MODE": "bank_only"}
    t.env_status = 500
    t.store_env = False
    with pytest.raises(dp.DeployError, match="health"):
        dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key",
                  build_commit=SHA, mai_config=MAI, transport=t, poll_interval=0, health_attempts=2)


def test_association_put_keeps_existing_rows(tmp_path):
    t = FakeTransport()
    t.associations = [{"oauth_integration_guid": "other-integration"}]
    dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key",
              build_commit=SHA, mai_config=MAI, transport=t, poll_interval=0)
    put = next(c for c in t.calls if c[0] == "PUT" and c[1].endswith("/associations"))
    assert put[3] == [
        {"oauth_integration_guid": "other-integration"},
        {"oauth_integration_guid": FAKE_GUID},
    ]


def test_reuse_refuses_content_that_is_not_logged_in(tmp_path):
    t = FakeTransport(existing=[{"guid": "old-guid", "name": "fcv-screener", "access_type": "acl"}])
    with pytest.raises(dp.DeployError, match="access_type='acl'"):
        dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key",
                  build_commit=SHA, mai_config=MAI, transport=t, poll_interval=0)
    assert not any(c[0] in ("PATCH", "PUT", "POST") for c in t.calls)


def test_reuse_allows_existing_all_access_type(tmp_path):
    t = FakeTransport(existing=[{"guid": "old-guid", "name": "fcv-screener", "access_type": "all"}])
    guid = dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key",
                     build_commit=SHA, mai_config=MAI, transport=t, poll_interval=0)
    assert guid == "old-guid"
    patch = next(c for c in t.calls if c[0] == "PATCH" and c[1] == "/v1/content/old-guid")
    assert "access_type" not in patch[3]


def test_dirty_bundled_files_reports_modified_tracked_files(monkeypatch):
    seen = {}

    def fake_git(*args, cwd=None):
        seen["args"] = args
        return b" M app.py\nM  static/fcv_readout.js\n"

    monkeypatch.setattr(dp, "_git", fake_git)
    monkeypatch.setattr(dp, "bundle_file_list", lambda: ["app.py", "static/fcv_readout.js"])
    assert dp.dirty_bundled_files() == ["app.py", "static/fcv_readout.js"]
    assert seen["args"][:3] == ("status", "--porcelain", "--untracked-files=no")
    assert seen["args"][-2:] == ("app.py", "static/fcv_readout.js")


def test_main_refuses_deploy_from_dirty_tree(monkeypatch):
    monkeypatch.setattr(dp, "dirty_bundled_files", lambda: ["app.py"])
    monkeypatch.setattr(dp, "stage_bundle", lambda out: pytest.fail("must not stage"))
    with pytest.raises(dp.DeployError, match="uncommitted changes.*app.py"):
        dp.main(["--deploy"])


def _no_registry(monkeypatch):
    monkeypatch.setattr(dp, "_registry_value", lambda name: "")


def test_script_hardcodes_no_internal_server_or_mai_identifiers():
    text = SCRIPT.read_text(encoding="utf-8")
    assert "DEFAULT_SERVER" not in text and "OAUTH_INTEGRATION_GUID = " not in text
    assert not ({"MAI_BASE_URL", "MAI_TEAM_NAME", "MAI_OAUTH_INTEGRATION_GUID"} & set(dp.ENVIRONMENT))


def test_mai_environment_reads_local_settings(monkeypatch):
    _no_registry(monkeypatch)
    for name, value in MAI.items():
        monkeypatch.setenv(name, value)
    assert dp.mai_environment() == MAI


def test_mai_environment_names_missing_without_values(monkeypatch):
    _no_registry(monkeypatch)
    monkeypatch.setenv("MAI_BASE_URL", MAI["MAI_BASE_URL"])
    monkeypatch.delenv("MAI_TEAM_NAME", raising=False)
    monkeypatch.delenv("MAI_OAUTH_INTEGRATION_GUID", raising=False)
    with pytest.raises(dp.DeployError) as exc:
        dp.mai_environment()
    msg = str(exc.value)
    assert "MAI_TEAM_NAME" in msg and "MAI_OAUTH_INTEGRATION_GUID" in msg
    assert MAI["MAI_BASE_URL"] not in msg and "MAI_BASE_URL" not in msg


def test_mai_environment_falls_back_to_registry(monkeypatch):
    for name in MAI:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(dp, "_registry_value", lambda name: MAI.get(name, ""))
    assert dp.mai_environment() == MAI


def test_server_comes_from_flag_or_local_setting(monkeypatch):
    _no_registry(monkeypatch)
    monkeypatch.delenv("POSIT_CONNECT_SERVER", raising=False)
    with pytest.raises(dp.DeployError, match="POSIT_CONNECT_SERVER"):
        dp.resolve_server(None)
    assert dp.resolve_server("https://flag.example") == "https://flag.example"
    monkeypatch.setenv("POSIT_CONNECT_SERVER", "https://env.example")
    assert dp.resolve_server(None) == "https://env.example"


def test_main_deploy_requires_server_before_staging(monkeypatch):
    _no_registry(monkeypatch)
    monkeypatch.delenv("POSIT_CONNECT_SERVER", raising=False)
    monkeypatch.setattr(dp, "dirty_bundled_files", lambda: [])
    monkeypatch.setattr(dp, "stage_bundle", lambda out: pytest.fail("must not stage"))
    with pytest.raises(dp.DeployError, match="POSIT_CONNECT_SERVER"):
        dp.main(["--deploy"])


def test_deploy_health_check_requires_mai_provider(tmp_path):
    """A build that came up on the Anthropic path must not pass verification."""
    t = FakeTransport()

    def anthropic_health(method, url, **kw):
        resp = t(method, url, **kw)
        if "/__api__" not in url:
            resp._payload["llm_provider"] = "anthropic"
        return resp

    with pytest.raises(dp.DeployError, match="llm_provider"):
        dp.deploy(_tiny_bundle(tmp_path), server="https://connect.example", api_key="secret-test-key",
                  build_commit=SHA, mai_config=MAI, transport=anthropic_health, poll_interval=0,
                  health_attempts=1)
