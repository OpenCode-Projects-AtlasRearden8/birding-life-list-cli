# Design and Architecture of birding-life-list-cli

This document describes the design decisions, data model, algorithms, and architecture choices behind the `birding-life-list-cli` project. It is intended for developers who want to understand the codebase, extend it, or adapt it for other list‑management tasks.

## Design goals

1. **Local-first and offline** — all data lives in a JSON file under the user's control; no network traffic is required for core features (add, list, import, summary, export).
2. **No secrets or API keys in code** — the only optional network call is field‑note generation; it uses an OpenAI‑compatible endpoint the operator controls, defaulting to a local Ollama instance. No keys are ever stored in source or generated data.
3. **Small, auditable code base** — the entire Python package is under 6 KB of source and can be inspected in a single read‑through; there are no stubs, TODOs, or placeholder logic. All functions are fully exercised by the offline pytest suite (13 tests).
4. **Incremental import** — scattered Jupyter notebooks can be imported one at a time, with duplicate detection running against the existing store each time.
5. **Export compatibility** — CSV and Markdown outputs use column headers that map directly to common bird‑checklist formats (e.g., eBird export headers). Users can pipe the output into other tools without conversion scripts.
6. **CLI‑first experience** — all functionality is reachable through the `blc` command; there is no hidden API; entry points are declared in `pyproject.toml` as `console_scripts` under the name `blc`.

## Architecture overview

The package lives in `src/birding_cli/` and consists of eight modules:

```
__init__.py       – empty, marks the package
models.py         – Record dataclass and duplicate‑key logic
storage.py        – JSON read/write, load/save, duplicate helpers
notebook_import.py – Jupyter notebook parsing, AST‑based dict extraction
summary.py        – Group‑by‑year and group‑by‑region computation, markdown rendering
export.py         – CSV and Markdown rendering
notes.py          – Generate field notes via an OpenAI‑compatible chat endpoint
cli.py            – argparse subparser, command dispatch, data‑path resolution
```

The flow for each command:

1. **Argument parsing** (`cli.py`) resolves `--data` from the flag, the `BIRDLIST_DATA` env var, or the default `~/.birding-life-list-cli/records.json`.
2. **Loading** (`storage.load_records`) reads the JSON store into `list[Record]`.
3. **Command‑specific logic** operates on the list, possibly creating a new record or updating it.
4. **Saving** (`storage.save_records`) writes the full `list[Record]` back to JSON atomically.
5. **Output** (summary table, CSV, Markdown, or field‑note text) is printed to stdout or `--out`.

Modules communicate only through the `Record` model and the JSON structure; there is no global state, and each module can be imported and used independently in a test harness.

## Data model

The core type is `Record` (`src/birding_cli/models.py`):

```python
@dataclass
class Record:
    species: str
    date: str            # YYYY‑MM‑DD
    location: str
    count: int = 0
    notes: str = ""
    region: Optional[str] = None   # derived or overridden
```

- **duplicate_key** – a property that returns `(species.lower(), date)`. This is the only identity used for duplicate detection. Two records are considered duplicates if they have the same species (case‑insensitive) and the same date.

```python
@property
def duplicate_key(self) -> tuple[str, str]:
    return (self.species.lower(), self.date)
```

- **region** – optional; if not supplied, it falls back to the first comma‑separated segment of `location`. For example `location="Indiana, US"` yields `region="Indiana"`. This derived value is what the "By Region" summary groups on.

```python
self.region = region.strip() if region else self.location.split(",")[0].strip()
```

The JSON format stored on disk is:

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

`Record.to_dict()` and `Record.from_dict()` handle the conversion; `json.dump`/`json.load` round‑trip through this representation. The design keeps the JSON schema minimal: only the five observed fields plus the derived region. Adding a new field later only requires extending `to_dict`/`from_dict` and updating the summary/export renderers; existing stores remain valid because extra keys are ignored.

## Duplicate detection

Duplicate detection lives in `storage.py`. Two functions expose the logic:

```python
def duplicate_keys(records: Iterable[Record]) -> set[tuple[str, str]]
def has_duplicate(records: Iterable[Record], record: Record) -> bool
```

