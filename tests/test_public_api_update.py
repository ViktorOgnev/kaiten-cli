from __future__ import annotations

import json
from unittest.mock import AsyncMock

import pytest
import respx
from httpx import Response

from kaiten_cli.app import cli
from kaiten_cli.errors import ConfigError, MutationBlockedError, ValidationError
from kaiten_cli.registry import resolve_tool
from kaiten_cli.runtime.executor import build_request, execute_tool
from kaiten_cli.runtime.input import merge_inputs
from kaiten_cli.runtime.support.audit import fetch_all_space_activity
from kaiten_cli.runtime.trace import redact_argv

CARD_A = "331c3918-2639-4818-8df1-610ab025a281"
CARD_B = "6868d07c-fc04-41bb-b5a5-47aeee9136ba"
API = "https://sandbox.kaiten.ru/api/latest"


def request_for(name, **args):
    tool = resolve_tool(name)
    return build_request(tool, merge_inputs(tool, args))


@pytest.fixture
def sandbox(monkeypatch):
    monkeypatch.setenv("KAITEN_DOMAIN", "sandbox")
    monkeypatch.setenv("KAITEN_TOKEN", "test-token")


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize("page_info", [False, True])
async def test_activity_page_keeps_metadata_with_projection(sandbox, page_info):
    route = respx.get(f"{API}/company/activity", params={"cursor": "p1", "card_id": "5"}).mock(
        return_value=Response(
            200, json={"items": [{"id": "2", "card_id": 5}], "next_cursor": "p2", "limit": 50}
        )
    )
    tool = resolve_tool("company-activity.get")
    result = await execute_tool(
        tool,
        merge_inputs(tool, {"cursor": "p1", "card_id": 5, "fields": "id", "page_info": page_info}),
    )
    assert route.called
    assert result == (
        {"items": [{"id": "2"}], "next_cursor": "p2", "limit": 50} if page_info else [{"id": "2"}]
    )


@pytest.mark.asyncio
async def test_cursor_continues_on_a_short_activity_page():
    get = AsyncMock(
        side_effect=[
            {"items": [{"id": "3", "author_id": 2}], "limit": 2, "next_cursor": "next"},
            {"items": [{"id": "2", "author_id": 2}], "limit": 2, "next_cursor": None},
        ]
    )
    client = type("Client", (), {"get": get})()
    rows = await fetch_all_space_activity(
        client, {"space_id": 1, "page_size": 2, "max_pages": 2, "author_id": 2}, timeout=4
    )
    assert [row["id"] for row in rows] == ["3", "2"]
    assert [call.kwargs["params"] for call in get.await_args_list] == [
        {"limit": 2, "author_id": 2},
        {"limit": 2, "author_id": 2, "cursor": "next"},
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("second", "max_pages", "error"),
    [
        (None, 1, "max_pages"),
        ({"items": [{"id": "2"}], "limit": 2, "next_cursor": "next"}, 2, "without progress"),
        ({"items": []}, 2, "invalid activity page"),
        ([], 2, "pagination format"),
    ],
)
async def test_activity_pagination_errors_do_not_return_partial_results(second, max_pages, error):
    client = type(
        "Client",
        (),
        {
            "get": AsyncMock(
                side_effect=[{"items": [{"id": "3"}], "limit": 2, "next_cursor": "next"}, second]
            )
        },
    )()
    with pytest.raises(ConfigError, match=error):
        await fetch_all_space_activity(
            client, {"space_id": 1, "page_size": 2, "max_pages": max_pages}, timeout=4
        )


def test_space_user_uses_max_previous_user_id_and_supports_server_limit():
    path, params, body = request_for("space-users.list", space_id=9, last_user_id=110, limit=500)
    assert (path, params, body) == ("/spaces/9/users", {"limit": 500, "last_user_id": 110}, None)
    with pytest.raises(ValidationError, match="last_user_id"):
        request_for("space-users.list", space_id=9, offset=100)


@pytest.mark.asyncio
@respx.mock
async def test_blocker_lookup_reaches_second_page(sandbox):
    respx.get(f"{API}/cards/7/blockers", params={"limit": "100", "offset": "0"}).respond(
        200, json=[{"id": idx} for idx in range(100)]
    )
    second = respx.get(f"{API}/cards/7/blockers", params={"limit": "100", "offset": "100"}).respond(
        200, json=[{"id": 105}]
    )
    tool = resolve_tool("blockers.get")
    result = await execute_tool(tool, merge_inputs(tool, {"card_id": 7, "blocker_id": 105}))
    assert result == {"id": 105}
    assert second.called


