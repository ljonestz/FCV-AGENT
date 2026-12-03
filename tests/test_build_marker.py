import app


def test_build_marker_prefers_render_commit(monkeypatch):
    monkeypatch.setenv("RENDER_GIT_COMMIT", "aaaaaaaaaaaaaaaa")
    monkeypatch.setenv("FCV_BUILD_COMMIT", "bbbbbbbbbbbbbbbb")
    assert app._build_marker() == "aaaaaaaaaaaa"


def test_build_marker_falls_back_to_posit_build_commit(monkeypatch):
    monkeypatch.delenv("RENDER_GIT_COMMIT", raising=False)
    monkeypatch.setenv("FCV_BUILD_COMMIT", "bbbbbbbbbbbbbbbb")
    assert app._build_marker() == "bbbbbbbbbbbb"


def test_build_marker_defaults_to_dev(monkeypatch):
    monkeypatch.delenv("RENDER_GIT_COMMIT", raising=False)
    monkeypatch.delenv("FCV_BUILD_COMMIT", raising=False)
    assert app._build_marker() == "dev"
