"""`consume inputs`: Credentials and variables from the command line (§198, D-483).

The TUI's Credentials and variables without a screen. The application is the TUI's own
composition, every change is prepared and executed by `LocalConsumerActions`, and what an
installation's inputs are is `application.credentials_and_variables`, the module the screens read
too. So the checks, the review digest and what is written are the ones the screens get; this module
only parses, prints, and decides when a person has to be at the terminal.

A credential's value never passes through here. `set-credential` takes none: the credential store
asks for it on the terminal this process lends it, and the answer goes from the person to the store.
"""

from __future__ import annotations

import json
import os
import shlex
import sys
from datetime import date

from . import command_outcome as _common
from .application.artifact_account import SignInView, sign_in_line
from .application.consumer_ui import (
    ConsumerActionKind,
    ConsumerUiCommand,
    ConsumerUiCommandKind,
    ConsumerUiEventKind,
)
from .application.credentials_and_variables import (
    ConfigurationValue,
    InstallationInputs,
    InstallationSelector,
    credential_setting,
    credential_state,
    installation_inputs,
    installation_parts,
    reinstall_command,
    select_installations,
)
from .commands._artifact_account import (
    change_check,
    change_review,
    installation_accounts,
    installation_sign_ins,
)
from .consumer_actions import LocalConsumerActions
from .domain.inputs import (
    ConfigInput,
    InputChoices,
    already_empty_text,
    choices_hint,
    config_review_from,
    config_review_to,
    config_value_data,
    config_value_text,
    normalize_config_value,
)
from .domain.installation_owner import describe_installation, environment_roots
from .domain.result import Err
from .io.terminal_briefing import BriefingHandover, terminal_present
from .model import Request
from .redaction import redact_text
from .tui import _canonical_consumer_actions

_REFUSED = "consumer-inputs-refused"


#: Looked up when called, so a test can say whether a person is at the terminal.
_terminal_present = terminal_present


def _command(action: str, key: str, argument: str) -> str:
    """The command line that runs `action` on exactly this installation, ready to copy."""

    coordinate, label, scope, root = installation_parts(key)
    words = ["aart-cli", "consume", "inputs", action, coordinate.partition("@")[0], argument]
    if label:
        words += ["--harness", label]
    if scope:
        words += ["--scope", scope]
    if scope == "project" and root:
        words += ["--project", root]
    return " ".join(shlex.quote(word) for word in words)


class _Refusal(Exception):
    """Why a command stopped before changing anything, and what to run instead."""

    def __init__(self, message: str, *remediation: str, **extra: object) -> None:
        super().__init__(message)
        self.message = message
        self.remediation = remediation
        self.extra = extra


def _emit(request: Request, payload: dict[str, object], lines: tuple[str, ...]) -> None:
    if request.json:
        print(json.dumps(payload, indent=2))
    else:
        for line in lines:
            print(line)


def _refuse(request: Request, operation: str, refusal: _Refusal) -> int:
    message = redact_text(refusal.message)
    remediation = tuple(redact_text(item) for item in refusal.remediation)
    _emit(
        request,
        {
            "schema_version": 1,
            "ok": False,
            "operation": operation,
            "finalized": False,
            "diagnostics": [
                {"code": _REFUSED, "message": message, "remediation": list(remediation)}
            ],
            **refusal.extra,
        },
        (f"error: {message}", *(f"  {item}" for item in remediation)),
    )
    return _common.ERROR


def run(request: Request) -> int:
    action = request.inputs_action or ""
    operation = f"inputs.{action}"
    from .commands import marketplace

    composed = _canonical_consumer_actions(
        project=request.project,
        user_home=request.user_home,
        today=date.today(),
        credential_providers=marketplace._credential_providers(),
        handover=BriefingHandover(stream=sys.stderr),
        credential_entry=marketplace._credential_entry(),
    )
    try:
        if isinstance(composed, Err):
            raise _Refusal(composed.diagnostics[0].message)
        actions = composed.value
        if action == "list":
            return _list(request, actions)
        inputs = _one_installation(request, actions)
        if action == "set":
            return _set(request, actions, inputs)
        return _set_credential(request, actions, inputs)
    except _Refusal as refusal:
        return _refuse(request, operation, refusal)


