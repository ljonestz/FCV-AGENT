"""Secondary-document distillation for the FCV Project Screener.

Primary project documents are still read through the normal Stage 1 path. This
module only handles secondary package/context documents by turning each one into
a compact, traceable card before Stage 1 receives it.
"""
from __future__ import annotations

import concurrent.futures
import json
import logging
import re
import time
from typing import Any

logger = logging.getLogger(__name__)


CARD_CHARS_2A = 2_800
CARD_CHARS_2B = 1_200
CARD_CHARS_CONTEXT = 1_800

SECONDARY_CARD_BUDGET_CHARS = 32_000
CONTEXT_RESERVE_CHARS = 7_000

DISTILL_MAX_TOKENS = 900
DISTILL_TIMEOUT_SECONDS = 120
# Per-document soft deadline: collect whatever chunks finished by then and
# merge them, rather than letting the hard timeout discard the whole document.
DISTILL_SOFT_DEADLINE_SECONDS = 95
# An LLM reduce call is only attempted when this much time is left.
REDUCE_MIN_REMAINING_SECONDS = 30
DISTILL_MAX_WORKERS = 4
DISTILL_POLL_SECONDS = 2
CONFIDENCE_FLOOR = 0.65
CHUNK_TARGET_CHARS = 20_000
CHUNK_REDUCE_THRESHOLD_CHARS = 24_000
MAX_CHUNKS_PER_DOC = 12

_RELEVANCE_TERMS = (
    "conflict", "fragil", "violence", "security", "displac", "refugee", "idp",
    "grievance", "grm", "stakeholder", "safeguard", "escp", "esrs", "sort",
    "dli", "prior action", "policy matrix", "governance", "exclusion", "livelihood",
    "resilience", "climate", "risk", "rra", "cpf", "conflit", "fragilit",
    "securite", "sécurité", "deplace", "déplacé", "plaintes", "gouvernance",
)

HAIKU_MODEL = "claude-haiku-5-5"

TIER_2A_TYPES = {
    "policy_matrix",
    "dli_matrix",
    "sort",
    "escp",
    "sep",
    "results_framework",
}
PACKAGE_TYPES = TIER_2A_TYPES | {"package_other"}
CONTEXT_TYPES = {"rra", "cpf", "other_context"}

TYPE_LABELS = {
    "policy_matrix": "Policy Matrix / Prior Actions",
    "dli_matrix": "DLI Matrix / PAP",
    "sort": "SORT",
    "escp": "ESCP / ESRS",
    "sep": "SEP",
    "results_framework": "Results Framework",
    "package_other": "Project Package (other)",
    "rra": "RRA",
    "cpf": "CPF / CEN",
    "other_context": "Context (other)",
}


def _schema_instructions(role: str) -> str:
    if role == "context":
        allowed = "rra, cpf, other_context"
        schema = (
            "Then extract by detected_type:\n"
            "- rra: `drivers` = ranked top conflict drivers as short strings; "
            "`at_risk` = at-risk groups and geographies as short strings.\n"
            "- cpf: `pillars` = core pillars, focus areas, or higher-level "
            "objectives as short strings.\n"
            "- other_context: `key_facts` = 5-8 FCV-relevant facts as short "
            "strings, or ['No FCV-relevant content found'].\n"
        )
    else:
        allowed = (
            "policy_matrix, dli_matrix, sort, escp, sep, "
            "results_framework, package_other"
        )
        schema = (
            "Then extract by detected_type:\n"
            "- policy_matrix: `items` = prior actions or triggers as "
            "'<policy area>: <one-line description>'; prefix '[FCV] ' when a "
            "distributional, exclusion, or conflict-sensitivity angle is present.\n"
            "- dli_matrix: `items` = DLIs as '<indicator> | target: <t> | "
            "verification: <v>'; add FCV-relevant PAP actions prefixed '[PAP] '.\n"
            "- sort: `ratings` = '<risk category>: <rating>' strings, quoting "
            "political and governance, security, and FCV/fragility ratings; "
            "`notes` = one line per high/substantial rating where rationale is given.\n"
            "- escp: `commitments` = key E&S commitments; `sea_sh` = SEA/SH "
            "risk rating and mitigation commitments; include security-of-personnel "
            "and labour-influx items when present.\n"
            "- sep: `grm` = grievance mechanism design and accessibility; "
            "`inclusion` = vulnerable/excluded-group engagement provisions; "
            "`access` = stakeholder-access constraints.\n"
            "- results_framework: `indicators` = PDO-level and FCV-sensitive "
            "intermediate indicators with baselines/targets where present.\n"
            "- package_other: `key_facts` = 5-8 FCV-relevant facts as short "
            "strings, or ['No FCV-relevant content found'].\n"
        )

    return (
        "You are distilling ONE supporting document for an FCV screening tool. "
        "Do not assess the document. Extract only what is present in the text. "
        "Do not invent, infer beyond the text, or use outside knowledge. "
        "Write all extracted output fields in English, even if the source document "
        "is in French or another language.\n\n"
        f"First classify `detected_type` as one of: {allowed}. "
        "Also return `confidence` from 0.0 to 1.0 for that classification.\n\n"
        f"{schema}\n"
        "Return ONLY one JSON object with keys: detected_type, confidence, and "
        "the extraction fields named above for that type. No prose and no "
        "markdown fences."
    )


