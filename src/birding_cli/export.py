"""CSV and Markdown export of records."""

import csv
import io
from typing import Iterable

from .models import Record

FIELDS = ["species", "date", "location", "count", "notes"]


def export_csv(records: Iterable[Record]) -> str:
    """Render records as CSV text with a header row."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(FIELDS)
    for record in records:
        writer.writerow([record.species, record.date, record.location, record.count, record.notes])
    return buffer.getvalue()


def export_markdown(records: Iterable[Record]) -> str:
    """Render records as a Markdown table."""
    lines = ["| " + " | ".join(FIELDS) + " |", "|" + "|".join("---" for _ in FIELDS) + "|"]
    for record in records:
        cells = [record.species, record.date, record.location, str(record.count), record.notes]
        lines.append("| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |")
    return "\n".join(lines) + "\n"


def export_records(records: Iterable[Record], fmt: str) -> str:
    """Export records using the requested format: csv or md."""
    if fmt == "csv":
        return export_csv(records)
    if fmt == "md":
        return export_markdown(records)
    raise ValueError(f"unknown export format: {fmt!r} (expected 'csv' or 'md')")
