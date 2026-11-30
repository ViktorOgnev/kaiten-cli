"""Request planning and tool execution."""

from __future__ import annotations

import asyncio
import os
from typing import Any

from kaiten_cli.errors import ConfigError, MutationBlockedError
from kaiten_cli.i18n import tr
from kaiten_cli.models import DebugReporter, ResolvedProfile, ToolSpec
from kaiten_cli.profiles import resolve_profile
from kaiten_cli.runtime.cache import ExecutionContext
from kaiten_cli.runtime.client import DEFAULT_TIMEOUT, HEAVY_TIMEOUT, KaitenClient
from kaiten_cli.runtime.trace import ExecutionStats
from kaiten_cli.runtime.transforms import compact_response, select_fields, strip_base64

READ_ONLY_ENV = "KAITEN_CLI_READ_ONLY"
TRUTHY_ENV_VALUES = frozenset({"1", "true", "yes", "on"})


def read_only_enabled(explicit: bool | None = None) -> bool:
    environment_enabled = os.environ.get(READ_ONLY_ENV, "").strip().lower() in TRUTHY_ENV_VALUES
    return bool(explicit) or environment_enabled


def enforce_mutation_policy(tool: ToolSpec, *, read_only: bool | None = None) -> None:
    if (
        read_only_enabled(read_only)
        and tool.is_mutation
        and tool.runtime_behavior.enforce_mutation_guard
    ):
        command_name = ".".join(tool.command_segments)
        raise MutationBlockedError(
            tr(
                "Command {value_0} is blocked by read-only mode. Run without --read-only and unset KAITEN_CLI_READ_ONLY only after explicitly authorizing the mutation.",
                value_0=command_name,
            )
        )


def build_request(
    tool: ToolSpec, payload: dict[str, Any]
) -> tuple[str, dict[str, Any] | None, dict[str, Any] | None]:
    path_values = {name: str(payload[name]) for name in tool.operation.path_fields}
    path = tool.operation.path_template.format(**path_values)
    query = {
        field: payload[field]
        for field in tool.operation.query_fields
        if field in payload and payload[field] is not None
    } or None
    body = {
        field: payload[field] for field in tool.operation.body_fields if field in payload
    } or None
    if "limit" in tool.operation.query_fields and tool.response_policy.default_limit is not None:
        query = dict(query or {})
        query.setdefault("limit", tool.response_policy.default_limit)
    if tool.runtime_behavior.request_shaper is not None:
        path, query, body = tool.runtime_behavior.request_shaper(tool, payload, path, query, body)
    return path, query, body


def timeout_for_tool(tool: ToolSpec) -> float:
    return HEAVY_TIMEOUT if tool.response_policy.heavy else DEFAULT_TIMEOUT


def request_path_for_tool(tool: ToolSpec, path: str, client: KaitenClient | None) -> str:
    if tool.operation.api_base_path is None:
        return path
    if client is None:
        return path
    base = tool.operation.api_base_path.rstrip("/")
    suffix = path if path.startswith("/") else f"/{path}"
    return f"{client.root_url}{base}{suffix}"


def _emit_debug(reporter: DebugReporter | None, message: str) -> None:
    if reporter is not None:
        reporter(message)


async def execute_tool(
    tool: ToolSpec,
    payload: dict[str, Any],
    *,
    profile_name: str | None = None,
    cache_mode: str | None = None,
    cache_ttl_seconds: int | None = None,
    reporter: DebugReporter | None = None,
    read_only: bool | None = None,
) -> Any:
    result, _ = await execute_tool_with_diagnostics(
        tool,
        payload,
        profile_name=profile_name,
        cache_mode=cache_mode,
        cache_ttl_seconds=cache_ttl_seconds,
        reporter=reporter,
        read_only=read_only,
    )
    return result