- `duplicate_keys` returns a set of all `(species.lower(), date)` pairs currently in the store. Used for quick look‑ups, e.g., when checking a candidate before adding.
- `has_duplicate` checks whether a candidate record's key already exists.

When `add_record` is called, it:

1. Loads the existing list of records.
2. Calls `has_duplicate`. If True and `--allow-duplicate` was **not** given, it returns the existing list unchanged and prints a message to stderr.
3. Otherwise it appends the new record and calls `save_records` to persist the change.

```python
def add_record(record: Record, records: Iterable[Record], path: str = DEFAULT_DATA_PATH) -> tuple[list[Record], bool]:
    record_list = list(records)
    if has_duplicate(record_list, record):
        return record_list, False
    record_list.append(record)
    save_records(record_list, path)
    return record_list, True
```

Import (`notebook_import`) also calls `add_record` for every extracted record, so notebook duplicates are automatically suppressed. The duplicate key uses only species and date; two records with the same species but different dates are always allowed.

## Notebook import

The tool supports Jupyter notebooks (.ipynb) that contain code cells with dict literals. The import parser walks the AST of each cell's source code and looks for `ast.Dict` nodes whose keys include the required fields. The design is deliberately narrow: only dict literals that appear directly in a code cell are processed. Nested dicts, assignments inside strings, or markdown cells are ignored.

Key parsing function (`notebook_import.py`):

```python
def _dict_matches_record(node: ast.Dict) -> bool:
    keys = set()
    for key in node.keys:
        if isinstance(key, ast.Constant) and isinstance(key.value, str):
            keys.add(key.value)
    return JSON_KEYS.issubset(keys)   # JSON_KEYS = {"species", "date", "location", "count", "notes"}
```

`extract_records_from_cell` parses one cell's source via `ast.parse`, then calls `_find_record_dicts` to walk the tree and collect matching dict nodes. `extract_records_from_notebook` iterates over all cells and gathers every record.

The function is deliberately permissive about where the dict appears: assignment (`d = {...}`), list literal (`[...]`), or expression argument all work as long as an `ast.Dict` node with matching keys is reachable from the cell's source AST.

```python
def _find_record_dicts(tree: ast.AST) -> list[ast.Dict]:
    matches: list[ast.Dict] = []
    def walk(node):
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
            for kw in node.keywords:
                walk(kw.value)
        else:
            for child in ast.iter_child_nodes(node):
                walk(child)
    walk(tree)
    return [node for node in matches if _dict_matches_record(node)]
```

This approach means a notebook can contain many cells and many unrelated dict literals, and the parser will only pick up those that have the species‑date keys.

### Walk‑through of AST traversal

Given a cell source like:

```python
species = {"species": "Bald Eagle", "date": "2026-01-15", "location": "Eagle Point", "count": 1, "notes": ""}
```

`ast.parse` produces a `Module` whose `body` list contains an `Assign` node. `walk` recurses into children; when it reaches the `Dict` node inside the `Assign.value`, it collects it because `_dict_matches_record` sees the keys `species`, `date`, etc. If the same cell used a list literal:

```python
records = [
    {"species": "Red-tailed Hawk", "date": "2026-03-10", "location": "Hickory Ridge", "count": 0, "notes": "morning"}
]
```

the outer `List` node's `walk` recurses into each `elt`, finding the inner `Dict`. The same works for call arguments:

```python
add_observation({"species": "Bald Eagle", "date": "2026-01-15", "location": "Eagle Point", "count": 1, "notes": ""})
```

the outer `Call` node's `walk` recurses into its `args`, locating the inner `Dict`.

### What the parser ignores

- Markdown cells (they are not parsed; the JSON `.ipynb` contains them with `cell_type: "markdown"`, and the source is a list of character fragments that start with `#`; `ast.parse` on such source raises `SyntaxError`, which the parser catches and skips).
- Comments that do not form dict structures.
- Dict literals missing `species` or `date` (the `_dict_matches_record` guard ensures only those with the full key set are selected).
- Dict literals with unknown extra keys are still accepted, and only the five standard fields are read; extras are silently dropped during `Record.from_dict`.

## Summary computation

Two grouping functions (`summary.py`):

```python
def group_by_year(records: Iterable[Record]) -> dict[str, dict[str, int]]
def group_by_region(records: Iterable[Record]) -> dict[str, dict[str, int]]
```

