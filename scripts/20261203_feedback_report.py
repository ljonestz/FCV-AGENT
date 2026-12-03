"""Merge harvested feedback exports into a dated .xlsx report.

Usage (from the repo root)::

    C:/WBG/Python313/python.exe scripts/20261203_feedback_report.py

Reads every *.jsonl in the archive folder written by the Posit deploy script,
deduplicates on the record id, and writes Responses, Ratings and Problems
sheets. Document text and file names are never collected, so none appear here.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font

ARCHIVE_DEFAULT = Path.home() / "OneDrive - WBG" / "fcv-project-screener" / "feedback"
RATING_LABELS = {1: "Not useful", 2: "Slightly", 3: "Moderately", 4: "Very", 5: "Extremely"}
RUN_KEYS = ("mode", "stage", "doc_type", "instrument", "run_id")
COLUMNS = (
    "id", "timestamp", "build", "kind", "source", "page", "rating", "rating_label",
    "problem_types", "description", "suggestion", "contact", "user",
    *[f"run_{k}" for k in RUN_KEYS],
)
ARIAL = Font(name="Arial", size=10)
ARIAL_BOLD = Font(name="Arial", size=10, bold=True)


def load_records(archive_dir: Path) -> list[dict]:
    seen: dict[str, dict] = {}
    for path in sorted(Path(archive_dir).glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict) and rec.get("id") and rec["id"] not in seen:
                seen[rec["id"]] = rec
    return sorted(seen.values(), key=lambda r: str(r.get("timestamp", "")))


def _row(rec: dict) -> list:
    context = rec.get("run_context") or {}
    values = []
    for col in COLUMNS:
        if col == "problem_types":
            values.append("; ".join(rec.get("problem_types") or []))
        elif col.startswith("run_"):
            values.append(context.get(col[4:], ""))
        else:
            value = rec.get(col)
            values.append("" if value is None else value)
    return [_cell(v) for v in values]


_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def spreadsheet_safe(value: object) -> object:
    """Stop Excel from treating user text as a formula (mirrors feedback_store)."""
    if isinstance(value, str) and value.startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value


def _cell(value: object) -> object:
    """Drop characters openpyxl rejects and neutralise formula-like text."""
    if isinstance(value, str):
        value = ILLEGAL_CHARACTERS_RE.sub("", value)
    return spreadsheet_safe(value)


def _style(ws, widths: dict[str, int] | None = None) -> None:
    for row in ws.iter_rows():
        for cell in row:
            cell.font = ARIAL_BOLD if cell.row == 1 else ARIAL
    ws.freeze_panes = "A2"
    for letter, width in (widths or {}).items():
        ws.column_dimensions[letter].width = width


def build_report(archive_dir: Path, out_path: Path) -> dict:
    records = load_records(archive_dir)
    ratings = [r["rating"] for r in records if r.get("kind") == "rating"
               and isinstance(r.get("rating"), int)]
    problems = [r for r in records if r.get("kind") == "problem"]

    wb = Workbook()
    ws = wb.active
    ws.title = "Responses"
    ws.append(list(COLUMNS))
    for rec in records:
        ws.append(_row(rec))
    _style(ws, {"B": 26, "J": 50, "K": 50})

    rs = wb.create_sheet("Ratings")
    rs.append(["Rating", "Label", "Count"])
    for score, label in RATING_LABELS.items():
        rs.append([score, label, ratings.count(score)])
    mean = round(sum(ratings) / len(ratings), 2) if ratings else None
    rs.append([])
    rs.append(["n", "", len(ratings)])
    rs.append(["Mean", "", mean if mean is not None else ""])
    _style(rs, {"B": 14})

    ps = wb.create_sheet("Problems")
    ps.append(list(COLUMNS))
    for rec in problems:
        ps.append(_row(rec))
    _style(ps, {"B": 26, "J": 50, "K": 50})

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return {"responses": len(records), "ratings": len(ratings),
            "mean_rating": mean, "problems": len(problems)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--archive", type=Path, default=ARCHIVE_DEFAULT)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    out = args.out or args.archive / f"{datetime.now().astimezone():%Y%m%d}_fcv-screener-feedback.xlsx"
    print(build_report(args.archive, out))
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
