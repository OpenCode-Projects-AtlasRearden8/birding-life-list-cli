"""Basic functional tests for the CLI data layer."""

import json
import os
import shutil
import tempfile

from birding_cli.storage import (
    DEFAULT_DATA_PATH,
    load_records,
    save_records,
    duplicate_keys,
    has_duplicate,
    add_record,
)
from birding_cli.models import Record


def test_load_empty_file(tmp_path):
    path = str(tmp_path / "empty.json")
    # ensure file does not exist
    assert not os.path.exists(path)
    assert load_records(path) == []


def test_add_and_save(tmp_path):
    path = str(tmp_path / "records.json")
    rec = Record(
        species="Bald Eagle",
        date="2026-01-15",
        location="Eagle Point",
        count=1,
        notes="First sighting.",
    )
    records, added = add_record(rec, [], path=path)
    assert added is True
    assert len(load_records(path)) == 1
    save_records(records, path)

def test_duplicate_skipped(tmp_path):
    path = str(tmp_path / "records.json")
    r1 = Record("Bald Eagle", "2026-01-15", "Eagle Point", count=1, notes="a")
    records, added1 = add_record(r1, [], path=path)
    assert added1 is True
    r2 = Record("Bald Eagle", "2026-01-15", "Eagle Point", count=1, notes="b")
    records, added2 = add_record(r2, records, path=path)
    assert added2 is False
    assert len(load_records(path)) == 1

def test_different_date_allowed(tmp_path):
    path = str(tmp_path / "records.json")
    r1 = Record("Bald Eagle", "2026-01-15", "Eagle Point", count=1, notes="a")
    records, _ = add_record(r1, [], path=path)
    r2 = Record("Bald Eagle", "2026-02-01", "Eagle Point", count=1, notes="b")
    records, added2 = add_record(r2, records, path=path)
    assert added2 is True
    assert len(load_records(path)) == 2

def test_region_fallback(tmp_path):
    path = str(tmp_path / "records.json")
    r = Record("Red-tailed Hawk", "2026-04-01", "Indiana", count=2, region="Indiana")
    records, _ = add_record(r, [], path=path)
    saved = load_records(path)
    assert saved[0].region == "Indiana"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
