"""Live validation contract metadata for the current test tenant."""

from __future__ import annotations

from dataclasses import dataclass

from kaiten_cli.registry.access_management import TOOLS as ACCESS_MANAGEMENT_TOOLS


LIVE_STATUS_PASSED = "live_passed"
LIVE_STATUS_PASSED_WITH_RUNTIME_FIX = "live_passed_with_runtime_fix"
LIVE_STATUS_PASSED_AS_EXPECTED_ERROR = "live_passed_as_expected_error"
LIVE_STATUS_SYNTHETIC_READ = "synthetic_read"
LIVE_STATUS_POLICY_EXCLUDED = "policy_excluded"
LIVE_STATUS_NOT_VALIDATED = "live_not_validated"

VALID_LIVE_STATUSES = {
    LIVE_STATUS_PASSED,
    LIVE_STATUS_PASSED_WITH_RUNTIME_FIX,
    LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
    LIVE_STATUS_SYNTHETIC_READ,
    LIVE_STATUS_POLICY_EXCLUDED,
    LIVE_STATUS_NOT_VALIDATED,
}


@dataclass(slots=True, frozen=True)
class LiveContract:
    status: str
    note: str
    expected_statuses: tuple[int, ...] = ()


_SPECIAL_CONTRACTS: dict[str, LiveContract] = {
    "iteration-cards.remove-batch": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="The documented batch removal request is tested offline and has not been validated on a live tenant.",
    ),
    "api-keys.create": LiveContract(
        status=LIVE_STATUS_POLICY_EXCLUDED,
        note="Creating API keys is excluded from live validation because teardown would require testing key deletion.",
    ),
    "api-keys.delete": LiveContract(
        status=LIVE_STATUS_POLICY_EXCLUDED,
        note="Deleting API keys is explicitly excluded from live validation by user instruction.",
    ),
    "boards.delete": LiveContract(
        status=LIVE_STATUS_PASSED_WITH_RUNTIME_FIX,
        note="Sandbox requires the force flag for board deletion; the CLI injects the live-safe request shape.",
    ),
    "projects.cards.list": LiveContract(
        status=LIVE_STATUS_SYNTHETIC_READ,
        note="If GET /projects/{project_id}/cards returns 405, the CLI falls back to GET /projects/{project_id}?with_cards_data=true and extracts the embedded cards list.",
        expected_statuses=(405,),
    ),
    "removed-boards.list": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Sandbox returns 405 for recycle-bin board listing; the live suite validates that contract explicitly.",
        expected_statuses=(405,),
    ),
    "removed-cards.list": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Sandbox returns 405 for recycle-bin card listing; the live suite validates that contract explicitly.",
        expected_statuses=(405,),
    ),
    "checklists.list": LiveContract(
        status=LIVE_STATUS_SYNTHETIC_READ,
        note="The collection GET returned 405 on the tested tenant and was also reported on production in kaiten-mcp PR #4; the CLI extracts checklists from GET /cards/{card_id}.",
        expected_statuses=(405,),
    ),
    "checklist-items.list": LiveContract(
        status=LIVE_STATUS_SYNTHETIC_READ,
        note="The collection GET returned 405 on tested instances; the CLI extracts items from GET /cards/{card_id}/checklists/{checklist_id} and preserves API errors.",
        expected_statuses=(405,),
    ),
    "card-subscribers.list": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Sandbox returns 405 for card subscriber listing; the live suite validates the expected error path.",
        expected_statuses=(405,),
    ),
    "column-subscribers.list": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Sandbox returns 405 for column subscriber listing; the live suite validates the expected error path.",
        expected_statuses=(405,),
    ),
    "sprints.create": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Sprint creation is permission-dependent on sandbox; the live suite accepts either success or a documented 403/405 error.",
        expected_statuses=(403, 405),
    ),
    "sprints.list": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Sprint listing is permission-dependent on sandbox; the live suite accepts either success or a documented 403/405 error.",
        expected_statuses=(403, 405),
    ),
    "sprints.get": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="When sprint creation is unavailable, the live suite validates the documented 403/404/405 error contract on a sentinel sprint id.",
        expected_statuses=(403, 404, 405),
    ),
    "sprints.update": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="When sprint creation is unavailable or the created sprint id cannot be resolved, sandbox may return 403/404/405 or 500 on a sentinel sprint id; the live suite validates that documented defect contract explicitly.",
        expected_statuses=(403, 404, 405, 500),
    ),
    "sprints.delete": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Sprint deletion is often unavailable on sandbox; the live suite accepts the documented 403/404/405 contract.",
        expected_statuses=(403, 404, 405),
    ),
    "webhooks.get": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Webhook GET may return 404/405 even after successful creation; the live suite validates that contract explicitly.",
        expected_statuses=(404, 405),
    ),
    "webhooks.delete": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Webhook DELETE may return 404/405 even after successful creation; the live suite validates that contract explicitly.",
        expected_statuses=(404, 405),
    ),
    "automations.get": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Automation GET-single may return 405 even after successful creation; the live suite validates that contract explicitly.",
        expected_statuses=(405,),
    ),
    "automations.create": LiveContract(
        status=LIVE_STATUS_PASSED,
        note="Automation creation passes on sandbox when the payload matches the known live-valid add_assignee shape derived from kaiten-mcp e2e.",
    ),
    "automations.update": LiveContract(
        status=LIVE_STATUS_PASSED,
        note="Automation update passes on sandbox for automations created with the known live-valid add_assignee payload shape.",
    ),
    "automations.delete": LiveContract(
        status=LIVE_STATUS_PASSED,
        note="Automation delete passes on sandbox for automations created during live validation; cleanup is verified.",
    ),
    "automations.copy": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Automation copy remains sandbox-dependent even with a live-valid source automation; the live suite accepts success or a documented 400/403/404/405 contract.",
        expected_statuses=(400, 403, 404, 405),
    ),
    "workflows.create": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Workflow creation is permission-dependent on sandbox; the live suite accepts either success or a documented 403/405 error.",
        expected_statuses=(403, 405),
    ),
    "workflows.get": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="When workflow creation is unavailable, the live suite validates the documented 403/404/405 error contract on a sentinel workflow id.",
        expected_statuses=(403, 404, 405),
    ),
    "workflows.update": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="When workflow creation is unavailable, the live suite validates the documented 403/404/405 error contract on a sentinel workflow id.",
        expected_statuses=(403, 404, 405),
    ),
    "workflows.delete": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="When workflow creation is unavailable, the live suite validates the documented 403/404/405 error contract on a sentinel workflow id.",
        expected_statuses=(403, 404, 405),
    ),
    "service-desk.users.set-temp-password": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Temporary password generation may succeed or return a documented 403/404/405 sandbox error; the live suite accepts both outcomes.",
        expected_statuses=(403, 404, 405),
    ),
    "service-desk.users.update": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="The current live account is not a Service Desk user, so update may return 400 'Should be service desk user'; the live suite validates that documented contract.",
        expected_statuses=(400, 403, 404, 405),
    ),
    "service-desk.organization-users.update": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Updating Service Desk organization-user permissions remains sandbox-dependent; the live suite accepts success or a documented 400/403/404/405 contract.",
        expected_statuses=(400, 403, 404, 405),
    ),
    "service-desk.requests.create": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Service Desk request creation is permission-dependent; the live suite accepts either success or a documented 400/403/404/405 contract.",
        expected_statuses=(400, 403, 404, 405),
    ),
    "service-desk.requests.get": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="When request creation is unavailable, the live suite validates the documented 403/404/405 error contract on a sentinel request id.",
        expected_statuses=(403, 404, 405),
    ),
    "service-desk.requests.update": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="When request creation is unavailable, the live suite validates the documented 403/404/405 error contract on a sentinel request id.",
        expected_statuses=(403, 404, 405),
    ),
    "service-desk.requests.delete": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="When request creation is unavailable, the live suite validates the documented 403/404/405 error contract on a sentinel request id.",
        expected_statuses=(403, 404, 405),
    ),
    "service-desk.sla-rules.create": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="SLA rule creation is permission- and schema-dependent; the live suite accepts either success or a documented 400/403/404/405 contract.",
        expected_statuses=(400, 403, 404, 405),
    ),
    "service-desk.sla-rules.update": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="When SLA-rule creation is unavailable, the live suite validates the documented 400/403/404/405 error contract on a sentinel rule id.",
        expected_statuses=(400, 403, 404, 405),
    ),
    "service-desk.sla-rules.delete": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="When SLA-rule creation is unavailable, the live suite validates the documented 400/403/404/405 error contract on a sentinel rule id.",
        expected_statuses=(400, 403, 404, 405),
    ),
    "compute-jobs.cancel": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="Canceling a compute job can legitimately return 400/404/409 depending on backend state; the live suite accepts that contract.",
        expected_statuses=(400, 404, 409),
    ),
    "user-timers.list": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="User-timer listing remains sandbox-dependent; the live suite accepts either success or a documented 403/405 error path.",
        expected_statuses=(403, 405),
    ),
    "user-timers.create": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="User-timer creation remains sandbox-dependent; the live suite accepts either success or a documented 400/403/405/409 contract.",
        expected_statuses=(400, 403, 405, 409),
    ),
    "user-timers.get": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="When timer creation is unavailable, the live suite validates the documented 403/404/405 error contract on a sentinel timer id.",
        expected_statuses=(403, 404, 405),
    ),
    "user-timers.update": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="When timer creation is unavailable, the live suite validates the documented 403/404/405 error contract on a sentinel timer id.",
        expected_statuses=(403, 404, 405),
    ),
    "user-timers.delete": LiveContract(
        status=LIVE_STATUS_PASSED_AS_EXPECTED_ERROR,
        note="When timer creation is unavailable, the live suite validates the documented 403/404/405 error contract on a sentinel timer id.",
        expected_statuses=(403, 404, 405),
    ),
    "addons.list": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="Addon commands were added after the last live campaign; the live suite exercises them on read and documented-error paths, but no full live run has confirmed them yet.",
    ),
    "addons.uid": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="Addon commands were added after the last live campaign; the live suite exercises them on read and documented-error paths, but no full live run has confirmed them yet.",
    ),
    "company-addons.list": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="Addon commands were added after the last live campaign; the live suite exercises them on read and documented-error paths, but no full live run has confirmed them yet.",
    ),
    "space-addons.list": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="Addon commands were added after the last live campaign; the live suite exercises them on read and documented-error paths, but no full live run has confirmed them yet.",
    ),
    "space-addons.install": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="Addon commands were added after the last live campaign; the live suite exercises them on read and documented-error paths, but no full live run has confirmed them yet.",
    ),
    "space-addons.uninstall": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="Addon commands were added after the last live campaign; the live suite exercises them on read and documented-error paths, but no full live run has confirmed them yet.",
    ),
    "card-addon-data.get": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="Addon commands were added after the last live campaign; the live suite exercises them on read and documented-error paths, but no full live run has confirmed them yet.",
    ),
    "card-addon-data.set": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="Addon commands were added after the last live campaign; the live suite exercises them on read and documented-error paths, but no full live run has confirmed them yet.",
    ),
    "user-addon-data.get": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="Addon commands were added after the last live campaign; the live suite exercises them on read and documented-error paths, but no full live run has confirmed them yet.",
    ),
    "user-addon-data.set": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="Addon commands were added after the last live campaign; the live suite exercises them on read and documented-error paths, but no full live run has confirmed them yet.",
    ),
    "github-addon.pulls.list": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="GitHub addon commands were added after the last live campaign. The live suite covers reads and dry runs; a real attach/detach needs a tenant with the addon installed and has not been live-validated yet.",
    ),
    "github-addon.pulls.attach": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="GitHub addon commands were added after the last live campaign. The live suite covers reads and dry runs; a real attach/detach needs a tenant with the addon installed and has not been live-validated yet.",
    ),
    "github-addon.pulls.detach": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="GitHub addon commands were added after the last live campaign. The live suite covers reads and dry runs; a real attach/detach needs a tenant with the addon installed and has not been live-validated yet.",
    ),
    "github-addon.branches.list": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="GitHub addon commands were added after the last live campaign. The live suite covers reads and dry runs; a real attach/detach needs a tenant with the addon installed and has not been live-validated yet.",
    ),
    "github-addon.branches.attach": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="GitHub addon commands were added after the last live campaign. The live suite covers reads and dry runs; a real attach/detach needs a tenant with the addon installed and has not been live-validated yet.",
    ),
    "github-addon.branches.detach": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="GitHub addon commands were added after the last live campaign. The live suite covers reads and dry runs; a real attach/detach needs a tenant with the addon installed and has not been live-validated yet.",
    ),
    "github-addon.commits.list": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="GitHub addon commands were added after the last live campaign. The live suite covers reads and dry runs; a real attach/detach needs a tenant with the addon installed and has not been live-validated yet.",
    ),
    "github-addon.commits.attach": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="GitHub addon commands were added after the last live campaign. The live suite covers reads and dry runs; a real attach/detach needs a tenant with the addon installed and has not been live-validated yet.",
    ),
    "github-addon.commits.detach": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="GitHub addon commands were added after the last live campaign. The live suite covers reads and dry runs; a real attach/detach needs a tenant with the addon installed and has not been live-validated yet.",
    ),
    "github-addon.issues.list": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="GitHub addon commands were added after the last live campaign. The live suite covers reads and dry runs; a real attach/detach needs a tenant with the addon installed and has not been live-validated yet.",
    ),
    "github-addon.issues.attach": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="GitHub addon commands were added after the last live campaign. The live suite covers reads and dry runs; a real attach/detach needs a tenant with the addon installed and has not been live-validated yet.",
    ),
    "github-addon.issues.detach": LiveContract(
        status=LIVE_STATUS_NOT_VALIDATED,
        note="GitHub addon commands were added after the last live campaign. The live suite covers reads and dry runs; a real attach/detach needs a tenant with the addon installed and has not been live-validated yet.",
    ),
}


