"""Agent CLI surface for the configured canonical marketplace.

This module exposes the configured-source marketplace and its canonical lifecycle.

Two properties are load-bearing for automation safety and are asserted by the tests:

* **Review before Finalize.**  The TUI asks a human to confirm an exact reviewed plan.  The
  non-interactive equivalent is ``--yes``: without it every action stops after Review and reports
  the plan it *would* apply.  Finalize always passes the digest of the review computed in this same
  process, so a plan can never drift between Review and Finalize.  ``--expect DIGEST`` extends that
  guarantee across two commands: it binds the decision a human actually read to the plan being
  applied, and refuses — showing the new review — when they have stopped being the same plan.
* **Authorizations are never implied.**  Untrusted-source setup, custom entrypoints, and setup
  effect consent each need their own flag.  Omitting a flag denies; it never asks and never
  assumes.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from aart_cli import command_outcome as _common
from aart_cli.application.artifact_account import sign_out_review_digest
from aart_cli.application.command_line_inputs import (
    COMMAND_LINE_INPUT_INVALID,
    CommandLineInput,
    command_line_sources,
    missing_input_flags,
    parse_command_line_input,
    resolve_command_line_inputs,
    secret_references,
)
from aart_cli.application.config_values import (
    config_value_lines,
    config_values_to_data,
    installation_config_values,
)
from aart_cli.application.consumer_views import (
    PresentationProfile,
    ReceiptArtifactView,
    consumer_plan_to_data,
    receipt_detail_to_data,
)
from aart_cli.application.credential_guidance import (
    CredentialGuidance,
    credential_guidance_lines,
    credential_guidance_to_data,
    gather_credential_guidance,
    guidance_by_input,
)
from aart_cli.application.installation_inputs import (
    OwnedInputSource,
    artifact_answer_key,
    retained_input_sources,
)
from aart_cli.application.installed_setup import declared_setup_to_data
from aart_cli.commands._artifact_account import (
    account_installations,
    installation_sign_ins,
    installing_accounts,
    setup_sign_in_report,
    shared_sign_in,
    sign_in_section,
    sign_out_report,
    sign_out_review,
)
from aart_cli.configuration.model import SourceKind
from aart_cli.configuration.policy import EffectiveConfiguration
from aart_cli.consumer.application import (
    CONSUMER_REVIEW_MISMATCH,
    ConsumerApplicationService,
)
from aart_cli.consumer.configured_setup import (
    NO_SETUP_DECLARED,
    ConfiguredSetupService,
    configured_consumer_completion,
    configured_installed_setup_completion,
)
from aart_cli.consumer.coordinates import (
    CONSUMER_INVALID,
    ArtifactSelector,
    parse_artifact_selectors,
)
from aart_cli.consumer.model import (
    ConsumerAction,
    ConsumerOutcome,
    ConsumerReview,
    ConsumerSetupQueue,
    consumer_review_value,
    render_consumer_review,
)
from aart_cli.consumer.resolution import INSTALLATION_NOT_FOUND, resolve_selectors
from aart_cli.consumer.runtime import load_local_consumer_service, load_read_only_marketplace
from aart_cli.consumer.runtime_requirements import (
    RUNTIME_ENVIRONMENT_INVALID,
    RuntimeEnvironment,
    RuntimeRequirementStatus,
    evaluate_runtime_requirements,
    parse_runtime_environment,
    parse_runtime_requirements,
    runtime_capability_to_data,
    runtime_check_to_data,
)
from aart_cli.domain.credentials import ProviderState
from aart_cli.domain.diagnostics import Diagnostic, DiagnosticCode, Severity, diagnostic_to_data
from aart_cli.domain.effects import DeleteCredential, effect_to_data
from aart_cli.domain.harness import Scope
from aart_cli.domain.identifiers import ArtifactCoordinate, InputId, SourceAlias
from aart_cli.domain.inputs import InputGuidance, RuntimeInput, SecretInput
from aart_cli.domain.installation_owner import (
    InstallationOwner,
    describe_installation,
    installation_key,
)
from aart_cli.domain.policies import EffectivePolicy
from aart_cli.domain.receipts import ArtifactReceipt, InstallationReceipt
from aart_cli.domain.reconciliation import DesiredState
from aart_cli.domain.result import Err, Ok, Result
from aart_cli.domain.selection import (
    ArtifactRequest,
    ArtifactSelection,
    Collection,
    CollectionCoordinate,
    OwnershipKind,
    VersionConstraint,
)
from aart_cli.io.artifact_account import InstalledAccount
from aart_cli.io.configured_configuration_action import installed_configuration_values
from aart_cli.io.configured_installation_action import (
    InstallationHost,
    PreparedConfiguredInstallation,
    complete_configured_installation,
    prepare_configured_installation,
)
from aart_cli.io.configured_selection import load_configured_approved_marketplace
from aart_cli.io.configured_uninstall_action import (
    complete_configured_uninstall,
    prepare_configured_uninstall,
)
from aart_cli.io.consumer_machine import (
    read_consumer_machine,
    read_installed_inspections,
)
from aart_cli.io.credential_entry import (
    CredentialEntryFallback,
    KeychainAccessInstructions,
    MacOsDialogEntry,
)
from aart_cli.io.credentials import (
    CredentialProviderPort,
    MacOsKeychainProvider,
)
from aart_cli.io.failure_journal import note_diagnostics
from aart_cli.io.terminal_briefing import BriefingHandover, terminal_present
from aart_cli.marketplace.catalog import marketplace_catalog_bytes, render_marketplace
from aart_cli.marketplace.search import Document, search, summary_line
from aart_cli.model import Request, SetupManualReference
from aart_cli.protocol.json import canonical_json_bytes
from aart_cli.protocol.native_schema import parse_artifact_manifest
from aart_cli.protocol.native_tree import SnapshotEntryKind
from aart_cli.protocol.semver import parse_semver
from aart_cli.receipt_service import (
    RECEIPT_ACTIONS,
    apply_undo,
    load_receipt,
    resolved_paths,
    show_view,
    undo_view,
    unsupported_action,
    verify_view,
)
from aart_cli.redaction import redact_text
from aart_cli.runtime_contract import EXECUTABLE_VERSION
from aart_cli.setup import (
    _command_strings,
    advisory_messages,
    project_setup_review,
    recovery_messages,
    render_setup_review,
    run_reload_reminders,
    setup_banner,
    setup_retry_command,
)
from aart_cli.setup_render import (
    render_receipt_payload,
    render_setup_payload,
    render_undo_payload,
    render_verification_payload,
)
from aart_cli.store.model import ObjectReadRequest
from aart_cli.tui_consumer import (
    render_install_plan,
    render_installed_artifact,
    render_pending_setup,
    render_transaction_success,
)

from ._configured_runtime import ConfiguredRuntime, load_runtime_configuration

_LIST_OPERATION = "marketplace.list"
_SEARCH_OPERATION = "marketplace.search"
_HEALTH_OPERATION = "marketplace.health"
_MAX_ENVIRONMENT_BYTES = 1024 * 1024

# ``setup`` is not a domain action: it reaches a terminal payload state through ``install`` and then
# runs only the setup work that state left pending.
_LIFECYCLE_ACTIONS: dict[str, ConsumerAction] = {
    "install": "install",
    "update": "update",
    "uninstall": "uninstall",
    "status": "status",
    "setup": "install",
}
_REQUIRES_COORDINATES = frozenset({"install", "uninstall", "setup"})


def _emit_error(request: Request, result: Err, operation: str = _LIST_OPERATION) -> int:
    note_diagnostics(result.diagnostics)
    if request.json:
        print(
            json.dumps(
                {
                    "schema_version": 1,
                    "ok": False,
                    "operation": operation,
                    "diagnostics": [diagnostic_to_data(item) for item in result.diagnostics],
                },
                indent=2,
            )
        )
    else:
        for diagnostic in result.diagnostics:
            print(f"{diagnostic.severity.value}: {diagnostic.message}")
            for remediation in diagnostic.remediation:
                print(f"  remediation: {remediation}")
    return _common.ERROR


def _list(request: Request) -> int:
    # Enforce the canonical content-operation no-source contract before building a marketplace.
    runtime = load_runtime_configuration(request, content_required=True)
    if isinstance(runtime, Err):
        return _emit_error(request, runtime)
    catalog = load_read_only_marketplace(
        runtime.value.loaded.effective,
        data_root=runtime.value.paths.data_root,
        observe_freshness=not request.offline,
    )
    if isinstance(catalog, Err):
        return _emit_error(request, catalog)
    if request.json:
        payload = json.loads(
            marketplace_catalog_bytes(
                catalog.value,
                executable_version=EXECUTABLE_VERSION,
            ).decode("utf-8")
        )
        payload["aart_version"] = str(EXECUTABLE_VERSION)
        payload["ok"] = True
        payload["operation"] = _LIST_OPERATION
        print(json.dumps(payload, indent=2))
    else:
        rendered = render_marketplace(catalog.value, executable_version=EXECUTABLE_VERSION)
        print(rendered, end="") if rendered else print("No marketplace artifacts are available.")
    return _common.OK


def _search_rows(catalog) -> tuple[tuple[Document, ...], tuple[dict, ...]]:
    """The catalog as searchable text, and the row each piece of text stands for.

    Every field searched is the redacted field, so what can be found is exactly what can be
    printed. Searching the unredacted text would let a query confirm, one letter at a time, a
    secret the output refuses to show.
    """

    documents: list[Document] = []
    rows: list[dict] = []
    for item in catalog.items:
        artifact = item.artifact.artifact
        summary = redact_text(artifact.summary)
        documents.append(
            Document(
                item.coordinate.artifact.name,
                str(item.coordinate),
                summary,
                (("collections", " ".join(artifact.collections)),) if artifact.collections else (),
            )
        )
        rows.append(
            {
                "coordinate": str(item.coordinate),
                "kind": "artifact",
                "summary": summary,
                "trust": item.trust.kind.value,
                "source": item.source.alias.value,
                # §197: the approved link, whole, or None where the artifact declares none.
                "documentation": artifact.documentation,
            }
        )
    for collection in catalog.collections:
        summary = redact_text(collection.summary)
        members = tuple(str(member) for member in collection.members)
        documents.append(
            Document(
                collection.coordinate.name,
                str(collection.coordinate),
                summary,
                (("members", " ".join(members)),),
            )
        )
        rows.append(
            {
                "coordinate": str(collection.coordinate),
                "kind": "collection",
                "summary": summary,
                "members": list(members),
            }
        )
    return tuple(documents), tuple(rows)


def _search(request: Request) -> int:
    runtime = load_runtime_configuration(request, content_required=True)
    if isinstance(runtime, Err):
        return _emit_error(request, runtime, _SEARCH_OPERATION)
    catalog = load_read_only_marketplace(
        runtime.value.loaded.effective,
        data_root=runtime.value.paths.data_root,
        observe_freshness=not request.offline,
    )
    if isinstance(catalog, Err):
        return _emit_error(request, catalog, _SEARCH_OPERATION)

    query = " ".join(request.query)
    documents, rows = _search_rows(catalog.value)
    limit = request.search_limit
    if limit is not None and limit < 1:
        return _emit_error(
            request,
            _invalid(
                "--limit is a count of rows to print, so it is at least 1",
                "drop --limit to print every match",
            ),
            _SEARCH_OPERATION,
        )
    hits = search(documents, query, limit=limit)

    if request.json:
        print(
            json.dumps(
                {
                    "schema_version": 1,
                    "ok": True,
                    "operation": _SEARCH_OPERATION,
                    "aart_version": str(EXECUTABLE_VERSION),
                    "query": query,
                    "searched": len(documents),
                    "matches": [
                        {
                            **rows[hit.index],
                            "score": hit.score,
                            "matched": list(hit.matched),
                        }
                        for hit in hits
                    ],
                },
                indent=2,
            )
        )
        return _common.OK

    print(summary_line(query, len(hits), len(documents)))
    for hit in hits:
        row = rows[hit.index]
        marker = "[collection]" if row["kind"] == "collection" else f"[{row['trust']}]"
        where = f" ({', '.join(hit.matched)})" if hit.matched else ""
        print(f"  {row['coordinate']} {marker} {row['summary']}{where}")
        if row.get("documentation"):
            # On its own line and never cut, so it can be copied whole (§197).
            print(f"    Documentation: {row['documentation']}")
    if not hits:
        print("Try one word, or part of one: matching is by substring, not by whole word.")
    return _common.OK


#: A Selection naming no connected, enabled Registry (INV-269).
REGISTRY_UNAVAILABLE = DiagnosticCode("registry-unavailable")
#: A Selection naming an Upstream repository, which a consumer never installs from (INV-269).
UPSTREAM_NOT_INSTALLABLE = DiagnosticCode("upstream-not-installable")


def _invalid(message: str, *remediation: str) -> Err:
    return Err((Diagnostic(CONSUMER_INVALID, Severity.ERROR, message, remediation=remediation),))


def _runtime_environment_error(message: str) -> Err:
    return Err((Diagnostic(RUNTIME_ENVIRONMENT_INVALID, Severity.ERROR, message),))


def _load_runtime_environment(request: Request) -> Result[RuntimeEnvironment]:
    raw_path = request.runtime_environment
    if raw_path is None:
        return _runtime_environment_error(
            "marketplace health requires a repository runtime environment description"
        )
    path = os.path.abspath(raw_path)
    try:
        if os.path.getsize(path) > _MAX_ENVIRONMENT_BYTES:
            return _runtime_environment_error(
                f"runtime environment description exceeds {_MAX_ENVIRONMENT_BYTES} bytes"
            )
        data = Path(path).read_bytes()
    except (OSError, ValueError) as error:
        return _runtime_environment_error(
            f"cannot read runtime environment description {path}: {error}"
        )
    if len(data) > _MAX_ENVIRONMENT_BYTES:
        return _runtime_environment_error(
            f"runtime environment description exceeds {_MAX_ENVIRONMENT_BYTES} bytes"
        )
    return parse_runtime_environment(data, path=path)


def _health_coordinates(request: Request, service: ConsumerApplicationService) -> Result[tuple]:
    if not request.names:
        return Ok(tuple(item.coordinate for item in service.context.catalog.items))
    parsed = parse_artifact_selectors(tuple(request.names))
    if isinstance(parsed, Err):
        return parsed
    return resolve_selectors(service.context.catalog, parsed.value)


def _health_item(service: ConsumerApplicationService, coordinate, environment) -> dict:
    item = next(
        candidate
        for candidate in service.context.catalog.items
        if candidate.coordinate == coordinate
    )
    loaded = service.ports.read_object(
        ObjectReadRequest(service.context.store_paths, item.artifact.artifact.object_digest)
    )
    if isinstance(loaded, Err):
        return {
            "coordinate": str(coordinate),
            "status": "unavailable",
            "requirements": [],
            "diagnostics": [diagnostic_to_data(value) for value in loaded.diagnostics],
        }
    if loaded.value is None:
        return {
            "coordinate": str(coordinate),
            "status": "unavailable",
            "requirements": [],
            "detail": (
                "verified artifact content is not available locally; synchronize or install it "
                "before inspecting advisory requirements"
            ),
        }
    manifest_entry = next(
        (
            entry
            for entry in loaded.value.candidate.entries
            if str(entry.path) == "artifact.json" and entry.kind is SnapshotEntryKind.FILE
        ),
        None,
    )
    if manifest_entry is None:
        return {
            "coordinate": str(coordinate),
            "status": "invalid",
            "requirements": [],
            "detail": "verified artifact content has no artifact.json file",
        }
    parsed_manifest = parse_artifact_manifest(manifest_entry.content, path="artifact.json")
    if isinstance(parsed_manifest, Err):
        return {
            "coordinate": str(coordinate),
            "status": "invalid",
            "requirements": [],
            "diagnostics": [diagnostic_to_data(value) for value in parsed_manifest.diagnostics],
        }
    parsed_requirements = parse_runtime_requirements(parsed_manifest.value)
    if isinstance(parsed_requirements, Err):
        return {
            "coordinate": str(coordinate),
            "status": "invalid",
            "requirements": [],
            "diagnostics": [diagnostic_to_data(value) for value in parsed_requirements.diagnostics],
        }
    if not parsed_requirements.value:
        return {
            "coordinate": str(coordinate),
            "status": "not-declared",
            "requirements": [],
        }
    checks = evaluate_runtime_requirements(parsed_requirements.value, environment)
    statuses = {check.status for check in checks}
    status = (
        RuntimeRequirementStatus.UNSATISFIED.value
        if RuntimeRequirementStatus.UNSATISFIED in statuses
        else (
            RuntimeRequirementStatus.UNKNOWN.value
            if RuntimeRequirementStatus.UNKNOWN in statuses
            else RuntimeRequirementStatus.SATISFIED.value
        )
    )
    return {
        "coordinate": str(coordinate),
        "status": status,
        "requirements": [runtime_check_to_data(check) for check in checks],
    }


def _health(request: Request) -> int:
    environment = _load_runtime_environment(request)
    if isinstance(environment, Err):
        return _emit_error(request, environment, _HEALTH_OPERATION)
    service = load_local_consumer_service(
        project=request.project,
        user_home=request.user_home,
        observe_freshness=True,
        refresh_sources=True,
        offline=request.offline,
    )
    if isinstance(service, Err):
        return _emit_error(request, service, _HEALTH_OPERATION)
    coordinates = _health_coordinates(request, service.value)
    if isinstance(coordinates, Err):
        return _emit_error(request, coordinates, _HEALTH_OPERATION)
    items = [
        _health_item(service.value, coordinate, environment.value)
        for coordinate in coordinates.value
    ]
    statuses = (
        "satisfied",
        "unsatisfied",
        "unknown",
        "not-declared",
        "unavailable",
        "invalid",
    )
    summary = {status: sum(item["status"] == status for item in items) for status in statuses}
    payload = {
        "schema_version": 1,
        "ok": True,
        "operation": _HEALTH_OPERATION,
        "advisory": True,
        "installation_blocking": False,
        "environment": {
            "path": os.path.abspath(request.runtime_environment or ""),
            "name": environment.value.name,
            "capabilities": [
                runtime_capability_to_data(item) for item in environment.value.capabilities
            ],
        },
        "summary": summary,
        "items": items,
    }
    lines = (
        f"Runtime requirement health: {len(items)} artifact(s)",
        *tuple(f"{item['coordinate']}: {item['status']}" for item in items),
        "Advisory only: these results never block artifact installation.",
    )
    _emit(request, _HEALTH_OPERATION, payload, lines)
    return _common.OK


def _selection(request: Request, action: str) -> Result[tuple]:
    """Parse and validate the requested selection without touching any source."""

    if not request.profiles:
        return _invalid(
            f"marketplace {action} requires at least one harness profile",
            "pass --profile <name> (repeatable, or comma-separated)",
        )
    if action in _REQUIRES_COORDINATES and not request.names:
        return _invalid(
            f"marketplace {action} requires at least one artifact or collection coordinate",
            "pass <source>/<kind>/<name>[@<version>] or <source>/collection/<name>",
            "run `aart-cli consume list --json` to see available coordinates",
        )
    return parse_artifact_selectors(tuple(request.names))


def _manual_payload(reference: SetupManualReference | None) -> dict | None:
    if reference is None:
        return None
    return {
        "relative_path": reference.relative_path,
        "source": reference.source,
    }


def _setup_plan_payload(plan) -> dict:
    projected = project_setup_review(plan.legacy_plan)
    return {
        "key": f"{plan.request.coordinate}#{plan.request.profile}/{plan.request.scope}",
        "trust": plan.trust,
        "recipe": str(plan.recipe_path),
        "review_digest": str(plan.review_digest),
        "manual": _manual_payload(projected.manual),
        "effects": [
            {
                "index": effect.index,
                "identity": effect.identity,
                "target": effect.target,
                "capability": effect.capability,
                "recovery": effect.recovery,
                "details": effect.details,
            }
            for effect in projected.effects
        ],
    }


def _setup_warnings(outcome) -> list[dict]:
    """Advisory findings a completed run recorded, carried to the surface the operator reads.

    A secret that is wrong — truncated at the prompt, or simply the one stored months ago and
    rotated since — configures cleanly and fails much later, at the server, as one word in a
    harness UI. The receipt knows; nothing read it until here.

    The reading itself is `advisory_messages`, shared with the wizard, because this command was
    the only surface that did it and the wizard is the one people use.
    """

    warnings: list[dict] = []
    for item in outcome.items:
        record = item.record
        if record is None:
            continue
        for advisory in advisory_messages(record):
            warnings.append(
                {
                    "key": f"{item.coordinate}#{item.profile}/{item.scope}",
                    "detail": str(advisory.get("detail", "")),
                    "commands": list(_command_strings(advisory.get("commands"))),
                }
            )
    return warnings


def _setup_reminders(outcome) -> list[dict]:
    """The reload a run cannot perform, carried the same way the advisories are.

    Once for the run, not once per artifact.  Three servers writing exports to
    `~/.zshrc` need the shell reloaded once, and the row carries no artifact key because the
    reminder is a fact about the machine — the key said it belonged to one item, which is how
    the same instruction came to be printed three times and read none.
    """

    return [
        {
            "detail": str(reminder.get("detail", "")),
            "commands": list(_command_strings(reminder.get("commands"))),
            "alternative": str(reminder.get("alternative", "")),
        }
        for reminder in run_reload_reminders(tuple(item.record for item in outcome.items))
    ]


def _setup_payload(queue: ConsumerSetupQueue, outcome=None) -> dict:
    payload: dict = {
        "planned": [_setup_plan_payload(plan) for plan in queue.plans],
        "planning_failures": [
            {
                "key": failure.key,
                "detail": failure.detail,
                "manual": _manual_payload(failure.manual),
            }
            for failure in queue.failures
        ],
    }
    if outcome is not None:
        payload["configured"] = outcome.configured
        payload["incomplete"] = outcome.incomplete
        payload["items"] = [
            {
                "key": f"{item.coordinate}#{item.profile}/{item.scope}",
                # The three parts beside the key, because a renderer that has to split a string
                # to name an artifact is one that will name it differently from the other
                # surface. Additive: `key` stays exactly as it was for whatever reads it.
                "coordinate": str(item.coordinate),
                "profile": item.profile,
                "scope": item.scope,
                "status": item.setup_status.value,
                "detail": item.detail,
                "successful": item.successful,
                "retry": (
                    ""
                    if item.successful
                    else setup_retry_command(
                        coordinate=str(item.coordinate), profile=item.profile, scope=item.scope
                    )
                ),
                # The wizard prints these and so does this path, so the note that says what a
                # rollback would do to a Docker image reaches anyone running setup from the
                # command line.
                "recovery": (
                    []
                    if item.record is None
                    else [str(one) for one in recovery_messages(item.record)]
                ),
            }
            for item in outcome.items
        ]
        warnings = _setup_warnings(outcome)
        if warnings:
            payload["warnings"] = warnings
        reminders = _setup_reminders(outcome)
        if reminders:
            payload["next_steps"] = reminders
    return payload


def _run_setup_queue(
    request: Request,
    service: ConsumerApplicationService | ConfiguredSetupService,
    review: ConsumerReview,
    outcome: ConsumerOutcome,
) -> tuple[dict, bool]:
    """Prepare and, only when explicitly authorized, execute the declared setup queue."""

    queue = service.setup_queue(
        review,
        outcome,
        authorize_untrusted_source=request.authorize_untrusted_source,
        authorize_custom_entrypoint=request.authorize_custom_entrypoint,
    )
    if not request.yes or not queue.plans:
        return _setup_payload(queue), not queue.failures
    # Consent is a decision, not a prompt: each reviewed effect is approved only when the caller
    # passed --approve-setup-effects.  A declined effect leaves installed payloads untouched.
    approved = request.approve_setup_effects

    def announce(position: int, total: int, plan) -> None:
        """Say whose setup is starting, on the stream the prompts already use.

        This path prints its whole report after the run, so while the run is happening the only
        thing on the terminal is `security` asking for a password twice while naming nothing
        and `Setup input:` asking for a value. With several servers selected
        that is an unlabelled sequence of credential prompts, and the wrong token typed into the
        right-looking one is a credential handed to the wrong server.

        stderr, because stdout carries one JSON document and nothing else may enter it — the
        same rule the runtime's own prompts follow.
        """

        for line in setup_banner(
            artifact=str(plan.request.coordinate),
            profile=plan.request.profile,
            scope=plan.request.scope,
            phase="START",
            position=position,
            total=total,
        ):
            print(line, file=sys.stderr, flush=True)

    setup_outcome = service.finalize_setup_queue(
        queue, consent=lambda _effect: approved, on_item_start=announce
    )
    return (
        _setup_payload(queue, setup_outcome),
        not queue.failures and setup_outcome.incomplete == 0,
    )


def _emit(
    request: Request,
    operation: str,
    payload: dict,
    lines: tuple[str, ...],
) -> None:
    if request.json:
        print(json.dumps(payload, indent=2))
        return
    for line in lines:
        print(line)


def _configured_registry_selection(
    selectors: tuple[ArtifactSelector, ...],
    effective: EffectiveConfiguration,
    collections: tuple[Collection, ...] = (),
) -> ArtifactSelection | None:
    """Return the Selection the Registry seam resolves, or None when no Registry owns it.

    An unqualified artifact takes the default Registry when one is set; without one it is left
    unbound, and the resolver installs the one Registry offering it or names every coordinate when
    more than one does. A Collection always names its Registry. A Collection without a version
    selects the highest one approved, the one its Marketplace row offers (D-428).
    """

    registry_aliases = {
        source.alias
        for source in effective.configuration.sources
        if source.enabled and source.is_registry
    }
    default = effective.configuration.default_registry
    if not registry_aliases:
        return None
    if any(
        (item.source is not None and item.source not in registry_aliases)
        or (
            item.source is None
            and item.identity.kind == "collection"
            and default not in registry_aliases
        )
        for item in selectors
    ):
        return None
    try:
        return ArtifactSelection(
            tuple(
                ArtifactRequest(
                    item.identity,
                    VersionConstraint(item.version or "*"),
                    item.source or (default if default in registry_aliases else None),
                )
                for item in selectors
                if item.identity.kind != "collection"
            ),
            tuple(
                _collection_coordinate(item, item.source or default, collections)
                for item in selectors
                if item.identity.kind == "collection"
            ),
        )
    except ValueError:
        return None


def _collection_coordinate(
    selector: ArtifactSelector,
    source: SourceAlias | None,
    collections: tuple[Collection, ...],
) -> CollectionCoordinate:
    """The exact Collection a selector names: its stated version, else the highest approved."""

    if source is None:
        raise ValueError("a Collection selector needs a registry")
    if selector.version is not None:
        return CollectionCoordinate(source, selector.identity.name, selector.version)
    approved = [
        item.coordinate
        for item in collections
        if item.coordinate.source == source and item.coordinate.name == selector.identity.name
    ]
    parsed = [(parse_semver(item.version), item) for item in approved]
    ranked = [(result.value, item) for result, item in parsed if isinstance(result, Ok)]
    if not ranked:
        # Nothing approved by that name: an exact coordinate nobody approved is what the resolver
        # refuses by name, with `collection-not-found`.
        return CollectionCoordinate(source, selector.identity.name, "0.0.0")
    return max(ranked, key=lambda pair: pair[0])[1]


def _configured_review_items(prepared) -> list[dict[str, str]]:
    action = prepared.action
    if action is None:
        return []
    return [
        {"key": str(item.coordinate), "status": "planned", "detail": ""}
        for item in action.installations
    ]


def _configured_install(request: Request, selectors: tuple[ArtifactSelector, ...]) -> int | None:
    """Run the canonical install seam, or decline when this Selection still belongs to legacy."""

    operation = "marketplace.install"
    runtime = load_runtime_configuration(request, content_required=True)
    if isinstance(runtime, Err):
        return _emit_error(request, runtime, operation)
    effective = runtime.value.loaded.effective
    collections: tuple[Collection, ...] = ()
    if any(item.identity.kind == "collection" for item in selectors):
        marketplace = load_configured_approved_marketplace(
            effective, data_root=runtime.value.paths.data_root
        )
        if isinstance(marketplace, Err):
            return _emit_error(request, marketplace, operation)
        collections = marketplace.value.collections
    selection = _configured_registry_selection(selectors, effective, collections)
    if selection is None:
        return None
    return _configured_lifecycle(request, operation, runtime.value, selection)


def _credential_providers() -> tuple[CredentialProviderPort, ...]:
    """The credential stores this machine offers: the macOS Keychain, or none."""

    return (MacOsKeychainProvider(),) if sys.platform == "darwin" else ()


def _credential_entry() -> tuple[CredentialEntryFallback, ...]:
    """The other ways to enter a credential the Keychain prompt cut (§204), speaking on stderr."""

    if sys.platform != "darwin":
        return ()
    return (
        MacOsDialogEntry(),
        KeychainAccessInstructions(write=lambda text: print(text, file=sys.stderr, flush=True)),
    )


def _command_line_sources(
    request: Request,
    prepared: PreparedConfiguredInstallation,
    credential_providers: tuple[CredentialProviderPort, ...],
    retained: tuple[OwnedInputSource, ...] = (),
) -> Result[tuple[OwnedInputSource, ...]]:
    """Turn `--input` and `--set-later` into this operation's input sources.

    `retained` is what an update's installations already hold: a flag replaces it, and neither a
    default nor `--set-later`'s placeholder does (§38, B-261).

    Every flag is checked against what the operation installs before anything else happens. Each
    credential nobody has stored yet is pointed at its own provider item, which the credential
    store's prompt fills when the reviewed run is applied, or `--set-later` fills with the
    placeholder; no value of a credential passes through aart-cli (§201).
    """

    parsed: list[CommandLineInput] = []
    problems: list[Diagnostic] = []
    for raw in request.install_inputs:
        item = parse_command_line_input(raw, flag="--input")
        if isinstance(item, Err):
            problems.extend(item.diagnostics)
        else:
            parsed.append(item.value)
    if problems:
        return Err(tuple(problems))
    fields = prepared.draft.inputs.fields
    resolved = resolve_command_line_inputs(fields, parsed)
    if isinstance(resolved, Err):
        return resolved
    sources = command_line_sources(
        fields, resolved.value.answers, retained=retained, set_later=request.set_later
    )
    unanswered = prepared.draft.inputs.unanswered
    credentials = _unanswered_credentials(prepared)
    if credentials:
        provider = next(
            (item for item in credential_providers if item.available() is ProviderState.AVAILABLE),
            None,
        )
        if provider is None:
            return Err(
                (
                    Diagnostic(
                        COMMAND_LINE_INPUT_INVALID,
                        Severity.ERROR,
                        "no credential store is available on this machine, so "
                        + ", ".join(credentials)
                        + " cannot be stored or left for later",
                        remediation=(
                            "install where a supported credential store is available (macOS "
                            "Keychain)",
                        ),
                    ),
                )
            )
        sources = (*sources, *secret_references(unanswered, provider=provider.provider))
    return Ok(tuple(sources))


def _unanswered_credentials(prepared: PreparedConfiguredInstallation) -> tuple[str, ...]:
    """Each credential nobody has stored yet, as `ALIAS/KIND/NAME:INPUT`, once per artifact."""

    return tuple(
        dict.fromkeys(
            f"{artifact_answer_key(field.owner)}:{field.input.id}"
            for field in prepared.draft.inputs.unanswered
            if isinstance(field.input, SecretInput)
        )
    )


def _asked_by_the_store(
    prepared: PreparedConfiguredInstallation, request: Request
) -> dict[str, tuple[CredentialGuidance, ...]]:
    """Each credential the store will ask a person for when this run is applied, once per artifact.

    Each is explained in the words the TUI and the store's briefing use: what it is, who needs it
    and how to get it (D-263), so the person can have it ready before applying.
    """

    if request.set_later:
        return {}
    declared: dict[str, tuple[str, list[tuple[str, InputGuidance | None]]]] = {}
    for field in prepared.draft.inputs.unanswered:
        if isinstance(field.input, SecretInput):
            key = f"{artifact_answer_key(field.owner)}:{field.input.id}"
            _, owners = declared.setdefault(key, (field.input.id.value, []))
            owners.append((str(field.owner), field.input.guidance))
    return {
        key: gather_credential_guidance(input_id, owners)
        for key, (input_id, owners) in declared.items()
    }


def _unchanged(artifact: ReceiptArtifactView) -> bool:
    """Whether this member of a finished transaction left the machine exactly as it found it."""

    return not artifact.steps and artifact.status == "completed"


def _configured_lifecycle(
    request: Request,
    operation: str,
    runtime: ConfiguredRuntime,
    selection: ArtifactSelection,
    previous: tuple[tuple[ArtifactCoordinate, DesiredState], ...] = (),
    previous_receipts: tuple[tuple[ArtifactCoordinate, ArtifactReceipt], ...] = (),
    stored: tuple[tuple[InstallationOwner, tuple[tuple[InputId, str], ...]], ...] = (),
) -> int:
    """Review one canonical Selection, and apply exactly the review that was confirmed.

    `stored` is the configuration an update's installations hold now. Each value is bound again for
    its own installation where the new version still accepts it, so only what is new or no longer
    fits is asked (§38, INV-196).

    Install and update are the same three steps -- prepare without touching anything, project the
    review, execute only the digest somebody confirmed -- differing in one input: whether each
    artifact replaces a version already here. Writing that flow twice would let the two drift, and
    the half that drifted would be the half that mutates the machine.
    """

    project_root, user_home = resolved_paths(
        data_root=runtime.paths.data_root,
        project=request.project,
        user_home=request.user_home,
    )
    host = InstallationHost(
        runtime.paths.data_root,
        project_root,
        user_home,
        Scope(request.scope),
        tuple(request.profiles),
    )
    policy = EffectivePolicy()
    credential_providers = _credential_providers()
    prepared = prepare_configured_installation(
        runtime.loaded.effective,
        selection,
        host=host,
        sources=(),
        policy=policy,
        selected_remediations=None,
        credential_providers=credential_providers,
        resolvers=credential_providers,
        previous=previous,
    )
    if isinstance(prepared, Err):
        return _emit_error(request, prepared, operation)
    asked: dict[str, tuple[CredentialGuidance, ...]] = {}
    flagged = request.install_inputs or request.set_later
    retained = retained_input_sources(prepared.value.draft.inputs.fields, stored)
    if flagged or retained or not prepared.value.ready:
        asked = _asked_by_the_store(prepared.value, request)
        answered = _command_line_sources(request, prepared.value, credential_providers, retained)
        if isinstance(answered, Err):
            return _emit_error(request, answered, operation)
        sources = answered.value
        if sources:
            prepared = prepare_configured_installation(
                runtime.loaded.effective,
                selection,
                host=host,
                sources=sources,
                policy=policy,
                selected_remediations=None,
                credential_providers=credential_providers,
                resolvers=credential_providers,
                previous=previous,
            )
            if isinstance(prepared, Err):
                return _emit_error(request, prepared, operation)
    if not prepared.value.ready:
        composition = prepared.value.draft.inputs
        flags = missing_input_flags(composition.unanswered)
        # A credential the command line cannot take is still explained here, in the words the TUI
        # and the provider prompt use: what it is, who needs it and how to get it (D-263).
        guidance = guidance_by_input((str(use.owner), use.input) for use in composition.uses)
        unanswered = [
            {
                "id": field.input.id.value,
                "kind": "credential" if isinstance(field.input, SecretInput) else "config",
                "owner": str(field.owner),
                # A credential has no flag: the credential store asks for it (§201).
                "flag": next(iter(missing_input_flags((field,))), None),
                **(
                    {"guidance": credential_guidance_to_data(guidance[field.input.id.value])}
                    if isinstance(field.input, SecretInput)
                    else {"documentation": _documentation(field.input)}
                ),
            }
            for field in composition.unanswered
        ]
        explained = tuple(
            line
            for field in composition.unanswered
            for line in (
                (f"  - {field.input.id.value} (credential)",)
                + tuple(
                    "    " + text
                    for text in credential_guidance_lines(guidance[field.input.id.value])
                )
                if isinstance(field.input, SecretInput)
                else (
                    f"  - {field.input.id.value} (config)",
                    *(
                        (f"    Documentation: {_documentation(field.input)}",)
                        if _documentation(field.input)
                        else ()
                    ),
                )
            )
        )
        diagnostic = Diagnostic(
            CONSUMER_INVALID,
            Severity.ERROR,
            "required installation inputs are unanswered",
            remediation=(
                "answer each on the command line, or pass --set-later to store the placeholder "
                "and set it later in Credentials and variables: " + " ".join(flags),
            ),
        )
        _emit(
            request,
            operation,
            {
                "schema_version": 1,
                "ok": False,
                "operation": operation,
                "finalized": False,
                "diagnostics": [diagnostic_to_data(diagnostic)],
                "inputs": unanswered,
            },
            (
                f"{diagnostic.severity.value}: {diagnostic.message}",
                *explained,
                "answer them with:",
                *(f"  {flag}" for flag in flags),
                "or pass --set-later to store the AART_NOT_SET placeholder",
            ),
        )
        return _common.ERROR

    assert prepared.value.action is not None
    view = prepared.value.action.flow.plan
    review_data = consumer_plan_to_data(view)
    review_data["items"] = _configured_review_items(prepared.value)
    documentation = _placed_documentation(prepared.value.draft.placements)
    if documentation:
        review_data["documentation"] = _documentation_data(documentation)
    # §220: what each configuration value is, in the review and again in the result.
    values = installation_config_values(prepared.value.draft.inputs)
    if values:
        review_data["configuration"] = config_values_to_data(values)
    digest = str(prepared.value.review_digest)
    if asked:
        review_data["asked_by_credential_store"] = [
            {"input": key, "guidance": credential_guidance_to_data(groups)}
            for key, groups in asked.items()
        ]
    asking = _asking_lines(asked)
    # Not part of the reviewed plan: it is what another installation's `status` says now (D-542).
    sharing = installing_accounts(prepared.value.draft.placements, prepared.value.draft.owners)
    if not request.yes:
        shared, shared_lines = shared_sign_in(runtime.paths.data_root, sharing)
        _emit(
            request,
            operation,
            {
                "schema_version": 1,
                "ok": True,
                "operation": operation,
                "finalized": False,
                "review_digest": digest,
                "review": review_data,
                **({"shared_sign_in": shared} if shared else {}),
            },
            render_install_plan(view, PresentationProfile.LESS_INFO)
            + config_value_lines(values)
            + _documentation_lines(documentation)
            + asking
            + shared_lines
            + ("Reviewed only; re-run with --yes to apply this exact plan.",),
        )
        return _common.OK

    if request.expect is not None and request.expect != digest:
        refusal = Diagnostic(
            CONSUMER_REVIEW_MISMATCH,
            Severity.ERROR,
            f"the plan changed since it was reviewed: expected {request.expect}, recomputed {digest}",
            remediation=("re-read the review below, then re-run --expect with its review_digest",),
        )
        _emit(
            request,
            operation,
            {
                "schema_version": 1,
                "ok": False,
                "operation": operation,
                "finalized": False,
                "diagnostics": [diagnostic_to_data(refusal)],
                "expected_review_digest": request.expect,
                "review_digest": digest,
                "review": review_data,
            },
            (
                f"{refusal.severity.value}: {refusal.message}",
                *(f"  remediation: {item}" for item in refusal.remediation),
                *render_install_plan(view, PresentationProfile.LESS_INFO),
                *config_value_lines(values),
            ),
        )
        return _common.ERROR

    if asked and not _terminal_present():
        # Refused before the lock is taken: the store would ask a terminal nobody is at.
        refusal = Diagnostic(
            CONSUMER_INVALID,
            Severity.ERROR,
            "the credential store asks a person for "
            + ", ".join(asked)
            + ", and there is no terminal; nothing was changed",
            remediation=(
                "run the same command in a terminal, where the credential store asks for each",
                "pass --set-later instead, then set each with aart-cli consume inputs "
                "set-credential COORDINATE INPUT --yes",
            ),
        )
        _emit(
            request,
            operation,
            {
                "schema_version": 1,
                "ok": False,
                "operation": operation,
                "finalized": False,
                "diagnostics": [diagnostic_to_data(refusal)],
                "review_digest": digest,
                "review": review_data,
            },
            (
                f"{refusal.severity.value}: {refusal.message}",
                *(f"  remediation: {item}" for item in refusal.remediation),
            ),
        )
        return _common.ERROR

    now = datetime.now(timezone.utc)
    completed = complete_configured_installation(
        prepared.value,
        expected_review_digest=prepared.value.review_digest,
        host=host,
        policy=policy,
        credential_providers=credential_providers,
        previous_receipts=previous_receipts,
        recorded_at=now.isoformat(),
        today=now.date(),
        offline=request.offline,
        # The store's own prompt takes each credential, on stderr's terminal, after its briefing.
        interactive_credentials=bool(asked),
        credential_handover=BriefingHandover(stream=sys.stderr) if asked else None,
        skipped_secrets_as_placeholders=request.set_later,
        credential_entry=_credential_entry() if asked else (),
        interface="cli",
    )
    if isinstance(completed, Err):
        return _emit_error(request, completed, operation)
    receipt = completed.value.action.flow.outcome
    assert receipt is not None
    receipt_data = receipt_detail_to_data(receipt)
    successful = receipt.outcome.value in {"succeeded", "attention"}
    payload = {
        "schema_version": 1,
        "ok": successful,
        "operation": operation,
        "finalized": True,
        "review_digest": digest,
        "session_status": receipt.outcome.value,
        "items": [
            {
                "key": item.coordinate,
                # A member that finished without running a single step changed nothing, because
                # the machine already matched what was asked for. Reporting that as "completed"
                # is true and useless -- it reads as though an update happened -- so it is
                # reported as what it is.
                "status": "current" if _unchanged(item) else item.status,
                "detail": item.detail,
            }
            for item in receipt.artifacts
        ],
        "receipt": receipt_data,
    }
    if documentation:
        payload["documentation"] = _documentation_data(documentation)
    if values:
        payload["configuration"] = config_values_to_data(values)
    lines = render_transaction_success(receipt, PresentationProfile.LESS_INFO)
    lines += config_value_lines(values)
    lines += _documentation_lines(documentation)
    setup_payload: dict | None = None
    projected = configured_consumer_completion(
        completed.value,
        runtime.loaded.effective,
        host,
        action="update" if operation == "marketplace.update" else "install",
    )
    if isinstance(projected, Ok):
        review, outcome, setup_service = projected.value
        if completed.value.pending_setup:
            setup_payload, _setup_ok = _run_setup_queue(request, setup_service, review, outcome)
            payload["setup"] = setup_payload
            lines += render_setup_payload(setup_payload)
    else:
        lines += ("warning: setup completion is unavailable; the installed payload is unchanged",)
    # Additive, and absent when there is nothing to say. An install that always carried the key --
    # empty -- would make every artifact look like one that was checked and found to need nothing,
    # which is a stronger claim than this seam makes.
    setup_complete = (
        setup_payload is not None
        and setup_payload.get("incomplete") == 0
        and not (setup_payload.get("planning_failures"))
    )
    if completed.value.pending_setup and not setup_complete:
        payload["pending_setup"] = [
            declared_setup_to_data(item) for item in completed.value.pending_setup
        ]
        lines += render_pending_setup(completed.value.pending_setup)
    shared, shared_lines = shared_sign_in(runtime.paths.data_root, sharing)
    if shared:
        payload["shared_sign_in"] = shared
        lines += shared_lines
    _emit(
        request,
        operation,
        payload,
        lines,
    )
    return _common.OK if successful else _common.ERROR


#: Looked up when called, so a test can say whether a person is at the terminal.
_terminal_present = terminal_present


def _asking_lines(asked: dict[str, tuple[CredentialGuidance, ...]]) -> tuple[str, ...]:
    if not asked:
        return ()
    return (
        "When applied, the credential store asks you for each of these on this terminal; "
        "aart-cli never sees them:",
        *(
            line
            for key, groups in asked.items()
            for line in (
                f"  - {key}",
                *(f"    {text}" for text in credential_guidance_lines(groups)),
            )
        ),
    )


def _documentation(item: RuntimeInput) -> str | None:
    return None if item.guidance is None else item.guidance.documentation


def _placed_documentation(placements) -> tuple[tuple[str, str], ...]:
    """Each placed artifact's documentation link (§197), once per artifact, in placement order."""

    found: dict[str, str] = {}
    for placement in placements:
        link = placement.description.documentation
        if link is not None:
            found.setdefault(str(placement.coordinate), link)
    return tuple(found.items())


