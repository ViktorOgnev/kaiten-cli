"""Roles, groups, and space-user tool specs."""

from __future__ import annotations

from dataclasses import replace

from kaiten_cli.models import (
    CACHE_POLICY_REQUEST_SCOPE,
    ExampleSpec,
    OperationSpec,
    ResponsePolicy,
    RuntimeBehavior,
)
from kaiten_cli.registry.access_management import EXTENSION, GUIDE, INHERITANCE, ROLE_KIND
from kaiten_cli.registry.base import make_tool, shaping_properties
from kaiten_cli.runtime.support.access_management import (
    company_permissions_request,
    execute_access_list_all,
    validate_access_list_all,
)
from kaiten_cli.runtime.public_validation import validate_public_request
from kaiten_cli.runtime.behaviors import company_members_section_request, payload_body_request
from kaiten_cli.runtime.support.company_users import (
    COMPANY_USERS_DEFAULT_MAX_PAGES,
    COMPANY_USERS_MAX_PAGE_SIZE,
    execute_company_users_list_all,
    validate_company_users_list_all,
)


COMPANY_USERS_DEFAULT_LIMIT = 100
NAMED_PERMISSIONS = {
    "type": "object",
    "additionalProperties": {"type": "boolean"},
    "description": "Partial company permission map, including mcpConnections. Send separately from the numeric permissions mask.",
}


EXTERNAL_STATUS = {
    "type": "string",
    "description": "Filter company members by external membership status.",
}


