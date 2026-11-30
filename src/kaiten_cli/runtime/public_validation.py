"""Small compatibility validators for alternate documented request forms."""

from uuid import UUID

from kaiten_cli.errors import ValidationError
from kaiten_cli.i18n import tr


def validate_public_request(tool, payload):
    name = tool.canonical_name
    alternatives = {
        "space-users.add": [("email",), ("user_id",)],
        "blocker-categories.add": [("name",), ("category_uuid",)],
        "custom-properties.create": [("name", "type"), ("formula", "formula_source_card")],
        "custom-properties.collective-vote-values.create": [
            ("value",),
            ("emoji_vote",),
            ("number_vote",),
            ("payload",),
        ],
    }
    if name in alternatives:
        if not any(all(field in payload for field in fields) for fields in alternatives[name]):
            choices = tr(" or ").join(" + ".join(fields) for fields in alternatives[name])
            raise ValidationError(tr("Missing required input: {value_0}.", value_0=choices))
    if name == "custom-properties.create" and payload.get("type") == "directory":
        if not payload.get("directory_id"):
            raise ValidationError(tr("Provide directory_id when creating a directory property."))
    if (
        name == "company-users.list"
        and payload.get("external_status")
        and any(
            payload.get(flag) for flag in ("invitesOnly", "owner_only", "only_paid", "only_virtual")
        )
    ):
        raise ValidationError(
            tr("Apply external_status without invite, owner, paid or virtual user filters.")
        )
    if name == "space-users.list" and payload.get("offset", 0):
        raise ValidationError(
            tr("Use last_user_id with the highest user ID from the previous page.")
        )
    if name.startswith("private-") and payload.get("redirect") is True:
        raise ValidationError(
            tr(
                "Field redirect=true returns binary/redirect content instead of JSON metadata. Use files.download to download restricted files safely."
            )
        )


def validate_nonempty_body(tool, payload):
    """Require a body field while preserving explicit zero, false, and null values."""
    if not any(field in payload for field in tool.operation.body_fields):
        raise ValidationError(tr("Provide at least one field to update."))


def validate_iteration_cards(tool, payload):
    if "card_uids" not in payload:
        return
    card_uids = payload["card_uids"]
    try:
        parsed = [str(UUID(uid)) for uid in card_uids]
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValidationError(tr("card_uids must contain UUID strings.")) from exc
    if any(uid.lower() != normalized for uid, normalized in zip(card_uids, parsed)):
        raise ValidationError(tr("card_uids must contain UUID strings."))
    if len(set(parsed)) != len(parsed):
        raise ValidationError(tr("card_uids must contain unique UUIDs."))


def validate_planned_relation_update(tool, payload):
    validate_nonempty_body(tool, payload)
    gap_fields = ("gap", "gap_type")
    if any(field in payload and payload[field] is None for field in gap_fields) and not all(
        field in payload and payload[field] is None for field in gap_fields
    ):
        raise ValidationError(
            tr("Send both gap and gap_type as null to clear a planned relation gap.")
        )


def validate_automation_context(tool, payload):
    value = payload.get("automation_context")
    if value is not None and (
        not value or value.strip() != value or not value.isascii() or not value.isprintable()
    ):
        raise ValidationError(tr("Provide a valid signed automation context header value."))
