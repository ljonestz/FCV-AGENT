"""Frontend must work when served under a path prefix (Posit Connect /fcv-screener/)."""
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = [ROOT / "index.html", *sorted((ROOT / "static").glob("*.js")),
            *sorted((ROOT / "static").glob("*.html")), *sorted((ROOT / "static").glob("*.css"))]
ROOT_ABSOLUTE = [
    re.compile(r"""(?:fetch|EventSource)\(\s*['"`]/(?!/)"""),
    re.compile(r"""(?:src|href|action)=["']/(?!/)[^"']"""),
    re.compile(r"""url\(\s*['"]?/(?!/)"""),
]


@pytest.mark.parametrize("path", FRONTEND, ids=lambda p: p.name)
def test_no_root_absolute_urls(path):
    text = path.read_text(encoding="utf-8")
    hits = [m.group(0) for rx in ROOT_ABSOLUTE for m in rx.finditer(text)]
    assert not hits, hits


def test_fetch_wrapper_matches_prefixed_paths():
    text = (ROOT / "index.html").read_text(encoding="utf-8")
    assert "'/api/run-express'" not in text


@pytest.fixture(scope="module")
def flask_app():
    from app import app
    return app


@pytest.mark.parametrize("prefix", ["", "/fcv-screener"])
def test_index_health_and_assets_under_prefix(flask_app, prefix):
    client = flask_app.test_client()
    base = {"SCRIPT_NAME": prefix} if prefix else {}
    assert client.get("/", environ_base=base).status_code == 200
    assert client.get("/health", environ_base=base).status_code == 200
    html = client.get("/", environ_base=base).get_data(as_text=True)
    assets = re.findall(r"""(?:src|href)="(static/[^"]+)\"""", html)
    assert "static/landing.css" in assets and "static/fcv_readout.js" in assets
    for rel in assets:
        resp = client.get("/" + rel, environ_base=base)
        assert resp.status_code == 200, rel


def test_connect_app_exposes_flask_app_without_gevent_patch():
    code = (
        "import sys; import connect_app, app; "
        "assert connect_app.app is app.app; assert connect_app.application is app.app; "
        "m = sys.modules.get('gevent.monkey'); "
        "assert m is None or not m.is_module_patched('socket')"
    )
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
