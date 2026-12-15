"""Explicit local AART executable replacement; index publication remains out of scope.

`--how` only reads: it says how the Registry's newer aart-cli is installed here (§211) and runs
nothing, so the replacement itself still comes from one explicit local input.
"""

from __future__ import annotations

import os
import re
import shlex
import stat
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal

from aart_cli.command_outcome import ERROR, OK
from aart_cli.domain.diagnostics import Diagnostic, DiagnosticCode, Severity
from aart_cli.domain.result import Err, Ok, Result
from aart_cli.model import Request

UPGRADE_INVALID = DiagnosticCode("upgrade-invalid")
_WHEEL_NAME_RE = re.compile(
    r"^aart_cli-[0-9]+\.[0-9]+\.[0-9]+(?:(?:a|b|rc)[0-9]+)?(?:\+[a-z0-9]+(?:\.[a-z0-9]+)*)?"
    r"-py3-none-any\.whl$"
)


@dataclass(frozen=True, slots=True)
class UpgradePlan:
    source_kind: Literal["wheel", "editable"]
    source_path: str
    argv: tuple[str, ...]

    def __post_init__(self) -> None:
        if (
            self.source_kind not in {"wheel", "editable"}
            or not os.path.isabs(self.source_path)
            or os.path.normpath(self.source_path) != self.source_path
            or len(self.argv) < 8
            or self.argv[0] != os.path.abspath(sys.executable)
            or self.argv[1:4] != ("-m", "pip", "install")
            or "--no-index" not in self.argv
            or "--no-deps" not in self.argv
            or any(option in self.argv for option in ("--index-url", "--extra-index-url"))
            or self.argv[-1] != self.source_path
        ):
            raise ValueError("upgrade plan is not an explicit index-free local install")


UpgradeRunner = Callable[[tuple[str, ...]], int]


def _error(message: str, *remediation: str) -> Err:
    return Err(
        (
            Diagnostic(
                UPGRADE_INVALID,
                Severity.ERROR,
                message,
                remediation=remediation,
            ),
        )
    )


def _real_regular_file(path: str) -> bool:
    try:
        return stat.S_ISREG(os.lstat(path).st_mode)
    except OSError:
        return False


def _real_directory(path: str) -> bool:
    try:
        return stat.S_ISDIR(os.lstat(path).st_mode)
    except OSError:
        return False


def plan_upgrade(
    executable: str,
    *,
    wheel: str | None,
    source_checkout: str | None,
) -> Result[UpgradePlan]:
    """Validate one explicit local candidate and return fixed, index-free pip argv."""

    if (wheel is None) == (source_checkout is None):
        return _error(
            "choose exactly one local AART upgrade source",
            "pass --wheel FILE or --source-checkout DIR",
        )
    python = os.path.abspath(executable)
    if executable != sys.executable or not os.path.isfile(python):
        return _error("current Python executable is not a regular file")
    argv: tuple[str, ...]
    if wheel is not None:
        path = os.path.abspath(wheel)
        if not _real_regular_file(path) or _WHEEL_NAME_RE.fullmatch(Path(path).name) is None:
            return _error(
                "local wheel must be a real aart_cli-<version>-py3-none-any.whl file",
                "build one with make wheel, then pass its exact path",
            )
        argv = (
            python,
            "-m",
            "pip",
            "install",
            "--no-index",
            "--no-deps",
            "--force-reinstall",
            path,
        )
        try:
            return Ok(UpgradePlan("wheel", path, argv))
        except ValueError as error:
            return _error(str(error))
    assert source_checkout is not None
    path = os.path.abspath(source_checkout)
    if (
        not _real_directory(path)
        or not _real_directory(os.path.join(path, "aart_cli"))
        or not _real_regular_file(os.path.join(path, "pyproject.toml"))
    ):
        return _error(
            "editable upgrade source must be a real AART checkout",
            "pass a directory containing pyproject.toml and aart_cli/",
        )
    argv = (
        python,
        "-m",
        "pip",
        "install",
        "--no-index",
        "--no-deps",
        "--no-build-isolation",
        "--force-reinstall",
        "--editable",
        path,
    )
    try:
        return Ok(UpgradePlan("editable", path, argv))
    except ValueError as error:
        return _error(str(error))


