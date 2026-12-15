"""Update aart-cli to the version its Registry pins, before the command runs (§211, D-562).

The composition root of the one case in which aart-cli runs an installer itself. What is decided is
`decide_auto_update`; the lock, the installer, the check, the refresh and the exec are edges handed
in as `Edges`. Nothing here raises or writes to stdout: whatever fails is one line on stderr, and
the command runs on the version it was started with.
"""

from __future__ import annotations

import contextlib
import os
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import ContextManager

from aart_cli.application.aart_cli_update import (
    DOCTOR_HINT,
    GUARD_VARIABLE,
    INSTALL_TIMEOUT_SECONDS,
    NO_AUTO_UPDATE_VARIABLE,
    REFRESH_TIMEOUT_SECONDS,
    SKIPPED_COMMANDS,
    AutoUpdateDecision,
    AutoUpdateReason,
    AutoUpdateState,
    LastResult,
    decide_auto_update,
    failure_line,
    refresh_due,
    still_old_line,
    updating_line,
)
from aart_cli.configuration.policy import EffectiveConfiguration
from aart_cli.domain.result import Err
from aart_cli.io import aart_cli_auto_update as store
from aart_cli.io import aart_cli_pins as pins
from aart_cli.model import Request
from aart_cli.protocol.semver import SemVer, parse_semver

__all__ = ["Edges", "default_edges", "run"]


@dataclass(frozen=True, slots=True)
class Edges:
    """Everything that touches the machine, so a test can stand in for each."""

    #: Run the installer's argv with a timeout; why it failed, or `None`.
    install: Callable[[Sequence[str], int], str | None]
    #: The version `<python> -m aart_cli --version` says, or `None`.
    version: Callable[[str], SemVer | None]
    #: Hold the update lock for the block; whether it was got.
    lock: Callable[[str], ContextManager[bool]]
    #: Refresh one Registry's pointer and snapshot, with a timeout in seconds.
    refresh: Callable[[EffectiveConfiguration, str, str, int], bool]
    #: Start the command again on the new aart-cli; returns only when it could not.
    reexec: Callable[[Sequence[str], str, Mapping[str, str]], None]
    now: Callable[[], float]
    say: Callable[[str], None]


def _say(line: str) -> None:
    print(line, file=sys.stderr)


def default_edges() -> Edges:
    io = store

    def refresh(
        effective: EffectiveConfiguration, alias: str, data_root: str, seconds: int
    ) -> bool:
        return io.refresh_registry(effective, alias, data_root=data_root, timeout_seconds=seconds)

    return Edges(
        io.run_installer,
        io.installed_version,
        io.acquire_update_lock,
        refresh,
        io.reexec,
        time.time,
        _say,
    )


def run(
    command: str | None,
    args: Sequence[str],
    *,
    user_home: str | None = None,
    env: Mapping[str, str] | None = None,
    edges: Edges | None = None,
) -> None:
    """Update aart-cli first when its Registry asks for it and nothing says no.

    `command` is the command about to run, `None` for the bare terminal interface, and `args` the
    arguments it was started with, which the new aart-cli is started with again. Returns when the
    command is to run on this version; it does not return when it has been started on a new one.
    """

    environment = os.environ if env is None else env
    # Nothing is read for a command or a person that has already said no.
    if (
        command in SKIPPED_COMMANDS
        or environment.get(NO_AUTO_UPDATE_VARIABLE)
        or environment.get("CI")
    ):
        return
    try:
        _run(
            command, list(args), user_home, environment, default_edges() if edges is None else edges
        )
    except Exception:  # noqa: BLE001 -- failing to update never stops the command (D-562)
        return


def _run(
    command: str | None,
    args: list[str],
    user_home: str | None,
    environment: Mapping[str, str],
    edges: Edges,
) -> None:
    from aart_cli.commands._configured_runtime import load_runtime_configuration

    runtime = load_runtime_configuration(
        Request(command="upgrade", user_home=user_home), content_required=False
    )
    if isinstance(runtime, Err):
        return
    data_root = runtime.value.paths.data_root
    effective = runtime.value.loaded.effective
    running = pins.running_aart_cli()
    facts = pins.auto_update_facts(command, pins.person_allows_auto_update(data_root), environment)
    default_alias = pins.default_registry_alias()

    def decide() -> AutoUpdateDecision:
        return decide_auto_update(
            pins.read_registry_pins(effective, data_root=data_root),
            running,
            facts,
            default_alias=default_alias,
            last=store.read_update_state(data_root).last,
            now=int(edges.now()),
        )

    decision = decide()
    if decision.reason in (
        AutoUpdateReason.READY,
        AutoUpdateReason.UP_TO_DATE,
        AutoUpdateReason.WAITING,
    ):
        # The pin is the last sync's; at most once a day the governing Registry's is refreshed.
        state = store.read_update_state(data_root)
        moment = int(edges.now())
        if refresh_due(state, decision.registry, moment):
            edges.refresh(effective, decision.registry, data_root, REFRESH_TIMEOUT_SECONDS)
            store.write_update_state(
                data_root,
                replace(state, refreshed={**state.refreshed, decision.registry: moment}),
            )
            decision = decide()
    if decision.reason is AutoUpdateReason.GUARD:
        edges.say(still_old_line(decision, decision.current))
        _keep(data_root, edges, "still-old", decision)
        return
    if not decision.update:
        return
    _update(decision, args, user_home, data_root, running.python, edges)


def _keep(
    data_root: str, edges: Edges, outcome: str, decision: AutoUpdateDecision, detail: str = ""
) -> None:
    """Remember the last result, for screen 30; never a reason to stop."""

    with contextlib.suppress(Exception):
        current: AutoUpdateState = store.read_update_state(data_root)
        last = LastResult(int(edges.now()), outcome, decision.current, decision.available, detail)
        store.write_update_state(data_root, replace(current, last=last))


def _journal(user_home: str | None) -> None:
    """Note the failure in the report journal the way a failed command is, without a message."""

    with contextlib.suppress(Exception):
        from aart_cli.commands.report import record_in_application_home

        record_in_application_home(
            user_home, "error", "auto-update", diagnostics=("aart-cli-auto-update-failed",)
        )


def _update(
    decision: AutoUpdateDecision,
    args: list[str],
    user_home: str | None,
    data_root: str,
    python: str,
    edges: Edges,
) -> None:
    parsed = parse_semver(decision.available)
    if isinstance(parsed, Err):
        return
    target = parsed.value

    def failed(reason: str) -> None:
        edges.say(failure_line(decision, reason))
        _keep(data_root, edges, "failed", decision, reason)
        _journal(user_home)

    with edges.lock(data_root) as got:
        if not got:
            failed("another aart-cli is updating it")
            return
        # The one that held the lock may have made the update already.
        installed = edges.version(python)
        if installed is None or installed < target:
            edges.say(updating_line(decision))
            failure = edges.install(decision.argv, INSTALL_TIMEOUT_SECONDS)
            if failure is not None:
                failed(failure)
                return
            installed = edges.version(python)
            if installed is None:
                failed("the new aart-cli did not say its version")
                return
            if installed < target:
                failed(f"it is still {installed} after the installer finished")
                return
            edges.say(DOCTOR_HINT)
        _keep(data_root, edges, "updated", decision)
    # The lock is let go before the command starts again, which may take as long as it likes.
    try:
        edges.reexec(args, python, {GUARD_VARIABLE: decision.available})
    except OSError as error:
        failed(f"the new aart-cli could not be started ({error.strerror or type(error).__name__})")
