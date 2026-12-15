"""Unit tests for secondary-document distillation."""
import json
import concurrent.futures
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import fcv_distillation


class FakeMessages:
    def __init__(self, response_text=None, error=None):
        self.response_text = response_text
        self.error = error
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(
            content=[SimpleNamespace(text=self.response_text)]
        )


class FakeClient:
    def __init__(self, response_text=None, error=None):
        self.messages = FakeMessages(response_text=response_text, error=error)


def _parse_events(events):
    payloads = []
    for event in events:
        assert event.startswith("data: ")
        payloads.append(json.loads(event[6:].strip()))
    return payloads


def test_distills_package_doc_into_traceable_card():
    client = FakeClient(json.dumps({
        "detected_type": "sort",
        "confidence": 0.94,
        "ratings": [
            "Political and governance: Substantial",
            "Security: High",
        ],
        "notes": ["Security risk reflects contested access in border areas."],
    }))
    doc_parts = [{
        "label": "PACKAGE INSTRUMENT",
        "name": "SORT.pdf",
        "raw_text": "Systematic Operations Risk-rating Tool content",
        "page_count": 2,
        "char_limit": 25_000,
    }]

    with ThreadPoolExecutor(max_workers=1) as executor:
        events = list(fcv_distillation.distill_doc_parts_stream(
            doc_parts, client, executor
        ))

    assert doc_parts[0]["distilled"] is True
    assert doc_parts[0]["tier"] == "2A"
    assert doc_parts[0]["detected_type"] == "sort"
    assert doc_parts[0]["char_limit"] == fcv_distillation.CARD_CHARS_2A
    assert "[Detected: SORT]" in doc_parts[0]["raw_text"]
    assert "Political and governance: Substantial" in doc_parts[0]["raw_text"]
    assert "Source: SORT.pdf" in doc_parts[0]["raw_text"]
    assert any(
        payload.get("preprocessing", {}).get("phase") == "complete"
        for payload in _parse_events(events)
    )


def test_distillation_yields_completed_doc_before_all_docs_finish(monkeypatch):
    """A slow secondary doc should not create a silent preprocessing gap."""
    slow_started = threading.Event()
    release_slow = threading.Event()

    def fake_distill(dp, _api_client):
        if dp["name"] == "fast.pdf":
            return {
                "name": dp["name"],
                "role": "package",
                "detected_type": "sort",
                "confidence": 0.9,
                "tier": "2A",
                "card": "Source: fast.pdf\nFAST CARD",
                "chars": 26,
                "failed": False,
            }
        slow_started.set()
        release_slow.wait(timeout=2)
        return {
            "name": dp["name"],
            "role": "context",
            "detected_type": "rra",
            "confidence": 0.9,
            "tier": "context",
            "card": "Source: slow.pdf\nSLOW CARD",
            "chars": 26,
            "failed": False,
        }

    monkeypatch.setattr(fcv_distillation, "_distill_one", fake_distill)
    doc_parts = [
        {
            "label": "PACKAGE INSTRUMENT",
            "name": "fast.pdf",
            "raw_text": "sort",
            "page_count": 1,
            "char_limit": 25_000,
        },
        {
            "label": "CONTEXT DOCUMENT",
            "name": "slow.pdf",
            "raw_text": "rra",
            "page_count": 1,
            "char_limit": 30_000,
        },
    ]

    with ThreadPoolExecutor(max_workers=2) as executor:
        gen = fcv_distillation.distill_doc_parts_stream(
            doc_parts, FakeClient("{}"), executor
        )
        first = json.loads(next(gen)[6:].strip())
        assert first["preprocessing"]["phase"] == "distilling"

        with ThreadPoolExecutor(max_workers=1) as poller:
            next_event = poller.submit(next, gen)
            assert slow_started.wait(timeout=0.2)
            try:
                payload = json.loads(next_event.result(timeout=0.2)[6:].strip())
            except concurrent.futures.TimeoutError:
                release_slow.set()
                next_event.result(timeout=2)
                raise AssertionError(
                    "distillation did not yield progress until every doc finished"
                )
            finally:
                release_slow.set()

    assert payload["preprocessing"]["phase"] == "distilled_one"
    assert payload["preprocessing"]["name"] == "fast.pdf"


