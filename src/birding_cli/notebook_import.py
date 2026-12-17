"""Import observation records from Jupyter notebook (.ipynb) files."""

import ast
import json
from typing import Any, Iterable

from .models import Record
from .storage import add_record, load_records, save_records


JSON_KEYS = {"species", "date", "location", "count", "notes"}


def _dict_matches_record(node: ast.Dict) -> bool:
    keys = set()
    for key in node.keys:
        if isinstance(key, ast.Constant) and isinstance(key.value, str):
            keys.add(key.value)
    return JSON_KEYS.issubset(keys)


def _dict_to_record(node: ast.Dict) -> Record | None:
    values: dict[str, Any] = {}
    for key, value in zip(node.keys, node.values):
        if not (isinstance(key, ast.Constant) and isinstance(key.value, str)):
            continue
        if key.value not in JSON_KEYS:
            continue
        if isinstance(value, ast.Constant):
            values[key.value] = value.value
        elif isinstance(value, ast.Name):
            values[key.value] = value.id
        else:
            try:
                values[key.value] = ast.literal_eval(value)
            except (ValueError, SyntaxError):
                values[key.value] = None
    if "species" not in values or "date" not in values:
        return None
    return Record(
        species=str(values.get("species", "")),
        date=str(values.get("date", "")),
        location=str(values.get("location", "")),
        count=int(values.get("count", 0) or 0),
        notes=str(values.get("notes", "")),
    )


def _find_record_dicts(tree: ast.AST) -> list[ast.Dict]:
    matches: list[ast.Dict] = []

    def walk(node: ast.AST) -> None:
        if isinstance(node, ast.Dict):
            matches.append(node)
        elif isinstance(node, ast.List):
            for item in node.elts:
                walk(item)
        elif isinstance(node, ast.Tuple):
            for item in node.elts:
                walk(item)
        elif isinstance(node, ast.Call):
            for arg in node.args:
                walk(arg)
            for keyword in node.keywords:
                walk(keyword.value)
        else:
            for child in ast.iter_child_nodes(node):
                walk(child)

    walk(tree)
    return [node for node in matches if _dict_matches_record(node)]


def extract_records_from_cell(cell: dict[str, Any]) -> list[Record]:
    """Extract record-like dict literals from a single notebook cell."""
    source = cell.get("source", "")
    if isinstance(source, list):
        source = "".join(source)
    if not isinstance(source, str) or not source.strip():
        return []
    records: list[Record] = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    for node in _find_record_dicts(tree):
        record = _dict_to_record(node)
        if record is not None:
            records.append(record)
    return records


def extract_records_from_notebook(path: str) -> list[Record]:
    """Extract all record-like dict literals from a .ipynb file."""
    with open(path, "r", encoding="utf-8") as handle:
        notebook = json.load(handle)
    cells = notebook.get("cells", [])
    if not isinstance(cells, list):
        return []
    records: list[Record] = []
    for cell in cells:
        if not isinstance(cell, dict):
            continue
        records.extend(extract_records_from_cell(cell))
    return records


def import_notebook(notebook_path: str, data_path: str) -> dict[str, int]:
    """Import notebook records into the JSON store, skipping duplicates."""
    records = load_records(data_path)
    new_records = extract_records_from_notebook(notebook_path)
    imported = 0
    skipped = 0
    for record in new_records:
        records, added = add_record(record, records)
        if added:
            imported += 1
        else:
            skipped += 1
    save_records(records, data_path)
    return {"imported": imported, "skipped": skipped}


def import_records(records: Iterable[Record], data_path: str) -> dict[str, int]:
    """Import an iterable of records into the JSON store, skipping duplicates."""
    existing = load_records(data_path)
    imported = 0
    skipped = 0
    for record in records:
        existing, added = add_record(record, existing)
        if added:
            imported += 1
        else:
            skipped += 1
    save_records(existing, data_path)
    return {"imported": imported, "skipped": skipped}
