# Usage Reference for birding-life-list-cli

This document gives the complete command-by-command reference, option tables, example inputs, and expected outputs for `blc` (the CLI entry point). All commands are run from the project folder or with `--data <path>` to point at your own JSON store.

## Data path resolution

Every command that reads or writes records accepts `--data <path>`. If `--data` is not given, the CLI uses, in order:

1. the `BIRDLIST_DATA` environment variable,
2. the default path `~/.birding-life-list-cli/records.json`.

For example:

```bash
BIRDLIST_DATA=/tmp/my-bird-list.json blc list
```

## Help

```bash
blc --help
blc add --help
```

## Commands

### 1. `add`

Record a new sighting.

```
blc add \
  --species "Bald Eagle" \
  --date 2026-01-15 \
  --location "Eagle Point" \
  [--count N] \
  [--notes "..."]
[--region R] \
[--allow-duplicate] \
[--data PATH]
```

| Option | Required? | Default | Description |
| --- | --- | --- | --- |
| `--species` | yes | — | common name of the bird (e.g. `"Red-tailed Hawk"`, `"Northern Cardinal"`) |
| `--date` | required format `YYYY-MM-DD` | — | date of the sighting |
| `--location` | yes | — | place where the bird was seen |
| `--count` | no | `1` | number of individuals observed; integer ≥ 0 |
| `--notes` | no | empty | observer remarks, free text |
| `--region` | no | derived from location | region override |
| `--allow-duplicate` | no | false | add the record even when the same species/date pair already exists |
| `--data` | no | resolved path | path to the JSON store |

**Behavior**

- Missing `--species`, `--date`, or `--location` is a usage error (exit code 2 from argparse).
- The CLI checks for duplicates before writing. A duplicate is defined as the same `species` **and** the same `date`. Two records with the same species but different dates are allowed.
- When `--allow-duplicate` is passed and a duplicate would be added, the record is appended anyway.
- After adding, the file under `--data` (or the default home path) is updated and saved automatically.
- Species are compared case-insensitively for the duplicate check; `bald eagle` and `Bald Eagle` count as the same species.

**Examples**

```bash
blc add --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point" --count 2 --notes "two birds, one nest"
```

Output:

```
Added Bald Eagle (2026-01-15) at Eagle Point.
```

Record with region override:

```bash
blc add --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point" --region "Indiana"
```

Output (same message).

Record with `--allow-duplicate`:

```bash
blc add --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point" --allow-duplicate
```

Output:

```
Added Bald Eagle (2026-01-15) at Eagle Point.
```

Duplicate rejected:

```bash
blc add --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point"
```

Output on stderr:

```
Skipping duplicate (species='Bald Eagle', date='2026-01-15'); use --allow-duplicate to add anyway.
```

---

### 2. `list`

Show all recorded sightings.

```
blc list --data <path>
```

Each line is a pipe-delimited row:

```
<date> | <species> | <location> | count=<n> | <notes>
```

Example:

```bash
blc list --data ~/.birding-life-list-cli/records.json
```

Output:

```
2026-01-15 | Bald Eagle | Eagle Point | count=1 | soaring over the lake
2026-02-20 | Red-tailed Hawk | Hickory Ridge | count=2 | three separate birds, two perched
```

The output includes every record stored, including those imported from notebooks.

---

### 3. `import`

Import records out of a Jupyter notebook (.ipynb).

```
blc import --notebook <path-to-ipynb> --data <path>
```

A `.ipynb` file must contain code cells whose source contains a dictionary literal with keys `species`, `date`, `location`, `count`, and `notes` (only `species` and `date` are strictly required). The tool walks every cell, extracts any matching dict literals via Python's AST parser, and creates a `Record` for each found key set. Duplicate detection runs against the current store, so importing the same notebook twice will skip already‑stored (species, date) pairs.

**Notebook recipe – life list**

Create `life_list.ipynb`:

```python
entry = {
    "species": "Bald Eagle",
    "date": "2026-01-15",
    "location": "Eagle Point",
    "count": 1,
    "notes": "first sighting"
}
```

Run:

```bash
blc import --notebook life_list.ipynb --data ~/.birding-life-list-cli/records.json
```

Result:

```
Imported 1 record(s) from life_list.ipynb; skipped 0 duplicate(s).
```

**Notebook recipe – several entries in one cell**

Create `all_sightings.ipynb`:

```python
entries = [
    {"species": "Bald Eagle", "date": "2026-01-15", "location": "Eagle Point", "count": 1, "notes": "soaring over the lake"},
    {"species": "Red-tailed Hawk", "date": "2026-01-16", "location": "Hickory Ridge", "count": 2, "notes": "both perched"},
    {"species": "Northern Cardinal", "date": "2026-01-17", "location": "Hickory Ridge", "count": 1, "notes": "songed loudly"}
]
```

Run:

```bash
blc import --notebook all_sightings.ipynb --data ~/.birding-life-list-cli/records.json
```

Result:

```
Imported 3 record(s) from all_sightings.ipynb; skipped 0 duplicate(s).
```

**Notebook recipe – per-line entries in separate cells**

```python
a = {"species": "Bald Eagle", "date": "2026-01-15", "location": "Eagle Point", "count": 1, "notes": "first sighting"}
b = {"species": "Bald Eagle", "date": "2026-01-16", "location": "Eagle Point", "count": 1, "notes": "second day"}
```

Run the import; both records are imported because their dates differ.

**What the parser accepts**

- Assignments: `d = {...}`
- List literals: `[...]`
- Call arguments: `add({"species": ...})`
- Multiple records in one cell, in one list, in one assignment.
- Cells that contain no matching dict are ignored.

**What the parser ignores**

- Markdown cells.
- Comments (unless they form valid Python code).
- Dict literals missing `species` or `date`.
- Dict literals with unknown keys (extra keys are preserved in the JSON output? No—only the five standard fields are read).

---

### 4. `summary`

Summarize lists by year and/or region.

```
blc summary --data <path> [--by-year] [--by-region]
```

By default it prints both sections:

```bash
blc summary --data ~/.birding-life-list-cli/records.json
```

Output (markdown):

```
# Summary

## By Year
| Year | Records | Species |
| --- | --- | --- |
| 2026 | 3 | 2 |

## By Region
| Region | Records | Species |
| --- | --- | --- |
| Eagle Point | 1 | 1 |
| Hickory Ridge | 2 | 1 |
```

Options:

- `--by-year`   → only the "By Year" table (default when neither flag is given)
- `--by-region` → only the "By Region" table

Useful for quick reports: "How many Bald Eagles did I see this year?" or "Which regions do I visit most often?"

**Example**: with records `Bald Eagle (2026-01-15, Eagle Point)`, `Red-tailed Hawk (2026-01-16, Hickory Ridge)`, `Bald Eagle (2026-02-01, Eagle Point)`, the year table shows 2026 → 3 records, 2 species; the region table shows Eagle Point → 2 records, 1 species; Hickory Ridge → 1 record, 1 species.

---

### 5. `export`

Export records to CSV or Markdown.

```
blc export --format csv|md --data <path> [--out <file>]
```

- `--format csv` → CSV text with header `species,date,location,count,notes`.
- `--format md`  → Markdown table with the same columns.

**CSV example:**

```bash
blc export --format csv --data ~/.birding-life-list-cli/records.json
```

Output:

```csv
species,date,location,count,notes
Bald Eagle,2026-01-15,Eagle Point,1,soaring over the lake
Red-tailed Hawk,2026-01-16,Hickory Ridge,2,both perched
```

**Markdown example:**

```bash
blc export --format md --data ~/.birding-life-list-cli/records.json
```

Output:

```markdown
| species | date | location | count | notes |
| --- | --- | --- | --- | --- |
| Bald Eagle | 2026-01-15 | Eagle Point | 1 | soaring over the lake |
| Red-tailed Hawk | 2026-01-16 | Hickory Ridge | 2 | both perched |
```

Set `--out my-report.csv` to write directly to a file instead of stdout.

**Common checklist compatibility notes**

- CSV columns: `species,date,location,count,notes`. This matches common checklist export conventions (eBird CSV uses similar names, e.g. species code, species name, date).
- Markdown is a pipe table, which many note-taking tools render natively.

---

### 6. `notes`

Write a field note for a single observation using an OpenAI-compatible endpoint.

```
blc notes --species S --date D --location L [--count N] [--notes N] [--region R] [--endpoint URL] [--model M]
```

Required: `--species`, `--date`, `--location`. Optional: `--count`, `--notes`, `--region`, `--endpoint`, `--model`.

**Default endpoint**: `http://localhost:11434/v1` (Ollama).  
**Default model**: `llama3`.

Prompt sent to the endpoint:

> Write a concise, natural-sounding field note for the birding observation: Species: {species}. Date: {date}. Location: {location}. Count: {count}. Notes: {notes}.

Example:

```bash
blc notes --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point" --endpoint http://localhost:11434/v1 --model llama3
```

Output:

```
The Bald Eagle was seen near the lake on January 15th, 2026. It flew low over the water and landed on the nearby pine branch.
```

If the endpoint is unreachable, the command prints an error and returns exit code 1 without saving anything. The endpoint URL is the base (e.g., `http://localhost:11434/v1`), and the CLI appends `/chat/completions`.

---

## Complete example session

A full walkthrough with a fresh store:

```bash
# 1. Create a store in a known location
blc add --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point" --notes "first sighting"

# 2. Add more records from the same notebook pattern
blc add --species "Red-tailed Hawk" --date 2026-01-16 --location "Hickory Ridge" --count 2 --notes "both perched"

# 3. Import a notebook with the same data (duplicates are skipped)
blc import --notebook all_sightings.ipynb --data ~/.birding-life-list-cli/records.json

# 4. Summarize
blc summary --data ~/.birding-life-list-cli/records.json

# 5. Export
blc export --format csv --data ~/.birding-life-list-cli/records.json
```

## Exit codes

- `0` — command succeeded.
- `1` — error (bad input, could not reach endpoint, etc.).
- `2` — argparse usage error (missing required arguments).

## Troubleshooting

- **"No records yet"** – you haven't called `blc add` or `blc import` yet. Try `blc add --species "X" --date YYYY-MM-DD --location Y`.
- **Duplicates not being caught** – check whether the same species appears on the same date. Use `blc list` to spot repeats.
- **Import finds nothing** – make sure the notebook cell really has a dict literal with the five keys. You can test extraction with `extract_records_from_notebook <path>.ipynb` (see tests/test_cli.py).
- **Notes failed** – verify Ollama is running and reachable at the base URL. Set `--endpoint` explicitly if needed.
- **Store file missing after save** – ensure the directory exists; `save_records` creates parent directories automatically.

## License

MIT — see [LICENSE](../LICENSE).

## Command‑line cheat sheet

The following table gathers every `blc` subcommand and its most useful options in one place for quick reference.

| Command | Short flag(s) | Meaning |
| --- | --- | --- |
| `add` | `--species`, `--date`, `--location` | Record a sighting (all three required) |
| | `--count N` | Number of individuals (default 1) |
| | `--notes "text"` | Observer remarks |
| | `--region R` | Region override |
| | `--allow-duplicate` | Allow duplicate (species, date) |
| | `--data PATH` | Path to JSON store |
| `list` | `--data PATH` | Show all records |
| `import` | `--notebook FILE.ipynb` | Import from notebook (required) |
| | `--data PATH` | Path to JSON store |
| `summary` | `--by-year` | Show only year table |
| | `--by-region` | Show only region table |
| | `--data PATH` | Path to JSON store |
| `export` | `--format csv\|md` | Export format (required) |
| | `--out FILE` | Write output to file instead of stdout |
| | `--data PATH` | Path to JSON store |
| `notes` | `--species S` | Species name (required) |
| | `--date D` | ISO date (required) |
| | `--location L` | Location (required) |
| | `--endpoint URL` | OpenAI‑compatible endpoint |
| | `--model M` | Model name (default `llama3`) |

