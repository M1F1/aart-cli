"""Write and remove the artifact-usage hook in a harness's user configuration (§212).

Claude Code's hook is one entry in `~/.claude/settings.json`; opencode's is one plugin file in
`~/.config/opencode/plugins/`. Both are user-wide, because consent is given per harness rather than
per project. A settings file that is not JSON is refused and left exactly as it was.

Several aart-cli installations share those files, so a hook is written, refreshed or removed only by
the installation whose data root it names, or once that one is gone (D-556).
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from aart_cli.application.usage_recording import (
    OPENCODE_PLUGIN_MARK,
    ArtifactUsageView,
    HookOwner,
    UsageHook,
    claude_settings_with,
    claude_settings_without,
    claude_usage_hooks,
    gone_hook_removed_line,
    gone_hook_taken_line,
    hook_owner,
    opencode_plugin,
    opencode_plugin_hook,
    other_hook_line,
)
from aart_cli.domain.artifact_usage import USAGE_HARNESSES, installed_names, rank_usage
from aart_cli.domain.diagnostics import Diagnostic, DiagnosticCode, Severity
from aart_cli.domain.result import Err, Ok, Result

from . import usage_hook
from .activity_store import ActivityDatabase
from .receipt_store import LocalReceiptStore
from .telemetry_store import TelemetryOutbox

__all__ = [
    "HookChange",
    "USAGE_HOOK_UNWRITABLE",
    "harness_file",
    "read_artifact_usage",
    "reconcile_usage_hooks",
    "running_usage_hook",
    "set_usage_hook",
    "telemetry_endpoint",
    "usage_hooked",
]

USAGE_HOOK_UNWRITABLE = DiagnosticCode("usage-hook-unwritable")

_MAX_SETTINGS = 4 * 1024 * 1024


def _error(message: str) -> Err:
    return Err((Diagnostic(USAGE_HOOK_UNWRITABLE, Severity.ERROR, message),))


def harness_file(harness: str, *, user_home: str) -> str:
    """The one file turning usage on changes in this harness."""

    if harness == "claude":
        return str(Path(user_home) / ".claude" / "settings.json")
    if harness == "opencode":
        return str(Path(user_home) / ".config" / "opencode" / "plugins" / "aart-cli-usage.js")
    raise ValueError(f"artifact usage cannot be recorded in {harness}")


def running_usage_hook(harness: str, *, data_root: str) -> UsageHook:
    """The hook this aart-cli would install: its own interpreter and its own copy of the script."""

    return UsageHook(
        harness,
        sys.executable,
        str(Path(usage_hook.__file__).resolve()),
        os.path.abspath(data_root),
    )


def _read_settings(path: Path) -> Result[dict[str, object]]:
    try:
        if path.stat().st_size > _MAX_SETTINGS:
            return _error(f"{path} is too large to be settings; aart-cli changed nothing in it")
        document = json.loads(path.read_bytes().decode("utf-8"))
    except FileNotFoundError:
        return Ok({})
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        return _error(f"{path} is not readable JSON ({error}); aart-cli changed nothing in it")
    if not isinstance(document, dict):
        return _error(f"{path} does not hold a JSON object; aart-cli changed nothing in it")
    return Ok(document)


def _write(path: Path, content: bytes) -> Result[str]:
    stage: str | None = None
    try:
        mode = path.stat().st_mode & 0o777 if path.exists() else 0o600
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        descriptor, stage = tempfile.mkstemp(prefix=".aart-usage-", dir=path.parent)
        with os.fdopen(descriptor, "wb") as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(stage, path)
        stage = None
        return Ok(str(path))
    except OSError as error:
        return _error(f"cannot write {path}: {error}")
    finally:
        if stage is not None:
            try:
                os.unlink(stage)
            except OSError:
                pass


def _found_hooks(harness: str, *, user_home: str) -> tuple[UsageHook | None, ...]:
    """The usage hooks in this harness's user configuration now, of any installation."""

    path = Path(harness_file(harness, user_home=user_home))
    if harness == "claude":
        read = _read_settings(path)
        return claude_usage_hooks(read.value) if isinstance(read, Ok) else ()
    try:
        text = path.read_bytes().decode("utf-8", errors="replace")
    except OSError:
        return ()
    return (opencode_plugin_hook(text),) if text.startswith(OPENCODE_PLUGIN_MARK) else ()


def usage_hooked(harness: str, *, user_home: str) -> bool:
    """Whether this harness's user configuration runs an aart-cli usage hook now."""

    return bool(_found_hooks(harness, user_home=user_home))


def _gone(path: str) -> bool:
    """Only a path that is certainly not there; one that cannot be looked at is not gone."""

    try:
        os.stat(path)
    except (FileNotFoundError, NotADirectoryError):
        return True
    except OSError:
        return False
    return False


@dataclass(frozen=True, slots=True)
class _Owned:
    """The hooks in place, by whose they are to the installation at one data root."""

    own: tuple[UsageHook, ...]
    other: tuple[UsageHook | None, ...]
    gone: tuple[UsageHook, ...]


def _owned(harness: str, *, user_home: str, data_root: str) -> _Owned:
    own: list[UsageHook] = []
    other: list[UsageHook | None] = []
    gone: list[UsageHook] = []
    for hook in _found_hooks(harness, user_home=user_home):
        owner = hook_owner(
            hook, data_root=os.path.abspath(data_root), gone=_gone, canonical=os.path.realpath
        )
        if hook is None or owner is HookOwner.OTHER:
            other.append(hook)
        elif owner is HookOwner.OWN:
            own.append(hook)
        else:
            gone.append(hook)
    return _Owned(tuple(own), tuple(other), tuple(gone))