def _documentation_lines(documentation: tuple[tuple[str, str], ...]) -> tuple[str, ...]:
    if not documentation:
        return ()
    return ("Documentation:", *(f"  {artifact}: {link}" for artifact, link in documentation))


def _documentation_data(documentation: tuple[tuple[str, str], ...]) -> list[dict[str, str]]:
    return [{"artifact": artifact, "url": link} for artifact, link in documentation]


def _configured_update(request: Request, selectors: tuple[ArtifactSelector, ...]) -> int | None:
    """Converge canonical installs onto what the approved registry now offers, or decline.

    Update acts on something already installed, so the record decides whether this seam owns the
    request: an artifact with no canonical receipt is left to the characterized path rather than
    installed here under a verb that promises to replace something. That is also why the selection
    is rebuilt from the records instead of from the coordinates somebody typed -- what is being
    updated is what is installed, and its source is the one it came from.

    No version is pinned unless somebody pinned one. `update` asks for what the registry approves
    now; whether that is newer, the same, or older than what is installed is answered by the plan
    (`supersession_intent`), which is where the refusal to call a rollback an update lives.
    """

    operation = "marketplace.update"
    runtime = load_runtime_configuration(request, content_required=True)
    if isinstance(runtime, Err):
        return _emit_error(request, runtime, operation)
    effective = runtime.value.loaded.effective
    registry_aliases = {
        source.alias
        for source in effective.configuration.sources
        if source.enabled and source.is_registry
    }
    if not registry_aliases:
        return None
    if selectors and _configured_registry_selection(selectors, effective) is None:
        return None

    project_root, user_home = resolved_paths(
        data_root=runtime.value.paths.data_root,
        project=request.project,
        user_home=request.user_home,
    )
    scope = Scope(request.scope)
    inspected = read_installed_inspections(
        state_root=os.path.join(runtime.value.paths.data_root, "state"),
        harness_root=project_root if scope is Scope.PROJECT else user_home,
        credential_providers=_credential_providers(),
        scope=scope,
        profiles=tuple(request.profiles),
    )
    if isinstance(inspected, Err):
        return _emit_error(request, inspected, operation)
    installed = tuple(
        item
        for item in inspected.value.inspections
        if item.record.coordinate.source in registry_aliases
        and (
            not selectors
            or any(_status_matches(selector, item.coordinate) for selector in selectors)
        )
    )
    if not installed:
        return None

    try:
        selection = ArtifactSelection(
            tuple(
                ArtifactRequest(
                    item.record.coordinate.artifact,
                    VersionConstraint(_pinned_version(selectors, item.coordinate) or "*"),
                    item.record.coordinate.source,
                )
                for item in installed
            )
        )
    except ValueError:
        return None
    # One entry per installation, which is what `propose_installation` matches them by: two
    # harnesses are two installations of one artifact (§169.3), and each names its own previous
    # state through the owner its desired state carries.
    previous = tuple(
        (replace(item.record.coordinate, version=None), item.desired) for item in installed
    )
    receipts = tuple((item.record.coordinate, item.record.receipt) for item in installed)
    return _configured_lifecycle(
        request,
        operation,
        runtime.value,
        selection,
        previous,
        receipts,
        stored=installed_configuration_values(installed),
    )


