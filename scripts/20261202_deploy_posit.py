"""Stage and deploy the FCV Screener to the internal World Bank Posit Connect.

Usage (from the repo root)::

    C:/WBG/Python313/python.exe scripts/20261202_deploy_posit.py --stage-only
    C:/WBG/Python313/python.exe scripts/20261202_deploy_posit.py --deploy

The bundle is built from an allowlist of git-tracked files plus the pinned
country-bank runtime release. It never contains secrets, test documents or
scratch files. Deployment uses the Connect REST API directly (the upload,
preview-deploy, then activate pattern that works from Windows).

The API key is read from the POSIT_CONNECT_API_KEY environment variable or,
failing that, from HKCU\\Environment. It is never printed or written. The
server URL (POSIT_CONNECT_SERVER or --server) and the mAI settings pushed to
Connect (MAI_BASE_URL, MAI_TEAM_NAME, MAI_OAUTH_INTEGRATION_GUID) are read the
same way; only their names are ever printed.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CONTENT_NAME = "fcv-screener"
CONTENT_TITLE = "FCV Screener"
VANITY_PATH = "/fcv-screener/"
PYTHON_VERSION = "3.11.9"
ENTRYPOINT = "connect_app:app"
APP_MODE = "python-api"
# mAI settings read from the local environment and pushed to Connect.
MAI_SETTING_NAMES = ("MAI_BASE_URL", "MAI_TEAM_NAME", "MAI_OAUTH_INTEGRATION_GUID")

# Non-secret runtime configuration only. Secrets are never set by this script.
ENVIRONMENT = {
    "FCV_LLM_PROVIDER": "mai",
    "CLIMATE_RESEARCH_MODE": "live",
    "FCV_APP_ENV": "posit-qa",
    "FCV_FEEDBACK_ENABLED": "1",
    "FCV_ALLOW_INTERNAL_DOCS": "1",
    "FCV_INTERNAL_CONTEXT_ENABLED": "1",
    # Sector mechanism cards on the normal FCV route, as in Render production
    # since 2026-11-29 (never active with the Climate-FCV lens or impl reviews).
    "SECTOR_CARDS_ENABLED": "1",
    # Serve concurrent SSE streams in one Connect process without cross-process state split.
    "GUNICORN_CMD_ARGS": "--worker-class gthread --threads 8",
}
RUNTIME_SETTINGS = {
    "min_processes": 1,
    "max_processes": 1,
    "read_timeout": 1200,
    "connection_timeout": 1200,
    "idle_timeout": 1800,
    "init_timeout": 300,
}

# Allowlist: top-level tracked *.py modules plus these tracked files/dirs.
INCLUDE_FILES = ("index.html", "prompts.json", "requirements.txt")
INCLUDE_DIRS = ("sector_lenses/", "sector_cards/", "static/", "logo/")
BANK_SUBMODULE = "data/climate-fcv-country-bank"
BANK_FILES = ("releases/current/runtime.json",)

# Feedback exports are archived here before every deploy (outside the repo).
FEEDBACK_ARCHIVE_DEFAULT = Path.home() / "OneDrive - WBG" / "fcv-project-screener" / "feedback"

# Safety net applied after the allowlist.
EXCLUDE_PATTERNS = (
    ".env*", "*.key", "credentials*", "*.docx", "*.pdf", ".tmp*", ".task4_*",
    "*.patch", "*.pyc", ".git*",
)
EXCLUDE_TOP = {
    "tests", "output", "docs", ".superpowers", ".playwright-mcp", ".git",
    ".github", "scripts", "test_documents", "app_feedback", "__pycache__",
}


class DeployError(RuntimeError):
    """Deployment failed. Messages never contain the API key."""


# ── Staging ─────────────────────────────────────────────────────────────────


def _git(*args: str, cwd: Path = REPO_ROOT) -> bytes:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True
    ).stdout


def _tracked_files() -> list[str]:
    raw = _git("ls-files", "-z").decode("utf-8")
    return [p for p in raw.split("\0") if p]


def _excluded(path: str) -> bool:
    parts = path.split("/")
    if parts[0] in EXCLUDE_TOP or "__pycache__" in parts:
        return True
    return any(fnmatch.fnmatch(part, pat) for part in parts for pat in EXCLUDE_PATTERNS)


def bundle_file_list() -> list[str]:
    selected = []
    for path in _tracked_files():
        top_level_py = "/" not in path and path.endswith(".py")
        if (top_level_py or path in INCLUDE_FILES or path.startswith(INCLUDE_DIRS)) and not _excluded(path):
            selected.append(path)
    return sorted(selected)


def dirty_bundled_files() -> list[str]:
    """Tracked bundle files whose working copy differs from HEAD."""
    files = bundle_file_list()
    if not files:
        return []
    raw = _git("status", "--porcelain", "--untracked-files=no", "--", *files).decode("utf-8")
    return sorted(line[3:].strip() for line in raw.splitlines() if line.strip())


def head_commit() -> str:
    return _git("rev-parse", "HEAD").decode("utf-8").strip()


def _pinned_bank_file(relative: str) -> bytes:
    """Read a bank file at the commit the superproject pins, not the worktree."""
    tree = _git("ls-tree", "HEAD", BANK_SUBMODULE).decode("utf-8").split()
    if len(tree) < 3 or tree[1] != "commit":
        raise DeployError(f"{BANK_SUBMODULE} is not a pinned submodule")
    return _git("show", f"{tree[2]}:{relative}", cwd=REPO_ROOT / BANK_SUBMODULE)


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest()


def write_manifest(bundle_dir: Path) -> Path:
    files = sorted(
        p.relative_to(bundle_dir).as_posix()
        for p in bundle_dir.rglob("*")
        if p.is_file() and p.name != "manifest.json"
    )
    manifest = {
        "version": 1,
        "locale": "en_US",
        "metadata": {"appmode": APP_MODE, "entrypoint": ENTRYPOINT},
        "python": {
            "version": PYTHON_VERSION,
            "package_manager": {"name": "pip", "package_file": "requirements.txt"},
        },
        "files": {f: {"checksum": _md5(bundle_dir / f)} for f in files},
    }
    out = bundle_dir / "manifest.json"
    out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return out


def stage_bundle(out_dir: Path) -> Path:
    """Copy the allowlisted app files into out_dir/bundle and write manifest.json."""
    bundle_dir = Path(out_dir) / "bundle"
    if bundle_dir.exists():
        shutil.rmtree(bundle_dir)
    bundle_dir.mkdir(parents=True)
    for rel in bundle_file_list():
        dest = bundle_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / rel, dest)
    for rel in BANK_FILES:
        dest = bundle_dir / BANK_SUBMODULE / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(_pinned_bank_file(rel))
    write_manifest(bundle_dir)
    return bundle_dir


def make_tarball(bundle_dir: Path) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for path in sorted(p for p in Path(bundle_dir).rglob("*") if p.is_file()):
            tar.add(path, arcname=path.relative_to(bundle_dir).as_posix(), recursive=False)
    return buf.getvalue()


# ── Connect API ─────────────────────────────────────────────────────────────

Transport = Callable[..., object]


def _httpx_transport(timeout: float = 600.0) -> Transport:
    import httpx

    client = httpx.Client(timeout=httpx.Timeout(timeout, connect=30.0))

    def send(method, url, *, headers, params=None, json=None, content=None):
        return client.request(method, url, headers=headers, params=params, json=json, content=content)

    return send


class _Api:
    def __init__(self, server: str, api_key: str, transport: Transport):
        self.base = server.rstrip("/") + "/__api__"
        self._headers = {"Authorization": "Key " + api_key}
        self._send = transport

    def call(self, method: str, path: str, *, ok=(200, 201, 202, 204), **kw):
        headers = dict(self._headers)
        if "content" in kw:
            headers["Content-Type"] = "application/gzip"
        resp = self._send(method, self.base + path, headers=headers, **kw)
        if resp.status_code not in ok:
            detail = (resp.text or "")[:300]
            raise DeployError(f"{method} {path} returned {resp.status_code}: {detail}")
        return resp

    def json(self, method: str, path: str, **kw):
        resp = self.call(method, path, **kw)
        return resp.json() if resp.status_code != 204 and resp.text else None


def _wait_task(api: _Api, task_id: str, *, poll_interval: float, timeout: float, label: str) -> list[str]:
    deadline = time.monotonic() + timeout
    first = 0
    lines: list[str] = []
    while True:
        task = api.json("GET", f"/v1/tasks/{task_id}", params={"first": first, "wait": 5})
        output = task.get("output") or []
        lines.extend(output)
        first = task.get("last", first + len(output))
        if task.get("finished"):
            if task.get("code") not in (0, None) or task.get("error"):
                tail = "\n".join(lines[-15:])
                raise DeployError(f"{label} task failed: {task.get('error') or task.get('code')}\n{tail}")
            return lines
        if time.monotonic() > deadline:
            raise DeployError(f"{label} task did not finish within {int(timeout)}s")
        time.sleep(poll_interval)


def harvest_feedback(send, api_key: str, content_url: str, archive_dir: Path, *,
                     now: datetime) -> Path | None:
    """Download the feedback export from the running app into archive_dir.

    Returns the written path, or None when there is nothing to save (404 means
    the feature is not deployed yet; an empty body means no feedback yet).
    Failures never include the response body or the API key.
    """
    url = content_url.rstrip("/") + "/api/feedback/export?format=jsonl"
    resp = send("GET", url, headers={"Authorization": "Key " + api_key})
    if resp.status_code == 404:
        return None
    if resp.status_code != 200:
        hint = (" (check that FCV_FEEDBACK_ADMINS includes the API key owner's Connect user name)"
                if resp.status_code == 403 else "")
        raise DeployError(f"feedback harvest failed: HTTP {resp.status_code}{hint}")
    body = resp.text or ""
    if not body.strip():
        return None
    archive_dir = Path(archive_dir)
    archive_dir.mkdir(parents=True, exist_ok=True)
    out = archive_dir / f"{now:%Y%m%d-%H%M%S}_feedback.jsonl"
    out.write_bytes(body.encode("utf-8"))
    return out


def deploy(
    bundle: Path,
    *,
    server: str,
    api_key: str,
    build_commit: str,
    mai_config: dict[str, str],
    transport: Transport | None = None,
    poll_interval: float = 5.0,
    task_timeout: float = 1800.0,
    health_attempts: int = 12,
    feedback_archive: Path | None = None,
    feedback_admins: str = "",
    now: datetime | None = None,
) -> str:
    """Create or reuse 'fcv-screener', configure it, upload and activate. Returns guid.

    After activation the live /health endpoint must report this build and the
    configured CLIMATE_RESEARCH_MODE, which proves the environment values (not
    just names) reached the running app.
    """
    if not build_commit:
        raise DeployError("build_commit is required")
    missing_mai = [n for n in MAI_SETTING_NAMES if not (mai_config or {}).get(n)]
    if missing_mai:
        raise DeployError("mAI settings missing: " + ", ".join(missing_mai))
    oauth_guid = mai_config["MAI_OAUTH_INTEGRATION_GUID"]
    environment = {
        **ENVIRONMENT,
        **{n: mai_config[n] for n in MAI_SETTING_NAMES},
        "FCV_BUILD_COMMIT": build_commit,
    }
    if feedback_admins:
        environment["FCV_FEEDBACK_ADMINS"] = feedback_admins
    send = transport or _httpx_transport()
    api = _Api(server, api_key, send)

    existing = api.json("GET", "/v1/content", params={"name": CONTENT_NAME}) or []
    matches = [c for c in existing if c.get("name") == CONTENT_NAME]
    if matches:
        guid = matches[0]["guid"]
        access = matches[0].get("access_type")
        if access != "logged_in":
            raise DeployError(
                f"existing '{CONTENT_NAME}' has access_type={access!r}, expected 'logged_in'; "
                "change it deliberately in the Connect dashboard, this script will not"
            )
        if feedback_archive is not None:
            # Connect gives each bundle a fresh directory, so save feedback first.
            live = api.json("GET", f"/v1/content/{guid}")
            if live.get("content_url"):
                saved = harvest_feedback(send, api_key, live["content_url"], feedback_archive,
                                         now=now or datetime.now().astimezone())
                if saved:
                    print(f"Feedback archived to {saved}")
    else:
        created = api.json("POST", "/v1/content", json={
            "name": CONTENT_NAME, "title": CONTENT_TITLE, "access_type": "logged_in",
        })
        guid = created["guid"]

    api.call("PATCH", f"/v1/content/{guid}", json=dict(RUNTIME_SETTINGS))
    # Connect 2026.08 answers environment PATCH (and the OAuth association PUT
    # below) with an empty 500 even though it stores the change; on this
    # server the follow-up GET is the source of truth. GET lists names only.
    env_path = f"/v1/content/{guid}/environment"
    env_put = api.call("PATCH", env_path, ok=(200, 204, 500),
                       json=[{"name": k, "value": v} for k, v in environment.items()])
    missing = set(environment) - set(api.json("GET", env_path) or [])
    if missing:
        raise DeployError(f"environment not stored (PATCH {env_put.status_code}): {sorted(missing)}")

    assoc_path = f"/v1/content/{guid}/oauth/integrations/associations"

    def associated_guids() -> list[str]:
        rows = api.json("GET", assoc_path) or []
        return [a["oauth_integration_guid"] for a in rows if a.get("oauth_integration_guid")]

    current = associated_guids()
    if oauth_guid not in current:
        # PUT replaces the full set, so keep any existing associations.
        body = [{"oauth_integration_guid": g} for g in [*current, oauth_guid]]
        put = api.call("PUT", assoc_path, ok=(200, 201, 204, 500), json=body)
        if oauth_guid not in associated_guids():
            raise DeployError(f"OAuth integration association was not recorded (PUT {put.status_code})")

    vanity = api.call("GET", f"/v1/content/{guid}/vanity", ok=(200, 404))
    current_vanity = vanity.json().get("path") if vanity.status_code == 200 else None
    if current_vanity != VANITY_PATH:
        api.call("PUT", f"/v1/content/{guid}/vanity", json={"path": VANITY_PATH, "force": False})

    tarball = make_tarball(Path(bundle))
    bundle_id = str(api.json("POST", f"/v1/content/{guid}/bundles", content=tarball)["id"])

    for activate in (False, True):
        task = api.json("POST", f"/v1/content/{guid}/deploy",
                        json={"bundle_id": bundle_id, "activate": activate})
        _wait_task(api, task["task_id"], poll_interval=poll_interval, timeout=task_timeout,
                   label="activate" if activate else "build")

    content = api.json("GET", f"/v1/content/{guid}")
    if str(content.get("bundle_id")) != bundle_id:
        raise DeployError(f"active bundle is {content.get('bundle_id')}, expected {bundle_id}")
    _verify_health(send, api, content["content_url"], environment,
                   attempts=health_attempts, poll_interval=poll_interval)
    return guid


def _verify_health(send, api: _Api, content_url: str, environment: dict, *,
                   attempts: int, poll_interval: float) -> dict:
    url = content_url.rstrip("/") + "/health"
    expected = {
        "build": environment["FCV_BUILD_COMMIT"][:12],
        "climate_research_mode": environment["CLIMATE_RESEARCH_MODE"],
        "llm_provider": environment["FCV_LLM_PROVIDER"],
    }
    seen: dict = {}
    for attempt in range(max(1, attempts)):
        resp = send("GET", url, headers=dict(api._headers))
        if resp.status_code == 200:
            body = resp.json() or {}
            seen = {k: body.get(k) for k in expected}
            if seen == expected:
                return body
        else:
            seen = {"status": resp.status_code}
        if attempt + 1 < attempts:
            time.sleep(poll_interval)
    raise DeployError(f"live /health does not match the deployed configuration: expected {expected}, got {seen}")


# ── CLI ─────────────────────────────────────────────────────────────────────


def _registry_value(name: str) -> str:
    """HKCU\\Environment value, or "" when absent or not on Windows."""
    if sys.platform != "win32":
        return ""
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as handle:
            return str(winreg.QueryValueEx(handle, name)[0]).strip()
    except OSError:
        return ""


def local_setting(name: str) -> str:
    """A local setting from the process env, else HKCU\\Environment ("" if unset)."""
    return os.environ.get(name, "").strip() or _registry_value(name)


def read_api_key() -> str:
    key = local_setting("POSIT_CONNECT_API_KEY")
    if not key:
        raise DeployError("POSIT_CONNECT_API_KEY is not set (env or HKCU\\Environment)")
    return key


def resolve_server(flag: str | None) -> str:
    server = (flag or "").strip() or local_setting("POSIT_CONNECT_SERVER")
    if not server:
        raise DeployError(
            "POSIT_CONNECT_SERVER is not set (pass --server, or set it in env or HKCU\\Environment)"
        )
    return server


def mai_environment() -> dict[str, str]:
    """mAI settings to push to Connect. Errors name missing settings, never values."""
    values = {name: local_setting(name) for name in MAI_SETTING_NAMES}
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise DeployError(
            "mAI settings not set (env or HKCU\\Environment): " + ", ".join(missing)
        )
    return values


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--stage-only", action="store_true")
    mode.add_argument("--deploy", action="store_true")
    parser.add_argument("--out", type=Path, default=None, help="staging directory; its bundle/ subfolder is deleted and rebuilt")
    parser.add_argument("--server", default=None,
                        help="Connect server URL (default: POSIT_CONNECT_SERVER from env or registry)")
    parser.add_argument("--skip-feedback-harvest", action="store_true",
                        help="do not download the feedback export before deploying")
    parser.add_argument("--feedback-archive", type=Path, default=FEEDBACK_ARCHIVE_DEFAULT,
                        help="folder for harvested feedback (default: %(default)s)")
    args = parser.parse_args(argv)

    server = mai_config = None
    feedback_admins = ""
    if args.deploy:
        dirty = dirty_bundled_files()
        if dirty:
            raise DeployError(
                "refusing to deploy uncommitted changes in bundled files: " + ", ".join(dirty)
            )
        server = resolve_server(args.server)
        mai_config = mai_environment()
        feedback_admins = local_setting("FCV_FEEDBACK_ADMINS")
        if not feedback_admins and args.skip_feedback_harvest:
            print("WARNING: FCV_FEEDBACK_ADMINS is not set (env or the user environment); "
                  "the feedback export will stay closed, so the next deploy's harvest will fail.")
        elif not feedback_admins:
            raise DeployError(
                "FCV_FEEDBACK_ADMINS is not set (env or the user environment). Without it the "
                "server's feedback export is closed, so feedback cannot be saved before a "
                "redeploy. Set it to your Connect user name, or pass --skip-feedback-harvest."
            )
    out = args.out or Path(tempfile.mkdtemp(prefix="fcv-posit-"))
    bundle = stage_bundle(out)
    count = sum(1 for p in bundle.rglob("*") if p.is_file())
    print(f"Staged {count} files in {bundle}")
    if args.stage_only:
        return 0
    commit = head_commit()
    guid = deploy(bundle, server=server, api_key=read_api_key(), build_commit=commit,
                  mai_config=mai_config, feedback_admins=feedback_admins,
                  feedback_archive=None if args.skip_feedback_harvest else args.feedback_archive)
    print(f"Deployed content guid {guid} at build {commit[:12]}")
    print(f"URL: https://datanalytics-int.worldbank.org{VANITY_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