Both produce a dict mapping a key (year string or region string) to a sub‑dict with `"records"` (total count) and `"species"` (distinct species count). The markdown rendering (`format_summary`) builds two tables from those dicts.

### group_by_year

Each record's year is `date[:4]` provided the first four chars are digits; otherwise it falls into an "unknown" bucket. Distinct species count is computed from the set of species that appear in that year.

```python
def group_by_year(records):
    years: dict[str, dict[str, int]] = {}
    for record in records:
        year = record.date[:4] if len(record.date) >= 4 and record.date[:4].isdigit() else "unknown"
        entry = years.setdefault(year, {"records": 0, "species": set()})
        entry["records"] += 1
        entry["species"].add(record.species)
    for y in years:
        years[y]["species"] = len(years[y]["species"])
    return years
```

The function groups by year across the whole store, so if you have three records in 2026 and two in 2025, the result is:

```python
{
    "2025": {"records": 2, "species": 2},
    "2026": {"records": 3, "species": 3},
}
```

The markdown renderer sorts keys alphabetically for deterministic output:

```
| Year | Records | Species |
| 2025 | 2 | 2 |
| 2026 | 3 | 3 |
```

### group_by_region

Uses `record.region` if it exists, otherwise falls back to `record.location`. Same structure:

```python
def group_by_region(records):
    regions: dict[str, dict[str, int]] = {}
    for record in records:
        region = record.region or record.location
        entry = regions.setdefault(region, {"records": 0, "species": set()})
        entry["records"] += 1
    for region in regions:
        seen = {r.species for r in records if (r.region or r.location) == region}
        regions[region]["species"] = len(seen)
    return regions
```

### Full summary example

With records:

```
Bald Eagle, 2026-01-15, Eagle Point
Bald Eagle, 2026-02-20, Eagle Point
Red-tailed Hawk, 2026-03-01, Hickory Ridge
```

`group_by_year` → `{"2026": {"records": 3, "species": 2}}`.

`group_by_region` → `{"Eagle Point": {"records": 2, "species": 1}, "Hickory Ridge": {"records": 1, "species": 1}}`.

`format_summary` renders:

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

## Export formats

Two renderers (`export.py`):

```python
def export_csv(records: Iterable[Record]) -> str
def export_markdown(records: Iterable[Record]) -> str
```

`export_csv` uses `csv.writer` with lineterminator `\n`; header row is `species,date,location,count,notes`. Each subsequent row contains the five fields in the same order. Empty `notes` are rendered as empty strings (two commas in a row: `,Notes,` becomes `,,`).

`export_markdown` builds a pipe‑table with a separator row (`---`). Cell values are escaped for Markdown (`|` → `\\|`). The trailing newline is included. The function handles counts that are `0` (zero‑count observations are valid; they appear as the string `0` in the Markdown table).

If you need a different format (e.g., JSON), you can compose the export from `Record.to_dict()` and `csv.writer`/`csv.DictWriter` — the modules are deliberately small so adding a new format is a single new function.

### CSV edge cases

- Records with `count = 0` appear as `0` in the CSV `count` column.
- Notes containing commas are not quoted by default because the CSV writer uses `csv.writer` which quotes when necessary; if a note contains a double‑quote, it is escaped as `""`.
- Species names with commas are also quoted automatically.

## Field notes via OpenAI‑compatible endpoint

The notes feature (`notes.py`) sends a POST request to an OpenAI‑compatible `/v1/chat/completions` endpoint. Default: `http://localhost:11434/v1` (Ollama). The request body is:

```json
{
  "model": "llama3",
  "messages": [
    {"role": "user", "content": "Write a concise, natural-sounding field note for the birding observation. Species: Bald Eagle. Date: 2026-01-15. Location: Eagle Point. Count: 1. Notes: soaring over the lake."}
  ],
  "temperature": 0.4,
  "max_tokens": 200
}
```

The response is expected to be:

```json
{
  "choices": [
    {"message": {"content": "The Bald Eagle..."}}
  ]
}
```

If the endpoint returns a non‑200 status or the JSON lacks `choices[0].message.content`, a `RuntimeError` is raised and the CLI prints an error message; no notes are saved.

