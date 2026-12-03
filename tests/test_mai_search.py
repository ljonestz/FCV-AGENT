import json

import httpx
import pytest

from mai_client import MaiUnavailable
from mai_search import MaiSearch, SearchHit

BASE = "https://mai.example.worldbank.org/maifactory"
TEAM = "TEAM-TEST"
QUERY = "Chad conflict and displacement trends 2026"


def _openai_ok():
    return {
        "output": [
            {"type": "web_search_call", "action": {"sources": [
                {"url": "https://reliefweb.int/report/chad/a"},
                {"url": "http://localhost/internal"},
            ]}},
            {"type": "message", "content": [{"type": "output_text",
                "text": "Displacement rose in Chad.",
                "annotations": [
                    {"type": "url_citation", "url": "https://www.crisisgroup.org/x",
                     "title": "Crisis Group", "start_index": 0, "end_index": 10},
                    {"type": "url_citation", "url": "https://reliefweb.int/report/chad/a",
                     "title": "ReliefWeb Chad", "start_index": 0, "end_index": 10},
                    {"type": "url_citation", "url": "https://foo.blogspot.com/p",
                     "title": "blog"},
                ]}]},
        ]
    }


def _gemini_ok():
    return {"candidates": [{"finishReason": "STOP", "groundingMetadata": {
        "groundingChunks": [{"web": {"uri": "https://www.unhcr.org/chad", "title": "UNHCR"}}]}}]}


def _make(handler):
    sleeps = []
    s = MaiSearch(lambda: "tok123", base_url=BASE, team_name=TEAM,
                  transport=httpx.MockTransport(handler), sleep=sleeps.append)
    s.sleeps = sleeps
    return s


def test_openai_hits_parsed_deduped_and_filtered():
    seen = []

    def handler(req):
        seen.append(req)
        return httpx.Response(200, json=_openai_ok())

    hits = _make(handler).search(QUERY)
    assert all(isinstance(h, SearchHit) for h in hits)
    urls = [h.url for h in hits]
    assert urls == ["https://reliefweb.int/report/chad/a", "https://www.crisisgroup.org/x"]
    assert hits[0].title == "ReliefWeb Chad"
    req = seen[0]
    assert str(req.url) == BASE + "/openai/responses"
    body = json.loads(req.content)
    assert body["model"] == "gpt-5.6-luna"
    assert body["input"] == QUERY
    assert {"type": "web_search"} in body["tools"]
    assert req.headers["authorization"] == "Bearer tok123"
    assert req.headers["x-source-type"] == "job"
    assert req.headers["x-team-name"] == TEAM
    assert req.headers["content-type"].startswith("application/json")


def test_openai_400_retries_without_include():
    bodies = []

    def handler(req):
        bodies.append(json.loads(req.content))
        if len(bodies) == 1:
            return httpx.Response(400, json={})
        return httpx.Response(200, json=_openai_ok())

    assert _make(handler).search(QUERY)
    assert "include" in bodies[0] and "include" not in bodies[1]


def test_openai_5xx_falls_back_to_gemini():
    seen = []

    def handler(req):
        seen.append(req)
        if req.url.path.endswith("/openai/responses"):
            return httpx.Response(503, json={})
        return httpx.Response(200, json=_gemini_ok())

    s = _make(handler)
    hits = s.search(QUERY)
    assert [h.url for h in hits] == ["https://www.unhcr.org/chad"]
    assert hits[0].title == "UNHCR"
    assert s.sleeps == [5.0, 15.0]
    g = seen[-1]
    assert str(g.url) == BASE + "/gemini/responses/gemini-3.8-flash"
    body = json.loads(g.content)
    assert body["contents"] == [{"role": "user", "parts": [{"text": QUERY}]}]
    assert body["tools"] == [{"googleSearch": {}}]
    assert g.headers["authorization"] == "Bearer tok123"


def test_both_fail_returns_empty():
    s = _make(lambda req: httpx.Response(500, json={}))
    assert s.search(QUERY) == []


def test_network_error_returns_empty():
    def handler(req):
        raise httpx.ConnectError("boom")

    assert _make(handler).search(QUERY) == []


def test_token_unavailable_propagates():
    def bad():
        raise MaiUnavailable("no creds")

    s = MaiSearch(bad, base_url=BASE, team_name=TEAM, transport=httpx.MockTransport(lambda r: httpx.Response(200)))
    with pytest.raises(MaiUnavailable):
        s.search(QUERY)


def test_non_worldbank_base_url_rejected():
    with pytest.raises(MaiUnavailable):
        MaiSearch(lambda: "t", base_url="https://evil.example.com/maifactory", team_name=TEAM)
    with pytest.raises(MaiUnavailable):
        MaiSearch(lambda: "t", base_url="https://worldbank.org.evil.com/x", team_name=TEAM)


