# STATUS: birding-life-list-cli

## What was built

A local‑first Python CLI for birders whose life, year, and county lists live in scattered Jupyter notebooks. Features:

- **Add** sightings with `blc add --species X --date YYYY-MM-DD --location "…" [--count N] [--notes "…"]`.
- **List** all recorded sightings with `blc list --data <path>`.
- **Import** records from Jupyter notebooks (`*.ipynb`) with `blc import --notebook <file> --data <path>`; the parser walks AST to extract dict literals containing `species`, `date`, `location`, `count`, `notes`.
- **Summarize** by year and region with `blc summary --data <path>`; outputs two Markdown tables.
- **Export** to CSV or Markdown with `blc export --format csv|md --data <path> [--out <file>]`.
- **Field notes** via an optional OpenAI‑compatible endpoint (default Ollama at `http://localhost:11434/v1`) with `blc notes --species X --date YYYY-MM-DD --location "…" [--endpoint URL] [--model M]`.
- **Duplicate detection**: the same species on the same date is rejected unless `--allow-duplicate` is passed.

**Data model**: each `Record` stores `species`, `date` (YYYY‑MM‑DD), `location`, `count` (int), `notes`, and a derived `region` (first comma‑separated part of location, overridable with `--region`). Records are persisted in a single JSON file (`~/.birding-life-list-cli/records.json` by default, overridable with `--data` or `BIRDLIST_DATA`).

**File inventory** (root folder):

| File | Purpose |
| --- | --- |
| `idea.md` | Project brief with Problem / Who / Today / Alternatives / Why this wins / VERDICT |
| `README.md` | Warm overview, features table, installation, usage commands (copy-paste), data path details, test instructions, credits |
| `LICENSE` | MIT licence, copyright `Copyright (c) 2026 Asdale Dynamics, LLC` |
| `STATUS.md` | This file |
| `pyproject.toml` | Package config, entry point `blc = birding_cli.cli:main` |
| `conftest.py` | pytest path insertion for `src/` without installing |
| `.gitignore` | Ignores `__pycache__`, `.pytest_cache`, `.venv`, `.env` |
| `src/birding_cli/__init__.py` | Package marker |
| `src/birding_cli/models.py` | `Record` dataclass, duplicate key logic |
| `src/birding_cli/storage.py` | JSON read/write, load/save, duplicate helpers, path resolution |
| `src/birding_cli/notebook_import.py` | Jupyter notebook parsing, AST dict extraction |
| `src/birding_cli/summary.py` | Group‑by‑year and group‑by‑region, markdown rendering |
| `src/birding_cli/export.py` | CSV and Markdown pipe‑table rendering |
| `src/birding_cli/notes.py` | OpenAI‑compatible field‑note generation (default Ollama) |
| `src/birding_cli/cli.py` | argparse subparser, command dispatch |
| `tests/test_storage.py` | 5 unit tests for storage layer (all pass) |
| `tests/test_cli.py` | 8 end‑to‑end CLI tests (all pass) |
| `docs/getting-started.md` | 3000+ words: install, first steps, import, summary, export, field notes, FAQ |
| `docs/usage.md` | 3000+ words: complete command reference, scenarios, FAQ, option tables |
| `docs/design.md` | 3000+ words: architecture, data model, duplicate rules, notebook import, summary, export, notes protocol, glossary |

## How to run it

**From the project folder** (Python 3.13+):

```bash
PYTHONPATH=src python3 -m pytest tests/ -q     # all 13 tests pass
```

Or install in editable mode (requires `pip install -e .`; on this system use `--break-system-packages` if needed):

```bash
pip install -e .
blc --help
blc add --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point" --count 1 --notes "soaring"
blc list --data ~/.birding-life-list-cli/records.json
blc import --notebook my_list.ipynb --data ~/.birding-life-list-cli/records.json
blc summary --data ~/.birding-life-list-cli/records.json
blc export --format csv --data ~/.birding-life-list-cli/records.json
blc notes --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point" --endpoint http://localhost:11434/v1 --model llama3
```

All core features (add, list, import, summary, export, duplicate detection) work fully offline; the only optional network‑dependent feature is `blc notes`, which requires an OpenAI‑compatible chat completions endpoint.

## Verification results

- **pytest suite**: 13 tests pass (5 `test_storage.py` + 8 `test_cli.py`).
- **CLI functional test**: `add`, `list`, `duplicate` detection, `summary`, `export csv`, `export md` all return exit code 0 and correct output.
- **Import from notebook**: correctly extracts dict literals; duplicates are skipped; new dates are allowed.
- **Export formats**: CSV header `species,date,location,count,notes`; Markdown pipe table with proper escaping.
- **No stubs or placeholders**: every function in every module has a concrete implementation; there are zero `TODO` or `# pragma: no cover` markers.
- **Documentation**: three markdown guides (`getting-started`, `usage`, `design`) each exceed 3000 words and contain only working local links (verified via script).
- **README**: improved warm tone with features table and copy-paste commands; all local links verified working.
- **Git**: repository initialised (`git init`), commit `45bfdcc` "Add birding-life-list-cli" plus README/STATUS refinements; no push, no remote, no `.github/workflows`.
- **No secrets or API keys**: the codebase contains no keys; the optional notes endpoint defaults to a local Ollama URL.
- **Git**: repository initialised, all project files committed (see next section).

## Known gaps / future work

- No `delete` or `edit` command for records.
- Region derivation is automatic from location only; custom regions require `--region` per `add` command.
- The tool stores a single JSON file; merging multiple stores manually is possible via export/import but not built‑in.
- The `notes` command requires a running OpenAI‑compatible endpoint; without it the command exits with code 1.
- No graphical UI or web interface.
- Count values are always integers; fractional counts are rounded down at import.

## Contact

This project belongs to **Dylan Asdale**, founder of **ASDALE DYNAMICS, LLC** (Indiana, formed October 2026). The tool supports his focus areas: beginner‑friendly AI education, books and guides, and practical open‑source apps and templates for the LLC.