def test_low_confidence_package_doc_falls_back_to_generic_tier():
    client = FakeClient(json.dumps({
        "detected_type": "sort",
        "confidence": 0.2,
        "key_facts": ["The document mentions implementation in insecure areas."],
    }))
    doc_parts = [{
        "label": "PACKAGE INSTRUMENT",
        "name": "unclear-annex.pdf",
        "raw_text": "This annex is ambiguous.",
        "page_count": 1,
        "char_limit": 25_000,
    }]

    with ThreadPoolExecutor(max_workers=1) as executor:
        list(fcv_distillation.distill_doc_parts_stream(doc_parts, client, executor))

    assert doc_parts[0]["tier"] == "2B"
    assert doc_parts[0]["detected_type"] == "package_other"
    assert doc_parts[0]["char_limit"] == fcv_distillation.CARD_CHARS_2B
    assert "[Detected: Project Package (other)]" in doc_parts[0]["raw_text"]


def test_context_cards_are_kept_when_budget_is_tight(monkeypatch):
    monkeypatch.setattr(fcv_distillation, "SECONDARY_CARD_BUDGET_CHARS", 95)
    monkeypatch.setattr(fcv_distillation, "CONTEXT_RESERVE_CHARS", 80)

    def fake_distill(dp, _api_client):
        if dp["label"] == "CONTEXT DOCUMENT":
            return {
                "name": dp["name"],
                "role": "context",
                "detected_type": "rra",
                "confidence": 0.9,
                "tier": "context",
                "card": "Source: RRA.pdf\nCONFLICT DRIVERS:\n  - land conflict",
                "chars": 54,
                "failed": False,
            }
        return {
            "name": dp["name"],
            "role": "package",
            "detected_type": "sort",
            "confidence": 0.9,
            "tier": "2A",
            "card": "Source: SORT.pdf\n" + ("x" * 70),
            "chars": 87,
            "failed": False,
        }

    monkeypatch.setattr(fcv_distillation, "_distill_one", fake_distill)
    doc_parts = [
        {
            "label": "PACKAGE INSTRUMENT",
            "name": "SORT.pdf",
            "raw_text": "sort",
            "page_count": 1,
            "char_limit": 25_000,
        },
        {
            "label": "CONTEXT DOCUMENT",
            "name": "RRA.pdf",
            "raw_text": "rra",
            "page_count": 1,
            "char_limit": 30_000,
        },
    ]

    with ThreadPoolExecutor(max_workers=2) as executor:
        list(fcv_distillation.distill_doc_parts_stream(
            doc_parts, FakeClient("{}"), executor
        ))

    assert "CONFLICT DRIVERS" in doc_parts[1]["raw_text"]
    assert doc_parts[1]["overflow_reason"] is None
    assert "budget reached" in doc_parts[0]["raw_text"]
    assert doc_parts[0]["overflow_reason"] == "budget_reached"


def test_failed_distillation_produces_named_failure_stub():
    client = FakeClient(error=RuntimeError("model unavailable"))
    doc_parts = [{
        "label": "CONTEXT DOCUMENT",
        "name": "CPF.pdf",
        "raw_text": "Country Partnership Framework",
        "page_count": 1,
        "char_limit": 30_000,
    }]

    with ThreadPoolExecutor(max_workers=1) as executor:
        events = list(fcv_distillation.distill_doc_parts_stream(
            doc_parts, client, executor
        ))

    assert doc_parts[0]["distilled"] is True
    assert doc_parts[0]["overflow_reason"] == "distillation_failed"
    assert "Could not distill this document automatically" in doc_parts[0]["raw_text"]
    assert "CPF.pdf" in doc_parts[0]["raw_text"]
    complete_events = [
        payload for payload in _parse_events(events)
        if payload.get("preprocessing", {}).get("phase") == "complete"
    ]
    assert complete_events
    assert complete_events[0]["preprocessing"]["overflow"] == [
        {"name": "CPF.pdf", "reason": "distillation_failed"}
    ]


def test_distillation_timeout_returns_named_stub_without_waiting(monkeypatch):
    monkeypatch.setattr(fcv_distillation, "DISTILL_TIMEOUT_SECONDS", 0.01)
    monkeypatch.setattr(fcv_distillation, "DISTILL_POLL_SECONDS", 0.005)

    def slow_distill(dp, _api_client):
        time.sleep(0.2)
        return {
            "name": dp["name"],
            "role": "package",
            "detected_type": "sort",
            "confidence": 0.9,
            "tier": "2A",
            "card": "This should arrive too late.",
            "chars": 28,
            "failed": False,
        }

    monkeypatch.setattr(fcv_distillation, "_distill_one", slow_distill)
    doc_parts = [{
        "label": "PACKAGE INSTRUMENT",
        "name": "slow-sort.pdf",
        "raw_text": "sort",
        "page_count": 1,
        "char_limit": 25_000,
    }]

    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=1) as executor:
        events = list(fcv_distillation.distill_doc_parts_stream(
            doc_parts, FakeClient("{}"), executor
        ))
    elapsed = time.monotonic() - started

    assert elapsed < 0.15
    assert doc_parts[0]["overflow_reason"] == "distillation_failed"
    assert "slow-sort.pdf" in doc_parts[0]["raw_text"]
    complete_events = [
        payload for payload in _parse_events(events)
        if payload.get("preprocessing", {}).get("phase") == "complete"
    ]
    assert complete_events[0]["preprocessing"]["overflow"] == [
        {"name": "slow-sort.pdf", "reason": "distillation_failed"}
    ]