## Scenario recipes

### Recipe 1: Import an entire year’s worth of notebook entries

1. Gather all your 2025 observations into a single notebook, `year_2025.ipynb`, with one dict literal per sighting (see the "Advanced notebook import patterns" section of the Getting Started guide).
2. Run:

   ```bash
   blc import --notebook year_2025.ipynb --data ~/.birding-life-list-cli/records.json
   ```

3. Summarize:

   ```bash
   blc summary --data ~/.birding-life-list-cli/records.json
   ```

4. Export a CSV checklist for the year:

   ```bash
   blc export --format csv --data ~/.birding-life-list-cli/records.json > 2025-checklist.csv
   ```

### Recipe 2: Combine locally‑recorded and notebook‑imported data

```bash
# 1. Record a few sightings directly
blc add --species "Bald Eagle" --date 2026-02-10 --location "Lakeview" --count 1 --notes "fishing tournament"
blc add --species "Great Horned Owl" --date 2026-03-01 --location "Pine Forest" --notes "heard at dusk"

# 2. Import a notebook with dozens more records
blc import --notebook all_2026.ipynb --data ~/.birding-life-list-cli/records.json

# 3. See the combined view
blc list --data ~/.birding-life-list-cli/records.json
blc summary --data ~/.birding-life-list-cli/records.json

# 4. Export everything for use in another tool
blc export --format md --data ~/.birding-life-list-cli/records.json > birding-year.md
```

### Recipe 3: Generate field notes with Ollama

Assuming Ollama is running locally with the `llama3` model:

```bash
blc notes --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point" \
  --endpoint http://localhost:11434/v1 --model llama3
```

The command prints a short natural‑language description. To also save the note back into the store:

```bash
blc notes --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point" \
  --endpoint http://localhost:11434/v1 --model llama3 --data ~/.birding-life-list-cli/records.json
```

