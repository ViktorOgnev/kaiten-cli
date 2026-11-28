"""Card relation tool specs."""

from __future__ import annotations

from kaiten_cli.models import ExampleSpec, OperationSpec, ResponsePolicy, RuntimeBehavior
from kaiten_cli.registry.base import make_tool
from kaiten_cli.runtime.public_validation import validate_planned_relation_update
from kaiten_cli.runtime.behaviors import (
    card_child_add_request,
    card_parent_add_request,
    execute_card_children_batch_list,
    planned_relation_add_request,
    validate_card_id_batch,
)


RELATION_TYPE = {
    "type": "string",
    "enum": ["end-start", "start-start", "end-end", "start-end"],
    "description": "Relation type linking predecessor and successor dates.",
}
BROKEN_API = {
    "type": "boolean",
    "description": "Use user UUIDs instead of numeric IDs for user custom properties.",
}


TOOLS = (
    make_tool(
        canonical_name="card-children.list",
        mcp_alias="kaiten_list_card_children",
        description="List one page of child cards for a given card.",
        input_schema={
            "type": "object",
            "properties": {
                "broken_api": BROKEN_API,
                "card_id": {"type": "integer", "description": "ID of the parent card."},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max results (default 50, max 100).",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Pagination offset.",
                },
            },
            "required": ["card_id"],
        },
        operation=OperationSpec(
            method="GET",
            path_template="/cards/{card_id}/children",
            path_fields=("card_id",),
            query_fields=("limit", "offset", "broken_api"),
        ),
        response_policy=ResponsePolicy(default_limit=50, result_kind="list"),
        examples=(
            ExampleSpec(
                command="kaiten --json card-children list --card-id 10",
                description="List child cards.",
            ),
        ),
        usage_notes=(
            "This direct command returns one page; increase offset to read subsequent pages.",
            "This is a per-card read and becomes expensive when repeated across many parent cards.",
            "For investigation and reporting workflows, prefer card-children.batch-list over one-card-at-a-time loops.",
        ),
        bulk_alternative="card-children.batch-list",
    ),
    make_tool(
        canonical_name="card-children.batch-list",
        mcp_alias="kaiten_batch_list_card_children",
        description="Fetch child-card relations for multiple parent cards with bounded worker concurrency.",
        input_schema={
            "type": "object",
            "properties": {
                "card_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Parent card IDs to inspect",
                },
                "workers": {
                    "type": "integer",
                    "description": "Parallel workers (default 2, max 6)",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Child cards per request (default 100, max 100).",
                },
                "max_pages": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Safety limit per card (default 100, max 1000).",
                },
                "compact": {
                    "type": "boolean",
                    "description": "Strip heavy nested fields from child card payloads",
                },
                "fields": {
                    "type": "string",
                    "description": "Comma-separated field names to keep for each child card",
                },
            },
            "required": ["card_ids"],
        },
        operation=OperationSpec(method="GET", path_template="/cards/children/batch"),
        response_policy=ResponsePolicy(result_kind="entity", heavy=True),
        runtime_behavior=RuntimeBehavior(
            execution_mode="aggregated",
            payload_validator=validate_card_id_batch,
            custom_executor=execute_card_children_batch_list,
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json card-children batch-list --card-ids '[1,2,3]'",
                description="Fetch child-card relations for several parent cards.",
            ),
            ExampleSpec(
                command="kaiten --json card-children batch-list --card-ids '[1,2,3]' --workers 2 --compact --fields id,title",
                description="Fetch narrowed child-card payloads with bounded concurrency.",
            ),
        ),
        usage_notes=(
            "The command returns items, errors, and meta so partial per-card failures stay visible without aborting the whole batch.",
            "Each card is paginated to completion; a full max_pages boundary becomes a per-card error instead of a partial child-card list.",
            "Use this bulk path for relation-heavy investigations instead of per-parent card-children.list loops.",
        ),
    ),
    make_tool(
        canonical_name="card-children.add",
        mcp_alias="kaiten_add_card_child",
        description="Add a child card to a given card.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {"type": "integer", "description": "ID of the parent card."},
                "child_card_id": {
                    "type": "integer",
                    "description": "ID of the card to add as a child.",
                },
            },
            "required": ["card_id", "child_card_id"],
        },
        operation=OperationSpec(
            method="POST",
            path_template="/cards/{card_id}/children",
            path_fields=("card_id",),
            body_fields=("child_card_id",),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=card_child_add_request),
        examples=(
            ExampleSpec(
                command="kaiten --json card-children add --card-id 10 --child-card-id 11",
                description="Add a child card relation.",
            ),
        ),
    ),
    make_tool(
        canonical_name="card-children.remove",
        mcp_alias="kaiten_remove_card_child",
        description="Remove a child card from a given card.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {"type": "integer", "description": "ID of the parent card."},
                "child_id": {"type": "integer", "description": "ID of the child card to remove."},
            },
            "required": ["card_id", "child_id"],
        },
        operation=OperationSpec(
            method="DELETE",
            path_template="/cards/{card_id}/children/{child_id}",
            path_fields=("card_id", "child_id"),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json card-children remove --card-id 10 --child-id 11",
                description="Remove a child card relation.",
            ),
        ),
    ),
    make_tool(
        canonical_name="card-parents.list",
        mcp_alias="kaiten_list_card_parents",
        description="List one page of parent cards for a given card.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {"type": "integer", "description": "ID of the child card."},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max results (default 50, max 100).",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Pagination offset.",
                },
            },
            "required": ["card_id"],
        },
        operation=OperationSpec(
            method="GET",
            path_template="/cards/{card_id}/parents",
            path_fields=("card_id",),
            query_fields=("limit", "offset"),
        ),
        response_policy=ResponsePolicy(default_limit=50, result_kind="list"),
        examples=(
            ExampleSpec(
                command="kaiten --json card-parents list --card-id 10",
                description="List parent cards.",
            ),
        ),
        usage_notes=(
            "This direct command returns one page; increase offset to read subsequent pages.",
        ),
    ),
    make_tool(
        canonical_name="card-parents.add",
        mcp_alias="kaiten_add_card_parent",
        description="Add a parent card to a given card.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {"type": "integer", "description": "ID of the child card."},
                "parent_card_id": {
                    "type": "integer",
                    "description": "ID of the card to add as a parent.",
                },
            },
            "required": ["card_id", "parent_card_id"],
        },
        operation=OperationSpec(
            method="POST",
            path_template="/cards/{card_id}/parents",
            path_fields=("card_id",),
            body_fields=("parent_card_id",),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=card_parent_add_request),
        examples=(
            ExampleSpec(
                command="kaiten --json card-parents add --card-id 10 --parent-card-id 11",
                description="Add a parent card relation.",
            ),
        ),
    ),
    make_tool(
        canonical_name="card-parents.remove",
        mcp_alias="kaiten_remove_card_parent",
        description="Remove a parent card from a given card.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {"type": "integer", "description": "ID of the child card."},
                "parent_id": {"type": "integer", "description": "ID of the parent card to remove."},
            },
            "required": ["card_id", "parent_id"],
        },
        operation=OperationSpec(
            method="DELETE",
            path_template="/cards/{card_id}/parents/{parent_id}",
            path_fields=("card_id", "parent_id"),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json card-parents remove --card-id 10 --parent-id 11",
                description="Remove a parent card relation.",
            ),
        ),
    ),
    make_tool(
        canonical_name="planned-relations.add",
        mcp_alias="kaiten_add_planned_relation",
        description=(
            "Create a planned relation (successor link) between two cards on Timeline/Gantt. "
            "The source card becomes a predecessor and the target card becomes its successor."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {
                    "type": "integer",
                    "description": "ID of the source (predecessor) card.",
                },
                "target_card_id": {
                    "type": "integer",
                    "description": "ID of the target (successor) card.",
                },
                "type": {**RELATION_TYPE, "default": "end-start"},
            },
            "required": ["card_id", "target_card_id"],
        },
        operation=OperationSpec(
            method="POST",
            path_template="/cards/{card_id}/planned-relation",
            path_fields=("card_id",),
            body_fields=("target_card_id", "type"),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=planned_relation_add_request),
        examples=(
            ExampleSpec(
                command="kaiten --json planned-relations add --card-id 10 --target-card-id 11",
                description="Create a finish-to-start planned relation.",
            ),
        ),
    ),
    make_tool(
        canonical_name="planned-relations.update",
        mcp_alias="kaiten_update_planned_relation",
        description="Update the type or gap of a planned relation between two cards.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {
                    "type": "integer",
                    "description": "ID of the source (predecessor) card.",
                },
                "target_card_id": {
                    "type": "integer",
                    "description": "ID of the target (successor) card.",
                },
                "type": RELATION_TYPE,
                "gap": {
                    "type": ["integer", "null"],
                    "minimum": -1000,
                    "maximum": 1000,
                    "description": "Distance between cards (-1000..1000). Positive = lag, negative = lead. null to clear.",
                },
                "gap_type": {
                    "type": ["string", "null"],
                    "enum": ["hours", "days"],
                    "description": "Unit of the gap: 'hours', 'days', or null to clear.",
                },
            },
            "required": ["card_id", "target_card_id"],
        },
        operation=OperationSpec(
            method="PATCH",
            path_template="/cards/{card_id}/planned-relation/{target_card_id}",
            path_fields=("card_id", "target_card_id"),
            body_fields=("type", "gap", "gap_type"),
        ),
        runtime_behavior=RuntimeBehavior(payload_validator=validate_planned_relation_update),
        examples=(
            ExampleSpec(
                command="kaiten --json planned-relations update --card-id 10 --target-card-id 11 --gap 2 --gap-type days",
                description="Set a 2-day lag for a planned relation.",
            ),
        ),
    ),
    make_tool(
        canonical_name="planned-relations.remove",
        mcp_alias="kaiten_remove_planned_relation",
        description="Remove a planned relation (successor link) between two cards.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {
                    "type": "integer",
                    "description": "ID of the source (predecessor) card.",
                },
                "target_card_id": {
                    "type": "integer",
                    "description": "ID of the target (successor) card to unlink.",
                },
            },
            "required": ["card_id", "target_card_id"],
        },
        operation=OperationSpec(
            method="DELETE",
            path_template="/cards/{card_id}/planned-relation/{target_card_id}",
            path_fields=("card_id", "target_card_id"),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json planned-relations remove --card-id 10 --target-card-id 11",
                description="Remove a planned relation.",
            ),
        ),
    ),
)