def _pinned_version(selectors: tuple[ArtifactSelector, ...], coordinate: str) -> str | None:
    """The version somebody asked for by name, if they asked for one at all."""

    for selector in selectors:
        if _status_matches(selector, coordinate) and selector.version:
            return selector.version
    return None


def _status_matches(selector: ArtifactSelector, coordinate: str) -> bool:
    """Match a validated selector against a canonical view without reparsing domain identity."""

    body, separator, version = coordinate.rpartition("@")
    if not separator:
        body, version = coordinate, ""
    source, kind, name = body.split("/", 2)
    return (
        (selector.source is None or str(selector.source) == source)
        and selector.identity.kind == kind
        and selector.identity.name == name
        and (selector.version is None or selector.version == version)
    )


def _configured_uninstall(request: Request, selectors: tuple[ArtifactSelector, ...]) -> int | None:
    """Take canonical installations back out from what this machine recorded, or decline.

    Nothing here reads a registry. An artifact stays installed after the source that delivered it
    is removed from the configuration, so the receipts are the authority on what is removed and
    where from; requiring the source would refuse exactly when somebody most needs this to work.
    That is also why the runtime is loaded without content: the configuration is consulted for the
    paths this machine keeps its state under, not for anything to resolve.

    Declining means there is no canonical record matching what was asked for, which is left to the
    characterized path rather than answered here -- an uninstall of something this seam has never
    heard of is not an uninstall it can claim to have performed.
    """

    operation = "marketplace.uninstall"
    runtime = load_runtime_configuration(request, content_required=False)
    if isinstance(runtime, Err):
        return _emit_error(request, runtime, operation)

    project_root, user_home = resolved_paths(
        data_root=runtime.value.paths.data_root,
        project=request.project,
        user_home=request.user_home,
    )
    scope = Scope(request.scope)
    credential_providers = _credential_providers()
    inspected = read_installed_inspections(
        state_root=os.path.join(runtime.value.paths.data_root, "state"),
        harness_root=project_root if scope is Scope.PROJECT else user_home,
        credential_providers=credential_providers,
        scope=scope,
        profiles=tuple(request.profiles),
    )
    if isinstance(inspected, Err):
        return _emit_error(request, inspected, operation)
    collections = tuple(item for item in selectors if item.identity.kind == "collection")
    if collections and len(collections) != len(selectors):
        return _emit_error(
            request,
            _invalid(
                "a Collection is uninstalled on its own, not together with artifacts",
                "uninstall the Collection, then the artifacts, in two commands",
            ),
            operation,
        )
    # A Collection is the member installations it owns. Uninstalling it gives up only its own
    # claim on each, so a member something else still owns stays installed (INV-215).
    release = tuple(
        dict.fromkeys(
            reason
            for item in inspected.value.inspections
            for reason in item.record.ownership
            if reason.kind is OwnershipKind.COLLECTION
            and any(_status_matches(selector, reason.owner) for selector in collections)
        )
    )
    if collections:
        installed = tuple(
            item
            for item in inspected.value.inspections
            if set(release) & set(item.record.ownership)
        )
    else:
        installed = tuple(
            item
            for item in inspected.value.inspections
            if not selectors
            or any(_status_matches(selector, item.coordinate) for selector in selectors)
        )
    if not installed:
        return None

    host = InstallationHost(
        runtime.value.paths.data_root,
        project_root,
        user_home,
        scope,
        tuple(request.profiles),
    )
    policy = EffectivePolicy()
    prepared = prepare_configured_uninstall(
        tuple(item.record for item in installed),
        host=host,
        policy=policy,
        credential_providers=credential_providers,
        release=release or None,
    )
    if isinstance(prepared, Err):
        return _emit_error(request, prepared, operation)

    proposal = prepared.value.proposal
    # The sign-outs an artifact that keeps its own sign-in is given are reviewed with the removal,
    # so the digest that confirms one covers both; with none it is the removal's own (§219).
    digest = str(
        sign_out_review_digest(
            prepared.value.review_digest,
            tuple(item.installation for item in prepared.value.sign_out),
        )
    )
    # Each removal is one installation, named by harness, scope and project as well as by
    # coordinate, so two removals of one artifact never read as two identical lines.
    removing = [
        {
            "key": str(item.coordinate),
            "installation": (
                installation_key(item.coordinate, item.record.receipt.owner)
                if item.record.receipt.owner is not None
                else str(item.coordinate)
            ),
            "status": "planned",
            "detail": "",
        }
        for item in prepared.value.removals
    ]
    # Each removed installation takes its own credential items with it (§208). Said either way,
    # because a reader deciding about a token would otherwise have to guess.
    deleting = {
        effect.reference for effect in proposal.effects if isinstance(effect, DeleteCredential)
    }
    deleted = [
        f"{item.coordinate}: {reference.input}"
        for item in prepared.value.removals
        if isinstance(item.record.receipt, InstallationReceipt)
        for reference in item.record.receipt.credentials
        if str(reference) in deleting
    ]
    review_data: dict[str, object] = {
        "items": removing,
        "effects": [effect_to_data(effect) for effect in proposal.effects],
        "risks": [risk.name.lower().replace("_", "-") for risk in proposal.risks],
        "credentials": {"deleted": deleted},
    }
    signing_out, signing_lines = sign_out_review(prepared.value.sign_out, prepared.value.kept)
    if signing_out:
        review_data["sign_out"] = signing_out
    review_lines = (
        f"Removing {len(removing)} artifact(s):",
        *(f"  - {describe_installation(str(item['installation']))}" for item in removing),
        *(
            ("Credentials deleted with their installations:", *(f"  - {item}" for item in deleted))
            if deleted
            else ("Credentials deleted with their installations: none.",)
        ),
        *signing_lines,
    )
    if not request.yes:
        _emit(
            request,
            operation,
            {
                "schema_version": 1,
                "ok": True,
                "operation": operation,
                "finalized": False,
                "review_digest": digest,
                "review": review_data,
            },
            review_lines + ("Reviewed only; re-run with --yes to apply this exact removal.",),
        )
        return _common.OK

    if request.expect is not None and request.expect != digest:
        refusal = Diagnostic(
            CONSUMER_REVIEW_MISMATCH,
            Severity.ERROR,
            f"the removal changed since it was reviewed: expected {request.expect}, "
            f"recomputed {digest}",
            remediation=("re-read the review below, then re-run --expect with its review_digest",),
        )
        _emit(
            request,
            operation,
            {
                "schema_version": 1,
                "ok": False,
                "operation": operation,
                "finalized": False,
                "diagnostics": [diagnostic_to_data(refusal)],
                "expected_review_digest": request.expect,
                "review_digest": digest,
                "review": review_data,
            },
            (
                f"{refusal.severity.value}: {refusal.message}",
                *(f"  remediation: {item}" for item in refusal.remediation),
                *review_lines,
            ),
        )
        return _common.ERROR

    now = datetime.now(timezone.utc)
    completed = complete_configured_uninstall(
        prepared.value,
        expected_review_digest=prepared.value.review_digest,
        host=host,
        policy=policy,
        credential_providers=credential_providers,
        recorded_at=now.isoformat(),
        today=now.date(),
        interface="cli",
        sign_out=True,
    )
    if isinstance(completed, Err):
        return _emit_error(request, completed, operation)
    signed_out, signed_out_lines = sign_out_report(completed.value.signed_out)
    receipt = completed.value.recorded.receipt
    successful = receipt.outcome.value in {"succeeded", "attention"}
    payload = {
        "schema_version": 1,
        "ok": successful,
        "operation": operation,
        "finalized": True,
        "review_digest": digest,
        "session_status": receipt.outcome.value,
        "items": [
            {
                "key": item.coordinate,
                # Nothing to do means it was not here to take away, which is a different fact
                # from having removed it and worth saying so.
                "status": "absent" if _unchanged(item) else "removed",
                "detail": item.detail,
            }
            for item in receipt.artifacts
        ],
        "receipt": receipt_detail_to_data(receipt),
        **({"sign_out": signed_out} if signed_out else {}),
    }
    _emit(
        request,
        operation,
        payload,
        render_transaction_success(receipt, PresentationProfile.LESS_INFO) + signed_out_lines,
    )
    return _common.OK if successful else _common.ERROR