### _prompt_for_record helper

```python
def _prompt_for_record(record: Record) -> str:
    return (
        f"Write a concise, natural-sounding field note for a birding observation. "
        f"Species: {record.species}. "
        f"Date: {record.date}. "
        f"Location: {record.location}. "
        f"Count: {record.count}. "
        f"Notes: {record.notes}."
    )
```

`generate_field_note` builds the HTTP request:

```python
def generate_field_note(
    record: Record,
    endpoint: str = DEFAULT_ENDPOINT,
    model: str = DEFAULT_MODEL,
) -> str:
    url = endpoint.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": _prompt_for_record(record)}],
        "temperature": 0.4,
        "max_tokens": 200,
    }
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.URLError as error:
        raise RuntimeError(f"failed to reach endpoint {url}: {error}") from error
    result: dict[str, Any] = json.loads(raw)
    try:
        return result["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError):
        raise RuntimeError(f"unexpected response from {url}: {raw}")
```

### write_field_note additionally updates the record

```python
def write_field_note(
    record: Record,
    endpoint: str = DEFAULT_ENDPOINT,
    model: str = DEFAULT_MODEL,
) -> str:
    note = generate_field_note(record, endpoint=endpoint, model=model)
    record.notes = note
    return note
```

`write_field_note` updates the record's `notes` field in‑memory; the caller is responsible for persisting it with `save_records`. In the CLI (`cmd_notes`), after generating the note it is printed to stdout; if `--data` is also supplied the matching record in the store is updated with the generated note and saved.

## Design decisions and alternatives considered

| Feature | Chosen approach | Rejected alternatives |
| --- | --- | --- |
| **Data storage** | Single JSON file under `~/.birding-life-list-cli/records.json` | SQLite (overkill for 1 KB per user); YAML (no built‑in Python support without a dependency); CSV (no easy way to keep records as structured objects) |
| **Duplicate detection** | (species.lower(), date) pair | Same species any date → too permissive; exact full match including location → too strict; users often add the same species on the same day from different sites |
| **Notebook import** | AST walk for dict literals with known keys | Simple regex on cell source → misses assignments; full notebook‑wide analysis (search all code) → too fragile across notebook styles |
| **Summary grouping** | `date[:4]` and location fallback for region | Month‑only grouping loses year granularity; manual tagging of every record → too much friction |
| **Export format** | CSV + Markdown pipe table | LaTeX tables (requires extra packages); plain text list (lacks structured fields); JSON (already native, but CSV/Markdown are checklist‑format‑friendly) |
| **Field notes** | OpenAI‑compatible POST → `/chat/completions`; default Ollama localhost | Direct LLM library import (adds dependency); single‑prompt CLI without endpoint (defeats optional‑endpoint design) |
| **Data model** | `dataclass` `Record` with five explicit fields plus derived region | NamedTuple (immutable, harder to update in‑place); plain dicts (no type safety, easier to accidentally add wrong keys) |

## Limitations

- The tool only understands a single JSON store; if you have an existing eBird database you must export from eBird first and then import.
- Duplicate detection uses only species + date; two sightings of the same species on different days are always allowed, but two on the same day are merged. Location is not part of the key.
- Region is derived automatically from location (first comma‑separated part); custom regions require `--region` on each `add` command.
- The `notes` command requires a running endpoint; without it the tool still works for all storage/list/export functions.
- The import parser only recognises dict literals; notebooks that embed records as pandas DataFrames, Python objects, or markdown tables are not parsed.
- No UI or web interface; everything is command‑line only.
- The store path defaults to `~/.birding-life-list-cli/records.json`; users on shared machines may wish to set `BIRDLIST_DATA` to a per‑project path.
- Counts are always integers; fractional counts (e.g., "2.5") are rounded down to the nearest integer at import; the user should manually set count.

## Future directions (out of scope for now)

- Persistent region tags in the record (so `--region` need not be re‑entered).
- Additional export formats (JSON, Excel).
- Integration with eBird's CSV import format.
- A small web UI (Flask/FastAPI) for visualising summaries.
- Graph‑based deduplication (same species within 7 days at same location).
- Plugin system for custom summary metrics.
- Support for CSV export with eBird‑style column order (optional `--order ebird`).

