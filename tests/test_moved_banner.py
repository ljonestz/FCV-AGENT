"""Optional 'moved to Posit' banner on the Render index page."""
import pytest

URL = "https://datanalytics-int.worldbank.org/fcv-screener/"
TEXT = ("The FCV Project Screener has moved to the World Bank's internal "
        "Posit Connect. Please use the internal version:")


@pytest.fixture(scope="module")
def client():
    from app import app
    return app.test_client()


def _body(client):
    return client.get("/").get_data(as_text=True)


def test_banner_shown_when_url_set(client, monkeypatch):
    monkeypatch.setenv("FCV_MOVED_NOTICE_URL", URL)
    body = _body(client)
    assert 'role="status"' in body
    assert TEXT.replace("'", "&#39;") in body or TEXT in body
    assert f'href="{URL}"' in body
    assert "\u2014" not in body[: body.index(URL) + 200].split("<body>")[-1]


def test_no_banner_and_unchanged_when_unset(client, monkeypatch):
    monkeypatch.delenv("FCV_MOVED_NOTICE_URL", raising=False)
    body = _body(client)
    assert "has moved to the World Bank" not in body
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    src = root / "static" / "index.html"
    src = src if src.exists() else root / "index.html"
    assert body.encode("utf-8") == src.read_bytes()


@pytest.mark.parametrize("bad", [
    "http://datanalytics-int.worldbank.org/x", "javascript:alert(1)",
    "//evil.example/x", "/relative", "https://", "ftp://x.org", "   ", "",
])
def test_invalid_values_give_no_banner(client, monkeypatch, bad):
    monkeypatch.setenv("FCV_MOVED_NOTICE_URL", bad)
    assert "has moved to the World Bank" not in _body(client)


def test_url_is_escaped(client, monkeypatch):
    monkeypatch.setenv("FCV_MOVED_NOTICE_URL", 'https://x.org/a"><script>alert(1)</script>')
    body = _body(client)
    assert "<script>alert(1)</script>" not in body
    assert "&lt;script&gt;" in body