def _configured_status(request: Request, selectors: tuple[ArtifactSelector, ...]) -> int | None:
    """Read canonical status when the configured registry owns this public selection."""

    operation = "marketplace.status"
    runtime = load_runtime_configuration(request, content_required=False)
    if isinstance(runtime, Err):
        return _emit_error(request, runtime, operation)
    # Status reads what this machine recorded, so it answers even after the Registry an
    # installation came from is disconnected.
    project_root, user_home = resolved_paths(
        data_root=runtime.value.paths.data_root,
        project=request.project,
        user_home=request.user_home,
    )
    harness_root = project_root if request.scope == "project" else user_home
    credential_providers = _credential_providers()
    machine = read_consumer_machine(
        state_root=os.path.join(runtime.value.paths.data_root, "state"),
        harness_root=harness_root,
        today=datetime.now(timezone.utc).date(),
        project_root=project_root,
        user_home=user_home,
        data_root=runtime.value.paths.data_root,
        credential_providers=credential_providers,
        scope=Scope(request.scope),
        profiles=tuple(request.profiles),
    )
    if isinstance(machine, Err):
        return _emit_error(request, machine, operation)
    installed = tuple(
        item
        for item in machine.value.installed
        if not selectors
        or any(_status_matches(selector, item.coordinate) for selector in selectors)
    )
    # Whether each installation whose artifact keeps its own sign-in is signed in (§219).
    signed = {
        view.installation: view
        for view in installation_sign_ins(
            runtime.value.paths.data_root, frozenset(item.row for item in installed)
        )
    }
    payload = {
        "schema_version": 1,
        "ok": True,
        "operation": operation,
        "finalized": True,
        "items": [
            {
                "key": item.coordinate,
                # Preserve the public command's record-oriented status while exposing the
                # measured health separately. Presence in this list means the durable record is
                # current; readiness is an observation and may be unknown or drifted.
                "status": "current",
                "detail": "" if item.health == "ready" else f"health: {item.health}",
                "health": item.health,
                **({"members": list(item.members)} if item.members else {}),
                **({"sign_in": signed[item.row].to_data()} if item.row in signed else {}),
            }
            for item in installed
        ],
    }
    _emit(
        request,
        operation,
        payload,
        tuple(
            line
            for item in installed
            for line in render_installed_artifact(item, PresentationProfile.LESS_INFO)
        )
        + sign_in_section(tuple(signed.values())),
    )
    return _common.OK