def test_chunked_distillation_selects_relevant_chunks_and_reports_partial_reads():
    class CountingClient:
        def __init__(self):
            self.calls = []
            self.messages = self

        def create(self, **kwargs):
            self.calls.append(kwargs)
            content = kwargs["messages"][0]["content"]
            if "Synthesize these parallel chunk extractions" in content:
                payload = {
                    "detected_type": "rra",
                    "confidence": 0.92,
                    "drivers": ["Reduced subnational conflict driver"],
                    "at_risk": ["Displaced border households"],
                }
            else:
                payload = {
                    "detected_type": "rra",
                    "confidence": 0.9,
                    "drivers": [f"Driver chunk {len(self.calls)}"],
                    "at_risk": ["Pastoralists"],
                }
            return SimpleNamespace(content=[SimpleNamespace(text=json.dumps(payload))])

    filler = ("Neutral administrative boilerplate sentence. " * 40) + "\n\n"
    rich = ("Conflict fragility displacement grievance safeguard risk security driver. " * 25) + "\n\n"
    # 18 chunks (~21k each? Use smaller target in test by calling helper + >24k trigger)
    large_doc = (filler * 12) + "\n\n" + (rich * 8) + "\n\n" + (filler * 12)
    doc_parts = [{
        "label": "CONTEXT DOCUMENT",
        "name": "Huge_RRA.pdf",
        "raw_text": large_doc,
        "page_count": 320,
        "char_limit": 30_000,
    }]
    client = CountingClient()
    with ThreadPoolExecutor(max_workers=1) as executor:
        events = list(fcv_distillation.distill_doc_parts_stream(doc_parts, client, executor))

    assert len(client.calls) >= 2
    assert "Reduced subnational conflict driver" in doc_parts[0]["raw_text"]

    # Also test partial_read truncation at MAX_CHUNKS_PER_DOC
    chunks = [f"Section {i} " + ("filler " * 100) for i in range(20)]
    chunks[18] = "Section 18 conflict fragility displacement security risk grievance"
    selected, total = fcv_distillation._select_relevant_chunks(chunks, max_chunks=4)
    assert total == 20
    assert len(selected) == 4
    assert selected[0].startswith("Section 0")
    assert any("Section 18" in c for c in selected)
    assert any("partial_reads" in p.get("preprocessing", {}) for p in _parse_events(events))


class _SlowChunkMessages:
    """First two chunk calls answer at once; the rest outlast the soft deadline."""

    def __init__(self):
        self.lock = threading.Lock()
        self.calls = 0

    def create(self, **kwargs):
        with self.lock:
            self.calls += 1
            n = self.calls
        if n > 2:
            time.sleep(3)
        return SimpleNamespace(content=[SimpleNamespace(text=json.dumps({
            "detected_type": "rra",
            "confidence": 0.9,
            "drivers": [f"Driver from call {n}"],
        }))])


def test_soft_deadline_keeps_finished_chunks(monkeypatch):
    monkeypatch.setattr(fcv_distillation, "DISTILL_SOFT_DEADLINE_SECONDS", 1)
    monkeypatch.setattr(fcv_distillation, "DISTILL_TIMEOUT_SECONDS", 2)
    monkeypatch.setattr(fcv_distillation, "DISTILL_MAX_WORKERS", 2)
    client = SimpleNamespace(messages=_SlowChunkMessages())
    paragraph = "Conflict drivers and violence in the region. " * 60
    dp = {
        "label": "CONTEXT DOCUMENT",
        "name": "Big RRA.docx",
        "raw_text": "\n\n".join([paragraph] * 120),
    }
    started = time.monotonic()
    result = fcv_distillation._distill_one(dp, client)
    elapsed = time.monotonic() - started
    assert result["failed"] is False
    assert "Driver from call" in result["card"]
    assert result["partial_read"]["chunks_read"] < result["partial_read"]["chunks_total"]
    assert elapsed < 3, "slow chunks must not hold the document past the soft deadline"


def test_no_retry_client_uses_with_options():
    seen = {}

    class _Client:
        def with_options(self, **kwargs):
            seen.update(kwargs)
            return "copy"

    assert fcv_distillation._no_retry_client(_Client()) == "copy"
    assert seen == {"max_retries": 0}
    plain = object()
    assert fcv_distillation._no_retry_client(plain) is plain
