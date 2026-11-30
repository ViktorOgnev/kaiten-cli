"""Support helpers for audit/activity commands."""

from __future__ import annotations

from typing import Any

from kaiten_cli.errors import ConfigError, ValidationError
from kaiten_cli.i18n import tr
from kaiten_cli.runtime.support.batch import (
    DEFAULT_BATCH_WORKERS,
    MAX_BATCH_WORKERS,
    fetch_card_collection_batch,
)
from kaiten_cli.runtime.support.pagination import (
    LEGACY_OVERSIZED_FIRST_PAGE,
    LEGACY_REPEATED_FIRST_PAGE,
    OffsetPageGuard,
    report_legacy_pagination,
    validate_page_bounds,
)
from kaiten_cli.runtime.transforms import compact_response, select_fields, strip_base64

MAX_ACTIVITY_PAGES = 50
MAX_ACTIVITY_PAGE_SIZE = 100
DEFAULT_HISTORY_WORKERS = DEFAULT_BATCH_WORKERS
MAX_HISTORY_WORKERS = MAX_BATCH_WORKERS


LEGACY_ACTIVITY_PAGINATION = ("offset", "cursor_created", "cursor_id")


def validate_activity_page(tool, payload: dict[str, Any]) -> None:
    if ("cursor" in payload or payload.get("page_info")) and any(
        key in payload for key in LEGACY_ACTIVITY_PAGINATION
    ):
        raise ValidationError(
            tr("Use cursor pagination separately from legacy activity pagination.")
        )


def activity_page(result: Any) -> tuple[list[dict[str, Any]], str | None, int | None]:
    """Read a cursor envelope or a legacy list. A missing limit identifies legacy mode."""
    if isinstance(result, list) and all(isinstance(item, dict) for item in result):
        return result, None, None
    if isinstance(result, dict):
        items = result.get("items")
        limit = result.get("limit")
        cursor = result.get("next_cursor")
        if (
            isinstance(items, list)
            and type(limit) is int
            and 1 <= limit <= MAX_ACTIVITY_PAGE_SIZE
            and len(items) <= limit
            and all(isinstance(item, dict) for item in items)
            and "next_cursor" in result
            and (cursor is None or isinstance(cursor, str) and bool(cursor))
        ):
            return items, cursor, limit
    raise ConfigError(tr("Kaiten returned an invalid activity page."))


async def execute_activity_page(client, tool, payload, path, query, body, timeout, reporter):
    result = await client.get(path, params=query, timeout=timeout)
    items, next_cursor, limit = activity_page(result)
    if limit is None and ("cursor" in payload or payload.get("page_info")):
        raise ConfigError(
            tr("This Kaiten server returns legacy activity pages. Use offset without page_info.")
        )
    if limit is not None and any(payload.get(key) for key in LEGACY_ACTIVITY_PAGINATION):
        raise ValidationError(
            tr(
                "This activity feed uses cursor pagination. Request page_info and pass next_cursor as cursor."
            )
        )
    items = compact_response(items, payload.get("compact", False))
    items = select_fields(items, payload.get("fields"))
    items, _ = strip_base64(items)
    if payload.get("page_info"):
        return {"items": items, "limit": limit, "next_cursor": next_cursor}
    return items


async def fetch_all_space_activity(
    client, args: dict[str, Any], *, timeout: float, reporter=None
) -> list[dict[str, Any]]:
    """Collect activity using the continuation mechanism returned by the first request."""
    page_size = min(args.get("page_size", MAX_ACTIVITY_PAGE_SIZE), MAX_ACTIVITY_PAGE_SIZE)
    max_pages = min(args.get("max_pages", MAX_ACTIVITY_PAGES), MAX_ACTIVITY_PAGES)
    validate_page_bounds(page_size=page_size, max_pages=max_pages)
    path = f"/spaces/{args['space_id']}/activity"
    params = {
        key: args[key]
        for key in ("actions", "created_after", "created_before", "author_id")
        if args.get(key) is not None
    }
    params["limit"] = page_size

    rows: list[dict[str, Any]] = []
    seen_cursors: set[str] = set()
    offset_guard = OffsetPageGuard(page_size=page_size)
    cursor_mode = None
    for page_index in range(max_pages):
        result = await client.get(path, params=dict(params), timeout=timeout)
        page, next_cursor, applied_limit = activity_page(result)
        is_cursor_page = applied_limit is not None
        if cursor_mode is not None and cursor_mode != is_cursor_page:
            raise ConfigError(tr("Kaiten changed the activity pagination format midstream."))
        cursor_mode = is_cursor_page
        if cursor_mode:
            rows.extend(page)
            if next_cursor is None:
                return rows
            if next_cursor in seen_cursors:
                raise ConfigError(
                    tr("Kaiten activity pagination returned a cursor without progress.")
                )
            seen_cursors.add(next_cursor)
            params["cursor"] = next_cursor
            continue

        state = offset_guard.observe(page, page_index=page_index)
        if state in (LEGACY_OVERSIZED_FIRST_PAGE, LEGACY_REPEATED_FIRST_PAGE):
            complete = page if state == LEGACY_OVERSIZED_FIRST_PAGE else rows
            report_legacy_pagination(
                client, path=path, reason=state, rows=len(complete), reporter=reporter
            )
            return complete
        if state is not None:
            raise ConfigError(tr("Kaiten activity pagination returned a repeated page."))
        rows.extend(page)
        if len(page) < page_size:
            return rows
        params["offset"] = (page_index + 1) * page_size

    raise ConfigError(
        tr("Kaiten activity pagination reached max_pages before the end of the feed.")
    )


async def fetch_card_location_histories(
    *,
    domain: str,
    token: str,
    card_ids: list[int],
    workers: int,
    fields: str | None,
    timeout: float,
    reporter,
    execution_context=None,
    cache_policy: str = "request_scope",
) -> dict[str, Any]:
    return await fetch_card_collection_batch(
        domain=domain,
        token=token,
        card_ids=card_ids,
        workers=workers,
        timeout=timeout,
        reporter=reporter,
        execution_context=execution_context,
        cache_policy=cache_policy,
        path_for_card=lambda card_id: f"/cards/{card_id}/location-history",
        result_field="history",
        transform_items=lambda items: select_fields(items, fields),
        worker_label="batch-history",
    )