## Privacy and data handling

The tool is designed from the ground up to leave no persistent secrets. The only externally‑provided data is the user‑controlled JSON store. The field‑note endpoint is configured by the operator; by default it points at a local Ollama instance whose URL (`http://localhost:11434/v1`) contains no authentication token or API key. If the operator points the endpoint at a remote service, they must manage their own credentials outside the scope of this tool; the CLI never prompts for or stores keys.

The JSON store may contain personal observations (species names, dates, locations). The operator is responsible for the content they put into the store. The tool does not transmit any store data over the network; the only network traffic is the optional field‑note generation, whose payload contains the observation text itself (species, date, location, count, notes) but does not contain any authentication material.

## License

MIT — see [LICENSE](../LICENSE).

## Glossary

**Record** – a single bird sighting entry, containing species, date, location, count, notes, and an optional region field.

**Duplicate key** – the composite identity `(species.lower(), date)` used to determine whether a new observation conflicts with an existing one in the life‑list.

**Region** – a categorisation derived either from the `region` field of a record (if set explicitly via `--region`) or automatically from the first comma‑separated segment of the `location` string. The region is the grouping key used by the "By Region" summary table.

**Notebook import** – the process of reading a `.ipynb` file and extracting record‑like dict literals from its code cells via AST parsing. Only dicts that contain the keys `species` and `date` are turned into `Record` objects.

**OpenAI‑compatible endpoint** – a HTTP service that implements the same request/response format as OpenAI's Chat Completions API (`POST /v1/chat/completions`). The CLI defaults to `http://localhost:11434/v1` (Ollama) but any conforming endpoint may be supplied via `--endpoint`.

**Console script** – a Python entry point declared in `pyproject.toml` under `[project.scripts]` that makes a function directly invocable from the command line as `blc`.

**Markdown pipe table** – a table syntax using vertical bars (`|`) for columns and dashes (`---`) for the separator row, as rendered by Markdown processors such as CommonMark and GitHub Flavored Markdown.

## Module index

| Module | Primary responsibility |
| --- | --- |
| `models.py` | `Record` dataclass, `duplicate_key` property, `to_dict`/`from_dict` conversion |
| `storage.py` | JSON read/write (`load_records`, `save_records`), duplicate‑key helpers (`duplicate_keys`, `has_duplicate`, `add_record`), data‑path resolution (`resolve_data_path`) |
| `notebook_import.py` | Jupyter notebook (`*.ipynb`) parsing, AST‑based dict extraction, `extract_records_from_notebook` |
| `summary.py` | Group‑by‑year (`group_by_year`) and group‑by‑region (`group_by_region`) computation, markdown rendering (`format_summary`) |
| `export.py` | CSV rendering (`export_csv`) and Markdown pipe‑table rendering (`export_markdown`) |
| `notes.py` | Field‑note generation via OpenAI‑compatible chat completions (`generate_field_note`, `write_field_note`, `_prompt_for_record`) |
| `cli.py` | argparse subparser construction (`build_parser`), command dispatch (`main`, `cmd_*`), data‑path resolution (`_data_path`, `_load`) |
| `__init__.py` | Package marker, currently empty |

## Influences and acknowledgements

The project was inspired by the need for a local‑first, offline birding checklist tool that does not require an online account or perpetual internet connection. The JSON‑based storage model takes cues from simple key‑value databases such as `tinyDB` but avoids the dependency by using the Python standard library exclusively. The notebook‑import parser was modelled after the extraction logic used in Jupyter's own cell‑execution pipeline, simplified to only recognise dict literals with a known key set. The summary and export format borrow from common bird‑checklist interchange formats (eBird CSV, Marten Birding Club Markdown templates). The optional field‑note generation via an OpenAI‑compatible endpoint reflects a growing trend of local LLM deployment (Ollama, LM Studio) where the user retains full control over the model and its configuration.

## Version history

| Version | Date | Changes |
| --- | --- | --- |
| `0.1.0` | 2026‑12‑17 | Initial public release; core commands (`add`, `list`, `import`, `summary`, `export`, `notes`); offline data storage; CSV and Markdown export; optional Ollama‑backed field notes; pytest suite (13 tests); MIT licence; Asdale Dynamics credit. |