def _default_runner(argv: tuple[str, ...]) -> int:
    return subprocess.run(argv, check=False).returncode


def _newer_aart_cli(user_home: str | None):
    """The newer aart-cli a connected Registry runs, read from the synced snapshots, else `None`."""

    from aart_cli.commands._configured_runtime import load_runtime_configuration
    from aart_cli.io.aart_cli_pins import read_aart_cli_update

    runtime = load_runtime_configuration(
        Request(command="upgrade", user_home=user_home), content_required=False
    )
    if isinstance(runtime, Err):
        return None
    return read_aart_cli_update(
        runtime.value.loaded.effective, data_root=runtime.value.paths.data_root
    )


def announce_newer_aart_cli(write: Callable[[str], None], *, user_home: str | None) -> None:
    """Say in one line that a Registry runs a newer aart-cli, for a `consume` command's stderr.

    Advice may not stop a command, so a defect in finding out says nothing.
    """

    try:
        update = _newer_aart_cli(user_home)
    except Exception:
        return
    if update is not None:
        write(
            f"aart-cli {update.available} is available (Registry {update.registry} runs it; "
            f"this is {update.current}). Run `aart-cli upgrade --how` to see how to install it."
        )


def _how(user_home: str | None) -> int:
    from aart_cli.application.aart_cli_update import upgrade_guidance
    from aart_cli.io import aart_cli_pins

    update = _newer_aart_cli(user_home)
    if update is None:
        # The version the comparison was made against, so the sentence and the check agree.
        running = aart_cli_pins.running_aart_cli().version
        print(f"No connected Registry runs an aart-cli newer than {running}.")
        return OK
    for line in upgrade_guidance(update):
        print(line)
    return OK


def _auto_update(request: Request) -> int:
    """Keep the person's choice about updating aart-cli to a Registry's pin, in Settings (D-562)."""

    from dataclasses import replace

    from aart_cli.commands._configured_runtime import load_runtime_configuration
    from aart_cli.io.consumer_settings import read_consumer_settings, write_consumer_settings

    runtime = load_runtime_configuration(request, content_required=False)
    if isinstance(runtime, Err):
        print(f"error: {runtime.diagnostics[0].message}")
        return ERROR
    root = runtime.value.paths.data_root
    settings = read_consumer_settings(root)
    if isinstance(settings, Err):
        print(f"error: {settings.diagnostics[0].message}")
        return ERROR
    on = request.upgrade_auto_update == "on"
    written = write_consumer_settings(
        replace(settings.value, auto_update_aart_cli=on), data_root=root
    )
    if isinstance(written, Err):
        print(f"error: {written.diagnostics[0].message}")
        return ERROR
    if on:
        # Asking for it again is asking for it now: a failed attempt's wait is over (D-564).
        from aart_cli.application.aart_cli_update import clear_wait
        from aart_cli.io.aart_cli_auto_update import read_update_state, write_update_state

        write_update_state(root, clear_wait(read_update_state(root)))
    print(
        "Updating aart-cli automatically: "
        + (
            "on, where a Registry asks for it. Kept in Settings, which changes it too."
            if on
            else "off. Kept in Settings, which changes it too."
        )
    )
    return OK


def run(request: Request, *, runner: UpgradeRunner | None = None) -> int:
    """Review or apply an explicit local replacement; never discover or contact an index."""

    if request.upgrade_auto_update:
        return _auto_update(request)
    if request.upgrade_how:
        return _how(request.user_home)
    planned = plan_upgrade(
        sys.executable,
        wheel=request.upgrade_wheel,
        source_checkout=request.upgrade_source_checkout,
    )
    if isinstance(planned, Err):
        for diagnostic in planned.diagnostics:
            print(f"error: {diagnostic.message}")
            for remediation in diagnostic.remediation:
                print(f"  remediation: {remediation}")
        return ERROR
    print(shlex.join(planned.value.argv))
    if request.dry_run:
        return OK
    execute = _default_runner if runner is None else runner
    return OK if execute(planned.value.argv) == 0 else ERROR


__all__ = ["UpgradePlan", "announce_newer_aart_cli", "plan_upgrade", "run"]