def _configured_setup(request: Request, selectors: tuple[ArtifactSelector, ...]) -> int | None:
    """Run setup from canonical receipts without consulting the retiring install-state store."""

    operation = "marketplace.setup"
    runtime = load_runtime_configuration(request, content_required=True)
    if isinstance(runtime, Err):
        return _emit_error(request, runtime, operation)
    project_root, user_home = resolved_paths(
        data_root=runtime.value.paths.data_root,
        project=request.project,
        user_home=request.user_home,
    )
    scope = Scope(request.scope)
    providers = _credential_providers()
    inspected = read_installed_inspections(
        state_root=os.path.join(runtime.value.paths.data_root, "state"),
        harness_root=project_root if scope is Scope.PROJECT else user_home,
        credential_providers=providers,
        scope=scope,
        profiles=tuple(request.profiles),
    )
    if isinstance(inspected, Err):
        return _emit_error(request, inspected, operation)
    selected = tuple(
        item
        for item in inspected.value.inspections
        if not selectors
        or any(_status_matches(selector, item.coordinate) for selector in selectors)
    )
    installed = tuple(item.record.coordinate for item in selected)
    if not installed:
        return None
    # An artifact that keeps its own sign-in is set up by signing in (§219).
    data_root = runtime.value.paths.data_root
    accounts = account_installations((item.record for item in selected), data_root)
    host = InstallationHost(
        runtime.value.paths.data_root,
        project_root,
        user_home,
        scope,
        tuple(request.profiles),
    )
    projected = configured_installed_setup_completion(
        runtime.value.loaded.effective,
        host,
        installed,
        platform=sys.platform,
        authorize_untrusted_source=request.authorize_untrusted_source,
        authorize_custom_entrypoint=request.authorize_custom_entrypoint,
    )
    if isinstance(projected, Err):
        if accounts and projected.diagnostics[0].message == NO_SETUP_DECLARED:
            return _sign_in_only(request, operation, accounts, data_root)
        return _emit_error(request, projected, operation)
    review, outcome, service = projected.value
    review_data = json.loads(canonical_json_bytes(consumer_review_value(review)).decode("utf-8"))
    queue = service.setup_queue(
        review,
        outcome,
        authorize_untrusted_source=request.authorize_untrusted_source,
        authorize_custom_entrypoint=request.authorize_custom_entrypoint,
    )
    if not request.yes:
        setup_data = _setup_payload(queue)
        signing, signing_lines, _ = setup_sign_in_report(accounts, data_root, confirmed=False)
        _emit(
            request,
            operation,
            {
                "schema_version": 1,
                "ok": True,
                "operation": operation,
                "finalized": False,
                "review_digest": str(review.review_digest),
                "review": review_data,
                "setup": setup_data,
                **signing,
            },
            render_consumer_review(review)
            + tuple(line for plan in queue.plans for line in render_setup_review(plan.legacy_plan))
            + render_setup_payload(setup_data, planned_effects=False)
            + signing_lines
            + ("Reviewed only; re-run with --yes to apply this exact plan.",),
        )
        return _common.OK
    if request.expect is not None and request.expect != str(review.review_digest):
        refusal = Diagnostic(
            CONSUMER_REVIEW_MISMATCH,
            Severity.ERROR,
            f"the plan changed since it was reviewed: expected {request.expect}, recomputed {review.review_digest}",
            remediation=("re-read the review, then re-run --expect with its review_digest",),
        )
        return _emit_error(request, Err((refusal,)), operation)
    setup_payload, setup_ok = _run_setup_queue(request, service, review, outcome)
    signing, signing_lines, signed_in = setup_sign_in_report(accounts, data_root, confirmed=True)
    payload = {
        "schema_version": 1,
        "ok": setup_ok and signed_in,
        "operation": operation,
        "finalized": True,
        "review_digest": str(review.review_digest),
        "session_status": outcome.session_status,
        "setup": setup_payload,
        **signing,
    }
    lines = render_setup_payload(setup_payload) + signing_lines
    _emit(request, operation, payload, lines)
    return _common.OK if payload["ok"] else _common.ERROR