_SPECIAL_CONTRACTS.update(
    {
        f"restrictions.{action}": LiveContract(
            status=LIVE_STATUS_NOT_VALIDATED,
            note="Restrictions are an undocumented server-code extension. The opt-in live scenario has not been run; compatibility and cleanup remain unverified on a live tenant.",
        )
        for action in ("list", "get", "create", "update", "delete", "copy")
    }
)


_SPECIAL_CONTRACTS.update(
    {
        tool.canonical_name: LiveContract(
            status=LIVE_STATUS_PASSED_WITH_RUNTIME_FIX
            if tool.canonical_name == "story-maps.create"
            else LIVE_STATUS_PASSED,
            note="Validated with an ordinary API token on a user-authorized test company on 2026-11-04; temporary grants, revocations and cleanup were verified. Story-map creation supplies a missing sort_order in the CLI.",
        )
        for tool in ACCESS_MANAGEMENT_TOOLS
    }
)

_SPECIAL_CONTRACTS.update(
    {
        name: LiveContract(
            status=LIVE_STATUS_PASSED,
            note="Named company permissions were granted and revoked on a temporary group with readback and cleanup on 2026-11-04.",
        )
        for name in ("company-groups.create", "company-groups.update")
    }
)

_SPECIAL_CONTRACTS["company-users.update"] = LiveContract(
    status=LIVE_STATUS_NOT_VALIDATED,
    note="On 2026-11-04 the test company returned HTTP 500 for named company permissions on a temporary virtual user. The CLI reported an uncertain mutation without retrying; cleanup was verified. Company-user permission success remains unvalidated.",
)

_SPECIAL_CONTRACTS.update(
    {
        name: LiveContract(
            status=LIVE_STATUS_PASSED,
            note="On 2026-11-04 an ordinary API token read three temporary group assignments as pages of two and one, verified list-all parity, revoked all assignments and confirmed cleanup.",
        )
        for name in ("group-entities.list", "group-entities.list-all")
    }
)


def get_live_contract(canonical_name: str) -> LiveContract:
    return _SPECIAL_CONTRACTS.get(
        canonical_name,
        LiveContract(
            status=LIVE_STATUS_PASSED,
            note="Validated on the normal success path in the full live suite.",
        ),
    )


def iter_special_live_contracts() -> tuple[tuple[str, LiveContract], ...]:
    return tuple(sorted(_SPECIAL_CONTRACTS.items()))


def has_special_live_contract(canonical_name: str) -> bool:
    return canonical_name in _SPECIAL_CONTRACTS


LIVE_POLICY_EXCLUSIONS = {
    name: contract.note
    for name, contract in _SPECIAL_CONTRACTS.items()
    if contract.status == LIVE_STATUS_POLICY_EXCLUDED
}