def _card_cap_for_tier(tier: str) -> int:
    return {
        "2A": CARD_CHARS_2A,
        "2B": CARD_CHARS_2B,
        "context": CARD_CHARS_CONTEXT,
    }.get(tier, CARD_CHARS_2B)


def _role_for(dp: dict[str, Any]) -> str:
    return "context" if dp.get("label") == "CONTEXT DOCUMENT" else "package"


def _normalise_type(detected_type: str, role: str, confidence: float) -> str:
    detected_type = (detected_type or "").strip().lower()
    if role == "context":
        if detected_type not in CONTEXT_TYPES or confidence < CONFIDENCE_FLOOR:
            return "other_context"
        return detected_type
    if detected_type not in PACKAGE_TYPES:
        return "package_other"
    if detected_type in TIER_2A_TYPES and confidence < CONFIDENCE_FLOOR:
        return "package_other"
    return detected_type


def _tier_for(detected_type: str, role: str) -> str:
    if role == "context":
        return "context"
    if detected_type in TIER_2A_TYPES:
        return "2A"
    return "2B"


def _coerce_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    return [text] if text else []


def _render_card(name: str, detected_type: str, tier: str, fields: dict[str, Any]) -> str:
    label = TYPE_LABELS.get(detected_type, detected_type or "Document")
    lines = [f"Source: {name}", f"[Detected: {label}]"]

    def add_bullets(title: str, items: Any) -> None:
        values = _coerce_list(items)
        if not values:
            return
        lines.append(f"{title}:")
        for item in values:
            lines.append(f"  - {item}")

    add_bullets("CONFLICT DRIVERS", fields.get("drivers"))
    add_bullets("AT-RISK GROUPS / GEOGRAPHIES", fields.get("at_risk"))
    add_bullets("CPF PILLARS", fields.get("pillars"))
    if detected_type in {"policy_matrix", "dli_matrix"}:
        add_bullets("PRIOR ACTIONS / TRIGGERS", fields.get("items"))
    add_bullets("RISK RATINGS", fields.get("ratings"))
    add_bullets("RATING NOTES", fields.get("notes"))
    add_bullets("E&S COMMITMENTS", fields.get("commitments"))
    add_bullets("SEA/SH", fields.get("sea_sh"))
    add_bullets("GRM", fields.get("grm"))
    add_bullets("INCLUSION", fields.get("inclusion"))
    add_bullets("STAKEHOLDER ACCESS", fields.get("access"))
    add_bullets("FCV-SENSITIVE INDICATORS", fields.get("indicators"))
    add_bullets("KEY FACTS", fields.get("key_facts"))

    if len(lines) == 2:
        lines.append("KEY FACTS:")
        lines.append("  - No structured content extracted.")

    text = "\n".join(lines).strip()
    cap = _card_cap_for_tier(tier)
    if len(text) > cap:
        text = text[:cap].rstrip() + "\n  - [card truncated to fit budget]"
    return text