def _sign_in_only(
    request: Request, operation: str, accounts: tuple[InstalledAccount, ...], data_root: str
) -> int:
    """`consume setup` of installations whose only setup is their own sign-in (§219).

    There is no recipe to review, so there is no review digest either: the review says each
    installation's state and that `--yes` runs `login` where one is missing, and `--yes` does.
    """

    signing, lines, signed_in = setup_sign_in_report(accounts, data_root, confirmed=request.yes)
    payload = {
        "schema_version": 1,
        "ok": signed_in or not request.yes,
        "operation": operation,
        "finalized": request.yes,
        **signing,
    }
    closing = () if request.yes else ("Reviewed only; re-run with --yes to sign in.",)
    _emit(request, operation, payload, lines + closing)
    return _common.OK if payload["ok"] else _common.ERROR


def _lifecycle(request: Request, action: str) -> int:
    operation = f"marketplace.{action}"
    selection = _selection(request, action)
    if isinstance(selection, Err):
        return _emit_error(request, selection, operation)
    configured = {
        "install": _configured_install,
        "update": _configured_update,
        "uninstall": _configured_uninstall,
        "status": _configured_status,
        "setup": _configured_setup,
    }[action](request, selection.value)
    if configured is not None:
        return configured
    return _emit_error(request, _outside_registries(request, action, selection.value), operation)


