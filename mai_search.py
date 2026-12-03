"""mAI search gateway: send ONE app-built public query to mAI search, return hits.

OpenAI Responses web_search first, Gemini Google Search grounding as fallback.
Request shapes follow the CPF reviewer's live-tested mai_posit.py. The query is
sent verbatim. No result pages are fetched. The bearer token is only ever sent
to the mAI base URL host, which must be on worldbank.org.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Self
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx

from live_source_policy import is_denied, safe_public_url
from mai_client import MaiUnavailable, mai_setting

OPENAI_SEARCH_MODEL = "gpt-5.6-luna"
GEMINI_MODEL = "gemini-3.8-flash"
RETRY_DELAYS_SECONDS = (5.0, 15.0)
_TRANSIENT = frozenset({429, 500, 502, 503, 504})
_MAX_HITS = 16
# Longest snippet kept. A longer one is dropped whole, never cut: callers show
# snippets as excerpts and must not receive a silently shortened one.
SNIPPET_MAX_CHARS = 1500


@dataclass(frozen=True)
class SearchHit:
    url: str
    title: str
    snippet: str
    page_age: str = ""


def _clean(text: object, limit: int) -> str:
    return " ".join(str(text or "").split())[:limit]


def _snippet(text: object) -> str:
    """Whitespace-normalised snippet, or "" when it exceeds the limit."""
    value = " ".join(str(text or "").split())
    return value if len(value) <= SNIPPET_MAX_CHARS else ""


_REDIRECT_HOSTS = ("vertexaisearch.cloud.google.com",)


def _normalise(url: str) -> str:
    """Strip utm_* query params and the fragment; keep everything else."""
    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith("utm_")]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), ""))


def _keep(url: object) -> str:
    safe = safe_public_url(url)
    if not safe or is_denied(safe):
        return ""
    return _normalise(safe)


def _host_title(url: str) -> str:
    return (urlsplit(url).hostname or "").removeprefix("www.")


class MaiSearch:
    def __init__(
        self,
        token_provider: Callable[[], str],
        *,
        base_url: str | None = None,
        timeout: float = 60.0,
        team_name: str | None = None,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        base = (base_url or mai_setting("MAI_BASE_URL")).strip().rstrip("/")
        parts = urlsplit(base)
        host = (parts.hostname or "").casefold()
        if parts.scheme != "https" or not (
            host == "worldbank.org" or host.endswith(".worldbank.org")
        ):
            raise MaiUnavailable("mAI base URL must be an https worldbank.org host.")
        self._base = base
        self._token = token_provider
        self._team = (team_name or mai_setting("MAI_TEAM_NAME")).strip()
        self._sleep = sleep
        self._client = httpx.Client(transport=transport, follow_redirects=False, timeout=timeout)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": "Bearer " + self._token(),
            "x-source-type": "job",
            "x-team-name": self._team,
            "Content-Type": "application/json",
        }

    def _post(self, path: str, payload: dict) -> httpx.Response | None:
        """POST with 429/5xx retries at 5 s and 15 s. None on transport failure."""
        url = self._base + path
        for attempt in range(len(RETRY_DELAYS_SECONDS) + 1):
            try:
                response = self._client.post(url, headers=self._headers(), json=payload)
            except httpx.HTTPError:
                return None
            if response.status_code in _TRANSIENT and attempt < len(RETRY_DELAYS_SECONDS):
                self._sleep(RETRY_DELAYS_SECONDS[attempt])
                continue
            return response
        return None

    def search(self, query: str) -> list[SearchHit]:
        hits = self._openai(query)
        if not hits:
            hits = self._gemini(query)
        return hits[:_MAX_HITS]

    def _openai(self, query: str) -> list[SearchHit]:
        base: dict[str, object] = {
            "model": OPENAI_SEARCH_MODEL,
            "input": query,
            "tools": [{"type": "web_search"}],
            "max_output_tokens": 2500,
        }
        response = None
        for payload in ({**base, "include": ["web_search_call.action.sources"]}, base):
            response = self._post("/openai/responses", payload)
            if response is None or response.status_code != 400:
                break
        if response is None or response.status_code != 200:
            return []
        try:
            body = response.json()
        except ValueError:
            return []
        return self._parse_openai(body)

    @staticmethod
    def _parse_openai(body: object) -> list[SearchHit]:
        output = body.get("output") if isinstance(body, dict) else None
        if not isinstance(output, list):
            return []
        found: dict[str, dict] = {}

        def add(raw: object, title: str = "", snippet: str = "", cited: bool = False) -> None:
            url = _keep(raw)
            if not url:
                return
            prev = found.setdefault(url, {"title": "", "snippet": "", "cited": False})
            if title and (cited or not prev["title"]):
                prev["title"] = title
            prev["cited"] = prev["cited"] or cited
            if len(snippet) > len(prev["snippet"]):
                prev["snippet"] = snippet

        for item in output:
            if not isinstance(item, dict):
                continue
            action = item.get("action")
            if isinstance(action, dict):
                for src in action.get("sources") or ():
                    if isinstance(src, dict):
                        add(src.get("url"), _clean(src.get("title"), 300))
            for part in item.get("content") or ():
                if not isinstance(part, dict):
                    continue
                text = part.get("text") if isinstance(part.get("text"), str) else ""
                for ann in part.get("annotations") or ():
                    if not isinstance(ann, dict):
                        continue
                    snippet = ""
                    start, end = ann.get("start_index"), ann.get("end_index")
                    if (
                        text
                        and isinstance(start, int)
                        and isinstance(end, int)
                        and 0 <= start <= len(text)
                    ):
                        lo = max(0, text.rfind("\n", 0, start) + 1)
                        hi = text.find("\n", max(start, end))
                        snippet = _snippet(text[lo : hi if hi >= 0 else len(text)])
                    add(ann.get("url"), _clean(ann.get("title"), 300), snippet, cited=True)
        ordered = sorted(found.items(), key=lambda kv: not kv[1]["cited"])  # stable
        return [SearchHit(u, m["title"] or _host_title(u), m["snippet"]) for u, m in ordered]

    def _gemini(self, query: str) -> list[SearchHit]:
        response = self._post(
            f"/gemini/responses/{GEMINI_MODEL}",
            {
                "contents": [{"role": "user", "parts": [{"text": query}]}],
                "tools": [{"googleSearch": {}}],
                "generationConfig": {
                    "maxOutputTokens": 6000,
                    "thinkingConfig": {"thinkingLevel": "low"},
                },
            },
        )
        if response is None or response.status_code != 200:
            return []
        try:
            body = response.json()
            candidates = body.get("candidates") or [] if isinstance(body, dict) else []
            if not isinstance(body, dict) or not candidates or not isinstance(candidates[0], dict):
                return []
            meta = candidates[0].get("groundingMetadata") or {}
            chunks = meta.get("groundingChunks") if isinstance(meta, dict) else None
            if not isinstance(chunks, list):
                return []
        except (ValueError, AttributeError, IndexError):
            return []
        # groundingSupports segments are the model's answer text attributed to
        # chunks; the longest one within the limit becomes that chunk's snippet.
        by_chunk: dict[int, str] = {}
        supports = meta.get("groundingSupports") if isinstance(meta, dict) else None
        for support in supports if isinstance(supports, list) else ():
            if not isinstance(support, dict):
                continue
            segment = support.get("segment")
            text = _snippet(segment.get("text")) if isinstance(segment, dict) else ""
            indices = support.get("groundingChunkIndices")
            for index in indices if (text and isinstance(indices, list)) else ():
                if isinstance(index, int) and len(text) > len(by_chunk.get(index, "")):
                    by_chunk[index] = text
        found: dict[str, SearchHit] = {}
        for index, chunk in enumerate(chunks):
            web = chunk.get("web") if isinstance(chunk, dict) else None
            if not isinstance(web, dict):
                continue
            url = _keep(web.get("uri"))
            if not url or (urlsplit(url).hostname or "").casefold() in _REDIRECT_HOSTS:
                continue
            snippet = by_chunk.get(index, "")
            prev = found.get(url)
            if prev is None or len(snippet) > len(prev.snippet):
                title = prev.title if prev else (
                    _clean(web.get("title"), 300) or _host_title(url)
                )
                found[url] = SearchHit(url, title, snippet)
        return list(found.values())
