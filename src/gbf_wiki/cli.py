from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from gbf_wiki.cargo import (
    cargo_query,
    comma_separated_field_names,
    iter_cargo_query,
    list_cargo_fields,
    list_cargo_tables,
)
from gbf_wiki.client import WikiClient


def _cmd_tables(client: WikiClient, args: argparse.Namespace) -> int:
    tables = list_cargo_tables(client)
    print(json.dumps(tables, indent=2))
    return 0


def _cmd_fields(client: WikiClient, args: argparse.Namespace) -> int:
    fields = list_cargo_fields(client, args.table)
    print(json.dumps(fields, indent=2))
    return 0


def _resolve_fields(client: WikiClient, table: str, args: argparse.Namespace) -> str:
    if getattr(args, "all_fields", False):
        return comma_separated_field_names(client, table)
    fields = getattr(args, "fields", None)
    if fields:
        return str(fields)
    raise SystemExit("Pass --fields … or --all-fields (this wiki does not support fields=*).")


def _cmd_sample(client: WikiClient, args: argparse.Namespace) -> int:
    fields = _resolve_fields(client, args.table, args)
    rows = cargo_query(
        client,
        tables=args.table,
        fields=fields,
        limit=args.limit,
        offset=0,
    )
    print(json.dumps(rows, indent=2))
    return 0


def _cmd_export(client: WikiClient, args: argparse.Namespace) -> int:
    fields = _resolve_fields(client, args.table, args)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with out.open("w", encoding="utf-8") as f:
        for row in iter_cargo_query(
            client,
            tables=args.table,
            fields=fields,
            page_size=args.page_size,
        ):
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
    print(f"Wrote {n} rows to {out}", file=sys.stderr)
    return 0


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Discover gbf.wiki Cargo tables, fields, and sample data.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("tables", help="List all Cargo table names")

    pf = sub.add_parser("fields", help="List fields and types for one Cargo table")
    pf.add_argument("table", help="Cargo table name, e.g. characters")

    ps = sub.add_parser("sample", help="Fetch up to N rows (single request)")
    ps.add_argument("table")
    fg = ps.add_mutually_exclusive_group(required=True)
    fg.add_argument(
        "--fields",
        help="Comma-separated Cargo field names",
    )
    fg.add_argument(
        "--all-fields",
        action="store_true",
        help="Include every column (from cargofields; slow first request)",
    )
    ps.add_argument("--limit", type=int, default=5)

    pe = sub.add_parser(
        "export",
        help="Export all rows as JSON Lines (paginated; respects request delay)",
    )
    pe.add_argument("table")
    fe = pe.add_mutually_exclusive_group(required=True)
    fe.add_argument(
        "--fields",
        help="Comma-separated Cargo field names",
    )
    fe.add_argument(
        "--all-fields",
        action="store_true",
        help="Include every column (from cargofields)",
    )
    pe.add_argument("--output", "-o", required=True, help="Output .jsonl path")
    pe.add_argument("--page-size", type=int, default=500)

    return p


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    with WikiClient() as client:
        if args.command == "tables":
            code = _cmd_tables(client, args)
        elif args.command == "fields":
            code = _cmd_fields(client, args)
        elif args.command == "sample":
            code = _cmd_sample(client, args)
        elif args.command == "export":
            code = _cmd_export(client, args)
        else:
            parser.error("unknown command")
            code = 2

    raise SystemExit(code)


if __name__ == "__main__":
    main()