def _parse_json_response(raw: str) -> dict[str, Any]:
    raw = (raw or "").strip()
    if raw.startswith("```"):
        raw = raw.strip("`").strip()
        if raw.lower().startswith("json"):
            raw = raw[4:].strip()
    start = raw.find("{")
    end = raw.rfind("}")
    if start == -1 or end == -1 or end < start:
        return {}
    return json.loads(raw[start:end + 1])


def _split_into_chunks(text: str, target_chars: int = CHUNK_TARGET_CHARS) -> list[str]:
    """Split text along paragraph/heading boundaries into bounded chunks."""
    source = str(text or "").strip()
    if not source:
        return []
    if len(source) <= target_chars:
        return [source]
    paragraphs = re.split(r"\n{2,}|(?=\n#{1,4}\s)", source)
    chunks: list[str] = []
    current: list[str] = []
    cur_len = 0
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if len(para) > target_chars:
            if current:
                chunks.append("\n\n".join(current))
                current, cur_len = [], 0
            for start in range(0, len(para), target_chars):
                chunks.append(para[start:start + target_chars])
            continue
        added_len = len(para) + (2 if current else 0)
        if current and cur_len + added_len > target_chars:
            chunks.append("\n\n".join(current))
            current = [para]
            cur_len = len(para)
        else:
            current.append(para)
            cur_len += added_len
    if current:
        chunks.append("\n\n".join(current))
    return chunks or [source[:target_chars]]


def _select_relevant_chunks(
    chunks: list[str],
    max_chunks: int = MAX_CHUNKS_PER_DOC,
) -> tuple[list[str], int]:
    """Keep chunk 0 (intro/TOC) plus highest-scoring FCV chunks in document order."""
    total = len(chunks)
    if total <= max_chunks:
        return chunks, total
    scored: list[tuple[int, int]] = []
    for idx in range(1, total):
        lower = chunks[idx].casefold()
        score = sum(lower.count(term) for term in _RELEVANCE_TERMS)
        scored.append((score, idx))
    scored.sort(key=lambda pair: (-pair[0], pair[1]))
    chosen_indices = sorted([0, *(idx for _, idx in scored[:max_chunks - 1])])
    return [chunks[i] for i in chosen_indices], total


def _extract_response_text(response: Any) -> str:
    """Extract concatenated text from Anthropic/mAI response blocks safely."""
    blocks = getattr(response, "content", None)
    if not isinstance(blocks, (list, tuple)):
        text_val = getattr(response, "text", None)
        return text_val.strip() if isinstance(text_val, str) else ""
    parts: list[str] = []
    for block in blocks:
        text_val = (
            block.get("text")
            if isinstance(block, dict)
            else getattr(block, "text", None)
        )
        if isinstance(text_val, str) and text_val.strip():
            parts.append(text_val.strip())
    return "\n".join(parts).strip()


def _distill_chunk_text(snippet: str, role: str, api_client: Any, *, chunk_label: str = "") -> dict[str, Any]:
    prefix = f"--- {chunk_label} ---\n" if chunk_label else "--- DOCUMENT START ---\n"
    response = api_client.messages.create(
        model=HAIKU_MODEL,
        max_tokens=DISTILL_MAX_TOKENS,
        messages=[{
            "role": "user",
            "content": _schema_instructions(role) + "\n\n" + prefix + snippet,
        }],
    )
    raw = _extract_response_text(response)
    return _parse_json_response(raw)


def _merge_chunk_results_deterministically(chunk_dicts: list[dict[str, Any]], role: str) -> dict[str, Any]:
    merged: dict[str, Any] = {}
    type_scores: dict[str, float] = {}
    list_keys = (
        "drivers", "at_risk", "pillars", "items", "ratings", "notes",
        "commitments", "sea_sh", "grm", "inclusion", "access",
        "indicators", "key_facts",
    )
    for item in chunk_dicts:
        dtype = str(item.get("detected_type", "") or "").strip().lower()
        try:
            conf = float(item.get("confidence", 0.0))
        except (TypeError, ValueError):
            conf = 0.0
        if dtype:
            type_scores[dtype] = type_scores.get(dtype, 0.0) + max(0.1, conf)
        for key in list_keys:
            values = _coerce_list(item.get(key))
            if not values:
                continue
            bucket = merged.setdefault(key, [])
            seen = set(bucket)
            for v in values:
                if v not in seen:
                    bucket.append(v)
                    seen.add(v)
    best_type = max(type_scores, key=type_scores.get) if type_scores else (
        "other_context" if role == "context" else "package_other"
    )
    confs = []
    for item in chunk_dicts:
        try:
            confs.append(float(item.get("confidence", 0.0)))
        except (TypeError, ValueError):
            pass
    merged["detected_type"] = best_type
    merged["confidence"] = max(confs) if confs else 0.7
    return merged