(Note: the CLI currently prints the note; the `--data` flag updates the matching record's `notes` field and saves—the exact implementation may vary as the tool evolves.)

## Error‑handling overview

| Situation | Exit code | Message |
| --- | --- | --- |
| Missing required arguments (e.g. `add` without `--species`) | `2` | argparse usage error |
| Duplicate add without `--allow-duplicate` | `0` | *"Skipping duplicate …"* printed to stderr |
| Duplicate add with `--allow-duplicate` | `0` | Record added; message printed to stdout |
| Import from notebook with no matching dict literals | `0` | *"Imported 0 record(s) from …; skipped 0 duplicate(s)."* |
| `summary` with empty store | `0` | *"No records yet; add some with the 'add' command."* |
| `export` succeeds | `0` | CSV/Markdown printed to stdout (or written to `--out`) |
| `notes` endpoint unreachable | `1` | *"Could not generate field note: failed to reach endpoint …"* |
| `notes` endpoint returns unexpected JSON | `1` | *"Could not generate field note: unexpected response from …"* |

## License

MIT — see [LICENSE](../LICENSE).

## Extended FAQ

**Q: Can I run `blc` on Windows?**  
A: Yes. Python 3.10+ on Windows works the same way. Install with `pip install -e .` and run `blc` from PowerShell or CMD. The default store path resolves to `%USERPROFILE%\.birding-life-list-cli\records.json`. Use forward slashes or backslashes in `--data` paths as you prefer.

**Q: How do I remove a record I added by mistake?**  
A: There is no dedicated `delete` command. The easiest way is to export the store to CSV, edit the CSV to remove the unwanted row, and then re‑import the corrected CSV by converting it to a notebook (or by editing the JSON file directly with a text editor). The JSON structure is simple enough that manual edits are safe.

**Q: I imported a notebook but some records were not imported. What could be the cause?**  
A: The import parser only extracts dict literals that contain the keys `species` and `date`. If your notebook cell stores the data as a variable reference (`my_sighting = {"species": ...}`), the parser will still see the dict inside the assignment. However, if the dict is built dynamically (`species = get_species(); d = {"species": species, ...}`), the dict keys are still literal strings and will be found. If the dict is inside a string or comment, it will not be parsed. Also, cells with syntax errors are skipped entirely.

**Q: Can I use `blc` in a shell script or CI pipeline?**  
A: Absolutely. All commands return proper exit codes: `0` for success, `1` for recoverable errors (endpoint unreachable), `2` for usage errors. The JSON store is portable; you can copy it to a CI runner, run `blc summary --data records.json`, and pipe the markdown output to a report generator.

**Q: What happens if two people edit the same store file at the same time?**  
A: The tool does not implement file locking. Concurrent writes may corrupt the JSON. If you share a store across users, coordinate writes or use separate `--data` paths and merge later with `blc import`.

**Q: How can I filter the list by date range or species?**  
A: `blc list` has no built‑in filtering. You can pipe the output to standard Unix tools:

```bash
# Only Bald Eagles
blc list --data records.json | grep "Bald Eagle"

# Only 2026 records
blc list --data records.json | grep "^2026-"
```

**Q: Can I export only the "By Year" summary as CSV?**  
A: The `summary` command prints markdown only. To get a CSV of the summary, capture the markdown table and convert it with a tool like `pandoc` or a small Python script. This is not built into `blc` because the core use case is exporting the raw records.

## Complete option reference table

| Option | Commands | Type | Default | Description |
| --- | --- | --- | --- | --- |
| `--species` | `add`, `notes` | string | required | Bird common name |
| `--date` | `add`, `notes` | string | required | ISO date `YYYY-MM-DD` |
| `--location` | `add`, `notes` | string | required | Observation place |
| `--count` | `add`, `notes` | int | `1` | Number of individuals |
| `--notes` | `add`, `notes` | string | empty | Observer remarks |
| `--region` | `add`, `notes` | string | derived from location | Region for summary grouping |
| `--allow-duplicate` | `add` | flag | false | Accept duplicate species/date |
| `--data` | all | string | `~/.birding-life-list-cli/records.json` | JSON store path |
| `--notebook` | `import` | path | required | Path to `.ipynb` file |
| `--by-year` | `summary` | flag | false | Show only year table |
| `--by-region` | `summary` | flag | false | Show only region table |
| `--format` | `export` | choice | required | `csv` or `md` |
| `--out` | `export` | path | stdout | Write export to file |
| `--endpoint` | `notes` | URL | `http://localhost:11434/v1` | OpenAI‑compatible base URL |
| `--model` | `notes` | string | `llama3` | Model identifier |

## License

MIT — see [LICENSE](../LICENSE).


## Quick reference table

The following compact table lists every subcommand together with its most common flags. It is useful for copy‑pasting into scripts or shell aliases.

| Command | Flags |
| --- | --- |
| `add` | `--species`, `--date`, `--location`, `--count`, `--notes`, `--region`, `--allow-duplicate`, `--data` |
| `list` | `--data` |
| `import` | `--notebook`, `--data` |
| `summary` | `--by-year`, `--by-region`, `--data` |
| `export` | `--format csv\|md`, `--out`, `--data` |
| `notes` | `--species`, `--date`, `--location`, `--endpoint`, `--model`, `--count`, `--notes`, `--region`, `--data` |

## License

MIT — see [LICENSE](../LICENSE).