def _inputs(
    actions: LocalConsumerActions, key: str, declared: tuple[ConfigInput, ...]
) -> InstallationInputs:
    """One installation's inputs, from the screens the TUI draws Credentials and variables from."""

    screens = actions.source().screens
    return installation_inputs(
        key,
        screens.configurations_for(key),
        screens.credentials_for(key),
        screens.documentation_for(key),
        tuple(item.id.value for item in declared),
    )


def _one_installation(request: Request, actions: LocalConsumerActions) -> InstallationInputs:
    coordinate = request.names[0]
    if len(request.profiles) > 1:
        raise _Refusal("name one harness: a change is made to one installation")
    selector = InstallationSelector(
        coordinate,
        request.profiles[0] if request.profiles else "",
        request.inputs_scope or "",
        _roots(request, actions),
    )
    declarations = actions.declared_config_inputs()
    keys = _installations(actions, declarations)
    chosen = select_installations(keys, selector, os.path.realpath)
    if not chosen:
        raise _Refusal(
            f"no installation of {coordinate} with inputs matches",
            "aart-cli consume inputs list shows each installation and its inputs",
        )
    if len(chosen) > 1:
        raise _Refusal(
            f"{coordinate} is installed more than once; name one installation",
            *(f"{describe_installation(key)}: {_selection_flags(key)}" for key in chosen),
        )
    return _inputs(actions, chosen[0], declarations.get(chosen[0], ()))


def _roots(request: Request, actions: LocalConsumerActions) -> tuple[tuple[str, str], ...]:
    """Edge: where this project and the home are; the installations named are those (D-551)."""

    project = actions.source().screens.project_root or os.path.realpath(
        request.project or os.getcwd()
    )
    home = os.path.abspath(request.user_home or os.path.expanduser("~"))
    roots = environment_roots(project_root=project, user_home=home, scope=None)
    return tuple((scope.value, root) for scope, root in roots.items())


def _selection_flags(key: str) -> str:
    _, label, scope, root = installation_parts(key)
    flags = [f"--harness {label}", f"--scope {scope}"]
    if scope == "project" and root:
        flags.append(f"--project {shlex.quote(root)}")
    return " ".join(flags)


def _empty_means(declared: ConfigInput) -> str | None:
    return None if declared.guidance is None else declared.guidance.empty_means


def _value_facts(
    declared: ConfigInput | None, value: str | None, *, known: bool = True
) -> dict[str, object]:
    """§220's JSON facts about one value; none where the declaration cannot be read.

    `known` is False where the file could not be read, so no value is not "nothing stored".
    """

    if declared is None:
        return {}
    facts = config_value_data(value, declared.default, _empty_means(declared))
    return facts if known else {**facts, "is_default": False}


def _effective(declared: ConfigInput | None, held: ConfigurationValue) -> str | None:
    """What the input runs with: its stored value, else its default (§220)."""

    if held.value is not None or declared is None or held.state in {"missing", "unreadable"}:
        return held.value
    return declared.default


def _installations(
    actions: LocalConsumerActions, declarations: dict[str, tuple[ConfigInput, ...]]
) -> tuple[str, ...]:
    """Every installation with a stored value, a credential or a declared input to run with."""

    declaring = {key for key, items in declarations.items() if items}
    return tuple(sorted(declaring | set(actions.source().screens.user_input_artifacts())))


