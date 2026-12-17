"""Command line interface for birding-life-list-cli."""

import argparse
import sys
from typing import Optional, Sequence

from .export import export_records
from .models import Record
from .notes import DEFAULT_ENDPOINT, DEFAULT_MODEL, write_field_note
from .notebook_import import import_notebook
from .storage import has_duplicate, load_records, resolve_data_path, save_records
from .summary import format_summary


def _load(args: argparse.Namespace):
    return load_records(resolve_data_path(args.data))


def cmd_add(args: argparse.Namespace) -> int:
    record = Record(
        species=args.species,
        date=args.date,
        location=args.location,
        count=args.count,
        notes=args.notes,
        region=args.region,
    )
    path = resolve_data_path(args.data)
    records = load_records(path)
    if has_duplicate(records, record) and not args.allow_duplicate:
        print(
            f"Skipping duplicate (species={record.species!r}, date={record.date!r}); "
            "use --allow-duplicate to add anyway.",
            file=sys.stderr,
        )
        return 0
    records.append(record)
    save_records(records, path)
    print(f"Added {record.species} ({record.date}) at {record.location}.")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    records = _load(args)
    for record in records:
        print(
            f"{record.date} | {record.species} | {record.location} | "
            f"count={record.count} | {record.notes}"
        )
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    path = resolve_data_path(args.data)
    result = import_notebook(args.notebook, path)
    print(
        f"Imported {result['imported']} record(s) from {args.notebook}; "
        f"skipped {result['skipped']} duplicate(s)."
    )
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    records = _load(args)
    if not records:
        print("No records yet; add some with the 'add' command.")
        return 0
    print(format_summary(records))
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    records = _load(args)
    content = export_records(records, args.format)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(content)
        print(f"Wrote {args.out}.")
    else:
        print(content, end="")
    return 0


def cmd_notes(args: argparse.Namespace) -> int:
    record = Record(
        species=args.species,
        date=args.date,
        location=args.location,
        count=args.count,
        notes=args.notes,
        region=args.region,
    )
    try:
        note = write_field_note(record, endpoint=args.endpoint, model=args.model)
    except RuntimeError as error:
        print(f"Could not generate field note: {error}", file=sys.stderr)
        return 1
    print(note)
    return 0


def _add_common_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--data", default=None, help="path to the JSON data file")
    parser.add_argument(
        "--allow-duplicate",
        action="store_true",
        help="add the record even if the same species/date pair already exists",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="blc",
        description=(
            "Local-first CLI for birders whose life, year, and county lists "
            "live in scattered Jupyter notebooks."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="record a sighting")
    add.add_argument("--species", required=True, help="species name, e.g. 'Bald Eagle'")
    add.add_argument("--date", required=True, help="date of the sighting, YYYY-MM-DD")
    add.add_argument("--location", required=True, help="where the bird was seen")
    add.add_argument("--count", type=int, default=1, help="number of individuals")
    add.add_argument("--notes", default="", help="observer notes")
    add.add_argument("--region", default=None, help="region override (defaults to location)")
    _add_common_arguments(add)
    add.set_defaults(func=cmd_add)

    list_cmd = sub.add_parser("list", help="list recorded sightings")
    _add_common_arguments(list_cmd)
    list_cmd.set_defaults(func=cmd_list)

    import_cmd = sub.add_parser("import", help="import records from a Jupyter notebook")
    import_cmd.add_argument("--notebook", required=True, help="path to a .ipynb file")
    _add_common_arguments(import_cmd)
    import_cmd.set_defaults(func=cmd_import)

    summary_cmd = sub.add_parser("summary", help="summarize lists by year and region")
    _add_common_arguments(summary_cmd)
    summary_cmd.set_defaults(func=cmd_summary)

    export_cmd = sub.add_parser("export", help="export records as CSV or Markdown")
    export_cmd.add_argument("--format", required=True, choices=["csv", "md"])
    export_cmd.add_argument("--out", default=None, help="write output to a file instead of stdout")
    _add_common_arguments(export_cmd)
    export_cmd.set_defaults(func=cmd_export)

    notes_cmd = sub.add_parser(
        "notes",
        help="write a field note for a sighting via an OpenAI-compatible endpoint",
    )
    notes_cmd.add_argument("--species", required=True)
    notes_cmd.add_argument("--date", required=True)
    notes_cmd.add_argument("--location", required=True)
    notes_cmd.add_argument("--count", type=int, default=1)
    notes_cmd.add_argument("--notes", default="")
    notes_cmd.add_argument("--region", default=None)
    notes_cmd.add_argument(
        "--endpoint",
        default=DEFAULT_ENDPOINT,
        help=f"OpenAI-compatible endpoint (default {DEFAULT_ENDPOINT})",
    )
    notes_cmd.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"model name (default {DEFAULT_MODEL})",
    )
    _add_common_arguments(notes_cmd)
    notes_cmd.set_defaults(func=cmd_notes)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
