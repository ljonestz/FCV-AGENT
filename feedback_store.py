"""Append-only JSONL store for user feedback, with JSONL and CSV export."""

from __future__ import annotations

import csv
import io
import json
import os
import threading
from pathlib import Path

from fcv_feedback import RUN_CONTEXT_KEYS

_BASE_COLUMNS = (
    "id", "timestamp", "build", "kind", "source", "page", "rating", "rating_label",
    "problem_types", "description", "suggestion", "contact", "user",
)
_FILE_NAME = "feedback.jsonl"
# Shared by every store instance: default_store() builds a new one per request.
_WRITE_LOCK = threading.Lock()


class FeedbackStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = _WRITE_LOCK

    def append(self, record: dict) -> None:
        line = json.dumps(record, ensure_ascii=False) + "\n"
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(line)

    def read_all(self) -> list[dict]:
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        records = []
        for line in text.splitlines():
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except ValueError:
                continue
            if isinstance(item, dict):
                records.append(item)
        return records

    def export_jsonl(self) -> str:
        return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in self.read_all())

    def export_csv(self) -> str:
        columns = list(_BASE_COLUMNS) + [f"run_{k}" for k in RUN_CONTEXT_KEYS]
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for rec in self.read_all():
            row = {c: rec.get(c) for c in _BASE_COLUMNS}
            row["problem_types"] = "; ".join(rec.get("problem_types") or [])
            context = rec.get("run_context") or {}
            for key in RUN_CONTEXT_KEYS:
                row[f"run_{key}"] = context.get(key, "")
            writer.writerow({k: ("" if v is None else spreadsheet_safe(v)) for k, v in row.items()})
        return out.getvalue()


_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def spreadsheet_safe(value: object) -> object:
    """Stop spreadsheet apps from treating user text as a formula."""
    if isinstance(value, str) and value.startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value


def default_store() -> FeedbackStore:
    directory = os.environ.get("FCV_FEEDBACK_DIR", "").strip()
    base = Path(directory) if directory else Path(__file__).resolve().parent / "instance" / "feedback"
    return FeedbackStore(base / _FILE_NAME)