@dataclass(frozen=True, slots=True)
class HookChange:
    """What turning a harness's hook on or off did."""

    file: str
    #: What the person is told about another installation's hook.
    notices: tuple[str, ...] = ()
    #: Another installation's live hook is why the file does not say what was asked.
    left: bool = False


def set_usage_hook(
    harness: str, enabled: bool, *, user_home: str, data_root: str
) -> Result[HookChange]:
    """Add or remove this installation's usage hook; a file with nothing to change is not written.

    Another installation's hook is neither overwritten nor removed while it can still run (D-556).
    """

    if harness not in USAGE_HARNESSES:
        return _error(f"artifact usage cannot be recorded in {harness}")
    path = Path(harness_file(harness, user_home=user_home))
    found = _owned(harness, user_home=user_home, data_root=data_root)
    others = tuple(other_hook_line(harness, hook) for hook in found.other)
    if enabled and others:
        return Ok(HookChange(str(path), others, left=True))
    said = gone_hook_taken_line if enabled else gone_hook_removed_line
    change = HookChange(
        str(path), (*(said(harness, hook) for hook in found.gone), *others), left=bool(others)
    )
    if enabled:
        try:
            # What tells another installation that this one is still here.
            os.makedirs(os.path.abspath(data_root), mode=0o700, exist_ok=True)
        except OSError as error:
            return _error(f"cannot create {data_root}: {error}")
    if harness == "claude":
        read = _read_settings(path)
        if isinstance(read, Err):
            return read
        try:
            document = (
                claude_settings_with(read.value, running_usage_hook(harness, data_root=data_root))
                if enabled
                else claude_settings_without(read.value, keeping=found.other)
            )
        except ValueError as error:
            return _error(f"{path}: {error}; aart-cli changed nothing in it")
        if document == read.value:
            return Ok(change)
        written = _write(path, (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode())
        return written if isinstance(written, Err) else Ok(change)
    if enabled:
        plugin = opencode_plugin(running_usage_hook(harness, data_root=data_root)).encode("utf-8")
        # OpenCode 2 watches this file and reloads the plugin in open sessions when it is written.
        try:
            if path.read_bytes() == plugin:
                return Ok(change)
        except OSError:
            pass
        written = _write(path, plugin)
        return written if isinstance(written, Err) else Ok(change)
    if others or not path.exists():
        return Ok(change)
    if not usage_hooked(harness, user_home=user_home):
        return _error(f"{path} was not written by aart-cli; aart-cli leaves it in place")
    try:
        path.unlink()
    except OSError as error:
        return _error(f"cannot remove {path}: {error}")
    return Ok(change)


def read_artifact_usage(*, data_root: str, user_home: str) -> ArtifactUsageView:
    """Where usage is kept, which hooks are in place, and the ranking against what is installed.

    Never raises and never stops a screen: what cannot be read ranks nothing.
    """

    state = str(Path(data_root) / "state")
    database = ActivityDatabase(state)
    files = tuple(
        (harness, harness_file(harness, user_home=user_home)) for harness in USAGE_HARNESSES
    )
    owned = {
        harness: _owned(harness, user_home=user_home, data_root=data_root)
        for harness in USAGE_HARNESSES
    }
    hooked = tuple(harness for harness, found in owned.items() if found.own)
    notices = tuple(
        (harness, other_hook_line(harness, found.other[0]))
        for harness, found in owned.items()
        if found.other
    )
    ranking: tuple = ()
    try:
        counts = database.usage_counts()
        installed = LocalReceiptStore(state).installations()
        if isinstance(counts, Ok) and counts.value:
            records = installed.value if isinstance(installed, Ok) else ()
            ranking = rank_usage(counts.value, installed_names(records))
    except Exception:  # noqa: BLE001 -- a ranking is never what stops a screen
        ranking = ()
    return ArtifactUsageView(
        database.path,
        files,
        hooked,
        ranking,
        telemetry_endpoint=telemetry_endpoint(data_root),
        notices=notices,
    )


def telemetry_endpoint(data_root: str) -> str:
    """Where telemetry sends uses, or empty while it is off or cannot be read; never raises."""

    try:
        setting = TelemetryOutbox(str(Path(data_root) / "state")).setting()
    except Exception:  # noqa: BLE001 -- a disclosure is never what stops a screen
        return ""
    if isinstance(setting, Ok) and setting.value is not None and setting.value.enabled:
        return setting.value.endpoint
    return ""


def harness_present(harness: str, *, user_home: str) -> bool:
    """Whether this harness keeps user configuration here, so it is one a hook can go into."""

    directory = Path(harness_file(harness, user_home=user_home)).parent
    if harness == "opencode":
        directory = directory.parent
    return directory.is_dir()


def reconcile_usage_hooks(
    recorded: tuple[str, ...],
    *,
    user_home: str,
    data_root: str,
    say: Callable[[str], None] = lambda line: None,
) -> tuple[str, ...]:
    """Each detected harness in `recorded` hooked; the harnesses newly recording for this one.

    A harness not recorded loses the hook; a harness that is not on this machine is left alone, so
    no configuration directory is created for a harness nobody installed. `say` is given what the
    person is told about another installation's hook (D-556).
    """

    added = []
    for harness in USAGE_HARNESSES:
        enabled = harness in recorded
        present = harness_present if enabled else usage_hooked
        if not present(harness, user_home=user_home):
            continue
        before = bool(_owned(harness, user_home=user_home, data_root=data_root).own)
        changed = set_usage_hook(harness, enabled, user_home=user_home, data_root=data_root)
        if isinstance(changed, Err):
            continue
        for line in changed.value.notices:
            say(line)
        if enabled and not before and not changed.value.left:
            added.append(harness)
    return tuple(added)
