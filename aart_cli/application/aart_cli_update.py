"""Whether a connected Registry runs a newer aart-cli, and how this one is upgraded to it (§211).

A Registry pins the aart-cli its CI runs in `.aart-cli-version`. It may also commit
`.aart-cli-source`, which says where its organisation gets aart-cli from in the names of the CI's
own variables, so the commands offered here are the route that deployment already uses rather than
one that does not work everywhere. Everything here is pure: the pins, the file and how this aart-cli
was installed are read elsewhere and handed in.
"""

from __future__ import annotations

import json
import re
import shlex
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from aart_cli.domain.diagnostics import Diagnostic, DiagnosticCode, Severity
from aart_cli.domain.result import Err, Ok, Result
from aart_cli.protocol.semver import SemVer, parse_semver

__all__ = [
    "AART_CLI_SOURCE_INVALID",
    "AUTO_UPDATE_NAME",
    "DOCTOR_HINT",
    "GUARD_VARIABLE",
    "INSTALLER_MARKS",
    "INSTALL_TIMEOUT_SECONDS",
    "NO_AUTO_UPDATE_VARIABLE",
    "REFRESH_EVERY_SECONDS",
    "REFRESH_TIMEOUT_SECONDS",
    "RETRY_AFTER_FAILURE_SECONDS",
    "SKIPPED_COMMANDS",
    "SOURCE_NAMES",
    "AartCliUpdate",
    "AutoUpdateDecision",
    "AutoUpdateFacts",
    "AutoUpdateReason",
    "AutoUpdateState",
    "Installer",
    "LastResult",
    "RegistryPin",
    "RunningAartCli",
    "UpdateStep",
    "aart_cli_update",
    "auto_update_status",
    "clear_wait",
    "decide_auto_update",
    "detect_installer",
    "failure_line",
    "governing_pin",
    "governing_registry",
    "refresh_due",
    "retry_at",
    "state_from_bytes",
    "state_to_bytes",
    "still_old_line",
    "updating_line",
    "parse_aart_cli_source",
    "upgrade_guidance",
    "upgrade_headline",
    "upgrade_steps",
]

AART_CLI_SOURCE_INVALID = DiagnosticCode("aart-cli-source-invalid")

