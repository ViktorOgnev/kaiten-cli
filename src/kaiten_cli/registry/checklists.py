"""Checklist and checklist item tool specs."""

from __future__ import annotations

from kaiten_cli.models import ExampleSpec, OperationSpec, ResponsePolicy, RuntimeBehavior
from kaiten_cli.registry.base import make_tool
from kaiten_cli.runtime.behaviors import (
    checklist_item_compat_request,
    checklist_relocation_request,
    execute_checklist_items_list,
    execute_checklists_list,
)


TOOLS = (
    make_tool(
        canonical_name="checklist-cards.list",
        mcp_alias="kaiten_list_checklist_cards",
        description="List cards that share a checklist.",
        input_schema={
            "type": "object",
            "properties": {
                "checklist_id": {"type": "integer", "description": "Checklist ID."},
                "only_shared_cards": {
                    "type": "boolean",
                    "description": "Return only shared cards.",
                },
            },
            "required": ["checklist_id"],
        },
        operation=OperationSpec(
            method="GET",
            path_template="/checklists/{checklist_id}",
            path_fields=("checklist_id",),
            query_fields=("only_shared_cards",),
        ),
        response_policy=ResponsePolicy(result_kind="list"),
        examples=(
            ExampleSpec(
                command="kaiten --json checklist-cards list --checklist-id 20 --only-shared-cards",
                description="List cards with a checklist.",
            ),
        ),
    ),
    make_tool(
        canonical_name="checklists.list",
        mcp_alias="kaiten_list_checklists",
        description="List all checklists on a Kaiten card.",
        input_schema={
            "type": "object",
            "properties": {"card_id": {"type": "integer", "description": "Card ID"}},
            "required": ["card_id"],
        },
        operation=OperationSpec(
            method="GET", path_template="/cards/{card_id}", path_fields=("card_id",)
        ),
        response_policy=ResponsePolicy(result_kind="list"),
        runtime_behavior=RuntimeBehavior(
            execution_mode="synthetic",
            custom_executor=execute_checklists_list,
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json checklists list --card-id 10",
                description="List checklists on a card.",
            ),
        ),
        usage_notes=(
            "GET /cards/{card_id}/checklists has returned 405 on tested instances, including "
            "a production instance reported in kaiten-mcp PR #4. This command reads the card "
            "and extracts embedded checklists.",
        ),
    ),
    make_tool(
        canonical_name="checklists.get",
        mcp_alias="kaiten_get_checklist",
        description="Get one checklist with its items from a Kaiten card.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {"type": "integer", "description": "Card ID."},
                "checklist_id": {"type": "integer", "description": "Checklist ID."},
                "compact": {
                    "type": "boolean",
                    "description": "Return compact output without heavy nested fields.",
                },
                "fields": {
                    "type": "string",
                    "description": "Comma-separated field names to return.",
                },
            },
            "required": ["card_id", "checklist_id"],
        },
        operation=OperationSpec(
            method="GET",
            path_template="/cards/{card_id}/checklists/{checklist_id}",
            path_fields=("card_id", "checklist_id"),
        ),
        response_policy=ResponsePolicy(
            compact_supported=True, fields_supported=True, result_kind="entity"
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json checklists get --card-id 10 --checklist-id 20 --fields id,name,items",
                description="Get one checklist with items.",
            ),
        ),
    ),
    make_tool(
        canonical_name="checklists.create",
        mcp_alias="kaiten_create_checklist",
        description="Create a checklist on a Kaiten card.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {"type": "integer", "description": "Card ID"},
                "name": {"type": "string", "description": "Checklist name"},
                "sort_order": {"type": "number", "description": "Sort order"},
                "items_source_checklist_id": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Checklist id to copy list items from",
                },
                "exclude_item_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "If source id is presented, these ids will be used to not include list items in created checklist",
                },
                "source_share_id": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Share checklist id",
                },
            },
            "required": ["card_id"],
        },
        operation=OperationSpec(
            method="POST",
            path_template="/cards/{card_id}/checklists",
            path_fields=("card_id",),
            body_fields=(
                "name",
                "sort_order",
                "items_source_checklist_id",
                "exclude_item_ids",
                "source_share_id",
            ),
        ),
        examples=(
            ExampleSpec(
                command='kaiten --json checklists create --card-id 10 --name "Ready for QA"',
                description="Create a checklist.",
            ),
        ),
    ),
    make_tool(
        canonical_name="checklists.update",
        mcp_alias="kaiten_update_checklist",
        description="Update a checklist on a Kaiten card.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {"type": "integer", "description": "Card ID"},
                "checklist_id": {"type": "integer", "description": "Checklist ID"},
                "name": {"type": "string", "description": "Checklist name"},
                "sort_order": {"type": "number", "description": "Sort order"},
                "target_card_id": {
                    "type": "integer",
                    "description": "Destination identifier sent in the request body; the source identifier remains in the URL.",
                },
            },
            "required": ["card_id", "checklist_id"],
        },
        operation=OperationSpec(
            method="PATCH",
            path_template="/cards/{card_id}/checklists/{checklist_id}",
            path_fields=("card_id", "checklist_id"),
            body_fields=("name", "sort_order"),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=checklist_relocation_request),
        examples=(
            ExampleSpec(
                command='kaiten --json checklists update --card-id 10 --checklist-id 20 --name "Ready for QA"',
                description="Update a checklist.",
            ),
        ),
    ),
    make_tool(
        canonical_name="checklists.delete",
        mcp_alias="kaiten_delete_checklist",
        description="Delete a checklist from a Kaiten card.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {"type": "integer", "description": "Card ID"},
                "checklist_id": {"type": "integer", "description": "Checklist ID"},
            },
            "required": ["card_id", "checklist_id"],
        },
        operation=OperationSpec(
            method="DELETE",
            path_template="/cards/{card_id}/checklists/{checklist_id}",
            path_fields=("card_id", "checklist_id"),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json checklists delete --card-id 10 --checklist-id 20",
                description="Delete a checklist.",
            ),
        ),
    ),
    make_tool(
        canonical_name="checklist-items.list",
        mcp_alias="kaiten_list_checklist_items",
        description="List all items in a checklist on a Kaiten card.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {"type": "integer", "description": "Card ID"},
                "checklist_id": {"type": "integer", "description": "Checklist ID"},
            },
            "required": ["card_id", "checklist_id"],
        },
        operation=OperationSpec(
            method="GET",
            path_template="/cards/{card_id}/checklists/{checklist_id}",
            path_fields=("card_id", "checklist_id"),
        ),
        response_policy=ResponsePolicy(result_kind="list"),
        runtime_behavior=RuntimeBehavior(
            execution_mode="synthetic",
            custom_executor=execute_checklist_items_list,
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json checklist-items list --card-id 10 --checklist-id 20",
                description="List checklist items.",
            ),
        ),
        usage_notes=(
            "GET /cards/{card_id}/checklists/{checklist_id}/items has returned 405 on tested "
            "instances. This command reads the individual checklist and extracts items; "
            "API errors, including a missing checklist, are preserved.",
        ),
    ),
    make_tool(
        canonical_name="checklist-items.create",
        mcp_alias="kaiten_create_checklist_item",
        description="Create an item in a checklist on a Kaiten card.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {
                    "type": "integer",
                    "description": "Optional card ID for the legacy nested route.",
                },
                "checklist_id": {"type": "integer", "description": "Checklist ID"},
                "text": {"type": "string", "description": "Item text"},
                "checked": {"type": "boolean", "description": "Whether the item is checked"},
                "sort_order": {"type": "number", "description": "Sort order"},
                "user_id": {"type": "integer", "description": "Assigned user ID"},
                "due_date": {
                    "type": ["string", "null"],
                    "description": "Due date (ISO 8601 format)",
                    "format": "date-time",
                    "x-documentation-alternatives": [
                        {
                            "type": "string",
                            "format": "date-time",
                            "description": "Due date of checklist item in format YYYY-MM-DD, for example 2025-12-24",
                        },
                        {
                            "type": "null",
                            "description": "Due date of checklist item in format YYYY-MM-DD, for example 2025-12-24",
                        },
                    ],
                },
                "responsible_id": {"type": "integer", "description": "Responsible user id"},
            },
            "required": ["checklist_id", "text"],
        },
        operation=OperationSpec(
            method="POST",
            path_template="/checklists/{checklist_id}/items",
            path_fields=("checklist_id",),
            body_fields=("text", "checked", "sort_order", "user_id", "due_date", "responsible_id"),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=checklist_item_compat_request),
        examples=(
            ExampleSpec(
                command='kaiten --json checklist-items create --checklist-id 20 --text "Ship it"',
                description="Create a checklist item through the official top-level route.",
            ),
            ExampleSpec(
                command='kaiten --json checklist-items create --card-id 10 --checklist-id 20 --text "Ship it"',
                description="Create through the compatible legacy nested route.",
            ),
        ),
        usage_notes=("--card-id is optional and preserves the legacy nested route.",),
    ),
    make_tool(
        canonical_name="checklist-items.update",
        mcp_alias="kaiten_update_checklist_item",
        description="Update an item in a checklist on a Kaiten card.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {
                    "type": "integer",
                    "description": "Optional card ID for the legacy nested route.",
                },
                "checklist_id": {"type": "integer", "description": "Checklist ID"},
                "item_id": {"type": "integer", "description": "Checklist item ID"},
                "text": {
                    "type": ["string", "null"],
                    "description": "Item text",
                    "x-documentation-alternatives": [
                        {"type": "string", "maxLength": 4096, "description": "Content of item"},
                        {"type": "null", "description": "Content of item"},
                    ],
                },
                "checked": {"type": "boolean", "description": "Whether the item is checked"},
                "sort_order": {"type": "number", "description": "Sort order"},
                "user_id": {"type": "integer", "description": "Assigned user ID"},
                "due_date": {
                    "type": ["string", "null"],
                    "description": "Due date (ISO 8601 format)",
                    "format": "date-time",
                    "x-documentation-alternatives": [
                        {
                            "type": "string",
                            "format": "date-time",
                            "description": "Due date of checklist item in format YYYY-MM-DD, for example 2025-12-24",
                        },
                        {
                            "type": "null",
                            "description": "Due date of checklist item in format YYYY-MM-DD, for example 2025-12-24",
                        },
                    ],
                },
                "responsible_id": {
                    "description": "Responsible user id",
                    "type": ["number", "null"],
                    "x-documentation-alternatives": [
                        {"type": "number", "description": "Responsible user id"},
                        {"type": "null", "description": "Remove responsible user"},
                    ],
                },
                "target_checklist_id": {
                    "type": "integer",
                    "description": "Destination identifier sent in the request body; the source identifier remains in the URL.",
                },
            },
            "required": ["checklist_id", "item_id"],
        },
        operation=OperationSpec(
            method="PATCH",
            path_template="/checklists/{checklist_id}/items/{item_id}",
            path_fields=("checklist_id", "item_id"),
            body_fields=("text", "checked", "sort_order", "user_id", "due_date", "responsible_id"),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=checklist_item_compat_request),
        examples=(
            ExampleSpec(
                command="kaiten --json checklist-items update --checklist-id 20 --item-id 30 --checked",
                description="Update a checklist item.",
            ),
        ),
        usage_notes=("--card-id is optional and preserves the legacy nested route.",),
    ),
    make_tool(
        canonical_name="checklist-items.delete",
        mcp_alias="kaiten_delete_checklist_item",
        description="Delete an item from a checklist on a Kaiten card.",
        input_schema={
            "type": "object",
            "properties": {
                "card_id": {
                    "type": "integer",
                    "description": "Optional card ID for the legacy nested route.",
                },
                "checklist_id": {"type": "integer", "description": "Checklist ID"},
                "item_id": {"type": "integer", "description": "Checklist item ID"},
            },
            "required": ["checklist_id", "item_id"],
        },
        operation=OperationSpec(
            method="DELETE",
            path_template="/checklists/{checklist_id}/items/{item_id}",
            path_fields=("checklist_id", "item_id"),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=checklist_item_compat_request),
        examples=(
            ExampleSpec(
                command="kaiten --json checklist-items delete --checklist-id 20 --item-id 30",
                description="Delete a checklist item.",
            ),
        ),
        usage_notes=("--card-id is optional and preserves the legacy nested route.",),
    ),
    make_tool(
        canonical_name="space-template-checklists.list",
        mcp_alias="kaiten_list_space_template_checklists",
        description="List template checklists for a space.",
        input_schema={
            "type": "object",
            "properties": {
                "space_uid": {"type": "string", "description": "Space UID."},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max results",
                },
                "offset": {"type": "integer", "minimum": 0, "description": "Pagination offset"},
            },
            "required": ["space_uid"],
        },
        operation=OperationSpec(
            method="GET",
            path_template="/spaces/{space_uid}/template-checklists",
            path_fields=("space_uid",),
            query_fields=("limit", "offset"),
        ),
        response_policy=ResponsePolicy(default_limit=100, result_kind="list"),
        examples=(
            ExampleSpec(
                command="kaiten --json space-template-checklists list --space-uid space-uuid",
                description="List space template checklists.",
            ),
        ),
    ),
    make_tool(
        canonical_name="space-template-checklists.create",
        mcp_alias="kaiten_create_space_template_checklist",
        description="Create a template checklist for a space.",
        input_schema={
            "type": "object",
            "properties": {
                "space_uid": {"type": "string", "description": "Space UID."},
                "name": {"type": "string", "description": "Template checklist name."},
                "sort_order": {"type": "number", "description": "Sort order."},
            },
            "required": ["space_uid"],
        },
        operation=OperationSpec(
            method="POST",
            path_template="/spaces/{space_uid}/template-checklists",
            path_fields=("space_uid",),
            body_fields=("name", "sort_order"),
        ),
        examples=(
            ExampleSpec(
                command='kaiten --json space-template-checklists create --space-uid space-uuid --name "Definition of Done"',
                description="Create a space template checklist.",
            ),
        ),
    ),
    make_tool(
        canonical_name="space-template-checklists.update",
        mcp_alias="kaiten_update_space_template_checklist",
        description="Update a template checklist for a space.",
        input_schema={
            "type": "object",
            "properties": {
                "space_uid": {"type": "string", "description": "Space UID."},
                "template_checklist_uid": {
                    "type": "string",
                    "description": "Template checklist UID.",
                },
                "name": {"type": "string", "description": "Template checklist name."},
                "sort_order": {"type": "number", "description": "Sort order."},
                "target_space_uid": {
                    "type": "string",
                    "description": "Destination identifier sent in the request body; the source identifier remains in the URL.",
                },
            },
            "required": ["space_uid", "template_checklist_uid"],
        },
        operation=OperationSpec(
            method="PATCH",
            path_template="/spaces/{space_uid}/template-checklists/{template_checklist_uid}",
            path_fields=("space_uid", "template_checklist_uid"),
            body_fields=("name", "sort_order"),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=checklist_relocation_request),
        examples=(
            ExampleSpec(
                command='kaiten --json space-template-checklists update --space-uid space-uuid --template-checklist-uid tmpl-uuid --name "Ready"',
                description="Update a space template checklist.",
            ),
        ),
    ),
    make_tool(
        canonical_name="space-template-checklists.delete",
        mcp_alias="kaiten_delete_space_template_checklist",
        description="Delete a template checklist from a space.",
        input_schema={
            "type": "object",
            "properties": {
                "space_uid": {"type": "string", "description": "Space UID."},
                "template_checklist_uid": {
                    "type": "string",
                    "description": "Template checklist UID.",
                },
            },
            "required": ["space_uid", "template_checklist_uid"],
        },
        operation=OperationSpec(
            method="DELETE",
            path_template="/spaces/{space_uid}/template-checklists/{template_checklist_uid}",
            path_fields=("space_uid", "template_checklist_uid"),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json space-template-checklists delete --space-uid space-uuid --template-checklist-uid tmpl-uuid",
                description="Delete a space template checklist.",
            ),
        ),
    ),
    make_tool(
        canonical_name="space-template-checklist-items.create",
        mcp_alias="kaiten_create_space_template_checklist_item",
        description="Create an item in a space template checklist.",
        input_schema={
            "type": "object",
            "properties": {
                "space_uid": {"type": "string", "description": "Space UID."},
                "template_checklist_uid": {
                    "type": "string",
                    "description": "Template checklist UID.",
                },
                "text": {"type": "string", "description": "Checklist item text."},
                "sort_order": {"type": "number", "description": "Sort order."},
            },
            "required": ["space_uid", "template_checklist_uid", "text"],
        },
        operation=OperationSpec(
            method="POST",
            path_template="/spaces/{space_uid}/template-checklists/{template_checklist_uid}/items",
            path_fields=("space_uid", "template_checklist_uid"),
            body_fields=("text", "sort_order"),
        ),
        examples=(
            ExampleSpec(
                command='kaiten --json space-template-checklist-items create --space-uid space-uuid --template-checklist-uid tmpl-uuid --text "Reviewed"',
                description="Create a space template checklist item.",
            ),
        ),
    ),
    make_tool(
        canonical_name="space-template-checklist-items.update",
        mcp_alias="kaiten_update_space_template_checklist_item",
        description="Update an item in a space template checklist.",
        input_schema={
            "type": "object",
            "properties": {
                "space_uid": {"type": "string", "description": "Space UID."},
                "template_checklist_uid": {
                    "type": "string",
                    "description": "Template checklist UID.",
                },
                "item_uid": {"type": "string", "description": "Template checklist item UID."},
                "text": {"type": "string", "description": "Checklist item text."},
                "sort_order": {"type": "number", "description": "Sort order."},
            },
            "required": ["space_uid", "template_checklist_uid", "item_uid"],
        },
        operation=OperationSpec(
            method="PATCH",
            path_template="/spaces/{space_uid}/template-checklists/{template_checklist_uid}/items/{item_uid}",
            path_fields=("space_uid", "template_checklist_uid", "item_uid"),
            body_fields=("text", "sort_order"),
        ),
        examples=(
            ExampleSpec(
                command='kaiten --json space-template-checklist-items update --space-uid space-uuid --template-checklist-uid tmpl-uuid --item-uid item-uuid --text "Reviewed"',
                description="Update a space template checklist item.",
            ),
        ),
    ),
    make_tool(
        canonical_name="space-template-checklist-items.delete",
        mcp_alias="kaiten_delete_space_template_checklist_item",
        description="Delete an item from a space template checklist.",
        input_schema={
            "type": "object",
            "properties": {
                "space_uid": {"type": "string", "description": "Space UID."},
                "template_checklist_uid": {
                    "type": "string",
                    "description": "Template checklist UID.",
                },
                "item_uid": {"type": "string", "description": "Template checklist item UID."},
            },
            "required": ["space_uid", "template_checklist_uid", "item_uid"],
        },
        operation=OperationSpec(
            method="DELETE",
            path_template="/spaces/{space_uid}/template-checklists/{template_checklist_uid}/items/{item_uid}",
            path_fields=("space_uid", "template_checklist_uid", "item_uid"),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json space-template-checklist-items delete --space-uid space-uuid --template-checklist-uid tmpl-uuid --item-uid item-uuid",
                description="Delete a space template checklist item.",
            ),
        ),
    ),
)