@pytest.mark.parametrize("command", ["add", "remove-batch"])
@respx.mock
def test_iteration_batch_sends_one_body_and_honors_read_only(runner, sandbox, command):
    http = respx.request(
        "POST" if command == "add" else "DELETE", f"{API}/spaces/s/iterations/i/cards"
    )
    route = http.respond(200, json={"added": [], "removed": []})
    args = [
        "--json",
        "iteration-cards",
        command,
        "--space-uid",
        "s",
        "--iteration-id",
        "i",
        "--card-uids",
        json.dumps([CARD_A, CARD_B]),
    ]
    blocked = runner.invoke(cli, ["--read-only", *args])
    assert blocked.exit_code == 6
    assert not route.called
    result = runner.invoke(cli, args)
    assert result.exit_code == 0, result.output
    assert route.call_count == 1
    assert json.loads(route.calls.last.request.content) == {"card_uids": [CARD_A, CARD_B]}


@pytest.mark.parametrize("invalid", [[], [CARD_A, CARD_A.upper()], ["invalid"], [CARD_A] * 501])
def test_iteration_rejects_invalid_batches(invalid):
    with pytest.raises(ValidationError):
        request_for("iteration-cards.add", space_uid="s", iteration_id="i", card_uids=invalid)


def test_planned_relations_can_change_type_without_touching_gap():
    assert request_for("planned-relations.update", card_id=1, target_card_id=2, type="start-end")[
        2
    ] == {"type": "start-end"}
    assert request_for("planned-relations.update", card_id=1, target_card_id=2, gap=0)[2] == {
        "gap": 0
    }
    with pytest.raises(ValidationError):
        request_for(
            "planned-relations.update", card_id=1, target_card_id=2, gap="null", gap_type="days"
        )


def test_catalog_filters_are_nested_query_parameters():
    filters = [{"fieldId": CARD_A, "fieldType": "checkbox", "comparison": "false", "value": False}]
    path, params, body = request_for(
        "custom-directory-records.list", directory_id=CARD_B, filters=filters
    )
    assert path == f"/company/custom-directories/{CARD_B}/records"
    assert params == {
        "limit": 100,
        "filters[0][fieldId]": CARD_A,
        "filters[0][fieldType]": "checkbox",
        "filters[0][comparison]": "false",
        "filters[0][value]": False,
    }
    assert body is None
    assert (
        request_for(
            "custom-directory-records.list", directory_id=CARD_B, filters={"key": "legacy"}
        )[1]["filters"]
        == '{"key": "legacy"}'
    )


def test_external_member_count_has_its_own_request_shape():
    assert request_for("company-users.list", external_members_status=True)[1] == {
        "external_members_status": True
    }
    with pytest.raises(ValidationError, match="external_status"):
        request_for("company-users.list", external_status="external", only_paid=True)


def test_explicit_document_schema_preserves_full_data_and_uses_content_guard():
    content = {"type": "doc", "content": [{"type": "bullet_list", "content": []}]}
    with pytest.raises(MutationBlockedError):
        request_for("documents.update", document_uid="d", schema_version="v28", data=content)
    with pytest.raises(ValidationError):
        request_for(
            "documents.update",
            document_uid="d",
            schema_version="v28",
            data=content,
            backup_version=2,
        )
    assert request_for(
        "documents.update",
        document_uid="d",
        schema_version="v28",
        data=content,
        allow_unsafe_content_replace=True,
    )[2] == {"data": content, "schema_version": "v28"}
    assert request_for("document-schemas.get", schema_id="latest")[0] == "/document-schemas/latest"


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize(
    ("name", "method", "path", "required"),
    [
        ("cards.create", "POST", "/cards", {"title": "T", "board_id": 1, "column_id": 2}),
        ("cards.update", "PATCH", "/cards/4", {"card_id": 4, "title": "T"}),
    ],
)
async def test_automation_context_is_request_scoped(sandbox, name, method, path, required):
    sent = respx.request(method, API + path).respond(200, json={"id": 4})
    tool = resolve_tool(name)
    token = "signed.test.context"
    await execute_tool(tool, merge_inputs(tool, {**required, "automation_context": token}))
    await execute_tool(tool, merge_inputs(tool, required))
    first, second = (call.request for call in sent.calls)
    assert first.headers["X-Kaiten-Automation"] == token
    assert first.headers["X-Kaiten-Client"] == "kaiten-cli"
    assert b"automation_context" not in first.content
    assert "X-Kaiten-Automation" not in second.headers
    assert token not in redact_argv(["--automation-context", token])
    assert token not in redact_argv([f"--automation-context={token}"])[0]