#: The Registry CI's own variables, in the order its "Provide AART" step tries them (§211).
SOURCE_NAMES = (
    "AART_CLI_PIP_INDEX_URL",
    "AART_CLI_PACKAGE",
    "AART_CLI_WHEEL_URL",
    "AART_CLI_TOOL_PATH",
    "AART_CLI_TOOL_URL",
    "AART_CLI_REPOSITORY",
    # Not a CI variable: the Registry's own word that the people running its aart-cli may have it
    # updated to its pin on their own (§211, D-562).
    "AART_CLI_AUTO_UPDATE",
)
AUTO_UPDATE_NAME = "AART_CLI_AUTO_UPDATE"
#: What the CI step installs a package from when no index is named.
DEFAULT_INDEX = "https://pypi.org/simple"
_NAME = re.compile(r"[A-Z][A-Z0-9_]*")
# A user name or password before `@` in any address a value carries, where it starts or inside a
# requirement such as `aart-cli @ https://...`.
_USERINFO = re.compile(r"([A-Za-z][A-Za-z0-9+.-]*)://([^/\s?#]*)@")
_SCP = re.compile(r"(?P<user>[^@/\s:]+)@(?P<host>[^/\s:]+):(?P<path>.+)")
#: A Registry origin as a URL: its scheme and the authority the repository is placed beside.
_ORIGIN = re.compile(r"(?P<scheme>https?|ssh)://(?P<netloc>[^/?#\s]+)(?:[/?#]\S*)?", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class RegistryPin:
    """What one connected Registry's current snapshot says about aart-cli."""

    alias: str
    #: `.aart-cli-version` as committed; empty when the snapshot has none.
    pin: str
    #: Where the Registry was connected from, which names the host `AART_CLI_REPOSITORY` is on.
    origin: str
    #: `.aart-cli-source` as committed, or `None` when the Registry has none.
    source: bytes | None = None


class Installer(str, Enum):
    PIP = "pip"
    PIPX = "pipx"
    UV = "uv"
    EDITABLE = "editable"


@dataclass(frozen=True, slots=True)
class RunningAartCli:
    version: SemVer
    #: The interpreter running aart-cli, which a pip install has to use.
    python: str
    installer: Installer
    #: The Git checkout an editable install runs from; empty for any other.
    checkout: str = ""


@dataclass(frozen=True, slots=True)
class UpdateStep:
    """One thing to do: what it is in prose, then the commands for it, bare and copyable."""

    says: str
    commands: tuple[str, ...] = ()
    #: The command a person would run, as the argv it is run with, or empty when there is none to
    #: run: `commands[0]` is `shlex.join(argv)` (D-562).
    argv: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class AartCliUpdate:
    current: str
    available: str
    registry: str
    installer: Installer
    steps: tuple[UpdateStep, ...]


#: What pipx and uv each leave at the root of the environment they install a tool into.
INSTALLER_MARKS = {"pipx_metadata.json": Installer.PIPX, "uv-receipt.toml": Installer.UV}


def detect_installer(prefix: str, checkout: str, marks: frozenset[str] = frozenset()) -> Installer:
    """How this aart-cli was installed, from where its environment and its code live.

    A checkout wins: the code runs from it whatever environment it was installed into, and moving
    the checkout is what upgrades it. Then the file pipx or uv left in the environment (`marks`),
    since `PIPX_HOME` and `UV_TOOL_DIR` put it anywhere; then their default paths.
    """

    if checkout:
        return Installer.EDITABLE
    for mark, installer in INSTALLER_MARKS.items():
        if mark in marks:
            return installer
    where = prefix.replace("\\", "/").rstrip("/") + "/"
    if "/pipx/venvs/aart-cli/" in where:
        return Installer.PIPX
    if "/uv/tools/aart-cli/" in where:
        return Installer.UV
    return Installer.PIP


def _read_pin(raw: str) -> SemVer | None:
    # The CI reads the file with `tr -d ' \t\r\n'`, so whitespace anywhere is not part of it.
    parsed = parse_semver(re.sub(r"[ \t\r\n]", "", raw))
    return parsed.value if isinstance(parsed, Ok) else None


def governing_registry(
    pins: tuple[RegistryPin, ...], *, default_alias: str
) -> tuple[RegistryPin, SemVer] | None:
    """The pin that says which aart-cli this person should run, whatever they run now.

    The default Registry's pin governs when it is connected and readable; otherwise the highest,
    and the first alias among equal pins (INV-316).
    """

    readable = sorted(
        ((pin, version) for pin in pins if (version := _read_pin(pin.pin)) is not None),
        key=lambda item: item[0].alias,
    )
    default = [item for item in readable if default_alias and item[0].alias == default_alias]
    if default:
        chosen = default[0]
    elif readable:
        chosen = max(readable, key=lambda item: item[1])
    else:
        return None
    return chosen


def governing_pin(
    pins: tuple[RegistryPin, ...], running: SemVer, *, default_alias: str
) -> tuple[RegistryPin, SemVer] | None:
    """The governing pin, if it is newer than this aart-cli (INV-316)."""

    chosen = governing_registry(pins, default_alias=default_alias)
    return chosen if chosen is not None and chosen[1] > running else None


def _refused(message: str) -> Err:
    return Err((Diagnostic(AART_CLI_SOURCE_INVALID, Severity.ERROR, message),))


def parse_aart_cli_source(raw: bytes) -> Result[dict[str, str]]:
    """Read `.aart-cli-source`, or say why the whole file is refused (INV-317).

    Nothing a refused file says is used: a half-read route could send a person to an address the
    maintainers did not mean. A reason never repeats a value, since the value may be what was
    wrong with it.
    """

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return _refused(".aart-cli-source is not UTF-8 text")
    values: dict[str, str] = {}
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        name, equals, value = stripped.partition("=")
        name, value = name.strip(), value.strip()
        if not equals or _NAME.fullmatch(name) is None:
            return _refused(f".aart-cli-source line {number} is not NAME=value")
        if name not in SOURCE_NAMES:
            return _refused(f".aart-cli-source line {number} names {name}, which it cannot set")
        if name in values:
            return _refused(f".aart-cli-source sets {name} twice")
        if any(ord(character) < 32 or ord(character) == 127 for character in value):
            return _refused(f".aart-cli-source {name} holds a control character")
        if '"' in value or "'" in value:
            return _refused(f".aart-cli-source {name} is quoted; write the value without quotes")
        if name == AUTO_UPDATE_NAME and value != "1":
            return _refused(f".aart-cli-source {AUTO_UPDATE_NAME} is 1, or it is not written")
        for scheme, userinfo in _USERINFO.findall(value):
            if ":" in userinfo or scheme.lower().removeprefix("git+") in {"http", "https"}:
                return _refused(
                    f".aart-cli-source {name} carries a credential in its address; a sign-in "
                    "belongs to the person's package manager or Git, never to the Registry"
                )
        values[name] = value
    return Ok(values)


def _pip_git(url: str, tag: str) -> str:
    """A Git address as pip, pipx and uv read it, at the tag."""

    if url.startswith("git+"):
        return f"{url}@{tag}"
    scp = _SCP.fullmatch(url)
    if scp is not None and "://" not in url:
        return f"git+ssh://{scp['user']}@{scp['host']}/{scp['path']}@{tag}"
    return f"git+{url}@{tag}"


def _repository_url(origin: str, repository: str) -> str | None:
    """`owner/name` on the Registry's own host, as the CI's `github.server_url` places it."""

    scp = _SCP.fullmatch(origin)
    if scp is not None and "://" not in origin:
        return f"{scp['user']}@{scp['host']}:{repository}.git"
    found = _ORIGIN.fullmatch(origin)
    if found is None:
        return None
    netloc = found["netloc"]
    host = netloc.rpartition("@")[2].split(":", 1)[0]
    if not host:
        return None
    return f"{found['scheme'].lower()}://{netloc}/{repository}.git"


def _install(running: RunningAartCli, says: str, *words: str) -> UpdateStep:
    """The step that installs `words`: the argv it runs by and the line it is copied from."""

    argv: tuple[str, ...]
    if running.installer is Installer.PIPX:
        argv = ("pipx", "install", "--force", *words)
    elif running.installer is Installer.UV:
        argv = ("uv", "tool", "install", "--force", *words)
    else:
        argv = (running.python, "-m", "pip", "install", "--upgrade", "--no-deps", *words)
    return UpdateStep(says, (shlex.join(argv),), argv)


def _index_words(running: RunningAartCli, index: str) -> tuple[str, ...]:
    # uv names the option differently; its `--index-url` is kept only as a deprecated alias.
    return ("--default-index" if running.installer is Installer.UV else "--index-url", index)


def _route(
    values: Mapping[str, str], pin: RegistryPin, version: str, running: RunningAartCli
) -> tuple[UpdateStep, ...]:
    def expand(name: str) -> str:
        return values.get(name, "").replace("{version}", version)

    if expand("AART_CLI_PACKAGE"):
        index = expand("AART_CLI_PIP_INDEX_URL") or DEFAULT_INDEX
        return (
            _install(
                running,
                f"Install it from the package index {pin.alias} uses:",
                *_index_words(running, index),
                expand("AART_CLI_PACKAGE"),
            ),
        )
    if expand("AART_CLI_WHEEL_URL"):
        return (
            _install(running, f"Install the wheel {pin.alias} uses:", expand("AART_CLI_WHEEL_URL")),
            UpdateStep(
                "If that address needs a sign-in, download the wheel in a browser, then:",
                ("aart-cli upgrade --wheel FILE",),
            ),
        )
    if expand("AART_CLI_TOOL_PATH"):
        return (
            UpdateStep(
                f"{pin.alias}'s CI takes aart-cli from a directory on its runner, so it names no "
                "place to install it from here. Its maintainers know where that copy comes from."
            ),
        )
    url = expand("AART_CLI_TOOL_URL")
    if not url and expand("AART_CLI_REPOSITORY"):
        url = _repository_url(pin.origin, expand("AART_CLI_REPOSITORY")) or ""
        if not url:
            return (
                UpdateStep(
                    f"{pin.alias} names AART_CLI_REPOSITORY, a repository on its own host, and "
                    "was connected from a local directory, which names no host. Its maintainers "
                    "can set AART_CLI_TOOL_URL in .aart-cli-source instead."
                ),
            )
    if url:
        return (
            _install(
                running,
                f"Install it from the Git repository {pin.alias} uses:",
                _pip_git(url, f"v{version}"),
            ),
        )
    return _no_route(pin)


def _no_route(pin: RegistryPin) -> tuple[UpdateStep, ...]:
    return (
        UpdateStep(
            f"{pin.alias} does not say where aart-cli comes from. Its maintainers can commit a "
            ".aart-cli-source naming the package index, wheel or Git repository its CI uses."
        ),
    )


def aart_cli_update(
    pins: tuple[RegistryPin, ...], running: RunningAartCli, *, default_alias: str
) -> AartCliUpdate | None:
    """The newer aart-cli to announce and how to install it, or `None` when none is newer."""

    governing = governing_pin(pins, running.version, default_alias=default_alias)
    if governing is None:
        return None
    pin, version = governing
    available = str(version)
    steps: tuple[UpdateStep, ...]
    if running.installer is Installer.EDITABLE:
        # The checkout is what runs, so it is moved; the Registry's route installs another copy.
        steps = (
            UpdateStep(
                "Move the checkout this aart-cli runs from to the release:",
                (
                    shlex.join(("git", "-C", running.checkout, "fetch", "--tags")),
                    shlex.join(("git", "-C", running.checkout, "checkout", f"v{available}")),
                ),
            ),
        )
    elif pin.source is None:
        steps = _no_route(pin)
    else:
        parsed = parse_aart_cli_source(pin.source)
        if isinstance(parsed, Err):
            steps = (
                UpdateStep(
                    f"{pin.alias}'s .aart-cli-source is not used: {parsed.diagnostics[0].message}."
                ),
            )
        else:
            steps = _route(parsed.value, pin, available, running)
    return AartCliUpdate(str(running.version), available, pin.alias, running.installer, steps)


_INSTALLED_WITH = {
    Installer.PIP: "Installed with pip.",
    Installer.PIPX: "Installed with pipx.",
    Installer.UV: "Installed with uv.",
    Installer.EDITABLE: "Running from a Git checkout.",
}


def upgrade_headline(update: AartCliUpdate) -> tuple[str, ...]:
    """Which aart-cli is available, from which Registry, and how this one was installed."""

    return (
        f"aart-cli {update.available} is available: Registry {update.registry} runs it, "
        f"and this is {update.current}.",
        _INSTALLED_WITH[update.installer],
    )


def upgrade_steps(update: AartCliUpdate) -> tuple[str, ...]:
    """Each step in prose with its commands under it, indented and bare, a blank line between."""

    lines: list[str] = []
    for step in update.steps:
        lines += [
            *([""] if lines else []),
            step.says,
            *(f"  {command}" for command in step.commands),
        ]
    return tuple(lines)


def upgrade_guidance(update: AartCliUpdate) -> tuple[str, ...]:
    """What `aart-cli upgrade --how` prints: the headline, then the steps."""

    return (*upgrade_headline(update), "", *upgrade_steps(update))


# --------------------------------------------------------------------------- #
# Automatic updating (§211, D-562)                                             #
# --------------------------------------------------------------------------- #

#: Commands that never update first: `--version` and `--help` end in the parser before this is
#: asked, and the others are the ones that replace, explain or erase aart-cli itself.
SKIPPED_COMMANDS = frozenset({"upgrade", "docs", "reset"})
#: The person's own off switch, beside the setting (§211).
NO_AUTO_UPDATE_VARIABLE = "AART_CLI_NO_AUTO_UPDATE"
#: Set before the process starts again on the new aart-cli, to the version it was updated to, so
#: that a process that is still old does not try again (D-562).
GUARD_VARIABLE = "AART_CLI_AUTO_UPDATED_TO"
INSTALL_TIMEOUT_SECONDS = 120
REFRESH_TIMEOUT_SECONDS = 5
REFRESH_EVERY_SECONDS = 24 * 60 * 60
#: After a failed attempt the same pinned version is not tried again for this long (D-564).
RETRY_AFTER_FAILURE_SECONDS = 60 * 60
DOCTOR_HINT = "run `aart-cli doctor` to refresh installations made by the older version"


class AutoUpdateReason(str, Enum):
    READY = "ready"
    COMMAND = "command"
    ENV = "env"
    SETTING = "setting"
    CI = "ci"
    GUARD = "guard"
    NO_REGISTRY = "no-registry"
    NOT_OPTED_IN = "not-opted-in"
    CHECKOUT = "checkout"
    NO_ROUTE = "no-route"
    UP_TO_DATE = "up-to-date"
    WAITING = "waiting"


@dataclass(frozen=True, slots=True)
class AutoUpdateFacts:
    """What the process and the person say, apart from the Registries."""

    #: The command being run, or `None` for the bare terminal interface.
    command: str | None
    #: The person's own setting; on unless they turned it off.
    person_enabled: bool
    #: `AART_CLI_NO_AUTO_UPDATE` is set.
    env_off: bool
    #: `CI` is set.
    ci: bool
    #: This process was started by an update that has already been made.
    guarded: bool


@dataclass(frozen=True, slots=True)
class AutoUpdateDecision:
    reason: AutoUpdateReason
    registry: str = ""
    current: str = ""
    available: str = ""
    #: The one command to run, empty unless the reason is `READY`.
    argv: tuple[str, ...] = ()
    #: When the same version may be tried again, seconds since the epoch; only for `WAITING`.
    retry_at: int = 0

    @property
    def update(self) -> bool:
        return self.reason is AutoUpdateReason.READY

    @property
    def enabled(self) -> bool:
        """Whether updating is on here, newer pin or not: what a pin refresh is worth doing for."""

        return self.reason in (
            AutoUpdateReason.READY,
            AutoUpdateReason.UP_TO_DATE,
            AutoUpdateReason.GUARD,
            AutoUpdateReason.WAITING,
        )


def _opted_in(pin: RegistryPin) -> dict[str, str] | None:
    if pin.source is None:
        return None
    parsed = parse_aart_cli_source(pin.source)
    if isinstance(parsed, Err) or parsed.value.get(AUTO_UPDATE_NAME) != "1":
        return None
    return parsed.value


def decide_auto_update(
    pins: tuple[RegistryPin, ...],
    running: RunningAartCli,
    facts: AutoUpdateFacts,
    *,
    default_alias: str,
    last: LastResult | None = None,
    now: int = 0,
) -> AutoUpdateDecision:
    """Whether to update this aart-cli before the command, and with which argv (D-562).

    Off wins: a person's setting or `AART_CLI_NO_AUTO_UPDATE` is read before anything a Registry
    says. Only the governing Registry's word counts, and only a pin strictly above the running
    version is installed: never a downgrade, and build metadata is not newer.
    """

    current = str(running.version)
    if facts.command in SKIPPED_COMMANDS:
        return AutoUpdateDecision(AutoUpdateReason.COMMAND, current=current)
    if facts.env_off:
        return AutoUpdateDecision(AutoUpdateReason.ENV, current=current)
    if not facts.person_enabled:
        return AutoUpdateDecision(AutoUpdateReason.SETTING, current=current)
    if facts.ci:
        return AutoUpdateDecision(AutoUpdateReason.CI, current=current)
    chosen = governing_registry(pins, default_alias=default_alias)
    if chosen is None:
        return AutoUpdateDecision(AutoUpdateReason.NO_REGISTRY, current=current)
    pin, version = chosen
    available = str(version)

    def decided(reason: AutoUpdateReason, argv: tuple[str, ...] = ()) -> AutoUpdateDecision:
        return AutoUpdateDecision(reason, pin.alias, current, available, argv)

    values = _opted_in(pin)
    if values is None:
        return decided(AutoUpdateReason.NOT_OPTED_IN)
    if running.installer is Installer.EDITABLE:
        return decided(AutoUpdateReason.CHECKOUT)
    steps = _route(values, pin, available, running)
    if not steps or not steps[0].argv:
        return decided(AutoUpdateReason.NO_ROUTE)
    if version <= running.version:
        return decided(AutoUpdateReason.UP_TO_DATE)
    if facts.guarded:
        # An update was made for this very command and the version is still old: say so, once.
        return decided(AutoUpdateReason.GUARD)
    until = retry_at(last, available, now)
    if until is not None:
        return AutoUpdateDecision(
            AutoUpdateReason.WAITING, pin.alias, current, available, retry_at=until
        )
    return decided(AutoUpdateReason.READY, steps[0].argv)


def retry_at(last: LastResult | None, available: str, now: int) -> int | None:
    """When `available` may be tried again after its failed attempt, or `None` when it may now.

    Only a failure of this very version waits; another pin, any other result, and a clock that
    went back before the failure are not waited for (D-564).
    """

    if last is None or last.outcome != "failed" or last.available != available:
        return None
    until = last.at + RETRY_AFTER_FAILURE_SECONDS
    return until if last.at <= now < until else None


def clear_wait(state: AutoUpdateState) -> AutoUpdateState:
    """The state without a failed attempt, so the next command tries again at once."""

    if state.last is not None and state.last.outcome == "failed":
        return AutoUpdateState(state.refreshed)
    return state


def updating_line(decision: AutoUpdateDecision) -> str:
    return (
        f"Updating aart-cli {decision.current} → {decision.available} "
        f"(Registry {decision.registry})…"
    )


def failure_line(decision: AutoUpdateDecision, reason: str) -> str:
    """One line saying why the update was not made, and where to do it by hand."""

    return (
        f"aart-cli {decision.current} was not updated to {decision.available}: {reason}. "
        "Run `aart-cli upgrade --how` to see how to install it."
    )


def still_old_line(decision: AutoUpdateDecision, running: str) -> str:
    return (
        f"aart-cli is still {running} after it was updated to {decision.available} "
        f"(Registry {decision.registry}); run `aart-cli upgrade --how` to see how to install it."
    )


@dataclass(frozen=True, slots=True)
class LastResult:
    at: int
    #: `updated`, `failed` or `still-old`.
    outcome: str
    current: str
    available: str
    detail: str = ""


@dataclass(frozen=True, slots=True)
class AutoUpdateState:
    """What is kept between runs: when each Registry's pin was last refreshed, and the last result."""

    refreshed: dict[str, int] = field(default_factory=dict)
    last: LastResult | None = None


_OUTCOMES = {"updated", "failed", "still-old"}


def state_to_bytes(state: AutoUpdateState) -> bytes:
    document: dict[str, object] = {"refreshed": dict(sorted(state.refreshed.items()))}
    if state.last is not None:
        document["last"] = {
            "at": state.last.at,
            "outcome": state.last.outcome,
            "current": state.last.current,
            "available": state.last.available,
            "detail": state.last.detail,
        }
    return json.dumps(document, sort_keys=True).encode("utf-8")


def state_from_bytes(raw: bytes | None) -> AutoUpdateState:
    """What was kept, or nothing at all when it cannot be read: this is a cache of convenience."""

    if raw is None:
        return AutoUpdateState()
    try:
        data = json.loads(raw.decode("utf-8"))
        refreshed = {
            alias: moment
            for alias, moment in data.get("refreshed", {}).items()
            if isinstance(alias, str) and isinstance(moment, int) and not isinstance(moment, bool)
        }
        last = data.get("last")
        result = None
        if isinstance(last, dict) and last.get("outcome") in _OUTCOMES:
            result = LastResult(
                int(last["at"]),
                str(last["outcome"]),
                str(last.get("current", "")),
                str(last.get("available", "")),
                str(last.get("detail", "")),
            )
        return AutoUpdateState(refreshed, result)
    except (ValueError, AttributeError, KeyError, TypeError):
        return AutoUpdateState()


def refresh_due(state: AutoUpdateState, alias: str, now: int) -> bool:
    """Whether this Registry's pointer was last refreshed more than a day ago, or never."""

    moment = state.refreshed.get(alias)
    return moment is None or moment > now or now - moment >= REFRESH_EVERY_SECONDS


_WHY_OFF = {
    AutoUpdateReason.COMMAND: "this command never updates first",
    AutoUpdateReason.ENV: f"{NO_AUTO_UPDATE_VARIABLE} is set",
    AutoUpdateReason.SETTING: "you turned it off in Settings",
    AutoUpdateReason.CI: "CI is set",
    AutoUpdateReason.NO_REGISTRY: "no connected Registry pins an aart-cli",
    AutoUpdateReason.CHECKOUT: "this aart-cli runs from a Git checkout, which you move yourself",
    AutoUpdateReason.NO_ROUTE: "its Registry names no command that installs aart-cli here",
}


def auto_update_status(decision: AutoUpdateDecision, last: LastResult | None) -> tuple[str, ...]:
    """Screen 30's lines: whether updating is on, who turned it on or why it is off, the last result."""

    if decision.enabled:
        head = (
            f"Automatic updating is on: Registry {decision.registry} turned it on; "
            "Settings or AART_CLI_NO_AUTO_UPDATE=1 turns it off for you."
        )
    elif decision.reason is AutoUpdateReason.NOT_OPTED_IN:
        head = (
            f"Automatic updating is off: Registry {decision.registry} has not turned it on "
            f"(its .aart-cli-source does not say {AUTO_UPDATE_NAME}=1)."
        )
    else:
        head = f"Automatic updating is off: {_WHY_OFF[decision.reason]}."
    if last is None:
        tail = "Last result: none yet."
    elif last.outcome == "updated":
        tail = f"Last result: updated {last.current} → {last.available}."
    elif last.outcome == "still-old":
        tail = f"Last result: still {last.current} after updating to {last.available}."
    else:
        tail = f"Last result: not updated to {last.available}: {last.detail}."
        if decision.reason is AutoUpdateReason.WAITING:
            tail += f" Next try after {datetime.fromtimestamp(decision.retry_at):%H:%M}."
    return (head, tail)