TOOLS = (
    make_tool(
        canonical_name="space-users.list",
        mcp_alias="kaiten_list_space_users",
        description="List one page of users in a Kaiten space.",
        input_schema={
            "type": "object",
            "properties": {
                "space_id": {"type": "integer", "description": "Space ID"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "description": "Max results (default 50, max 500).",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Legacy offset. Use last_user_id for the next page.",
                },
                "last_user_id": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Highest user ID from the previous page.",
                },
                "compact": {
                    "type": "boolean",
                    "description": "Return compact response without heavy fields.",
                },
                "include_inherited_access": {
                    "type": "boolean",
                    "description": "The result includes users with inherited access",
                },
                "inactive": {
                    "type": "boolean",
                    "description": "The result includes only inactive in company members",
                },
            },
            "required": ["space_id"],
        },
        operation=OperationSpec(
            method="GET",
            path_template="/spaces/{space_id}/users",
            path_fields=("space_id",),
            query_fields=("limit", "last_user_id", "include_inherited_access", "inactive"),
        ),
        response_policy=ResponsePolicy(
            compact_supported=True, default_limit=50, result_kind="list"
        ),
        runtime_behavior=RuntimeBehavior(payload_validator=validate_public_request),
        examples=(
            ExampleSpec(
                command="kaiten --json space-users list --space-id 1 --compact",
                description="List space users.",
            ),
        ),
        usage_notes=(
            "This direct command returns one page. Pass the highest user ID on that page as last_user_id.",
        ),
    ),
    make_tool(
        canonical_name="space-users.get",
        mcp_alias="kaiten_get_space_user",
        description="Get a user in a Kaiten space.",
        input_schema={
            "type": "object",
            "properties": {
                "space_id": {"type": "integer", "description": "Space ID"},
                "user_id": {"type": "integer", "description": "User ID"},
                "compact": {
                    "type": "boolean",
                    "description": "Return compact response without heavy fields.",
                },
            },
            "required": ["space_id", "user_id"],
        },
        operation=OperationSpec(
            method="GET",
            path_template="/spaces/{space_id}/users/{user_id}",
            path_fields=("space_id", "user_id"),
        ),
        response_policy=ResponsePolicy(compact_supported=True, result_kind="entity"),
        examples=(
            ExampleSpec(
                command="kaiten --json space-users get --space-id 1 --user-id 7 --compact",
                description="Get a space user.",
            ),
        ),
    ),
    make_tool(
        canonical_name="space-users.add",
        mcp_alias="kaiten_add_space_user",
        description="Add a user to a Kaiten space.",
        input_schema={
            "type": "object",
            "properties": {
                "space_id": {"type": "integer", "description": "Space ID"},
                "user_id": {"type": "integer", "description": "User ID to add"},
                "role_id": {"type": "string", "description": "Role ID (UUID) to assign"},
                "email": {"type": "string", "description": "User email address"},
                "guest": {
                    "type": "boolean",
                    "description": "Set true to invite the user as a guest",
                },
                "operator_comment": {"type": "string", "description": "Operator's comment"},
                "send_email": {"type": "boolean", "description": "Whether to send email or not"},
            },
            "required": ["space_id"],
        },
        operation=OperationSpec(
            method="POST",
            path_template="/spaces/{space_id}/users",
            path_fields=("space_id",),
            body_fields=("user_id", "role_id", "email", "guest", "operator_comment", "send_email"),
        ),
        runtime_behavior=RuntimeBehavior(payload_validator=validate_public_request),
        examples=(
            ExampleSpec(
                command="kaiten --json space-users add --space-id 1 --user-id 7",
                description="Add a user to a space.",
            ),
        ),
    ),
    make_tool(
        canonical_name="space-users.update",
        mcp_alias="kaiten_update_space_user",
        description="Update a user's role in a Kaiten space.",
        input_schema={
            "type": "object",
            "properties": {
                "space_id": {"type": "integer", "description": "Space ID"},
                "user_id": {"type": "integer", "description": "User ID to update"},
                "role_id": {"type": "string", "description": "New role ID (UUID)"},
                "notifications_enabled": {
                    "type": "boolean",
                    "description": "Enabled or disable notifications for space events",
                },
                "space_group_id": {
                    "description": "Space group id",
                    "type": ["number", "null"],
                    "x-documentation-alternatives": [{"type": "number"}, {"type": "null"}],
                },
                "settings": {"type": "object", "description": "Space user settings"},
            },
            "required": ["space_id", "user_id"],
        },
        operation=OperationSpec(
            method="PATCH",
            path_template="/spaces/{space_id}/users/{user_id}",
            path_fields=("space_id", "user_id"),
            body_fields=("role_id", "notifications_enabled", "space_group_id", "settings"),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json space-users update --space-id 1 --user-id 7 --role-id 9",
                description="Update a space user role.",
            ),
        ),
    ),
    make_tool(
        canonical_name="space-users.remove",
        mcp_alias="kaiten_remove_space_user",
        description="Remove a user from a Kaiten space.",
        input_schema={
            "type": "object",
            "properties": {
                "space_id": {"type": "integer", "description": "Space ID"},
                "user_id": {"type": "integer", "description": "User ID to remove"},
            },
            "required": ["space_id", "user_id"],
        },
        operation=OperationSpec(
            method="DELETE",
            path_template="/spaces/{space_id}/users/{user_id}",
            path_fields=("space_id", "user_id"),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json space-users remove --space-id 1 --user-id 7",
                description="Remove a user from a space.",
            ),
        ),
    ),
    make_tool(
        canonical_name="company-users.list",
        mcp_alias="kaiten_list_company_users",
        description=(
            "List company users from the administrative Members section. "
            "Defaults to for_members_section=true with paginated limit/offset."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "external_status": EXTERNAL_STATUS,
                "external_members_status": {
                    "type": "boolean",
                    "description": "Return the external member count and default group status.",
                },
                "for_members_section": {
                    "type": "boolean",
                    "description": "Use the administrative Members section response shape (default true).",
                },
                "query": {"type": "string", "description": "Search by email or full name."},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum number of users to return (default 100).",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of users to skip (default 0).",
                },
                "only_records_count": {
                    "type": "boolean",
                    "description": "Return only the filtered user count.",
                },
                "access_type_permissions": {
                    "type": "string",
                    "enum": ["member", "guest", "denied"],
                    "description": "Filter by Kaiten access type.",
                },
                "sd_access_type": {
                    "type": "string",
                    "enum": ["any", "has_access", "has_no_access"],
                    "description": "Filter by Service Desk access.",
                },
                "take_licence": {
                    "type": "string",
                    "enum": ["any", "yes", "no"],
                    "description": "Filter by users who take a paid license.",
                },
                "temporarily_inactive_status": {
                    "type": "string",
                    "enum": ["all_users", "only_temporarily_inactive_users", "only_active_users"],
                    "description": "Filter by temporary deactivation status.",
                },
                "group_ids": {"type": "array", "description": "JSON array of company group IDs."},
                "permissions": {
                    "type": "array",
                    "description": "JSON array of company permission criteria.",
                },
                "compact": {
                    "type": "boolean",
                    "description": "Return compact response without heavy fields.",
                },
                "fields": {
                    "type": "string",
                    "description": "Comma-separated field names to return per user.",
                },
                "invitesOnly": {"type": "boolean", "description": "Filter to return only invites"},
                "withTransferAccessStatus": {
                    "type": "boolean",
                    "description": "Data about the user rights transfer process is added",
                },
                "owner_only": {
                    "type": "boolean",
                    "description": "When this flag is enabled the company owner is returned",
                },
                "only_paid": {
                    "type": "boolean",
                    "description": "Only users with paid access are returned",
                },
                "only_virtual": {
                    "type": "boolean",
                    "description": "Only virtual users are returned and result of the request is displayed page by page (See limit and offset params).",
                },
            },
        },
        operation=OperationSpec(
            method="GET",
            path_template="/company/users",
            query_fields=(
                "external_status",
                "external_members_status",
                "for_members_section",
                "query",
                "limit",
                "offset",
                "only_records_count",
                "access_type_permissions",
                "sd_access_type",
                "take_licence",
                "temporarily_inactive_status",
                "group_ids",
                "permissions",
                "invitesOnly",
                "withTransferAccessStatus",
                "owner_only",
                "only_paid",
                "only_virtual",
            ),
        ),
        response_policy=ResponsePolicy(
            compact_supported=True,
            fields_supported=True,
            default_limit=COMPANY_USERS_DEFAULT_LIMIT,
            result_kind="list",
        ),
        runtime_behavior=RuntimeBehavior(
            request_shaper=company_members_section_request,
            payload_validator=validate_public_request,
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json company-users list --limit 100 --offset 0 --compact",
                description="List administrative company members.",
            ),
            ExampleSpec(
                command=(
                    "kaiten --json company-users list --only-records-count "
                    "--temporarily-inactive-status all_users"
                ),
                description="Count company members including temporarily inactive users.",
            ),
        ),
        usage_notes=(
            "Use this command for paginated administrative member exports. "
            "`users.list` is a generic users endpoint and may not be reliable for full member paging.",
        ),
    ),
    make_tool(
        canonical_name="company-users.list-all",
        mcp_alias="kaiten_list_all_company_users",
        description=(
            "List all administrative company users with bounded pagination and no silent truncation."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "external_status": EXTERNAL_STATUS,
                "for_members_section": {
                    "type": "boolean",
                    "description": "Use the administrative Members response shape (default true).",
                },
                "query": {"type": "string", "description": "Search by email or full name."},
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Users per request (1..100, default 100).",
                },
                "max_pages": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": (
                        "Safety cap for requests; a full final page causes an error instead of truncation "
                        f"(default {COMPANY_USERS_DEFAULT_MAX_PAGES})."
                    ),
                },
                "access_type_permissions": {
                    "type": "string",
                    "enum": ["member", "guest", "denied"],
                    "description": "Filter by Kaiten access type.",
                },
                "sd_access_type": {
                    "type": "string",
                    "enum": ["any", "has_access", "has_no_access"],
                    "description": "Filter by Service Desk access.",
                },
                "take_licence": {
                    "type": "string",
                    "enum": ["any", "yes", "no"],
                    "description": "Filter by paid-license usage.",
                },
                "temporarily_inactive_status": {
                    "type": "string",
                    "enum": [
                        "all_users",
                        "only_temporarily_inactive_users",
                        "only_active_users",
                    ],
                    "description": "Filter by temporary deactivation status.",
                },
                "group_ids": {"type": "array", "description": "JSON array of group IDs."},
                "permissions": {
                    "type": "array",
                    "description": "JSON array of company permission criteria.",
                },
                "compact": {
                    "type": "boolean",
                    "description": "Return compact output without heavy fields.",
                },
                "fields": {
                    "type": "string",
                    "description": "Comma-separated field names to return per user.",
                },
            },
        },
        operation=OperationSpec(
            method="GET",
            path_template="/company/users",
            query_fields=(
                "external_status",
                "for_members_section",
                "query",
                "access_type_permissions",
                "sd_access_type",
                "take_licence",
                "temporarily_inactive_status",
                "group_ids",
                "permissions",
            ),
        ),
        response_policy=ResponsePolicy(
            compact_supported=True,
            fields_supported=True,
            heavy=True,
            result_kind="list",
        ),
        runtime_behavior=RuntimeBehavior(
            execution_mode="aggregated",
            custom_executor=execute_company_users_list_all,
            payload_validator=validate_company_users_list_all,
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json company-users list-all --page-size 100 --max-pages 100 --fields id,uid,email,full_name --compact",
                description="Read every company user within an explicit safety cap.",
            ),
        ),
        usage_notes=(
            f"Uses at most {COMPANY_USERS_MAX_PAGE_SIZE} users per request for forward compatibility.",
            "Legacy endpoints that ignore pagination are accepted when the first page is oversized or the second page is identical; duplicate users are not appended.",
            "If max_pages is reached on a full page, the command fails instead of returning a partial list.",
        ),
    ),
    make_tool(
        canonical_name="company-users.update",
        mcp_alias="kaiten_update_company_user",
        description="Update a company user.",
        input_schema={
            "type": "object",
            "properties": {
                "user_id": {"type": "integer", "description": "User ID"},
                "full_name": {"type": "string", "description": "Full name"},
                "email": {"type": "string", "description": "Email"},
                "permissions": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Direct company permissions bit mask; excludes named-only permissions.",
                },
                "named_permissions": NAMED_PERMISSIONS,
                "payload": {
                    "type": "object",
                    "description": "Extra JSON body fields from the Kaiten API docs.",
                },
                "apps_permissions": {
                    "type": "integer",
                    "description": "User access.\n 0 - no access,\n 1 - full access to Kaiten, access to service desk denied.\n 2 - guest access to Kaiten, access to service desk denied.\n 4 - access only to service desk.\n 5 - full access to Kaiten and service desk.\n 6 - guest access to Kaiten, access to service desk",
                },
                "temporarily_inactive": {
                    "type": "boolean",
                    "description": "Temporarily inactive: user is still in company, but can't sign in and doesn't need a license",
                },
            },
            "required": ["user_id"],
        },
        operation=OperationSpec(
            method="PATCH",
            path_template="/company/users/{user_id}",
            path_fields=("user_id",),
            body_fields=(
                "full_name",
                "email",
                "payload",
                "apps_permissions",
                "temporarily_inactive",
                "permissions",
                "named_permissions",
            ),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=company_permissions_request),
        examples=(
            ExampleSpec(
                command='kaiten --json company-users update --user-id 7 --full-name "Alice Smith"',
                description="Update a company user.",
            ),
        ),
    ),
    make_tool(
        canonical_name="company-users.remove-virtual",
        mcp_alias="kaiten_remove_virtual_company_user",
        description="Remove a virtual company user.",
        input_schema={
            "type": "object",
            "properties": {"user_id": {"type": "integer", "description": "Virtual user ID"}},
            "required": ["user_id"],
        },
        operation=OperationSpec(
            method="DELETE", path_template="/company/users/{user_id}", path_fields=("user_id",)
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json company-users remove-virtual --user-id 7",
                description="Remove a virtual company user.",
            ),
        ),
    ),
    make_tool(
        canonical_name="user-roles.list",
        mcp_alias="kaiten_list_user_roles",
        description="List user roles.",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "limit": {"type": "integer", "description": "Max results"},
                "offset": {"type": "integer", "description": "Pagination offset"},
            },
        },
        operation=OperationSpec(
            method="GET", path_template="/user-roles", query_fields=("query", "limit", "offset")
        ),
        response_policy=ResponsePolicy(default_limit=50, result_kind="list"),
        examples=(
            ExampleSpec(command="kaiten --json user-roles list", description="List user roles."),
        ),
    ),
    make_tool(
        canonical_name="user-roles.get",
        mcp_alias="kaiten_get_user_role",
        description="Get a user role.",
        input_schema={
            "type": "object",
            "properties": {"role_id": {"type": "integer", "description": "User role ID"}},
            "required": ["role_id"],
        },
        operation=OperationSpec(
            method="GET", path_template="/user-roles/{role_id}", path_fields=("role_id",)
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json user-roles get --role-id 1", description="Get a user role."
            ),
        ),
    ),
    make_tool(
        canonical_name="user-roles.create",
        mcp_alias="kaiten_create_user_role",
        description="Create a user role.",
        input_schema={
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Role name"},
                "permissions": {"type": "object", "description": "Role permissions JSON."},
                "payload": {
                    "type": "object",
                    "description": "Extra JSON body fields from the Kaiten API docs.",
                },
            },
            "required": ["name"],
        },
        operation=OperationSpec(
            method="POST",
            path_template="/user-roles",
            body_fields=("name", "permissions", "payload"),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=payload_body_request),
        examples=(
            ExampleSpec(
                command='kaiten --json user-roles create --name "Manager"',
                description="Create a user role.",
            ),
        ),
    ),
    make_tool(
        canonical_name="user-roles.update",
        mcp_alias="kaiten_update_user_role",
        description="Update a user role.",
        input_schema={
            "type": "object",
            "properties": {
                "role_id": {"type": "integer", "description": "User role ID"},
                "name": {"type": "string", "description": "Role name"},
                "permissions": {"type": "object", "description": "Role permissions JSON."},
                "payload": {
                    "type": "object",
                    "description": "Extra JSON body fields from the Kaiten API docs.",
                },
            },
            "required": ["role_id"],
        },
        operation=OperationSpec(
            method="PATCH",
            path_template="/user-roles/{role_id}",
            path_fields=("role_id",),
            body_fields=("name", "permissions", "payload"),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=payload_body_request),
        examples=(
            ExampleSpec(
                command='kaiten --json user-roles update --role-id 1 --name "Manager"',
                description="Update a user role.",
            ),
        ),
    ),
    make_tool(
        canonical_name="user-roles.delete",
        mcp_alias="kaiten_delete_user_role",
        description="Delete a user role.",
        input_schema={
            "type": "object",
            "properties": {
                "role_id": {"type": "integer", "description": "User role ID"},
                "replace_role_id": {"type": "integer", "description": "Role id to replace deleted"},
            },
            "required": ["role_id"],
        },
        operation=OperationSpec(
            method="DELETE",
            path_template="/user-roles/{role_id}",
            path_fields=("role_id",),
            body_fields=("replace_role_id",),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json user-roles delete --role-id 1",
                description="Delete a user role.",
            ),
        ),
    ),
    make_tool(
        canonical_name="company-groups.list",
        mcp_alias="kaiten_list_company_groups",
        description="List company groups in Kaiten.",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max results to return",
                },
                "offset": {"type": "integer", "minimum": 0, "description": "Offset for pagination"},
                "with_tree_entities": {
                    "type": "boolean",
                    "description": "Legacy option. Use group-entities list-all for current servers.",
                },
                "with_users_count": {
                    "type": "boolean",
                    "description": "Add users count for each group",
                },
                "with_sync_group_attribute": {
                    "type": "boolean",
                    "description": "Add sync attribute for each group",
                },
                "condition": {"description": "1 - active, 2 - inactive", "type": "string"},
            },
        },
        operation=OperationSpec(
            method="GET",
            path_template="/company/groups",
            query_fields=(
                "query",
                "limit",
                "offset",
                "with_tree_entities",
                "with_users_count",
                "with_sync_group_attribute",
                "condition",
            ),
        ),
        response_policy=ResponsePolicy(default_limit=50, result_kind="list"),
        examples=(
            ExampleSpec(
                command='kaiten --json company-groups list --query "Engineering"',
                description="List company groups.",
            ),
        ),
    ),
    make_tool(
        canonical_name="company-groups.create",
        mcp_alias="kaiten_create_company_group",
        description="Create a new company group in Kaiten.",
        input_schema={
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Group name"},
                "permissions": {"type": "integer", "description": "Group permissions"},
                "named_permissions": NAMED_PERMISSIONS,
                "add_to_cards_and_spaces_enabled": {
                    "type": "boolean",
                    "description": "Should add cards and spaces",
                },
            },
            "required": ["name"],
        },
        operation=OperationSpec(
            method="POST",
            path_template="/company/groups",
            body_fields=(
                "name",
                "permissions",
                "named_permissions",
                "add_to_cards_and_spaces_enabled",
            ),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=company_permissions_request),
        examples=(
            ExampleSpec(
                command='kaiten --json company-groups create --name "Engineering"',
                description="Create a company group.",
            ),
        ),
    ),
    make_tool(
        canonical_name="company-groups.get",
        mcp_alias="kaiten_get_company_group",
        description="Get a company group by UID.",
        input_schema={
            "type": "object",
            "properties": {"group_uid": {"type": "string", "description": "Group UID"}},
            "required": ["group_uid"],
        },
        operation=OperationSpec(
            method="GET", path_template="/company/groups/{group_uid}", path_fields=("group_uid",)
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json company-groups get --group-uid grp-1",
                description="Get a company group.",
            ),
        ),
    ),
    make_tool(
        canonical_name="company-groups.update",
        mcp_alias="kaiten_update_company_group",
        description="Update a company group in Kaiten.",
        input_schema={
            "type": "object",
            "properties": {
                "group_uid": {"type": "string", "description": "Group UID"},
                "name": {"type": "string", "description": "New group name"},
                "permissions": {"type": "integer", "description": "Group permissions(bit mask)"},
                "named_permissions": NAMED_PERMISSIONS,
                "add_to_cards_and_spaces_enabled": {
                    "type": "boolean",
                    "description": "Ability to add all users of the group to cards, placed in group spaces. Ability to filter logs by group in «Timesheets»",
                },
            },
            "required": ["group_uid"],
        },
        operation=OperationSpec(
            method="PATCH",
            path_template="/company/groups/{group_uid}",
            path_fields=("group_uid",),
            body_fields=(
                "name",
                "permissions",
                "named_permissions",
                "add_to_cards_and_spaces_enabled",
            ),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=company_permissions_request),
        examples=(
            ExampleSpec(
                command='kaiten --json company-groups update --group-uid grp-1 --name "Docs"',
                description="Update a company group.",
            ),
        ),
    ),
    make_tool(
        canonical_name="company-groups.delete",
        mcp_alias="kaiten_delete_company_group",
        description="Delete a company group in Kaiten.",
        input_schema={
            "type": "object",
            "properties": {"group_uid": {"type": "string", "description": "Group UID"}},
            "required": ["group_uid"],
        },
        operation=OperationSpec(
            method="DELETE", path_template="/company/groups/{group_uid}", path_fields=("group_uid",)
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json company-groups delete --group-uid grp-1",
                description="Delete a company group.",
            ),
        ),
    ),
    make_tool(
        canonical_name="group-users.list",
        mcp_alias="kaiten_list_group_users",
        description="List one page of users in a company group.",
        input_schema={
            "type": "object",
            "properties": {
                "group_uid": {"type": "string", "description": "Group UID"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max results (default 50, max 100)",
                },
                "offset": {"type": "integer", "minimum": 0, "description": "Pagination offset"},
                "compact": {
                    "type": "boolean",
                    "description": "Return compact response without heavy fields.",
                },
            },
            "required": ["group_uid"],
        },
        operation=OperationSpec(
            method="GET",
            path_template="/groups/{group_uid}/users",
            path_fields=("group_uid",),
            query_fields=("limit", "offset"),
        ),
        response_policy=ResponsePolicy(
            compact_supported=True, default_limit=50, result_kind="list"
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json group-users list --group-uid grp-1 --compact",
                description="List group users.",
            ),
        ),
        usage_notes=(
            "This direct command returns one page; increase offset to read subsequent pages.",
        ),
    ),
    make_tool(
        canonical_name="group-users.add",
        mcp_alias="kaiten_add_group_user",
        description="Add a user to a company group.",
        input_schema={
            "type": "object",
            "properties": {
                "group_uid": {"type": "string", "description": "Group UID"},
                "user_id": {"type": "integer", "description": "User ID to add"},
                "request_id": {
                    "type": "string",
                    "description": "Request id if addition to the group is answer for access request",
                },
                "operator_comment": {
                    "minLength": 1,
                    "maxLength": 1024,
                    "description": "Operator's comment if addition to the group is answer for access request",
                    "type": ["string", "null"],
                    "x-documentation-alternatives": [
                        {
                            "type": "string",
                            "minLength": 1,
                            "maxLength": 1024,
                            "description": "Operator's comment if addition to the group is answer for access request",
                        },
                        {"type": "null"},
                    ],
                },
            },
            "required": ["group_uid", "user_id"],
        },
        operation=OperationSpec(
            method="POST",
            path_template="/groups/{group_uid}/users",
            path_fields=("group_uid",),
            body_fields=("user_id", "request_id", "operator_comment"),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json group-users add --group-uid grp-1 --user-id 7",
                description="Add a user to a group.",
            ),
        ),
    ),
    make_tool(
        canonical_name="group-users.remove",
        mcp_alias="kaiten_remove_group_user",
        description="Remove a user from a company group.",
        input_schema={
            "type": "object",
            "properties": {
                "group_uid": {"type": "string", "description": "Group UID"},
                "user_id": {"type": "integer", "description": "User ID to remove"},
            },
            "required": ["group_uid", "user_id"],
        },
        operation=OperationSpec(
            method="DELETE",
            path_template="/groups/{group_uid}/users/{user_id}",
            path_fields=("group_uid", "user_id"),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json group-users remove --group-uid grp-1 --user-id 7",
                description="Remove a user from a group.",
            ),
        ),
    ),
    make_tool(
        canonical_name="group-admins.list",
        mcp_alias="kaiten_list_group_admins",
        description="List admins of a company group.",
        input_schema={
            "type": "object",
            "properties": {
                "group_uid": {"type": "string", "description": "Group UID"},
                "compact": {
                    "type": "boolean",
                    "description": "Return compact response without heavy fields.",
                },
            },
            "required": ["group_uid"],
        },
        operation=OperationSpec(
            method="GET", path_template="/groups/{group_uid}/admins", path_fields=("group_uid",)
        ),
        response_policy=ResponsePolicy(compact_supported=True, result_kind="list"),
        examples=(
            ExampleSpec(
                command="kaiten --json group-admins list --group-uid grp-1 --compact",
                description="List group admins.",
            ),
        ),
    ),
    make_tool(
        canonical_name="group-admins.add",
        mcp_alias="kaiten_add_group_admin",
        description="Add an admin to a company group.",
        input_schema={
            "type": "object",
            "properties": {
                "group_uid": {"type": "string", "description": "Group UID"},
                "user_id": {"type": "integer", "description": "User ID to add as admin"},
            },
            "required": ["group_uid", "user_id"],
        },
        operation=OperationSpec(
            method="POST",
            path_template="/groups/{group_uid}/admins",
            path_fields=("group_uid",),
            body_fields=("user_id",),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json group-admins add --group-uid grp-1 --user-id 7",
                description="Add a group admin.",
            ),
        ),
    ),
    make_tool(
        canonical_name="group-admins.remove",
        mcp_alias="kaiten_remove_group_admin",
        description="Remove an admin from a company group.",
        input_schema={
            "type": "object",
            "properties": {
                "group_uid": {"type": "string", "description": "Group UID"},
                "user_id": {"type": "integer", "description": "User ID to remove"},
            },
            "required": ["group_uid", "user_id"],
        },
        operation=OperationSpec(
            method="DELETE",
            path_template="/groups/{group_uid}/admins/{user_id}",
            path_fields=("group_uid", "user_id"),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json group-admins remove --group-uid grp-1 --user-id 7",
                description="Remove a group admin.",
            ),
        ),
    ),
    make_tool(
        canonical_name="group-entities.list",
        mcp_alias="kaiten_list_group_entities",
        description="List one page of tree entities attached to a company group.",
        input_schema={
            "type": "object",
            "properties": {
                "group_uid": {"type": "string", "description": "Group UID"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max results (max 100); omitted keeps the server default.",
                },
                "offset": {"type": "integer", "minimum": 0, "description": "Pagination offset"},
                **shaping_properties(),
            },
            "required": ["group_uid"],
        },
        operation=OperationSpec(
            method="GET",
            path_template="/company/groups/{group_uid}/entities",
            path_fields=("group_uid",),
            query_fields=("limit", "offset"),
        ),
        response_policy=ResponsePolicy(
            result_kind="list", compact_supported=True, fields_supported=True
        ),
        bulk_alternative="group-entities.list-all",
        usage_notes=(
            "Reads one page. Use group-entities.list-all for a bounded complete group assignment listing.",
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json group-entities list --group-uid grp-1",
                description="List group entities.",
            ),
        ),
    ),
    make_tool(
        canonical_name="group-entities.list-all",
        mcp_alias="kaiten_list_all_group_entities",
        description="List all tree entities attached to a company group with bounded pagination.",
        input_schema={
            "type": "object",
            "properties": {
                "group_uid": {"type": "string", "description": "Group UID"},
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Page size (default 100, max 100).",
                },
                "max_pages": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum pages (default 100, max 1000).",
                },
                **shaping_properties(),
            },
            "required": ["group_uid"],
        },
        operation=OperationSpec(
            method="GET",
            path_template="/company/groups/{group_uid}/entities",
            path_fields=("group_uid",),
        ),
        response_policy=ResponsePolicy(
            result_kind="list", compact_supported=True, fields_supported=True, heavy=True
        ),
        runtime_behavior=RuntimeBehavior(
            execution_mode="aggregated",
            custom_executor=execute_access_list_all,
            payload_validator=validate_access_list_all,
            cache_policy=CACHE_POLICY_REQUEST_SCOPE,
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json group-entities list-all --group-uid grp-1 --page-size 100 --max-pages 100 --fields uid,title --compact",
                description="Read every entity assignment of a group within an explicit page cap.",
            ),
        ),
        usage_notes=(
            "Uses documented GET /company/groups/{group_uid}/entities; requires company members permission and the groups module.",
            "Requires a server that honors limit/offset. Repeated entities, malformed or oversized pages and a full final page at max_pages fail instead of returning a partial list. No legacy fallback is used.",
            "Concurrent assignment changes can shift offset pages; this listing is not an atomic snapshot. fields and compact only shape local output after all pages are read.",
        ),
    ),
    make_tool(
        canonical_name="group-entities.add",
        mcp_alias="kaiten_add_group_entity",
        description="Attach a tree entity to a company group.",
        input_schema={
            "type": "object",
            "properties": {
                "group_uid": {"type": "string", "description": "Group UID"},
                "entity_uid": {
                    "type": "string",
                    "description": "Tree entity UID",
                    "format": "uuid",
                },
                "role_ids": {
                    "type": "array",
                    "description": "Tree entity role IDs.",
                    "items": {"type": "string", "format": "uuid"},
                },
                "payload": {
                    "type": "object",
                    "description": "Extra JSON body fields from the Kaiten API docs.",
                },
            },
            "required": ["group_uid", "entity_uid", "role_ids"],
        },
        operation=OperationSpec(
            method="POST",
            path_template="/company/groups/{group_uid}/entities",
            path_fields=("group_uid",),
            body_fields=("entity_uid", "role_ids", "payload"),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=payload_body_request),
        examples=(
            ExampleSpec(
                command="kaiten --json group-entities add --group-uid grp-1 --entity-uid entity-1 --role-ids '[\"role-1\"]'",
                description="Attach a group entity.",
            ),
        ),
    ),
    make_tool(
        canonical_name="group-entities.update",
        mcp_alias="kaiten_update_group_entity",
        description="Update a tree entity attached to a company group.",
        input_schema={
            "type": "object",
            "properties": {
                "group_uid": {"type": "string", "description": "Group UID"},
                "entity_uid": {"type": "string", "description": "Tree entity UID"},
                "role_ids": {
                    "type": "array",
                    "description": "Tree entity role IDs.",
                    "items": {"type": "string", "format": "uuid"},
                },
                "payload": {
                    "type": "object",
                    "description": "Extra JSON body fields from the Kaiten API docs.",
                },
            },
            "required": ["group_uid", "entity_uid"],
        },
        operation=OperationSpec(
            method="PATCH",
            path_template="/company/groups/{group_uid}/entities/{entity_uid}",
            path_fields=("group_uid", "entity_uid"),
            body_fields=("role_ids", "payload"),
        ),
        runtime_behavior=RuntimeBehavior(request_shaper=payload_body_request),
        examples=(
            ExampleSpec(
                command="kaiten --json group-entities update --group-uid grp-1 --entity-uid entity-1 --role-ids '[\"role-1\"]'",
                description="Update a group entity.",
            ),
        ),
    ),
    make_tool(
        canonical_name="group-entities.remove",
        mcp_alias="kaiten_remove_group_entity",
        description="Remove a tree entity from a company group.",
        input_schema={
            "type": "object",
            "properties": {
                "group_uid": {"type": "string", "description": "Group UID"},
                "entity_uid": {"type": "string", "description": "Tree entity UID"},
            },
            "required": ["group_uid", "entity_uid"],
        },
        operation=OperationSpec(
            method="DELETE",
            path_template="/company/groups/{group_uid}/entities/{entity_uid}",
            path_fields=("group_uid", "entity_uid"),
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json group-entities remove --group-uid grp-1 --entity-uid entity-1",
                description="Remove a group entity.",
            ),
        ),
    ),
    make_tool(
        canonical_name="roles.list",
        mcp_alias="kaiten_list_roles",
        description="List available roles in Kaiten.",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "limit": {"type": "integer", "description": "Max results to return"},
                "offset": {"type": "integer", "description": "Offset for pagination"},
            },
        },
        operation=OperationSpec(
            method="GET",
            path_template="/tree-entity-roles",
            query_fields=("query", "limit", "offset"),
        ),
        response_policy=ResponsePolicy(default_limit=50, result_kind="list"),
        examples=(
            ExampleSpec(
                command='kaiten --json roles list --query "admin"', description="List roles."
            ),
        ),
    ),
    make_tool(
        canonical_name="roles.get",
        mcp_alias="kaiten_get_role",
        description="Get a role by ID.",
        input_schema={
            "type": "object",
            "properties": {"role_id": {"type": "string", "description": "Role ID (UUID)"}},
            "required": ["role_id"],
        },
        operation=OperationSpec(
            method="GET", path_template="/tree-entity-roles/{role_id}", path_fields=("role_id",)
        ),
        examples=(
            ExampleSpec(
                command="kaiten --json roles get --role-id role-1", description="Get a role."
            ),
        ),
    ),
)

# Keep access references discoverable without duplicating every existing declaration.
TOOLS = tuple(
    replace(
        tool,
        usage_notes=tool.usage_notes
        + (GUIDE,)
        + ((EXTENSION,) if tool.canonical_name == "roles.get" else ())
        + ((ROLE_KIND,) if tool.namespace in ("roles", "user-roles") else ())
        + ((INHERITANCE,) if tool.namespace in ("space-users", "group-entities") else ())
        + (
            (
                "Documented company permissions: https://developers.kaiten.ru/company-permissions. Named PATCH preserves omitted names; false removes a direct grant, not access through another group. Requires company members permission; profile probe checks authentication only.",
            )
            if tool.canonical_name
            in ("company-users.update", "company-groups.create", "company-groups.update")
            else ()
        ),
        search_terms=tool.search_terms + ("доступ права роли пользователи группы",),
    )
    for tool in TOOLS
)