def _outside_registries(
    request: Request, action: str, selectors: tuple[ArtifactSelector, ...]
) -> Err:
    """Why no connected Registry owns this request; a consumer reads nothing else (INV-269)."""

    runtime = load_runtime_configuration(request, content_required=False)
    if isinstance(runtime, Err):
        return runtime
    configuration = runtime.value.loaded.effective.configuration
    registries = {
        source.alias for source in configuration.sources if source.enabled and source.is_registry
    }
    upstreams = {source.alias for source in configuration.sources if not source.is_registry}
    connect = f"{SourceKind.REGISTRY_GIT.command} add --alias {{alias}} --kind git --location <url>"
    if action == "uninstall":
        # Uninstall plans from the installation records, never from a Registry, so a Registry
        # removed since is no reason to refuse it and no part of why nothing matched.
        return _nothing_installed(request, action)
    if not registries:
        return _refused(
            REGISTRY_UNAVAILABLE,
            "no Registry is connected; a consumer installs only from Registries",
            connect.format(alias="<alias>"),
        )
    for selector in selectors:
        if selector.source in upstreams:
            return _refused(
                UPSTREAM_NOT_INSTALLABLE,
                f"{selector.source} is an Upstream repository, not a Registry; a consumer installs "
                "only from Registries",
                "its Maintainer reviews its Candidates (`aart-cli maintain candidate list`) and "
                "promotes them into a Registry; install from that Registry",
            )
        if selector.source is not None and selector.source not in registries:
            return _refused(
                REGISTRY_UNAVAILABLE,
                f"{selector.source} is not a connected, enabled Registry",
                connect.format(alias=selector.source),
                f"{SourceKind.REGISTRY_GIT.command} list",
            )
        if (
            selector.source is None
            and selector.identity.kind == "collection"
            and configuration.default_registry not in registries
        ):
            return _invalid(
                f"collection/{selector.identity.name} names no Registry and no default Registry "
                "is set",
                "name it as <registry>/collection/<name>",
            )
    return _nothing_installed(request, action)