async def execute_tool_with_diagnostics(
    tool: ToolSpec,
    payload: dict[str, Any],
    *,
    profile_name: str | None = None,
    cache_mode: str | None = None,
    cache_ttl_seconds: int | None = None,
    reporter: DebugReporter | None = None,
    read_only: bool | None = None,
) -> tuple[Any, ExecutionStats]:
    effective_read_only = read_only_enabled(read_only)
    _emit_debug(
        reporter,
        tr(
            "safety: read_only={value_0} mutation={value_1} guarded={value_2}",
            value_0=effective_read_only,
            value_1=tool.is_mutation,
            value_2=tool.runtime_behavior.enforce_mutation_guard,
        ),
    )
    enforce_mutation_policy(tool, read_only=effective_read_only)
    path, query, body = build_request(tool, payload)
    headers = {
        header: payload[field] for field, header in tool.operation.header_fields if field in payload
    }
    request_options = {"headers": headers} if headers else {}
    profile: ResolvedProfile | None = None
    context: ExecutionContext | None = None
    client: KaitenClient | None = None
    if tool.runtime_behavior.requires_profile:
        profile = resolve_profile(
            profile_name,
            cache_mode_override=cache_mode,
            cache_ttl_seconds_override=cache_ttl_seconds,
        )
        _emit_debug(
            reporter,
            tr(
                "profile: source={value_0} name={value_1} domain={value_2} cache_mode={value_3} cache_ttl_seconds={value_4}",
                value_0=profile.source,
                value_1=profile.name or "-",
                value_2=profile.domain,
                value_3=profile.cache_mode,
                value_4=profile.cache_ttl_seconds,
            ),
        )
        context = ExecutionContext.for_profile(profile, reporter=reporter)
        context.stats.cache_policy = tool.cache_policy
        client = KaitenClient(
            domain=profile.domain,
            token=profile.token,
            reporter=reporter,
            execution_context=context,
            cache_policy=tool.cache_policy,
            mutates_remote_state=tool.remote_side_effects,
        )
    else:
        _emit_debug(reporter, tr("profile: not required for this command"))
    request_path = request_path_for_tool(tool, path, client)
    timeout = timeout_for_tool(tool)
    _emit_debug(
        reporter,
        tr(
            "request: method={value_0} path={value_1} timeout={value_2:.1f}s execution_mode={value_3} cache_policy={value_4}",
            value_0=tool.operation.method.upper(),
            value_1=request_path,
            value_2=timeout,
            value_3=tool.execution_mode,
            value_4=tool.cache_policy,
        ),
    )
    if tool.runtime_behavior.request_shaper is not None:
        _emit_debug(
            reporter,
            tr("request-shaper: {value_0}", value_0=tool.runtime_behavior.request_shaper.__name__),
        )
    result: Any
    try:
        method = tool.operation.method.upper()
        if tool.runtime_behavior.custom_executor is not None:
            _emit_debug(
                reporter,
                tr(
                    "custom-executor: {value_0}",
                    value_0=tool.runtime_behavior.custom_executor.__name__,
                ),
            )
            result = await tool.runtime_behavior.custom_executor(
                client, tool, payload, request_path, query, body, timeout, reporter
            )
        elif client is None:
            raise ConfigError(tr("This command requires a custom executor."))
        elif method == "GET":
            result = await client.get(request_path, params=query, timeout=timeout)
        elif method == "POST":
            result = await client.post(
                request_path, params=query, json=body, timeout=timeout, **request_options
            )
        elif method == "PUT":
            result = await client.put(request_path, params=query, json=body, timeout=timeout)
        elif method == "PATCH":
            result = await client.patch(
                request_path, params=query, json=body, timeout=timeout, **request_options
            )
        elif method == "DELETE":
            result = await client.delete(request_path, params=query, json=body, timeout=timeout)
        else:  # pragma: no cover - impossible with current registry
            raise ConfigError(tr("Unsupported method: {value_0}", value_0=method))
    except Exception as exc:
        if context is not None:
            setattr(exc, "_kaiten_trace_stats", context.stats)
        raise
    finally:
        if client is not None:
            await client.close()

    if tool.runtime_behavior.apply_common_transforms:
        compact_enabled = bool(payload.get("compact", False))
        if tool.runtime_behavior.compact_default is not None and "compact" not in payload:
            compact_enabled = tool.runtime_behavior.compact_default
        if tool.response_policy.compact_supported:
            result = compact_response(result, compact_enabled)
        if tool.response_policy.fields_supported:
            result = select_fields(result, payload.get("fields"))
        result, _ = strip_base64(result)
    return (
        result,
        context.stats if context is not None else ExecutionStats(cache_policy=tool.cache_policy),
    )


def execute_tool_sync(
    tool: ToolSpec,
    payload: dict[str, Any],
    *,
    profile_name: str | None = None,
    cache_mode: str | None = None,
    cache_ttl_seconds: int | None = None,
    reporter: DebugReporter | None = None,
    read_only: bool | None = None,
) -> Any:
    result, _ = execute_tool_sync_with_diagnostics(
        tool,
        payload,
        profile_name=profile_name,
        cache_mode=cache_mode,
        cache_ttl_seconds=cache_ttl_seconds,
        reporter=reporter,
        read_only=read_only,
    )
    return result


def execute_tool_sync_with_diagnostics(
    tool: ToolSpec,
    payload: dict[str, Any],
    *,
    profile_name: str | None = None,
    cache_mode: str | None = None,
    cache_ttl_seconds: int | None = None,
    reporter: DebugReporter | None = None,
    read_only: bool | None = None,
) -> tuple[Any, ExecutionStats]:
    return asyncio.run(
        execute_tool_with_diagnostics(
            tool,
            payload,
            profile_name=profile_name,
            cache_mode=cache_mode,
            cache_ttl_seconds=cache_ttl_seconds,
            reporter=reporter,
            read_only=read_only,
        )
    )
