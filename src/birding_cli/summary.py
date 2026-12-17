"""Summaries of records by year and by region."""

from typing import Iterable

from .models import Record


def group_by_year(records: Iterable[Record]) -> dict[str, dict[str, int]]:
    """Group records by the year of their date.

    Returns a mapping year -> {"records": <int>, "species": <int>}.
    """
    years: dict[str, dict[str, int]] = {}
    for record in records:
        year = record.date[:4] if len(record.date) >= 4 and record.date[:4].isdigit() else "unknown"
        entry = years.setdefault(year, {"records": 0, "species": 0})
        entry["records"] += 1
        entry["species"] += 1
    for year in years:
        seen = {r.species for r in records if (r.date[:4] if len(r.date) >= 4 and r.date[:4].isdigit() else "unknown") == year}
        years[year]["species"] = len(seen)
    return years


def group_by_region(records: Iterable[Record]) -> dict[str, dict[str, int]]:
    """Group records by region (record region, falling back to location)."""
    regions: dict[str, dict[str, int]] = {}
    for record in records:
        region = record.region or record.location
        entry = regions.setdefault(region, {"records": 0, "species": 0})
        entry["records"] += 1
    for region in regions:
        seen = {r.species for r in records if (r.region or r.location) == region}
        regions[region]["species"] = len(seen)
    return regions


def summarize(records: Iterable[Record]) -> dict[str, dict[str, dict[str, int]]]:
    """Return {"by_year": {...}, "by_region": {...}} for a set of records."""
    record_list = list(records)
    return {"by_year": group_by_year(record_list), "by_region": group_by_region(record_list)}


def format_summary(records: Iterable[Record]) -> str:
    """Render the summary as Markdown."""
    summary = summarize(records)
    lines: list[str] = ["# Summary", ""]
    lines.append("## By Year")
    lines.append("")
    lines.append("| Year | Records | Species |")
    lines.append("| --- | --- | --- |")
    for year in sorted(summary["by_year"]):
        entry = summary["by_year"][year]
        lines.append(f"| {year} | {entry['records']} | {entry['species']} |")
    lines.append("")
    lines.append("## By Region")
    lines.append("")
    lines.append("| Region | Records | Species |")
    lines.append("| --- | --- | --- |")
    for region in sorted(summary["by_region"]):
        entry = summary["by_region"][region]
        lines.append(f"| {region} | {entry['records']} | {entry['species']} |")
    lines.append("")
    return "\n".join(lines)
