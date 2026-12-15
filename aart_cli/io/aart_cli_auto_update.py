"""The edges of automatic aart-cli updating: the lock, the installer, the check, the exec (§211).

Everything that decides is `application/aart_cli_update.py`. What is here touches the machine, and
every part of it ends in a value rather than an exception, so a failure never stops the command
that asked for it (D-562).
"""

from __future__ import annotations

import contextlib
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path

from aart_cli.application.aart_cli_update import (
    AutoUpdateState,
    state_from_bytes,
    state_to_bytes,
)
from aart_cli.configuration.policy import EffectiveConfiguration
from aart_cli.domain.result import Err, Ok
from aart_cli.protocol.semver import SemVer, parse_semver
from aart_cli.store.model import StoreLockRequest

__all__ = [
    "acquire_update_lock",
    "installed_version",
    "read_update_state",
    "refresh_registry",
    "reexec",
    "run_installer",
    "write_update_state",
]

_VERSION_LINE = re.compile(r"aart-cli (?P<version>\S+)")
_CHECK_TIMEOUT_SECONDS = 30
#: How long a second terminal waits for the first one's update before it runs the old version.
LOCK_WAIT_SECONDS = 5.0
#: An update that has held the lock longer than its own timeout and the check is not running.
_LOCK_STALE_SECONDS = 300


def _state_file(data_root: str) -> Path:
    return Path(data_root) / "state" / "aart-cli-auto-update.json"


def read_update_state(data_root: str) -> AutoUpdateState:
    try:
        return state_from_bytes(_state_file(data_root).read_bytes())
    except OSError:
        return AutoUpdateState()


def write_update_state(data_root: str, state: AutoUpdateState) -> bool:
    """Keep the state atomically; an unwritable home is no reason to stop anything."""

    path = _state_file(data_root)
    stage: str | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        descriptor, stage = tempfile.mkstemp(prefix=".aart-update-", dir=path.parent)
        with os.fdopen(descriptor, "wb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(state_to_bytes(state))
        os.replace(stage, path)
        stage = None
        return True
    except OSError:
        return False
    finally:
        if stage is not None:
            with contextlib.suppress(OSError):
                os.unlink(stage)


@contextlib.contextmanager
def acquire_update_lock(
    data_root: str, *, wait_seconds: float = LOCK_WAIT_SECONDS
) -> Iterator[bool]:
    """Hold the update lock for the block, yielding whether it was got within `wait_seconds`."""

    from aart_cli.io.store_lock import acquire_store_lock, release_store_lock

    try:
        got = acquire_store_lock(
            StoreLockRequest(
                os.path.normpath(str(Path(data_root) / "state" / "aart-cli-update.lock")),
                wait_seconds,
                _LOCK_STALE_SECONDS,
            )
        )
    except Exception:  # noqa: BLE001 -- not getting the lock is a reason to skip, never to stop
        yield False
        return
    if isinstance(got, Err):
        yield False
        return
    try:
        yield True
    finally:
        with contextlib.suppress(Exception):
            release_store_lock(got.value)


def run_installer(argv: Sequence[str], timeout_seconds: int) -> str | None:
    """Run the installer's one command and return why it failed, or `None` when it did not.

    An argv list and no shell. It gets no terminal to ask for a sign-in on and is its own session,
    so a prompt fails instead of waiting; its output is kept from the person's streams.
    """

    environment = dict(os.environ)
    environment["GIT_TERMINAL_PROMPT"] = "0"
    environment["PIP_NO_INPUT"] = "1"
    try:
        done = subprocess.run(  # noqa: S603 -- argv from the Registry's route, never a shell
            list(argv),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=environment,
            timeout=timeout_seconds,
            start_new_session=True,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return f"the installer did not finish in {timeout_seconds} seconds"
    except FileNotFoundError:
        return f"{argv[0]} is not installed here"
    except OSError as error:
        return f"{argv[0]} could not run ({error.strerror or type(error).__name__})"
    if done.returncode != 0:
        return f"the installer exited with {done.returncode}"
    return None


def installed_version(python: str) -> SemVer | None:
    """The version `<python> -m aart_cli --version` now says, or `None` when it says none."""

    try:
        done = subprocess.run(  # noqa: S603
            [python, "-m", "aart_cli", "--version"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=_CHECK_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    found = _VERSION_LINE.search(done.stdout) if done.returncode == 0 else None
    if found is None:
        return None
    parsed = parse_semver(found["version"])
    return parsed.value if isinstance(parsed, Ok) else None


def reexec(args: Sequence[str], python: str, guard: Mapping[str, str]) -> None:
    """Start this command again on the aart-cli now installed, in this process.

    The entry point the person used when it is still an executable file, else the interpreter's
    own `-m aart_cli`. `guard` is put in the environment first, so the new process knows it was
    started by an update. Returns only if it could not (the caller then runs the old version).
    """

    os.environ.update(guard)
    entry = sys.argv[0] if sys.argv else ""
    if entry and not entry.endswith(".py") and os.path.isfile(entry) and os.access(entry, os.X_OK):
        os.execv(entry, [entry, *args])  # noqa: S606
    os.execv(python, [python, "-m", "aart_cli", *args])  # noqa: S606


def refresh_registry(
    effective: EffectiveConfiguration, alias: str, *, data_root: str, timeout_seconds: int
) -> bool:
    """Refresh the pointer and snapshot of one Registry as `consume registry sync` does, quickly.

    Silent on any failure: the last good snapshot stays, and the pin is read from it.
    """

    from aart_cli.io.source_runtime import sync_configured_source

    for configured in effective.configuration.sources:
        if str(configured.alias) != alias or not configured.enabled or not configured.is_registry:
            continue
        try:
            synced = sync_configured_source(
                configured,
                data_root=data_root,
                timeout_seconds=timeout_seconds,
                lock_timeout_seconds=1.0,
            )
        except Exception:  # noqa: BLE001
            return False
        return not isinstance(synced, Err)
    return False