def _list(request: Request, actions: LocalConsumerActions) -> int:
    declarations = actions.declared_config_inputs()
    keys = _installations(actions, declarations)
    roots = _roots(request, actions)
    named = {
        key
        for name in request.names or ("",)
        for harness in request.profiles or ("",)
        for key in select_installations(
            keys,
            InstallationSelector(name, harness, request.inputs_scope or "", roots),
            os.path.realpath,
        )
    }
    documents: list[dict[str, object]] = []
    lines: list[str] = []
    signed = _sign_ins(request, frozenset(named))
    for key in (item for item in keys if item in named):
        inputs = _inputs(actions, key, declarations.get(key, ()))
        declared = {item.id.value: item for item in declarations.get(key, ())}
        reinstall = reinstall_command(key) if inputs.unfiled else ""
        documents.append(
            {
                "installation": key,
                "coordinate": inputs.coordinate,
                "harness": inputs.harness,
                "scope": inputs.scope,
                "root": inputs.root,
                "documentation": inputs.documentation or None,
                "configuration": [
                    *(
                        {
                            "input": item.input,
                            # §220: nothing stored runs its default, or is empty; setting it is
                            # the same command as for any value (D-550).
                            "value": _effective(declared.get(item.input), item),
                            "placeholder": item.placeholder,
                            "path": item.path or None,
                            "state": item.state,
                            "command": None
                            if inputs.unfiled
                            else _command("set", key, f"{item.input}=VALUE"),
                            **_value_facts(
                                declared.get(item.input),
                                item.value,
                                known=item.state not in {"missing", "unreadable"},
                            ),
                        }
                        for item in inputs.configuration
                    ),
                ],
                "credentials": [
                    {
                        "input": item.input,
                        "provider": item.provider,
                        "reference": item.reference,
                        "state": item.health,
                        "placeholder": item.placeholder,
                        "detail": item.detail,
                        "command": _command("set-credential", key, item.input),
                    }
                    for item in inputs.credentials
                ],
                **({"sign_in": signed[key].to_data()} if key in signed else {}),
                **({"reinstall": reinstall} if reinstall else {}),
            }
        )
        if lines:
            lines.append("")
        lines.append(describe_installation(key))
        if inputs.root:
            lines.append(f"  Root: {inputs.root}")
        for value in inputs.configuration:
            item = declared.get(value.input)
            if item is None:
                shown = "not set" if value.value is None else value.value
            else:
                shown = (
                    config_value_text(value.value, item.default, _empty_means(item)) or "(empty)"
                )
            lines.append(f"  {value.input} = {shown}")
            if not inputs.unfiled and (value.placeholder or value.value is None):
                lines.append(f"    set it: {_command('set', key, f'{value.input}=VALUE')}")
                # On its own line, so the command above stays one that can be copied.
                if item is not None and isinstance(item.rule, InputChoices):
                    lines.append(f"      {value.input}=VALUE ({choices_hint(item.rule)})")
        if reinstall:
            lines.append(
                f"  Values cannot be set in place (no configuration file): run {reinstall}"
            )
        for view in inputs.credentials:
            lines.append(
                f"  {view.input}: {credential_state(view)}"
                f" (in {view.provider}; aart-cli never reads or shows it)"
            )
            if view.placeholder or view.health != "present":
                lines.append(
                    f"    set it in a terminal: {_command('set-credential', key, view.input)}"
                )
        if key in signed:
            lines.append(f"  Sign-in: {sign_in_line(signed[key])}")
        if inputs.documentation:
            lines.append(f"  Documentation: {inputs.documentation}")
    _emit(
        request,
        {
            "schema_version": 1,
            "ok": True,
            "operation": "inputs.list",
            "installations": documents,
        },
        tuple(lines) or ("No installed artifact here has configuration values or credentials.",),
    )
    return _common.OK


def _sign_ins(request: Request, keys: frozenset[str]) -> dict[str, SignInView]:
    """Edge: the sign-in of each listed installation whose artifact keeps its own (§219)."""

    from .commands._configured_runtime import load_runtime_configuration

    runtime = load_runtime_configuration(request, content_required=False)
    if isinstance(runtime, Err):
        return {}
    return {
        view.installation: view
        for view in installation_sign_ins(runtime.value.paths.data_root, keys)
    }


def _accounts(request: Request, key: str):
    """Edge: the installation, as one of the artifacts that keep their own sign-in, or none."""

    from .commands._configured_runtime import load_runtime_configuration

    runtime = load_runtime_configuration(request, content_required=False)
    if isinstance(runtime, Err):
        return ()
    return installation_accounts(runtime.value.paths.data_root, frozenset({key}))


def _notice(update) -> tuple[str, ...]:
    return tuple(update.source.screens.notice)


def _rewrites_launcher(update) -> bool:
    """Whether the prepared change also rewrites the installation's launcher (D-550)."""

    plan = update.source.screens.lifecycle
    return plan is not None and any(item.component == "launcher" for item in plan.drift)


def _prepared(update, refusal: str) -> str:
    """The review digest a prepared action established, or the service's reason it did not."""

    digest = update.event.review_digest
    if update.event.kind is not ConsumerUiEventKind.ACTION_PREPARED or not digest:
        raise _Refusal(refusal, *_notice(update))
    return digest


def _confirmed(request: Request, digest: str, review: dict[str, object]) -> None:
    if request.expect is not None and request.expect != digest:
        raise _Refusal(
            f"the change differs from the one reviewed: expected {request.expect}, "
            f"recomputed {digest}",
            "re-read the review, then re-run --expect with its review_digest",
            review_digest=digest,
            review=review,
        )


