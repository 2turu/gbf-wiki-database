from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from gbf_wiki.client import WikiClient


def _unwrap_cargo_row(raw: dict[str, Any]) -> dict[str, Any]:
    """Cargo API nests field values under a 'title' key."""
    inner = raw.get("title")
    if isinstance(inner, dict):
        return dict(inner)
    return dict(raw)


def list_cargo_tables(client: WikiClient) -> list[str]:
    data = client.get_json({"action": "cargotables", "format": "json"})
    if "error" in data:
        raise RuntimeError(f"Cargo API error: {data['error']!r}")
    tables = data.get("cargotables")
    if not isinstance(tables, list):
        raise ValueError(f"Unexpected cargotables response: {data!r}")
    return [str(t) for t in tables]


def list_cargo_fields(client: WikiClient, table: str) -> dict[str, Any]:
    data = client.get_json(
        {"action": "cargofields", "table": table, "format": "json"},
    )
    if "error" in data:
        raise RuntimeError(f"Cargo API error: {data['error']!r}")
    fields = data.get("cargofields")
    if not isinstance(fields, dict):
        raise ValueError(f"Unexpected cargofields response for {table!r}: {data!r}")
    return fields


def comma_separated_field_names(client: WikiClient, table: str) -> str:
    """All field names for a table, for cargoquery (this wiki rejects ``fields=*``)."""
    names = list(list_cargo_fields(client, table).keys())
    return ",".join(names)


def cargo_query(
    client: WikiClient,
    *,
    tables: str,
    fields: str,
    where: str | None = None,
    join_on: str | None = None,
    group_by: str | None = None,
    having: str | None = None,
    order_by: str | None = None,
    limit: int = 500,
    offset: int = 0,
) -> list[dict[str, Any]]:
    params: dict[str, Any] = {
        "action": "cargoquery",
        "format": "json",
        "tables": tables,
        "fields": fields,
        "limit": str(limit),
        "offset": str(offset),
    }
    if where:
        params["where"] = where
    if join_on:
        params["join_on"] = join_on
    if group_by:
        params["group_by"] = group_by
    if having:
        params["having"] = having
    if order_by:
        params["order_by"] = order_by

    data = client.get_json(params)
    if "error" in data:
        err = data["error"]
        raise RuntimeError(f"Cargo API error: {err!r}")
    rows = data.get("cargoquery")
    if rows is None:
        raise ValueError(f"Unexpected cargoquery response: {data!r}")
    if not isinstance(rows, list):
        raise ValueError(f"cargoquery not a list: {data!r}")
    return [_unwrap_cargo_row(r) if isinstance(r, dict) else {} for r in rows]


def iter_cargo_query(
    client: WikiClient,
    *,
    tables: str,
    fields: str,
    where: str | None = None,
    join_on: str | None = None,
    group_by: str | None = None,
    having: str | None = None,
    order_by: str | None = None,
    page_size: int = 500,
) -> Iterator[dict[str, Any]]:
    """Paginate with offset until a page shorter than page_size."""
    offset = 0
    while True:
        batch = cargo_query(
            client,
            tables=tables,
            fields=fields,
            where=where,
            join_on=join_on,
            group_by=group_by,
            having=having,
            order_by=order_by,
            limit=page_size,
            offset=offset,
        )
        if not batch:
            return
        for row in batch:
            yield row
        if len(batch) < page_size:
            return
        offset += page_size
