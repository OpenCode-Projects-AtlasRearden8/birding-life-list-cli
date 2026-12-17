"""End-to-end CLI tests, run offline."""

import json
import os

from birding_cli.cli import main
from birding_cli.notebook_import import extract_records_from_notebook


def test_add_and_list(tmp_path, capsys):
    data = str(tmp_path / "records.json")
    code = main(
        [
            "add",
            "--data",
            data,
            "--species",
            "Bald Eagle",
            "--date",
            "2026-01-15",
            "--location",
            "Eagle Point",
            "--count",
            "1",
            "--notes",
            "soaring over the lake",
        ]
    )
    assert code == 0
    out = capsys.readouterr().out
    assert "Added Bald Eagle" in out

    code = main(["list", "--data", data])
    assert code == 0
    out = capsys.readouterr().out
    assert "Bald Eagle" in out
    assert "2026-01-15" in out
    assert "soaring over the lake" in out


def test_duplicate_add_skipped(tmp_path, capsys):
    data = str(tmp_path / "records.json")
    main(
        [
            "add",
            "--data",
            data,
            "--species",
            "Bald Eagle",
            "--date",
            "2026-01-15",
            "--location",
            "Eagle Point",
        ]
    )
    code = main(
        [
            "add",
            "--data",
            data,
            "--species",
            "Bald Eagle",
            "--date",
            "2026-01-15",
            "--location",
            "Eagle Point",
        ]
    )
    assert code == 0
    captured = capsys.readouterr()
    out = captured.out
    err = captured.err
    assert "Skipping duplicate" in err
    code = main(["list", "--data", data])
    out = capsys.readouterr().out
    assert out.count("Bald Eagle") == 1


def test_allow_duplicate(tmp_path, capsys):
    data = str(tmp_path / "records.json")
    args = ["add", "--data", data, "--species", "Bald Eagle", "--date", "2026-01-15", "--location", "Eagle Point"]
    main(args)
    capsys.readouterr()
    code = main(args + ["--allow-duplicate"])
    assert code == 0
    capsys.readouterr()
    code = main(["list", "--data", data])
    out = capsys.readouterr().out
    assert out.count("Bald Eagle") == 2


def test_summary_by_year_and_region(tmp_path, capsys):
    data = str(tmp_path / "records.json")
    main(["add", "--data", data, "--species", "Bald Eagle", "--date", "2026-01-15", "--location", "Eagle Point"])
    main(["add", "--data", data, "--species", "Bald Eagle", "--date", "2026-02-01", "--location", "Eagle Point"])
    main(["add", "--data", data, "--species", "Red-tailed Hawk", "--date", "2026-03-01", "--location", "Hickory Ridge"])
    code = main(["summary", "--data", data])
    assert code == 0
    out = capsys.readouterr().out
    assert "## By Year" in out
    assert "## By Region" in out


def test_export_csv_and_md(tmp_path, capsys):
    data = str(tmp_path / "records.json")
    main(["add", "--data", data, "--species", "Bald Eagle", "--date", "2026-01-15", "--location", "Eagle Point"])
    capsys.readouterr()
    code = main(["export", "--data", data, "--format", "csv"])
    assert code == 0
    out = capsys.readouterr().out
    assert out.startswith("species,date,location,count,notes")

    code = main(["export", "--data", data, "--format", "md"])
    out = capsys.readouterr().out
    assert "| species |" in out


def test_import_notebook(tmp_path, capsys):
    data = str(tmp_path / "records.json")
    notebook = {
        "cells": [
            {
                "cell_type": "code",
                "source": [
                    "entry = {\"species\": \"Red-tailed Hawk\", \"date\": \"2026-03-10\", "
                    "\"location\": \"Hickory Ridge\", \"count\": 0, \"notes\": \"morning\"}\n"
                ],
                "outputs": [],
            }
        ]
    }
    nb_path = str(tmp_path / "birdlist.ipynb")
    with open(nb_path, "w") as handle:
        json.dump(notebook, handle)

    code = main(["import", "--notebook", nb_path, "--data", data])
    assert code == 0
    out = capsys.readouterr().out
    assert "Imported 1 record" in out

    code = main(["list", "--data", data])
    out = capsys.readouterr().out
    assert "Red-tailed Hawk" in out


def test_notes_with_mocked_endpoint(tmp_path, monkeypatch, capsys):
    import birding_cli.notes as notes_module

    def fake_generate(record, endpoint=None, model=None):
        assert endpoint == "http://localhost:11434/v1"
        assert model == "llama3"
        return "The Bald Eagle was seen near the lake."

    monkeypatch.setattr(notes_module, "generate_field_note", fake_generate)
    code = main(
        [
            "notes",
            "--species",
            "Bald Eagle",
            "--date",
            "2026-01-15",
            "--location",
            "Eagle Point",
            "--endpoint",
            "http://localhost:11434/v1",
            "--model",
            "llama3",
        ]
    )
    assert code == 0
    out = capsys.readouterr().out
    assert "seen near the lake" in out


def test_extract_records_from_notebook(tmp_path):
    notebook = {
        "cells": [
            {
                "cell_type": "code",
                "source": "species = {\"species\": \"Bald Eagle\", \"date\": \"2026-01-15\", \"location\": \"Eagle Point\", \"count\": 1, \"notes\": \"\"}",
                "outputs": [],
            }
        ]
    }
    nb_path = str(tmp_path / "nb.ipynb")
    with open(nb_path, "w") as handle:
        json.dump(notebook, handle)
    records = extract_records_from_notebook(nb_path)
    assert len(records) == 1
    assert records[0].species == "Bald Eagle"
    assert records[0].date == "2026-01-15"