def _reduce_chunk_results(
    chunk_dicts: list[dict[str, Any]],
    role: str,
    name: str,
    api_client: Any,
) -> dict[str, Any]:
    fallback = _merge_chunk_results_deterministically(chunk_dicts, role)
    try:
        payload = json.dumps(chunk_dicts, ensure_ascii=False)[:CHUNK_TARGET_CHARS]
        response = api_client.messages.create(
            model=HAIKU_MODEL,
            max_tokens=DISTILL_MAX_TOKENS,
            messages=[{
                "role": "user",
                "content": (
                    _schema_instructions(role)
                    + "\n\nSynthesize these parallel chunk extractions from a single document "
                    "(deduplicate and keep the strongest facts; output in English):\n"
                    + payload
                ),
            }],
        )
        reduced = _parse_json_response(_extract_response_text(response))
        if isinstance(reduced, dict) and any(reduced.get(k) for k in reduced if k not in {"detected_type", "confidence"}):
            return reduced
    except Exception as exc:  # noqa: BLE001
        logger.warning("Chunk reduce fallback for %s (%s)", name, type(exc).__name__)
    return fallback


def _no_retry_client(api_client: Any) -> Any:
    """Chunk calls run under a deadline; SDK retries would only push them past it."""
    with_options = getattr(api_client, "with_options", None)
    if callable(with_options):
        try:
            return with_options(max_retries=0)
        except Exception:  # noqa: BLE001 - fall back to the shared client.
            return api_client
    return api_client


def _distill_one(dp: dict[str, Any], api_client: Any) -> dict[str, Any]:
    role = _role_for(dp)
    name = dp.get("name", "document")
    raw_text = dp.get("raw_text") or ""
    partial_read = None
    started = time.monotonic()
    try:
        if len(raw_text) <= CHUNK_REDUCE_THRESHOLD_CHARS:
            data = _distill_chunk_text(raw_text, role, api_client)
        else:
            chunks = _split_into_chunks(raw_text, CHUNK_TARGET_CHARS)
            selected, total_chunks = _select_relevant_chunks(chunks, MAX_CHUNKS_PER_DOC)
            if total_chunks > len(selected):
                partial_read = {
                    "name": name,
                    "chunks_read": len(selected),
                    "chunks_total": total_chunks,
                }
            chunk_dicts: list[dict[str, Any]] = []
            max_workers = max(1, min(DISTILL_MAX_WORKERS, len(selected)))
            chunk_client = _no_retry_client(api_client)
            chunk_pool = concurrent.futures.ThreadPoolExecutor(max_workers=max_workers)
            try:
                futures = [
                    chunk_pool.submit(
                        _distill_chunk_text,
                        chunk,
                        role,
                        chunk_client,
                        chunk_label=f"CHUNK {idx + 1} OF {len(selected)}",
                    )
                    for idx, chunk in enumerate(selected)
                ]
                remaining = DISTILL_SOFT_DEADLINE_SECONDS - (time.monotonic() - started)
                done, not_done = concurrent.futures.wait(futures, timeout=max(1.0, remaining))
                for future in futures:
                    if future not in done:
                        continue
                    try:
                        parsed = future.result()
                        if isinstance(parsed, dict) and parsed:
                            chunk_dicts.append(parsed)
                    except Exception as chunk_exc:  # noqa: BLE001
                        detail = getattr(chunk_exc, "name", "") or str(chunk_exc)[:80]
                        logger.warning(
                            "Distillation chunk failed for %s (%s: %s)",
                            name,
                            type(chunk_exc).__name__,
                            detail,
                        )
                if not_done:
                    logger.warning(
                        "Distillation soft deadline for %s: %d of %d chunks finished",
                        name, len(done), len(futures),
                    )
            finally:
                # Do not wait for slow chunks: their results would be discarded anyway.
                chunk_pool.shutdown(wait=False, cancel_futures=True)
            if not chunk_dicts:
                raise RuntimeError("all chunks failed to distill")
            finished = len(chunk_dicts)
            if finished < len(selected):
                partial_read = {
                    "name": name,
                    "chunks_read": finished,
                    "chunks_total": total_chunks,
                }
            if len(chunk_dicts) == 1:
                data = chunk_dicts[0]
            elif DISTILL_TIMEOUT_SECONDS - (time.monotonic() - started) >= REDUCE_MIN_REMAINING_SECONDS:
                data = _reduce_chunk_results(chunk_dicts, role, name, chunk_client)
            else:
                data = _merge_chunk_results_deterministically(chunk_dicts, role)
        try:
            confidence = float(data.get("confidence", 0.0))
        except (TypeError, ValueError):
            confidence = 0.0
        detected_type = _normalise_type(
            str(data.get("detected_type", "")), role, confidence
        )
        tier = _tier_for(detected_type, role)
        card = _render_card(name, detected_type, tier, data)
        return {
            "name": name,
            "role": role,
            "detected_type": detected_type,
            "confidence": confidence,
            "tier": tier,
            "card": card,
            "chars": len(card),
            "failed": False,
            "partial_read": partial_read,
        }
    except Exception as exc:  # noqa: BLE001 - one failed doc must not sink Stage 1.
        logger.warning("Distillation failed for %s (%s)", name, type(exc).__name__)
        return _failure_result(dp, type(exc).__name__)