def _nothing_installed(request: Request, action: str) -> Err:
    return _refused(
        INSTALLATION_NOT_FOUND,
        f"nothing installed from a Registry matches this {action}",
        f"aart-cli consume status --profile {','.join(request.profiles)}",
    )


def _refused(code: DiagnosticCode, message: str, *remediation: str) -> Err:
    return Err((Diagnostic(code, Severity.ERROR, message, remediation=remediation),))


def _undo(request: Request, loaded, operation: str) -> int:
    """Review-first, exactly as every other mutating action: `--yes` finalizes, nothing else."""

    payload, digest = undo_view(loaded)

    if not request.yes:
        _emit(
            request,
            operation,
            {
                "schema_version": 1,
                "ok": True,
                "operation": operation,
                "finalized": False,
                "undo_digest": digest,
                "undo": payload,
            },
            render_undo_payload(payload)
            + ("Reviewed only; re-run with --yes to apply this exact undo.",),
        )
        return _common.OK

    if request.expect is not None and request.expect != digest:
        refusal = Diagnostic(
            CONSUMER_REVIEW_MISMATCH,
            Severity.ERROR,
            f"the undo changed since it was reviewed: expected {request.expect}, "
            f"recomputed {digest}",
            remediation=("re-read the undo below, then re-run --expect with its undo_digest",),
        )
        _emit(
            request,
            operation,
            {
                "schema_version": 1,
                "ok": False,
                "operation": operation,
                "finalized": False,
                "diagnostics": [diagnostic_to_data(refusal)],
                "expected_undo_digest": request.expect,
                "undo_digest": digest,
                "undo": payload,
            },
            (
                f"{refusal.severity.value}: {refusal.message}",
                *(f"  remediation: {item}" for item in refusal.remediation),
                *render_undo_payload(payload),
            ),
        )
        return _common.ERROR

    rolled = apply_undo(loaded)
    complete = rolled.status == "skipped"
    _emit(
        request,
        operation,
        {
            "schema_version": 1,
            "ok": complete,
            "operation": operation,
            "finalized": True,
            "undo_digest": digest,
            "status": rolled.status,
            "detail": rolled.detail,
            "undo": payload,
        },
        render_undo_payload(payload, applied=True)
        + (f"Undo outcome: {rolled.status} \u2014 {rolled.detail}",),
    )
    return _common.OK if complete else _common.ERROR


def _receipt(request: Request) -> int:
    operation = f"marketplace.receipt.{request.receipt_action or 'show'}"
    if request.receipt_action not in RECEIPT_ACTIONS:
        return _emit_error(request, unsupported_action(request.receipt_action), operation)

    runtime = load_runtime_configuration(request, content_required=False)
    if isinstance(runtime, Err):
        return _emit_error(request, runtime, operation)
    data_root = runtime.value.paths.data_root
    project_root, home = resolved_paths(
        data_root=data_root, project=request.project, user_home=request.user_home
    )
    loaded = load_receipt(
        data_root=data_root,
        project_root=project_root,
        user_home=home,
        scope=request.scope,
        selector=request.names[0],
        profiles=tuple(request.profiles),
    )
    if isinstance(loaded, Err):
        return _emit_error(request, loaded, operation)

    if request.receipt_action == "undo":
        return _undo(request, loaded.value, operation)

    if request.receipt_action == "verify":
        verification = verify_view(loaded.value)
        _emit(
            request,
            operation,
            {
                "schema_version": 1,
                # A false claim is a finding, and a finding must not report success to CI.
                "ok": verification["false"] == 0,
                "operation": operation,
                "coordinate": loaded.value.location.coordinate,
                "verification": verification,
            },
            render_verification_payload(verification),
        )
        return _common.OK if verification["false"] == 0 else _common.ERROR

    payload = show_view(loaded.value)
    _emit(
        request,
        operation,
        {
            "schema_version": 1,
            "ok": True,
            "operation": operation,
            "receipt": payload,
        },
        render_receipt_payload(payload),
    )
    return _common.OK


def run(request: Request) -> int:
    """Run one canonical marketplace command."""

    if request.marketplace_action == "receipt":
        return _receipt(request)
    if request.marketplace_action == "list":
        return _list(request)
    if request.marketplace_action == "search":
        return _search(request)
    if request.marketplace_action == "health":
        return _health(request)
    if request.marketplace_action in _LIFECYCLE_ACTIONS:
        return _lifecycle(request, request.marketplace_action)
    if request.json:
        print(
            json.dumps(
                {
                    "schema_version": 1,
                    "ok": False,
                    "operation": "marketplace",
                    "diagnostics": [
                        {
                            "code": "consumer-invalid",
                            "severity": "error",
                            "message": "unsupported marketplace command action",
                            "location": None,
                            "remediation": [],
                        }
                    ],
                },
                indent=2,
            )
        )
    else:
        print("error: unsupported marketplace command action")
    return _common.ERROR


__all__ = ["run"]
