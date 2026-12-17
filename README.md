# birding-life-list-cli

A warm, local-first Python command-line tool for **birders** who keep their **life list**, **year list**, and **county list** in scattered Jupyter notebooks instead of one dedicated app.

If you record species, dates, locations, counts, and notes across several notebooks, `birding-life-list-cli` gathers those sightings into one place, prevents duplicate life-list entries, and summarizes everything by **year** and **region**. Export CSV or Markdown for common checklist formats. An optional OpenAI-compatible endpoint (default Ollama) can write a friendly field note for each sighting.

## Who this is for

Hobbyist and aspiring birders who keep their observations in Jupyter notebooks rather than a dedicated birding app. That might be you if you:

- have a life-list notebook, a 2026 year-list notebook, and an Indiana county-list notebook, and
- are tired of re-typing the same sighting into several notebooks, or
- want a quick year-by-year or region-by-region summary without copying numbers by hand, or
- want CSV or Markdown exports to share with friends or paste into eBird-style checklists.

No account, no cloud, and no internet required for the core commands.

## What it does

| Feature | What it means for you |
| --- | --- |
| Record sightings | `blc add` stores species, date, location, count, and notes. |
| Prevent duplicates | Adding the same species on the same date is rejected unless you pass `--allow-duplicate`. |
| Import notebooks | `blc import` pulls records out of Jupyter `.ipynb` files containing dict literals. |
| Summarize | `blc summary` prints Markdown tables grouped by year and by region. |
| Export | `blc export --format csv|md` writes checklist-ready CSV or Markdown tables. |
| Field notes | `blc notes` asks an optional OpenAI-compatible endpoint (default Ollama at `http://localhost:11434/v1`) to write a short natural-language field note for a sighting. |

## Quick start

Install from the project folder:

```bash
# Install the package (editable, no third-party dependencies)
pip install -e .
```

If you prefer not to install, run the CLI directly from the source tree:

```bash
PYTHONPATH=src python3 -m birding_cli.cli --help
```

The default store lives at `~/.birding-life-list-cli/records.json`. You can override it per command with `--data <path>` or set `BIRDLIST_DATA=/path/to/records.json` in your environment.

## Usage (copy-paste commands)

### Record a sighting

```bash
blc add \
  --species "Bald Eagle" \
  --date 2026-01-15 \
  --location "Eagle Point" \
  --count 1 \
  --notes "soaring over the lake"
```

Only `--species`, `--date`, and `--location` are required. `--count` defaults to `1`, and `--notes` defaults to empty.

To add two entries for the same species on the same date (intentionally), pass `--allow-duplicate`:

```bash
blc add --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point" --allow-duplicate
```

### List all recorded sightings

```bash
blc list --data ~/.birding-life-list-cli/records.json
```

Example output:

```
2026-01-15 | Bald Eagle | Eagle Point | count=1 | soaring over the lake
```

### Import records from a Jupyter notebook

Create `my_list.ipynb` with a single code cell containing a dict literal:

```python
entry = {
    "species": "Red-tailed Hawk",
    "date": "2026-03-10",
    "location": "Hickory Ridge",
    "count": 0,
    "notes": "morning flight"
}
```

Then import it:

```bash
blc import --notebook my_list.ipynb --data ~/.birding-life-list-cli/records.json
```

Duplicate species+date pairs are skipped automatically.

### Summarize lists by year and region

```bash
blc summary --data ~/.birding-life-list-cli/records.json
```

Produces Markdown tables:

```
# Summary

## By Year
| Year | Records | Species |
| --- | --- | --- |
| 2026 | 3 | 2 |

## By Region
| Region | Records | Species |
| --- | --- | --- |
| Eagle Point | 2 | 1 |
| Hickory Ridge | 1 | 1 |
```

### Export to CSV or Markdown

```bash
blc export --format csv --data ~/.birding-life-list-cli/records.json
blc export --format md --data ~/.birding-life-list-cli/records.json
```

- **CSV** header: `species,date,location,count,notes`
- **Markdown** table with the same columns.

Add `--out my-report.md` to write to a file instead of stdout.

### Write a field note via an OpenAI-compatible endpoint (default Ollama)

```bash
blc notes --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point" \
  --endpoint http://localhost:11434/v1 --model llama3
```

The command posts a short prompt to the endpoint and prints the generated note. If the endpoint is unreachable, it reports the error without saving anything — the rest of the tool keeps working offline.

## Where the data lives

All records are stored in a single JSON file. Default path:

```
~/.birding-life-list-cli/records.json
```

Override with `--data <path>` on any command, or set:

```bash
export BIRDLIST_DATA=/path/to/records.json
```

The file format is simple JSON:

```json
{
  "records": [
    {
      "species": "Bald Eagle",
      "date": "2026-01-15",
      "location": "Eagle Point",
      "count": 1,
      "notes": "soaring over the lake",
      "region": "Eagle Point"
    }
  ]
}
```

`region` is derived from `location` automatically (the part before the first comma), or you can override it with `--region`.

## Test it

The project ships with an offline pytest suite:

```bash
python3 -m pytest tests/ -q
```

All tests pass without installing anything or connecting to the internet.

## Files in this project

| File | Purpose |
| --- | --- |
| `README.md` | This guide |
| `LICENSE` | MIT licence |
| `idea.md` | Project brief (Problem / Who / Today / Alternatives / Why this wins / VERDICT) |
| `STATUS.md` | What was built, how to run, verification results, known gaps |
| `pyproject.toml` | Package config and `blc` entry point |
| `src/birding_cli/` | Python package: models, storage, notebook import, summary, export, notes, CLI |
| `tests/` | pytest suite (add, list, import, summary, export, notes, duplicates) |
| `docs/getting-started.md` | Beginner installation and first steps |
| `docs/usage.md` | Complete command reference and scenario recipes |
| `docs/design.md` | Architecture, data model, and design decisions |

## License

MIT — see [LICENSE](LICENSE).

## Credits

This project belongs to **Dylan Asdale**, founder of **ASDALE DYNAMICS, LLC** (Indiana, formed October 2026). Dylan is a registered nurse turned AI author, and his book *The Massive AI Manual* plus his hub site **dylanasdale.github.io** explain AI "like a friend would": plain English, step by step, never condescending. ASDALE DYNAMICS, LLC focuses on beginner-friendly AI education, books and guides, and practical open-source apps and templates — tools like this one that the LLC can publish or sell.
