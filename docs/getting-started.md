# Getting Started with birding-life-list-cli

This guide walks a complete beginner through installing the tool, recording your first sighting, importing a notebook, summarizing your data, and exporting it as CSV or Markdown. It is written for birders who currently keep their life list, year list, and county list in scattered Jupyter notebooks and want one command-line workflow instead.

If you just want to see it run, the shortest path is:

```bash
cd /path/to/birding-life-list-cli
python3 -m pytest tests/ -q
```

Every command below has a copy-paste form in the [Usage](usage.md) guide.

## What you need

- Python 3.10 or newer (Python 3.13 is what this project is developed against).
- The project folder on disk (it is the current folder in most setups).

The tool itself has no third-party dependencies. It uses only the Python standard library, so it works fully offline. The only optional feature, field notes via an OpenAI-compatible endpoint, requires a running endpoint such as [Ollama](https://ollama.com/) on localhost.

## Install

From the project folder, install in editable mode:

```bash
pip install -e .
```

This adds a `blc` command to your PATH. If you prefer not to install, you can run the CLI directly from the source tree:

```bash
PYTHONPATH=src python3 -m birding_cli.cli --help
```

Check that the command exists:

```bash
blc --help
```

## Where the data lives

All records are stored in a single JSON file:

- Default path: `~/.birding-life-list-cli/records.json`
- Override with `--data <path>`
- Override with the environment variable `BIRDLIST_DATA=/path/to/records.json`

The file looks like this:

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

Each record stores five input fields plus a derived region:

- `species`
- `date`
- `location`
- `count`
- `notes`

The region is `region` if you set it with `--region`, otherwise it is the first part of `location` (before a comma, if any). Region is used for the "By Region" summary.

## Record your first sighting

The `add` command records one sighting:

```bash
blc add \
  --species "Bald Eagle" \
  --date 2026-01-15 \
  --location "Eagle Point" \
  --count 1 \
  --notes "soaring over the lake"
```

All options except `--species`, `--date`, and `--location` are optional:

| Option | Meaning |
| --- | --- |
| `--count` | number of individuals observed; default `1` |
| `--notes` | observer remarks |
| `--region` | region override; defaults to the location fallback |
| `--data` | path to the JSON store |
| `--allow-duplicate` | add the record even if the same species/date pair already exists |

Example with a count and notes:

```bash
blc add --species "Red-tailed Hawk" --date 2026-04-02 --location "Hickory Ridge" --count 2 --notes "three separate birds, two perched"
```

## Prevent duplicates

A duplicate is the same `species` **and** the same `date` as an existing record. When you try to add a duplicate, the CLI prints a message and does not store it:

```
Skipping duplicate (species='Bald Eagle', date='2026-01-15'); use --allow-duplicate to add anyway.
```

Try it:

```bash
blc add --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point"
blc add --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point"
```

The second command is skipped. If you really want two entries with the same species and date, add `--allow-duplicate`.

Different dates for the same species are allowed:

```bash
blc add --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point"
blc add --species "Bald Eagle" --date 2026-02-20 --location "Eagle Point"
```

Both records are stored.

## See what you have stored

List all records:

```bash
blc list --data ~/.birding-life-list-cli/records.json
```

Each line is a pipe-delimited row:

```
<date> | <species> | <location> | count=<n> | <notes>
```

Example:

```
2026-01-15 | Bald Eagle | Eagle Point | count=1 | soaring over the lake
2026-02-20 | Bald Eagle | Eagle Point | count=1 | soaring over the lake
2026-03-10 | Red-tailed Hawk | Hickory Ridge | count=2 | both perched
```

The output includes every record stored, including those imported from notebooks.

## Import records from a Jupyter notebook

The `import` command reads a `.ipynb` file and extracts records from code cells that contain a dict literal with the keys `species`, `date`, `location`, `count`, and `notes` (only `species` and `date` are strictly required).

Create a notebook file, for example `life_list.ipynb`, with a single code cell:

```python
entry = {
    "species": "Bald Eagle",
    "date": "2026-01-15",
    "location": "Eagle Point",
    "count": 1,
    "notes": "first sighting"
}
```

You can also write several entries in one cell:

```python
entries = [
    {"species": "Bald Eagle", "date": "2026-01-15", "location": "Eagle Point", "count": 1, "notes": "soaring over the lake"},
    {"species": "Red-tailed Hawk", "date": "2026-01-16", "location": "Hickory Ridge", "count": 2, "notes": "both perched"}
]
```

Then import it:

```bash
blc import --notebook life_list.ipynb --data ~/.birding-life-list-cli/records.json
```

Output:

```
Imported 2 record(s) from life_list.ipynb; skipped 0 duplicate(s).
```

Duplicates are still skipped during import: importing the same notebook twice reports `skipped 1 duplicate(s)` for the repeated entry.

You can also import several notebooks:

```bash
blc import --notebook life_list.ipynb --data ~/.birding-life-list-cli/records.json
blc import --notebook year_list.ipynb --data ~/.birding-life-list-cli/records.json
blc import --notebook county_list.ipynb --data ~/.birding-life-list-cli/records.json
```

## Summarize by year and region

After importing your scattered notebooks, summarize:

```bash
blc summary --data ~/.birding-life-list-cli/records.json
```

The summary prints two markdown tables:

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

The "By Year" table counts records per year (from the date). The "By Region" table counts records per region (location fallback).

## Export to CSV or Markdown

Export everything to CSV or Markdown:

```bash
blc export --format csv --data ~/.birding-life-list-cli/records.json
blc export --format md --data ~/.birding-life-list-cli/records.json
```

- **CSV** header: `species,date,location,count,notes`
- **Markdown** table with the same columns.

**CSV example:**

```csv
species,date,location,count,notes
Bald Eagle,2026-01-15,Eagle Point,1,soaring over the lake
Red-tailed Hawk,2026-01-16,Hickory Ridge,2,both perched
```

**Markdown example:**

```markdown
| species | date | location | count | notes |
| --- | --- | --- | --- | --- |
| Bald Eagle | 2026-01-15 | Eagle Point | 1 | soaring over the lake |
| Red-tailed Hawk | 2026-01-16 | Hickory Ridge | 2 | both perched |
```

Use `--out path/to/file.csv` to write the export to a file instead of stdout.

## Write a field note with an optional endpoint

If you run [Ollama](https://ollama.com/) locally, you can turn a record into a natural-language field note:

```bash
blc notes --species "Bald Eagle" --date 2026-01-15 --location "Eagle Point" --endpoint http://localhost:11434/v1 --model llama3
```

The command sends a prompt describing the observation to the endpoint and prints the answer. Any OpenAI-compatible endpoint works: set `--endpoint` to its base URL. The default model is `llama3`.

If the endpoint is not running, the command reports that it could not reach the endpoint; the CLI itself keeps working without it.

## Where to go next

- The full command reference, options, and recipes: [Usage](usage.md)
- Architecture, duplicate rules, and export format details: [Design](design.md)
- Project README: [README](../README.md)
- License: [LICENSE](../LICENSE)

## Migrating from eBird CSV

If you already keep your birding data in eBird's CSV format, you can import it into `birding-life-list-cli` with a simple conversion. eBird's full download produces a file with columns such as `Species`, `Observation Date`, `Observation Count`, `Location`, and `Duration (hh:mm:ss)`. The `birding-life-list-cli` store expects each record to have `species`, `date`, `location`, `count`, and `notes`. 

To migrate, follow these steps:

1. Open the eBird CSV in a spreadsheet program (LibreOffice Calc, Microsoft Excel, or Google Sheets).
2. Ensure the date column is in `YYYY-MM-DD` format. If it is not, use the spreadsheet's built‑in date conversion (e.g., `TEXT(A2, "YYYY-MM-DD")` in Excel).
3. Add a new column called `notes` and paste any observer remarks into it. If you have no remarks, leave the column empty.
4. Export or copy the table as comma‑separated values, making sure the column order matches: `species,date,location,count,notes`.
5. Create a temporary Jupyter notebook with a single code cell containing a list literal of dictionaries, one per row:

   ```python
   records = [
       {"species": "Bald Eagle", "date": "2024-07-12", "location": "Lake County", "count": 3, "notes": "family group"},
       {"species": "Red-tailed Hawk", "date": "2024-08-01", "location": "River Bend", "count": 1, "notes": "perched on snag"}
   ]
   ```

6. Save the notebook as `ebird_import.ipynb` and run:

   ```bash
   blc import --notebook ebird_import.ipynb --data ~/.birding-life-list-cli/records.json
   ```

All records are now in the single JSON store, where they can be listed, summarized, and exported just like natively recorded sightings.

## Advanced notebook import patterns

The import parser is deliberately permissive about where a dict literal appears inside a code cell. This section describes three common patterns and how they are handled.

### Assignment statements

When a notebook cell begins with `entry = {...}`, the parser walks the `Assign` node, finds the `Dict` value, and—if the dict contains the required keys—creates a `Record`. Example:

```python
entry = {
    "species": "Northern Cardinal",
    "date": "2025-03-15",
    "location": "Maple Park",
    "count": 1,
    "notes": "male at feeder"
}
```

The line `records, added = add_record(entry, load_records())` then adds the record. Multiple assignment statements in the same cell are each processed independently.

### List literals of dictionaries

When many records are stored in a single list, the cell source may read:

```python
sightings = [
    {"species": "Bald Eagle", "date": "2026-01-15", "location": "Eagle Point", "count": 1, "notes": "first"},
    {"species": "Red-tailed Hawk", "date": "2026-01-16", "location": "Hickory Ridge", "count": 2, "notes": "second"},
]
```

The `walk` function recurses into each `elt` of the outer `List` node, locating the inner `Dict` nodes. Every matching dict becomes a record. This is the most compact way to import dozens of observations at once.

### Dict literals as function arguments

Cells that pass a dict to a helper function are also supported:

```python
add_observation({"species": "Bald Eagle", "date": "2026-01-15", "location": "Eagle Point", "count": 1, "notes": "soaring"})
```

The `walk` function follows the `Call` node's `args` and `keywords` edges, locating the `Dict` inside the argument list. This pattern is useful when notebooks are generated by scripts that structure data programmatically.

## Managing multiple stores

By default the CLI uses `~/.birding-life-list-cli/records.json`, but you may want separate stores for different projects, years, or regions. The `--data` flag (and the `BIRDLIST_DATA` environment variable) make this trivial.

**Example: a project‑specific store**

```bash
mkdir project-bluebird
cd project-bluebird
PYTHONPATH=.. python3 -m pip install -e ..
blc add --species "Bluebird" --date 2026-05-10 --location "Willow Wetland" --notes "nesting"
blc summary --data ./bluebird_records.json
blc export --format csv --data ./bluebird_records.json > bluebird-list.csv
```

Each project's data lives in its own folder; the default home‑directory store remains untouched unless you explicitly point `--data` at it.

**Example: splitting a large store by year**

You can use the summary output to decide which records to move into a separate file, then `blc export --format csv --data shared_records.json > 2026.csv` and later `blc import --notebook 2026_notes.ipynb --data 2026_records.json` to rebuild a year‑specific store.

## Frequently asked questions

**Q: I keep getting “Skipping duplicate”. How do I add the same species on the same date twice?**  
A: Pass `--allow-duplicate` to the `add` command. Without it, the CLI treats any (species, date) pair as a duplicate and refuses to store a second entry. This is intentional: a life‑list traditionally records each species once. If you need multiple entries for the same species on the same day (e.g., two different observations), use the flag.

**Q: Can I use the tool without installing it?**  
A: Yes. Set `PYTHONPATH=src` and run `python3 -m birding_cli.cli <command> ...`. All commands work offline; the only optional network‑dependent feature is `blc notes`, which requires an OpenAI‑compatible endpoint.

**Q: The import parser didn't find my records. What should I check?**  
A: Verify that the notebook cell's source code contains a Python dict literal (not a string, not a variable reference) with the keys `species` and `date`. The keys must be string literals, not f‑strings or computed names. Also ensure the cell type is "code", not "markdown". If the cell source is spread across multiple lines, make sure the notebook JSON stores them as a single list of strings (which `ast.parse` handles).

**Q: How do I back up my store?**  
A: The store is a single JSON file. Copy `~/.birding-life-list-cli/records.json` (or whichever path `--data` points to) to a safe location. You can also run `blc export --format csv --data <path> > backup.csv` and later `blc import --notebook ...` to rebuild the store from CSV.

**Q: Can I change the region derivation logic?**  
A: The region defaults to the first comma‑separated part of `location`, but you can override it per‑record with `--region R` on the `add` command. If you need a different automatic rule, edit the `region` property in `src/birding_cli/models.py` and reinstall the package.

## Next steps after getting started

- Read the [Usage](usage.md) guide for the complete option reference and scenario recipes.
- Explore the [Design](design.md) document if you want to understand the data model, duplicate detection, and export format details under the hood.
- Add `--region` to your `add` commands if your observations span multiple regions; this will make the "By Region" summary more accurate.
- Set the `BIRDLIST_DATA` environment variable if you want to keep your store outside the default home directory.
- Experiment with the `blc notes` command once you have an Ollama instance running; it is the only feature that requires a network endpoint, and it integrates naturally with the same JSON store.
- Contribute new features or bug fixes: the project lives at `github.com/your‑org/birding-life-list-cli` (replace with the actual repo) and accepts pull requests that follow the existing coding style (no stubs, no TODOs, full pytest suite passing).


## Deep dive: how the store is written

Every command that modifies the store calls `save_records`, which serializes the full list of `Record` objects to JSON. The file is written with indentation for readability and UTF‑8 encoding for non‑English species names. For example, after adding two records, the file contains:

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
    },
    {
      "species": "Red-tailed Hawk",
      "date": "2026-01-16",
      "location": "Hickory Ridge",
      "count": 2,
      "notes": "both perched",
      "region": "Hickory Ridge"
    }
  ]
}
```

If you lose the file, you can rebuild the store from the exported CSV or Markdown (see the `export` command). Records are never split across multiple files; all commands operate on the single store path given by `--data`.

## Deep dive: how summaries are computed

The summary logic lives in `src/birding_cli/summary.py`. It has two functions, each returning a mapping from a string key to a sub‑dictionary with two counters.

For each record in the store:

- The **year key** is taken from the date string. The code checks that the first four characters are digits; if they are, the year is `date[:4]`. Records with a malformed or missing date are grouped under the key `"unknown"`.
- The **region key** is taken from `record.region` if that field is set, otherwise from `record.location`.

For every distinct key, the summary reports:

- `"records"`: the number of records in that group.
- `"species"`: the number of distinct species names in that group.

This means that if you have three records in 2026 and two of them share the same species, the year 2026 row shows `records = 3` and `species = 2`.

The markdown rendering prints two tables: one headed "By Year", one headed "By Region". Each table has columns `| key | Records | Species |`.

## Deep dive: what the export formats look like

The CSV export is a single table with the header row:

```csv
species,date,location,count,notes
```

Each data row contains the five fields in the same order. The CSV writer quotes fields containing commas, quotes, or newlines, so notes with commas are safe. The Markdown export renders a table with the same five columns and a `| --- | --- | --- | --- | --- |` separator row. Values are escaped by replacing `|` with `\|` so they cannot break the table.

Both exports include every record from the store, in the order they appear in the JSON file (which is the order in which they were added or imported).

## More on the `--region` option

When you pass `--region` to the `add` command, the record's region is set to the given value. This affects only the "By Region" summary grouping. Locations are not changed. If you omit `--region`, the region is derived from the location as described earlier. You can also set a region retroactively? No: the store does not have a command to rewrite regions. To fix existing data, edit the JSON file by hand or re-import from a notebook with explicit `--region` values.


## More tips

- If you ever want to see your data in a spreadsheet before importing, export `blc list --data <path>` output to CSV and open it in LibreOffice Calc.
- The tool can be run from any terminal that has Python 3.13+ and internet access for optional field notes.
- Remember to commit changes to git after adding files; this project uses plain commits without co-author trailers.


## Extending the tool

If you find yourself needing features beyond the current scope, the codebase is deliberately small and readable. Adding a new export format only requires writing a new function in `export.py` that returns a string, following the same pattern as `export_csv` and `export_markdown`. Supporting a new region‑derivation rule means editing the `region` property in `src/birding_cli/models.py` and reinstalling the package with `pip install -e .`. Contributing bug fixes or new commands follows the same principle: write the logic, add a pytest test in `tests/`, and update the documentation. All contributions are welcome as long as they keep the project stub‑free, fully tested, and free of secrets or API keys.


Lastly, remember that all commands can be chained together: add records, import a notebook, run `blc summary`, and then `blc export` — all without opening a browser or leaving your terminal.


Thank you for reading; the next step is to try the examples above with your own bird sightings.