def _executed(actions: LocalConsumerActions, action: ConsumerActionKind, digest: str):
    update = actions.handle(
        ConsumerUiCommand(ConsumerUiCommandKind.EXECUTE_ACTION, action=action, review_digest=digest)
    )
    if update.event.kind is not ConsumerUiEventKind.ACTION_RECORDED:
        raise _Refusal("nothing was changed", *_notice(update))
    return update


def _without_file(inputs: InstallationInputs, input_id: str) -> _Refusal:
    """Why a declared input cannot be set here, and the command that makes it settable (B-298)."""

    return _Refusal(
        f"{describe_installation(inputs.key)} was installed without a configuration file "
        "(by aart-cli 0.34 or older, with every value left empty), "
        f"so `{input_id}` cannot be set in place",
        "install it again over itself with this command (an update to a newer version, when "
        "there is one, works as well), then set the value",
        reinstall_command(inputs.key),
    )


def _set(request: Request, actions: LocalConsumerActions, inputs: InstallationInputs) -> int:
    key = inputs.key
    input_id, separator, value = (request.inputs_argument or "").partition("=")
    if not separator or not input_id:
        raise _Refusal("give the input and its value as INPUT=VALUE")
    if inputs.credential(input_id) is not None:
        # The value is not repeated, in this refusal or anywhere: it was meant to be a secret.
        raise _Refusal(
            f"{input_id} is a credential, and aart-cli never takes one as an argument",
            f"a person runs this in a terminal: {_command('set-credential', key, input_id)}",
        )
    held = [item for item in inputs.configuration if item.input == input_id]
    declared = next(
        (
            item
            for item in actions.declared_config_inputs().get(key, ())
            if item.id.value == input_id
        ),
        None,
    )
    if declared is not None and value != "":
        value = normalize_config_value(declared.rule, value)
    if declared is not None and inputs.unfiled:
        raise _without_file(inputs, input_id)
    files = actions.source().screens.configurations_for(key)
    # Any declared input can be set, whether or not the file holds it yet (D-550).
    if not held and (declared is None or not files):
        raise _Refusal(
            f"{describe_installation(key)} has no configuration input {input_id}",
            "aart-cli consume inputs list shows each installation and its inputs",
        )
    if declared is not None and value == "" and declared.required:
        raise _Refusal(f"{input_id} is required, so it cannot be set to empty")
    path = held[0].path if held else files[0].path
    before = held[0].value if held else None
    default = None if declared is None else declared.default
    empty_means = None if declared is None else _empty_means(declared)
    # Clearing what holds nothing is no change, and no mistake. An unread file holds who knows what.
    if (
        declared is not None
        and value == ""
        and all(item.value is None and item.state not in {"missing", "unreadable"} for item in held)
    ):
        message = f"Nothing changes: {already_empty_text(input_id, default, empty_means)}"
        _emit(
            request,
            {
                "schema_version": 1,
                "ok": True,
                "operation": "inputs.set",
                "finalized": False,
                "changed": False,
                "installation": key,
                "input": input_id,
                "from": None,
                "to": "",
                "path": path,
                "message": message,
            },
            (message,),
        )
        return _common.OK
    said_to = config_review_to(value, default, empty_means)
    update = actions.handle(
        ConsumerUiCommand(
            ConsumerUiCommandKind.PREPARE_ACTION,
            action=ConsumerActionKind.CONFIGURE,
            focus=key,
            config_answers=((input_id, value),),
            targets=tuple(dict.fromkeys(item.harness for item in held)) or (inputs.harness,),
        )
    )
    digest = _prepared(update, f"{input_id} cannot be changed to this value")
    rewritten = _rewrites_launcher(update)
    review: dict[str, object] = {
        "installation": key,
        "input": input_id,
        "from": before,
        "to": value,
        "path": path,
        "launcher_rewritten": rewritten,
    }
    accounts = _accounts(request, key)
    sign_in_review = change_review(accounts)
    if sign_in_review:
        review["sign_in_review"] = " ".join(sign_in_review)
    lines = (
        f"Change {input_id} of {describe_installation(key)}",
        f"  from: {config_review_from(before, default)}",
        f"  to:   {said_to}",
        f"  file: {path}",
        *(("  launcher: rewritten to read this input",) if rewritten else ()),
        *sign_in_review,
        f"review_digest: {digest}",
    )
    if not request.yes:
        _emit(
            request,
            {
                "schema_version": 1,
                "ok": True,
                "operation": "inputs.set",
                "finalized": False,
                "review_digest": digest,
                **review,
            },
            lines + ("Reviewed only; re-run with --yes to make this exact change.",),
        )
        return _common.OK
    _confirmed(request, digest, review)
    executed = _executed(actions, ConsumerActionKind.CONFIGURE, digest)
    # After the change, whatever it did to the sign-in: `status` is asked, and a status that does
    # not answer is said so. The change is recorded either way (D-559).
    checked, check_lines = change_check(accounts) if accounts else ([], ())
    _emit(
        request,
        {
            "schema_version": 1,
            "ok": True,
            "operation": "inputs.set",
            "finalized": True,
            "review_digest": digest,
            "recorded_at": executed.event.text,
            **review,
            **({"sign_in": checked[0]} if checked else {}),
        },
        (f"Changed {input_id} of {describe_installation(key)} to {said_to}.", *check_lines),
    )
    return _common.OK


