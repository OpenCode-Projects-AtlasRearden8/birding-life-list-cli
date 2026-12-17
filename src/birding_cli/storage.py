"""JSON storage for observation records."""

import json
import os
from typing import Iterable, Optional

from .models import Record


DEFAULT_DATA_PATH = os.path.expanduser("~/.birding-life-list-cli/records.json")


def resolve_data_path(path: Optional[str] = None) -> str:
    """Return the data file path, preferring args, then BIRDLIST_DATA env var, else default."""
    if path is not None:
        return path
    env = os.environ.get("BIRDLIST_DATA")
    if env:
        return env
    return DEFAULT_DATA_PATH


def load_records(path: str = DEFAULT_DATA_PATH) -> list[Record]:
    """Load records from a JSON file. Returns an empty list for missing files."""
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, dict):
        entries = data.get("records", [])
    elif isinstance(data, list):
        entries = data
    else:
        entries = []
    return [Record.from_dict(entry) for entry in entries]


def save_records(records: Iterable[Record], path: str = DEFAULT_DATA_PATH) -> None:
    """Persist all records to a JSON file, creating parent directories."""
    directory = os.path.dirname(os.path.abspath(path))
    if directory and not os.path.exists(directory):
        os.makedirs(directory, exist_ok=True)
    serializable = {"records": [record.to_dict() for record in records]}
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(serializable, handle, indent=2, ensure_ascii=False)


def duplicate_keys(records: Iterable[Record]) -> set[tuple[str, str]]:
    """Return the set of (species, date) pairs already present."""
    return {record.duplicate_key for record in records}


def has_duplicate(records: Iterable[Record], record: Record) -> bool:
    return record.duplicate_key in duplicate_keys(list(records))


def add_record(record: Record, records: Iterable[Record], path: str = DEFAULT_DATA_PATH) -> tuple[list[Record], bool]:
    """Add a record unless it duplicates an existing (species, date) pair.

    Returns (records, added). When ``added`` is False the record was skipped.
    """
    record_list = list(records)
    if has_duplicate(record_list, record):
        return record_list, False
    record_list.append(record)
    save_records(record_list, path)
    return record_list, True