def test_redirects_not_followed_and_token_stays_on_host():
    seen = []

    def handler(req):
        seen.append(req)
        return httpx.Response(302, headers={"location": "https://evil.example.com/x"})

    assert _make(handler).search(QUERY) == []
    assert {r.url.host for r in seen} == {"mai.example.worldbank.org"}


def test_cited_titled_hits_survive_truncation_with_clean_urls():
    sources = [{"type": "url", "url": f"https://example{i}.org/p"} for i in range(30)]
    anns = [
        {"type": "url_citation", "title": f"Title {i}",
         "url": f"https://example{25 + i % 5}.org/p?utm_source=openai#frag"}
        for i in range(5)
    ]
    body = {"output": [
        {"type": "web_search_call", "action": {"sources": sources}},
        {"type": "message", "content": [{"type": "output_text", "text": "x", "annotations": anns}]},
    ]}
    hits = _make(lambda r: httpx.Response(200, json=body)).search(QUERY)
    assert len(hits) == 16
    cited = hits[:5]
    assert [h.url for h in cited] == [f"https://example{25 + i}.org/p" for i in range(5)]
    assert all(h.title.startswith("Title") for h in cited)
    assert all("utm_" not in h.url and "#" not in h.url for h in hits)
    assert hits[5].title == hits[5].url.split("//")[1].split("/")[0]


def test_gemini_redirect_links_dropped():
    body = {"candidates": [{"groundingMetadata": {"groundingChunks": [
        {"web": {"uri": "https://vertexaisearch.cloud.google.com/grounding-api-redirect/abc",
                 "title": "unhcr.org"}},
        "junk",
    ]}}]}

    def handler(req):
        if req.url.path.endswith("/openai/responses"):
            return httpx.Response(500, json={})
        return httpx.Response(200, json=body)

    assert _make(handler).search(QUERY) == []


def test_gemini_malformed_bodies_return_empty_and_close():
    def handler(req):
        if req.url.path.endswith("/openai/responses"):
            return httpx.Response(500, json={})
        return httpx.Response(200, json=["not", "a", "dict"])

    with _make(handler) as s:
        assert s.search(QUERY) == []


def _gemini_only(body):
    def handler(req):
        if req.url.path.endswith("/openai/responses"):
            return httpx.Response(500, json={})
        return httpx.Response(200, json=body)
    return handler


def test_gemini_grounding_supports_become_snippets():
    body = {"candidates": [{"groundingMetadata": {
        "groundingChunks": [
            {"web": {"uri": "https://www.unhcr.org/chad", "title": "UNHCR"}},
            {"web": {"uri": "https://reliefweb.int/report/chad/a", "title": "ReliefWeb"}},
        ],
        "groundingSupports": [
            {"segment": {"text": "Refugees arrived in eastern Chad."},
             "groundingChunkIndices": [0, 1]},
            {"segment": {"text": "Displacement in Chad rose sharply during 2026."},
             "groundingChunkIndices": [1]},
            {"segment": {"text": "x" * 2000}, "groundingChunkIndices": [0]},
            {"segment": "junk", "groundingChunkIndices": [0]},
        ],
    }}]}
    hits = _make(_gemini_only(body)).search(QUERY)
    assert hits[0] == SearchHit("https://www.unhcr.org/chad", "UNHCR",
                                "Refugees arrived in eastern Chad.")
    assert hits[1].snippet == "Displacement in Chad rose sharply during 2026."


def test_openai_overlong_snippet_dropped_not_cut():
    text = "y" * 1600
    body = {"output": [{"type": "message", "content": [{"type": "output_text",
        "text": text, "annotations": [
            {"type": "url_citation", "url": "https://www.crisisgroup.org/x",
             "title": "Crisis Group", "start_index": 0, "end_index": 10}]}]}]}
    hits = _make(lambda r: httpx.Response(200, json=body)).search(QUERY)
    assert hits == [SearchHit("https://www.crisisgroup.org/x", "Crisis Group", "")]


def test_base_url_and_team_come_from_env_without_defaults(monkeypatch):
    import mai_search

    assert not hasattr(mai_search, "DEFAULT_MAI_BASE_URL")
    monkeypatch.delenv("MAI_BASE_URL", raising=False)
    monkeypatch.setenv("MAI_TEAM_NAME", TEAM)
    with pytest.raises(MaiUnavailable) as exc:
        MaiSearch(lambda: "t")
    assert "MAI_BASE_URL" in str(exc.value)
    monkeypatch.setenv("MAI_BASE_URL", BASE)
    monkeypatch.delenv("MAI_TEAM_NAME")
    with pytest.raises(MaiUnavailable) as exc:
        MaiSearch(lambda: "t")
    assert "MAI_TEAM_NAME" in str(exc.value) and BASE not in str(exc.value)
    monkeypatch.setenv("MAI_TEAM_NAME", TEAM)
    assert MaiSearch(lambda: "t")._base == BASE