def _set_credential(
    request: Request, actions: LocalConsumerActions, inputs: InstallationInputs
) -> int:
    key = inputs.key
    input_id = request.inputs_argument or ""
    if "=" in input_id:
        # Whatever followed the `=` was meant to be a secret, so none of it is repeated.
        raise _Refusal(
            "set-credential takes no value: the credential store asks for it on the terminal",
            f"a person runs this in a terminal: "
            f"{_command('set-credential', key, input_id.partition('=')[0])}",
        )
    credential = inputs.credential(input_id)
    if credential is None:
        if inputs.declares_configuration(input_id):
            raise _Refusal(
                f"{input_id} is ordinary configuration, not a credential",
                f"change it with: {_command('set', key, f'{input_id}=VALUE')}",
            )
        raise _Refusal(
            f"{describe_installation(key)} has no credential input {input_id}",
            "aart-cli consume inputs list shows each installation and its inputs",
        )
    setting = credential_setting(credential)
    if setting is None:
        raise _Refusal(
            f"{credential.provider} cannot say whether {input_id} is stored: {credential.detail}"
        )
    intent, action = setting
    update = actions.handle(
        ConsumerUiCommand(
            ConsumerUiCommandKind.PREPARE_ACTION, action=action, focus=credential.reference
        )
    )
    digest = _prepared(update, f"{input_id} cannot be {intent}d here")
    command = f"{_command('set-credential', key, input_id)} --yes --expect {digest}"
    review: dict[str, object] = {
        "installation": key,
        "input": input_id,
        "intent": intent,
        "provider": credential.provider,
        "state": credential.health,
        "placeholder": credential.placeholder,
    }
    lines = (
        f"{intent.title()} {input_id} of {describe_installation(key)} in {credential.provider}",
        f"  now: {credential_state(credential)}",
        f"  {credential.provider} asks for the value itself; "
        "aart-cli never reads, shows or keeps it.",
        f"review_digest: {digest}",
    )
    if not request.yes:
        _emit(
            request,
            {
                "schema_version": 1,
                "ok": True,
                "operation": "inputs.set-credential",
                "finalized": False,
                "review_digest": digest,
                "command": command,
                **review,
            },
            lines + ("Reviewed only. A person runs this in a terminal:", f"  {command}"),
        )
        return _common.OK
    _confirmed(request, digest, review)
    if not _terminal_present():
        # Refused before the store is touched: a replacement removes the old item first, so a
        # prompt nobody can answer would leave the credential absent.
        raise _Refusal(
            "setting a credential needs a terminal: the credential store asks for the value "
            "itself, and aart-cli never takes it",
            f"a person runs this in a terminal: {command}",
            command=command,
            review_digest=digest,
        )
    executed = _executed(actions, action, digest)
    after = installation_inputs(key, (), executed.source.screens.credentials_for(key)).credential(
        input_id
    )
    _emit(
        request,
        {
            "schema_version": 1,
            "ok": True,
            "operation": "inputs.set-credential",
            "finalized": True,
            "review_digest": digest,
            **review,
            "state": None if after is None else after.health,
            "placeholder": None if after is None else after.placeholder,
        },
        _notice(executed),
    )
    return _common.OK


__all__ = ["run"]