def _failure_result(dp: dict[str, Any], error: str) -> dict[str, Any]:
    return {
        "name": dp.get("name", "document"),
        "role": _role_for(dp),
        "detected_type": "other_context" if _role_for(dp) == "context" else "package_other",
        "confidence": 0.0,
        "tier": "context" if _role_for(dp) == "context" else "2B",
        "card": None,
        "chars": 0,
        "failed": True,
        "error": error,
    }


def _apply_budget(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    context = [r for r in results if r["role"] == "context"]
    package_2a = [r for r in results if r["role"] == "package" and r["tier"] == "2A"]
    package_2b = [r for r in results if r["role"] == "package" and r["tier"] == "2B"]

    spent_total = 0
    spent_context = 0

    def keep_or_mark(result: dict[str, Any], reserve_context: bool = False) -> None:
        nonlocal spent_context, spent_total
        if result["failed"]:
            result["overflow_reason"] = "distillation_failed"
            return
        if reserve_context and spent_context + result["chars"] <= CONTEXT_RESERVE_CHARS:
            spent_context += result["chars"]
            spent_total += result["chars"]
            result["overflow_reason"] = None
            return
        if spent_total + result["chars"] <= SECONDARY_CARD_BUDGET_CHARS:
            spent_total += result["chars"]
            result["overflow_reason"] = None
            return
        result["overflow_reason"] = "budget_reached"

    for result in context:
        keep_or_mark(result, reserve_context=True)
    for result in package_2a:
        keep_or_mark(result)
    for result in package_2b:
        keep_or_mark(result)
    return results


def _sse(payload: dict[str, Any]) -> str:
    return f"data: {json.dumps(payload)}\n\n"


def _mark_result_on_doc_part(result: dict[str, Any], dp: dict[str, Any]) -> dict[str, Any] | None:
    reason = result.get("overflow_reason")
    dp["detected_type"] = result["detected_type"]
    dp["tier"] = result["tier"]
    dp["distilled"] = True
    dp["char_limit"] = _card_cap_for_tier(result["tier"])
    dp["overflow_reason"] = reason
    if result.get("partial_read"):
        dp["partial_read"] = result["partial_read"]
    else:
        dp.pop("partial_read", None)
    if reason == "distillation_failed":
        dp["raw_text"] = (
            "[Could not distill this document automatically - "
            f"included by name only: {result['name']}]"
        )
        return {"name": result["name"], "reason": "distillation_failed"}
    if reason == "budget_reached":
        dp["raw_text"] = (
            "[Uploaded, not distilled (secondary-document budget reached): "
            f"{result['name']}]"
        )
        return {"name": result["name"], "reason": "budget_reached"}
    dp["raw_text"] = result["card"] or f"[No content extracted: {result['name']}]"
    return None


def _iter_distillation_events(
    dps: list[dict[str, Any]],
    api_client: Any,
):
    """Yield distillation results as soon as each doc finishes or times out."""
    max_workers = max(1, min(DISTILL_MAX_WORKERS, len(dps)))
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=max_workers)
    try:
        future_to_dp = {pool.submit(_distill_one, dp, api_client): dp for dp in dps}
        # A queued document's clock starts when it begins running, not when it
        # was submitted, so documents beyond the worker count are not timed out
        # while they wait their turn.
        start_times: dict[Any, float] = {}
        pending = set(future_to_dp)
        while pending:
            done, _ = concurrent.futures.wait(
                pending,
                timeout=DISTILL_POLL_SECONDS,
                return_when=concurrent.futures.FIRST_COMPLETED,
            )
            emitted = False
            for future in done:
                pending.remove(future)
                dp = future_to_dp[future]
                try:
                    result = future.result()
                except Exception as exc:  # noqa: BLE001
                    result = _failure_result(dp, str(exc)[:200])
                result["_dp"] = dp
                yield "result", result
                emitted = True

            now = time.monotonic()
            for future in list(pending):
                if future not in start_times:
                    if future.running():
                        start_times[future] = now
                    continue
                if now - start_times[future] >= DISTILL_TIMEOUT_SECONDS:
                    dp = future_to_dp[future]
                    future.cancel()
                    pending.remove(future)
                    result = _failure_result(
                        dp, f"timed out after {DISTILL_TIMEOUT_SECONDS}s"
                    )
                    result["_dp"] = dp
                    yield "result", result
                    emitted = True

            if pending and not emitted:
                yield "keepalive", {"pending": len(pending)}
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def distill_doc_parts_stream(secondary_dps: list[dict[str, Any]], api_client: Any, executor: Any):
    """Distill secondary doc_parts in place, yielding SSE-ready progress events.

    The `executor` argument is accepted for compatibility with app.py integration.
    A private bounded pool is used internally so an assessment worker cannot
    starve the shared assessment executor while waiting for its own subtasks.
    """
    del executor
    dps = list(secondary_dps or [])
    if not dps:
        return

    yield _sse({
        "status": "preprocessing",
        "preprocessing": {"phase": "distilling", "total": len(dps)},
    })

    results_by_id: dict[int, dict[str, Any]] = {}
    completed = 0
    for kind, payload in _iter_distillation_events(dps, api_client):
        if kind == "keepalive":
            yield _sse({
                "keepalive": True,
                "stage": 1,
                "status": "preprocessing",
                "preprocessing": {
                    "phase": "distilling_wait",
                    "pending": payload["pending"],
                    "total": len(dps),
                },
            })
            continue

        result = payload
        completed += 1
        results_by_id[id(result["_dp"])] = result
        yield _sse({
            "status": "preprocessing",
            "preprocessing": {
                "phase": "distilled_one",
                "name": result["name"],
                "detected_type": result["detected_type"],
                "done": completed,
                "total": len(dps),
            },
        })

    results = []
    for dp in dps:
        result = results_by_id.get(id(dp))
        if result is None:
            result = _failure_result(dp, "no distillation result")
            result["_dp"] = dp
        results.append(result)

    _apply_budget(results)
    overflow = []
    partial_reads = []
    for result in results:
        overflow_item = _mark_result_on_doc_part(result, result["_dp"])
        if overflow_item:
            overflow.append(overflow_item)
        if result.get("partial_read") and not result.get("overflow_reason"):
            partial_reads.append(result["partial_read"])

    yield _sse({
        "status": "preprocessing",
        "preprocessing": {
            "phase": "complete",
            "distilled": sum(1 for result in results if not result.get("overflow_reason")),
            "overflow": overflow,
            "partial_reads": partial_reads,
        },
    })
