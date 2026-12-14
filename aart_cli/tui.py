"""The terminal entry point, and the curses widgets and helpers it composes.

``run()`` is what ``cli._run_bare`` calls on a bare TTY. It composes the canonical consumer
application once and runs it: over ``curses`` when the terminal can host it, and over a
line-oriented terminal when it cannot (D-115). Both are the same application -- one screen source,
one reducer, one action handler -- because ERR05 permits a text fallback for exactly one condition,
the terminal cannot host curses, and says nothing about the product changing.

What lives here are the curses widgets the wizard stages compose, and the composition and failure-rendering helpers the
canonical route uses. Nothing in this module decides anything semantic; that lives in
``application/`` and is reached through the injected handler.
"""

from __future__ import annotations

import os
import sys
import threading
import traceback
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import date
from typing import TYPE_CHECKING, Callable, List, Literal, Optional, Sequence, Tuple

if TYPE_CHECKING:  # pragma: no cover - imported for annotations only
    from .commands.first_run import FirstRunSeedReport

from .application.consumer_ui import (
    ConsumerUiEventKind,
    ConsumerUiState,
    RegistryDraft,
    RegistryInitDraft,
    RepositoryScanDraft,
    SourceDraft,
    key_event,
    opening_state,
)
from .application.consumer_views import ConsumerScreen, ConsumerSession
from .application.installed_setup import DeclaredArtifactSetup, SetupRunState
from .configuration.model import ConfiguredSource
from .configuration.paths import ConfigPaths
from .consumer import (
    ConsumerApplicationService,
    ConsumerOutcome,
    ConsumerReview,
)
from .consumer.configured_setup import ConfiguredSetupService, configured_consumer_completion
from .consumer_actions import (
    ConsumerActionContext,
    LocalConsumerActions,
    RegistryBootstrapCompletion,
    RegistryConnectionSnapshot,
)
from .domain.harness import Scope
from .domain.identifiers import ArtifactCoordinate, SourceAlias
from .domain.result import Err as DomainErr
from .domain.result import Ok as DomainOk
from .domain.result import Result as DomainResult
from .io.configured_installation_action import (
    CompletedConfiguredInstallation,
    InstallationHost,
)
from .io.configured_offers import observe_configured_registries
from .io.consumer_machine import read_consumer_machine
from .io.consumer_settings import read_consumer_settings
from .io.credential_entry import default_entry_fallbacks
from .io.credentials import MacOsKeychainProvider
from .io.maintainer_views import read_maintainer_views
from .io.project_root import project_root_for
from .io.telemetry_consent import announce_turned_on
from .io.terminal_briefing import BriefingHandover
from .model import (
    Request,
)
from .redaction import redact_text
from .setup import (
    SETUP_EFFECT_PROMPT,
    SETUP_QUEUE_PROMPT,
    advisory_messages,
    project_setup_review,
    recovery_messages,
    render_run_summary,
    render_setup_outcome,
    render_setup_review,
    run_reload_reminders,
    setup_banner,
    setup_queue_choice,
    setup_queue_question,
    setup_retry_command,
)
from .tui_consumer import (
    ConsumerActionCompletion,
    ConsumerScreenSource,
    ConsumerTerminal,
    key_name,
    read_consumer_offers,
    run_consumer_shell,
)
from .tui_failures import (
    WizardOperation,
)
from .tui_marketplace import (
    MarketplaceTarget,
)
from .wizard import (
    WizardStage,
)

_TYPE_ATTR = {
    "skill": "skills",
    "guideline": "guidelines",
    "mcp": "mcp",
    "hook": "hooks",
    "memory": "memory",
}

ReadFn = Callable[[str], str]
WriteFn = Callable[[str], None]


def _dispatch(request: Request) -> int:
    """Route *request* to the `run` of its command module, the function `cli.DISPATCH` names.

    Imported on demand, which avoids importing every command. It does not read `cli`: `cli`
    launches this module, so reading it back closed an import cycle (B-186), and every
    `DISPATCH` entry is this same function.
    """

    from importlib import import_module

    module = import_module(f".commands.{request.command}", package=__package__)
    return int(module.run(request))


@dataclass(frozen=True, slots=True)
class _CanonicalSetupRun:
    exit_code: int
    states: Tuple[SetupRunState, ...]


def _setup_state_failure(status: str) -> Tuple[str, str] | None:
    if status in {"configured", "already-configured", "not-required"}:
        return None
    if status == "verification-failed":
        return ("verification", "setup-verification-failed")
    if status in {"rollback-incomplete", "rolled-back"}:
        return ("rollback", f"setup-{status}")
    if status in {"queue-declined", "planning-failed"}:
        return ("queue", f"setup-{status}")
    return ("setup-installer", f"setup-{status}")


def _setup_state_key(
    review: ConsumerReview,
    coordinate: ArtifactCoordinate,
    profile: str,
    scope: str,
) -> str:
    """Bind an unversioned setup identity back to its exact consumer Review item."""

    matches = tuple(
        item.key
        for item in review.items
        if item.coordinate.source == coordinate.source
        and item.coordinate.artifact == coordinate.artifact
        and item.profile == profile
        and item.scope == scope
    )
    if len(matches) == 1:
        return matches[0]
    return f"{coordinate}#{profile}/{scope}"


class _TerminalConversation:
    """Adapt the shell's draw/key port to the retained line-oriented completion boundary."""

    def __init__(self, terminal: ConsumerTerminal) -> None:
        self._terminal = terminal
        self._lines: list[str] = []

    def write(self, value: str) -> None:
        self._lines.extend(str(value).replace("\r", "\n").split("\n"))
        self._terminal.draw(tuple(self._lines))

    def read(self, prompt: str) -> str:
        value = ""
        state = ConsumerUiState(
            session=ConsumerSession(ConsumerScreen.MARKETPLACE),
            searching=True,
        )
        while True:
            self._terminal.draw((*self._lines, f"{prompt}{value}_"))
            name = key_name(self._terminal.key())
            if not name:
                continue
            event = key_event(name, state)
            if event is None:
                continue
            if event.kind is ConsumerUiEventKind.SEARCH:
                value = event.text
                # Shell confirmation prompts are one-key decisions, not line input disguised as
                # a screen.  The same adapter still supports ordinary setup text inputs below.
                if "[" in prompt and value in {"y", "Y", "n", "N", "s", "S", "v", "V"}:
                    return value
                state = replace(state, search=value)
                continue
            if event.kind is ConsumerUiEventKind.SEARCH_CLOSE:
                if event.accepted is not True:
                    raise EOFError
                return value


@dataclass(frozen=True, slots=True)
class _CanonicalTerminalCompletion:
    service: ConsumerApplicationService | ConfiguredSetupService
    review: ConsumerReview
    outcome: ConsumerOutcome
    pending_setup: tuple[DeclaredArtifactSetup, ...]
    source: Callable[[tuple[DeclaredArtifactSetup, ...]], ConsumerScreenSource]

    def complete(self, terminal: ConsumerTerminal) -> ConsumerScreenSource:
        conversation = _TerminalConversation(terminal)
        exit_code = _complete_canonical_consumer_action(
            self.service,
            self.review,
            self.outcome,
            read=conversation.read,
            write=conversation.write,
        )
        return self.source(() if exit_code == 0 else self.pending_setup)


@dataclass(frozen=True, slots=True)
class _UnavailableTerminalCompletion:
    message: str
    pending_setup: tuple[DeclaredArtifactSetup, ...]
    source: Callable[[tuple[DeclaredArtifactSetup, ...]], ConsumerScreenSource]

    def complete(self, terminal: ConsumerTerminal) -> ConsumerScreenSource:
        terminal.draw((f"warning: {self.message}",))
        return self.source(self.pending_setup)


def _canonical_setup_run(
    service: ConsumerApplicationService | ConfiguredSetupService,
    review: ConsumerReview,
    outcome: ConsumerOutcome,
    *,
    read: ReadFn,
    write: WriteFn,
) -> _CanonicalSetupRun:
    """Prepare, separately review, and sequentially execute canonical post-payload setup."""

    if not any(item.setup_status == "pending" for item in outcome.items):
        return _CanonicalSetupRun(0, ())
    queue = service.setup_queue(review, outcome)
    if queue.failures and all("authoriz" in item.detail.casefold() for item in queue.failures):
        write("Setup needs explicit permission for untrusted/custom source capabilities.")
        answer = _read_line(read, "Authorize these reviewed setup capabilities? [y/N]: ")
        if answer is not None and answer.strip().lower() in ("y", "yes"):
            queue = service.setup_queue(
                review,
                outcome,
                authorize_untrusted_source=True,
                authorize_custom_entrypoint=True,
            )
    if queue.failures:
        write("Payload outcome: installed; setup planning did not change installed payloads.")
    for failure in queue.failures:
        key, _separator, selector = failure.key.partition("#")
        profile, _separator, scope = selector.partition("/")
        for line in render_setup_outcome(
            artifact=key,
            profile=profile or "selected profile",
            scope=scope or "selected scope",
            status="planning-failed",
            detail=failure.detail,
            # `aart-cli consume setup` re-runs the recipe. Planning
            # failed here, so no effect was applied and the profile/scope may not be known: the
            # coordinate alone is the most this failure can honestly say.
            retry_command=f"aart-cli consume setup {key}",
            manual=failure.manual,
        ):
            write(line)
    if not queue.plans:
        plan_failures = tuple(
            SetupRunState(
                failure.key,
                "planning-failed",
                failure_phase="queue",
                failure_code="setup-planning-failed",
            )
            for failure in queue.failures
        )
        return _CanonicalSetupRun(1 if queue.failures else 0, plan_failures)
    # Keyed by identity because one ``step_id`` is only unique inside its own plan, and every
    # plan stays referenced by ``queue.plans`` for the whole run.
    safe_effects = {}
    for plan in queue.plans:
        safe_effects.update(
            {
                id(effect): rendered
                for effect, rendered in zip(
                    plan.legacy_plan.effects,
                    project_setup_review(plan.legacy_plan).effects,
                    strict=True,
                )
            }
        )
    for line in setup_queue_question(
        artifacts=len(queue.plans),
        steps=sum(len(plan.legacy_plan.effects) for plan in queue.plans),
    ):
        write(line)
    answer = _read_line(read, SETUP_QUEUE_PROMPT)
    choice = setup_queue_choice(answer)
    if choice == "show":
        write("Review setup queue (runs sequentially after installed payloads):")
        for plan in queue.plans:
            for line in render_setup_review(plan.legacy_plan):
                write(line)
    if choice == "stop":
        write("Payload outcome: installed; installed payloads were not rolled back.")
        write("Setup remains pending.")
        for plan in queue.plans:
            for line in render_setup_outcome(
                artifact=str(plan.request.coordinate),
                profile=plan.request.profile,
                scope=plan.request.scope,
                status="declined",
                detail="setup was declined before any effect ran",
                manual=project_setup_review(plan.legacy_plan).manual,
            ):
                write(line)
        declined = tuple(
            SetupRunState(
                _setup_state_key(
                    review,
                    plan.request.coordinate,
                    plan.request.profile,
                    plan.request.scope,
                ),
                "queue-declined",
                plan.recipe_digest,
                "queue",
                "setup-queue-declined",
            )
            for plan in queue.plans
        )
        planning = tuple(
            SetupRunState(
                failure.key,
                "planning-failed",
                failure_phase="queue",
                failure_code="setup-planning-failed",
            )
            for failure in queue.failures
        )
        return _CanonicalSetupRun(1, (*declined, *planning))

    def consent(effect) -> bool:
        """Report each step, and ask about it only when the operator asked to be asked.

        The two are different things, and treating them as one is what made this screen
        frightening (`#113`): a person who has chosen to install an artifact has already decided
        that its steps may run, so asking again per effect asks a question whose answer was
        settled. It stays available -- `s` at the question above -- because the answer can
        genuinely be no when a step touches something the operator owns.

        Quiet or not, a step that needs a value still asks for it: that prompt comes from the
        runtime, and nothing here can or should answer it.
        """

        reviewed = safe_effects.get(id(effect))
        if choice == "run":
            write(f"  {reviewed.index}. {reviewed.identity}" if reviewed else "  running a step")
            return True
        if reviewed is None:
            write("Approve this reviewed setup effect.")
        else:
            write(f"Approve {reviewed.index}. {reviewed.identity}. {reviewed.recovery}.")
        decision = _read_line(read, SETUP_EFFECT_PROMPT)
        return decision is not None and decision.strip().lower() in ("y", "yes")

    def announce(position: int, total: int, plan) -> None:
        """Say whose setup is starting, before anything asks the operator for anything.

        Everything between here and the item's own summary — approval prompts, and `security`
        taking the terminal to ask for a password twice while naming nothing — carries no
        artifact identity at all, and effect numbering restarts at 1 for each item, which reads
        as a glitch rather than as a boundary.
        """

        write("")
        for line in setup_banner(
            artifact=str(plan.request.coordinate),
            profile=plan.request.profile,
            scope=plan.request.scope,
            phase="START",
            position=position,
            total=total,
        ):
            write(line)

    setup_outcome = service.finalize_setup_queue(queue, consent=consent, on_item_start=announce)
    plan_by_key = {
        f"{plan.request.coordinate}#{plan.request.profile}/{plan.request.scope}": plan
        for plan in queue.plans
    }
    for position, item in enumerate(setup_outcome.items, start=1):
        setup_plan = plan_by_key.get(f"{item.coordinate}#{item.profile}/{item.scope}")
        for line in render_setup_outcome(
            artifact=str(item.coordinate),
            profile=item.profile,
            scope=item.scope,
            status=item.setup_status.value,
            detail=item.detail,
            retry_command=(
                ""
                if item.successful
                else setup_retry_command(
                    coordinate=str(item.coordinate), profile=item.profile, scope=item.scope
                )
            ),
            recovery=() if item.record is None else recovery_messages(item.record),
            # The wizard is how setup is normally run, so it prints the advisories the receipt
            # carries.
            advisories=() if item.record is None else advisory_messages(item.record),
            # The reload reminder is not per item: it is a fact about the machine, not about this
            # artifact, and it is printed once for the run.
            manual=None
            if setup_plan is None
            else project_setup_review(setup_plan.legacy_plan).manual,
            position=position,
            total=len(setup_outcome.items),
        ):
            write(line)
    for line in render_run_summary(
        tuple(
            {
                "artifact": str(item.coordinate),
                "profile": item.profile,
                "scope": item.scope,
                "status": item.setup_status.value,
                "detail": item.detail,
                "successful": item.successful,
                "retry_command": (
                    ""
                    if item.successful
                    else setup_retry_command(
                        coordinate=str(item.coordinate), profile=item.profile, scope=item.scope
                    )
                ),
            }
            for item in setup_outcome.items
        ),
        reminders=run_reload_reminders(tuple(item.record for item in setup_outcome.items)),
    ):
        write(line)
    reported_states: List[SetupRunState] = []
    for item in setup_outcome.items:
        key = f"{item.coordinate}#{item.profile}/{item.scope}"
        state_key = _setup_state_key(
            review,
            item.coordinate,
            item.profile,
            item.scope,
        )
        status = item.setup_status.value
        failure_spec = _setup_state_failure(status)
        setup_plan = plan_by_key.get(key)
        reported_states.append(
            SetupRunState(
                state_key,
                status,
                None if setup_plan is None else setup_plan.recipe_digest,
                None if failure_spec is None else failure_spec[0],
                None if failure_spec is None else failure_spec[1],
            )
        )
    reported_states.extend(
        SetupRunState(
            queue_failure.key,
            "planning-failed",
            failure_phase="queue",
            failure_code="setup-planning-failed",
        )
        for queue_failure in queue.failures
    )
    return _CanonicalSetupRun(
        0 if setup_outcome.incomplete == 0 and not queue.failures else 1,
        tuple(reported_states),
    )


def _complete_canonical_consumer_action(
    consumer: ConsumerApplicationService | ConfiguredSetupService,
    review: ConsumerReview,
    outcome: ConsumerOutcome,
    *,
    read: ReadFn,
    write: WriteFn,
    failure_context: InternalFailureContext | None = None,
) -> int:
    if failure_context is not None:
        failure_context.capture_operation("setup")
    setup = _canonical_setup_run(consumer, review, outcome, read=read, write=write)
    return setup.exit_code


# --------------------------------------------------------------------------- #
# Text / fallback flow — fully injectable, headless-testable.                   #
# --------------------------------------------------------------------------- #


def _read_line(read: ReadFn, prompt: str) -> Optional[str]:
    """Read one line; map EOF (``input`` raising ``EOFError``) to ``None`` (= quit)."""
    try:
        return read(prompt)
    except EOFError:
        return None


# --------------------------------------------------------------------------- #
# curses front-end — gather an immutable session, dispatch only after teardown. #
# --------------------------------------------------------------------------- #


class CursesUnavailable(Exception):
    """The terminal cannot host the curses wizard.

    Raised only for import, TTY, or curses initialisation failure detected **before** the wizard
    interacts with the user. It is the sole condition under which the text wizard may start as a
    fallback. Any failure after interaction begins propagates instead, so a defect is never
    mistaken for a missing terminal and never silently restarts the wizard at onboarding with the
    user's selections discarded.
    """


INTERNAL_FAILURE_CODE = "tui-stage-internal"


#: The boundaries ``run`` itself can name. A canonical failure has no ``WizardStage`` to report --
#: the stages are gone -- and reporting one anyway would send somebody looking for a screen that no
#: longer exists. What ``run`` does know is whether it was still composing the application or had
#: handed it to a terminal, and which terminal that was.
CanonicalBoundary = Literal["compose", "curses", "text"]


@dataclass(slots=True)
class InternalFailureContext:
    """The last safe frontend boundary, kept outside any session it describes."""

    stage: WizardStage | CanonicalBoundary = "compose"
    operation: WizardOperation = "load"

    def capture_operation(self, operation: WizardOperation) -> None:
        """Mark a shell operation while retaining the stage captured at its boundary."""

        self.operation = operation


def failure_location(error: BaseException) -> str | None:
    """Where in this package a defect was raised, as ``aart_cli/<module>.py:<line> in <function>``.

    Only the package-relative path is named, never the absolute one: the location tells a reader
    which code broke without disclosing where this machine keeps it, or anything the message says.
    """

    package = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(package)
    located = None
    for frame in traceback.extract_tb(error.__traceback__):
        path = os.path.abspath(frame.filename)
        if path.startswith(package + os.sep):
            located = f"{os.path.relpath(path, root)}:{frame.lineno} in {frame.name}"
    return located


def internal_failure_lines(
    error: BaseException,
    context: InternalFailureContext | None = None,
) -> Tuple[str, ...]:
    """Project a defect into stable, redacted terminal lines.

    Only the exception *type* is disclosed. Messages can carry filesystem paths, subprocess
    output, or setup input, so they are withheld by default. Context contains only the last safe
    stage and operation; it never owns terminal, service, or domain-state objects.
    """

    failure_context = context or InternalFailureContext()
    location = failure_location(error)
    return (
        f"internal error: {INTERNAL_FAILURE_CODE}",
        f"  stage: {failure_context.stage}",
        f"  operation: {failure_context.operation}",
        f"  type: {type(error).__name__}",
        *((f"  at: {location}",) if location else ()),
        "next: rerun the command; if it repeats, report it with the steps that reached this screen.",
        "  AART_CLI_DEBUG=1 prints the full traceback on stderr.",
    )


def text_fallback_lines(unavailable: BaseException) -> Tuple[str, ...]:
    """Why the full-screen terminal was given up, said before the text terminal starts (D-381).

    A terminal's own refusal is about the terminal -- ``setupterm`` and ``cbreak`` say what they
    could not do -- so its message is shown, redacted like any free text.
    """

    cause = unavailable.__cause__ or unavailable
    location = failure_location(cause)
    message = redact_text(str(cause)).replace("\n", " ").strip()
    return (
        "The full-screen terminal could not start, so AART continues in the text terminal.",
        f"  reason: {type(cause).__name__}" + (f": {message}" if message else ""),
        *((f"  at: {location}",) if location else ()),
        f"  TERM={os.environ.get('TERM', '')}",
    )


def _debug_traceback_enabled() -> bool:
    """Enable an explicitly local traceback channel without changing normal terminal output."""

    return os.environ.get("AART_CLI_DEBUG") == "1"


def _render_internal_failure(
    error: BaseException,
    context: InternalFailureContext | None = None,
    *,
    user_home: Optional[str] = None,
) -> int:
    for line in internal_failure_lines(error, context):
        print(line)
    # §215: journaled after the report is drawn, which it never changes (INV-335).
    from .commands.report import record_in_application_home

    record_in_application_home(user_home, "crash", "tui", error=error)
    if _debug_traceback_enabled():
        traceback.print_exception(error, file=sys.stderr)
    return 2


"""Rows the artifact pane asks for: one rule, identity, a summary line, and the field block."""


def _refusal(reasons: Optional[Sequence[str]], cursor: int) -> str:
    """What to say when Enter lands on a row that cannot be chosen."""

    reason = reasons[cursor] if reasons is not None and cursor < len(reasons) else ""
    return f"cannot select this row: {reason}" if reason else "this row cannot be selected"


"""The bar while a filter is being typed. Every other key is a letter, so no other key is offered."""


def _ellipsize(text: str, width: int) -> str:
    """Return one visual line no wider than ``width``, marking truncation with ``…``."""
    one_line = text.replace("\r", " ").replace("\n", " ")
    if width <= 0:
        return ""
    if len(one_line) <= width:
        return one_line
    if width == 1:
        return "…"
    return one_line[: width - 1] + "…"


class _CursesHandover(BriefingHandover):
    """The drawn screen, lent out to an effect that needs a person, and taken back (`QA-081`).

    Storing a credential is the provider's own conversation with the operator: `security` prompts,
    the operator types, and this process never learns the value (161.8/161.9, INV-206/INV-207).
    That conversation happens on the terminal curses is holding, so without a loan it is spoken
    over the frame -- the operator read `[q] Quitpassword data for new item:` and had nowhere to
    answer it.

    Lending is the whole of the fix, and it is deliberately not a redraw: the shell repaints at the
    top of its own loop, so this only has to give the terminal back in the mode a subprocess can
    use and restore curses' idea of it afterwards.  Unbound -- the text terminal, the CLI, a test
    -- it lends nothing, because there is no screen to lend, and only says the briefing.
    """

    def __init__(self, *, stream=None, columns=None) -> None:
        super().__init__(stream=stream, columns=columns)
        self._stdscr = None
        self._screen = threading.Lock()

    def bind(self, stdscr, screen: Optional[threading.Lock] = None) -> None:
        """Name the screen this will lend out; called once, by whoever drew it.

        `screen` is the lock every drawing takes, so a running action's heartbeat (§203) never
        paints over the prompt while the terminal is lent.
        """

        self._stdscr = stdscr
        if screen is not None:
            self._screen = screen

    def __call__(self, briefing: Tuple[str, ...] = ()):
        if self._stdscr is None:
            return self._briefed(briefing)
        return self._lent(self._stdscr, briefing)

    @contextmanager
    def _lent(self, stdscr, briefing: Tuple[str, ...] = ()):
        import curses  # stdlib; only reachable once a curses screen exists to lend.

        with self._screen:
            curses.def_prog_mode()
            curses.endwin()
            try:
                self._say(briefing)
                yield
            finally:
                curses.reset_prog_mode()
                # The prompt wrote wherever it liked; curses believes the screen is still its own,
                # so say plainly that all of it has to be painted again.
                stdscr.clear()
                stdscr.refresh()


class _CursesTerminal:
    """The whole curses dependency of the canonical consumer application.

    Drawing and one blocking read: everything else about that application -- what a key means,
    what a screen shows, when to reload rows -- lives in code that never touches a terminal.
    """

    def __init__(self, stdscr, screen: Optional[threading.Lock] = None) -> None:
        self._stdscr = stdscr
        # Shared with the handover: whoever holds it owns the terminal (§203).
        self._screen = threading.Lock() if screen is None else screen

    @property
    def rows(self) -> int:
        return max(self._stdscr.getmaxyx()[0] - 1, 0)

    @property
    def columns(self) -> int:
        return max(self._stdscr.getmaxyx()[1] - 1, 1)

    def draw(self, lines: Tuple[str, ...]) -> None:
        with self._screen:
            self._draw(lines)

    def tick(self, lines: Tuple[str, ...]) -> None:
        """A heartbeat's redraw, from its own thread, skipped while anyone else holds the screen.

        Skipping is the point: while the terminal is lent to a credential prompt the lock is held
        for the whole loan, and a heartbeat that waited would paint over the prompt the moment it
        ended rather than never during it (§203).
        """

        if not self._screen.acquire(blocking=False):
            return
        try:
            self._draw(lines)
        finally:
            self._screen.release()

    def _draw(self, lines: Tuple[str, ...]) -> None:
        self._stdscr.clear()
        height, width = self._stdscr.getmaxyx()
        drawable = max(height - 1, 0)
        if not lines or not drawable:
            self._stdscr.refresh()
            return

        # The legend is placed on the bottom rows rather than merely drawn after the body: on a
        # short screen a legend drawn directly under the text leaves the terminal blank beneath it,
        # so the keys sit at a different height on every screen (`QA-068`). It is a block of several
        # lines, so the whole block is anchored, not just its last line.
        #
        # A frame taller than the terminal is clipped in the body and keeps the legend whole, because
        # a long report that pushed the keys off screen would recreate the first-run trap the footer
        # exists to remove. The terminal only places and clips the already-composed frame; what a key
        # means, and what a screen says, remain in the pure shell.
        from .tui_layout import footer_start, wrap_lines

        # Wrapped before it is placed (D-386): a line cut at the edge lost the end of what it said.
        # The footer is found on the composed frame and each part wrapped on its own, because a
        # wrapped frame no longer carries the full-width rule that says where the footer begins,
        # and the padding has to count the rows the wrapped body and legend really take.
        start = footer_start(lines)
        footer = wrap_lines(lines[start:], width=width)[:drawable]
        body = wrap_lines(lines[:start], width=width)
        body = (*body, *("",) * max(drawable - len(body) - len(footer), 0))
        body = body[: max(drawable - len(footer), 0)]
        for row, line in enumerate((*body, *footer)):
            self._stdscr.addstr(row, 0, line[: max(width - 1, 0)])
        self._stdscr.refresh()

    def key(self) -> int | str:
        return int(self._stdscr.getch())


#: The keys a line editor cannot send. A line has no arrows and no bare Escape, so those get a
#: word; everything else is the character somebody typed. An unknown word is worth nothing rather
#: than its first letter: taking the "d" out of "delete" would act on a key nobody pressed.
_TEXT_KEY_WORDS: dict[str, int] = {
    "": 10,
    "enter": 10,
    "return": 10,
    "up": 259,
    "down": 258,
    "left": 260,
    "right": 261,
    "esc": 27,
    "escape": 27,
    "back": 263,
    "backspace": 263,
    "space": 32,
}

_TEXT_KEY_HINT = (
    "Keys: one character, or up / down / left / right / enter / esc / back. Blank line = enter."
)


class _TextTerminal:
    """The canonical consumer application in a terminal that cannot draw.

    The shell's terminal is two methods, so text is not a second application: it is the same one,
    written with ``print`` and driven by ``input()``. That is what ERR05's degradation means --
    the terminal cannot host curses, not that the product changes.
    """

    def __init__(self, read: ReadFn, write: WriteFn) -> None:
        self._read = read
        self._write = write
        self._ended = False

    def draw(self, lines: Tuple[str, ...]) -> None:
        for line in lines:
            self._write(line)
        self._write("")
        self._write(_TEXT_KEY_HINT)

    def key(self) -> int | str:
        try:
            raw = self._read("> ")
        except EOFError:
            # stdin ended. Quit, and answer the discard prompt quitting may raise -- nobody is
            # there to answer it, and redrawing it forever is the alternative.
            quitting = not self._ended
            self._ended = True
            return ord("q") if quitting else ord("y")
        if len(raw) == 1:
            return ord(raw)
        named = _TEXT_KEY_WORDS.get(raw.strip().lower())
        return raw if named is None else named


def launch_workspace(project: str | None, user_home: str | None) -> str:
    """The directory this invocation was launched from, written for a reader.

    Resolved here rather than where it is drawn: the frame is pure, and a screen that reached for
    the current directory itself would be a draw touching the filesystem (D-051). The resolution is
    the one `_canonical_consumer_actions` uses for `project_root`, so the line names the directory
    the actions actually work in rather than a second, plausible one (`QA-053`).
    """

    from .tui_layout import abbreviate_path

    return abbreviate_path(
        os.path.abspath(project or os.getcwd()),
        home=os.path.abspath(user_home or os.path.expanduser("~")),
    )


def run_consumer_text(
    actions: LocalConsumerActions,
    *,
    read: ReadFn = input,
    write: WriteFn = print,
    workspace: str = "",
) -> ConsumerUiState:
    """Run the canonical consumer application over a line-oriented terminal.

    The same screens, reducer and action handler the curses route runs. Only the terminal differs,
    which is the whole of what ERR05 permits a text fallback to change.
    """

    with actions.journaling_terminations() as running:
        return run_consumer_shell(
            actions.source(),
            _TextTerminal(read, write),
            state=opening_state(actions.settings, workspace=workspace),
            action_handler=actions,
            settings_writer=actions.save_settings,
            on_action_failed=actions.record_action_failed,
            on_action_running=running,
        )


def run_consumer(actions: LocalConsumerActions, *, workspace: str = "") -> ConsumerUiState:
    """Run the canonical consumer application over curses, or raise if there is no terminal.

    The handler is the argument rather than the screens, because the screens come from it: what is
    drawn after an action is what that action read back off the machine, and a caller holding its
    own snapshot beside the handler would be holding one that goes stale the first time somebody
    installs something.
    """

    try:
        import curses  # stdlib; imported lazily so the text path needs no terminal at all.
    except ImportError as error:
        raise CursesUnavailable("the curses application could not start") from error

    # ncurses otherwise waits around a second after a lone Escape byte in case it is the prefix of
    # a function-key sequence. Esc is the accepted global Back action, so that default makes the
    # application appear to hang on every return. Fifty milliseconds preserves terminal escape
    # sequences while keeping a local Back action immediate.
    curses.set_escdelay(50)

    captured: dict = {}

    def _ui(stdscr) -> None:
        # From here curses has started, so whatever fails is the application's and not the
        # terminal's: it must surface as itself rather than restart everything in the line
        # terminal with the defect unreported.
        captured["started"] = True
        # The screen exists only from here.  Binding it is what turns the composed handover from
        # an inert one into the real loan a credential prompt needs (`QA-081`).
        loan = actions.terminal_handover
        screen = threading.Lock()
        if isinstance(loan, _CursesHandover):
            loan.bind(stdscr, screen)
        with actions.journaling_terminations() as running:
            captured["state"] = run_consumer_shell(
                actions.source(),
                _CursesTerminal(stdscr, screen),
                state=opening_state(actions.settings, workspace=workspace),
                action_handler=actions,
                settings_writer=actions.save_settings,
                on_action_failed=actions.record_action_failed,
                on_action_running=running,
            )

    try:
        curses.wrapper(_ui)
    except CursesUnavailable:
        raise
    except Exception as error:  # pragma: no cover - terminal capability failure
        if "started" in captured:
            raise
        raise CursesUnavailable("the curses application could not start") from error
    state = captured.get("state")
    if not isinstance(state, ConsumerUiState):  # pragma: no cover - wrapper always runs _ui
        raise CursesUnavailable("the curses application did not run")
    return state


def _canonical_consumer_actions(
    *,
    project: str | None,
    user_home: str | None,
    today: date,
    observe: Callable[[str], None] | None = None,
    credential_providers: tuple | None = None,
    handover: "BriefingHandover | None" = None,
    credential_entry: tuple | None = None,
) -> DomainResult[LocalConsumerActions]:
    """Compose the canonical application from one durable read of the local machine.

    Everything an action needs is resolved here, once: where this machine keeps its state, what
    the configured sources offer, and which harnesses were actually measured. Composition is where
    an effect belongs, and a draw must never reach back into any of it (D-051).

    With `observe`, each connected Registry's origin is looked at first under `sync.mode`, as every
    CLI read does, and `observe` is told before each one is fetched (§194). Without it only the
    local snapshots are read.

    The command line composes the same application (§198): it names the credential stores its
    other commands use, and a loan that briefs on stderr, because its stdout is the command's.
    """

    from .configuration.paths import (
        APPLICATION_HOME_VARIABLE,
        Platform,
        resolve_config_paths,
    )

    platform = Platform.DARWIN if sys.platform == "darwin" else Platform.LINUX
    home = os.path.abspath(user_home or os.path.expanduser("~"))
    paths = resolve_config_paths(
        platform,
        home=home,
        application_home=os.environ.get(APPLICATION_HOME_VARIABLE) or None,
    )
    project_root = project_root_for(paths.data_root, project)
    # One set of adapters for the whole application. Measuring a credential through a provider the
    # actions could not act on would report an attention nothing here is able to close.
    providers = (
        credential_providers
        if credential_providers is not None
        else (MacOsKeychainProvider(),)
        if sys.platform == "darwin"
        else ()
    )
    # The other ways to enter a credential the Keychain prompt cut (§204) go with the real store;
    # stores a caller injected get none unless it names them too, so no test opens a dialog.
    entry = (
        credential_entry
        if credential_entry is not None
        else default_entry_fallbacks()
        if credential_providers is None and sys.platform == "darwin"
        else ()
    )
    # Composed here and bound by whichever terminal ends up drawing, so the actions hold one loan
    # rather than reaching for a screen that may never exist (`QA-081`).
    handover = handover if handover is not None else _CursesHandover()
    machine = read_consumer_machine(
        state_root=os.path.join(paths.data_root, "state"),
        harness_root=project_root,
        today=today,
        project_root=project_root,
        user_home=home,
        data_root=paths.data_root,
        credential_providers=providers,
    )
    if isinstance(machine, DomainErr):
        return machine
    loaded = _canonical_consumer_configuration(paths)
    if isinstance(loaded, DomainErr):
        return loaded
    target = _canonical_marketplace_target()
    # What each origin held when this application started. A Registry somebody then syncs, adds or
    # removes is read from its own snapshot again, so its entry is dropped here when it changes.
    observed = (
        {}
        if observe is None
        else observe_configured_registries(
            loaded.value, data_root=paths.data_root, announce=observe
        )
    )
    offers = read_consumer_offers(
        loaded.value, data_root=paths.data_root, target=target, observed=observed
    )
    if isinstance(offers, DomainErr):
        return offers
    # Preferences somebody already chose, not the ones this build happens to default to. An
    # unreadable file refuses here rather than opening on a Fast/consumer view that quietly
    # contradicts what screen 28 was last told.
    settings = read_consumer_settings(paths.data_root)
    if isinstance(settings, DomainErr):
        return settings
    maintainer = read_maintainer_views(
        loaded.value, data_root=paths.data_root, registry_root=project_root
    )
    if isinstance(maintainer, DomainErr):
        return maintainer

    def reread(changed: str = "") -> DomainResult[RegistryConnectionSnapshot]:
        """Re-derive everything a changed subscription changes, in one place.

        Connecting a registry, connecting an authoring Source and refreshing a registry all move
        the same three derived things.  Reading them back separately in each closure is how two of
        them would come to disagree about what the third had already been told.
        """

        refreshed = _canonical_consumer_configuration(paths)
        if isinstance(refreshed, DomainErr):
            return refreshed
        if changed:
            observed.pop(SourceAlias(changed), None)
        refreshed_offers = read_consumer_offers(
            refreshed.value, data_root=paths.data_root, target=target, observed=observed
        )
        if isinstance(refreshed_offers, DomainErr):
            return refreshed_offers
        refreshed_maintainer = read_maintainer_views(
            refreshed.value, data_root=paths.data_root, registry_root=project_root
        )
        if isinstance(refreshed_maintainer, DomainErr):
            return refreshed_maintainer
        return DomainOk(
            RegistryConnectionSnapshot(
                refreshed.value,
                refreshed_offers.value,
                refreshed_maintainer.value,
            )
        )

    def registry_connection(draft: RegistryDraft) -> DomainResult[RegistryConnectionSnapshot]:
        # One authority for both front ends: the TUI supplies a typed draft, while the canonical
        # source-add transaction retains schema validation, snapshot validation, CAS and policy.
        from .commands.source import add_configured_source

        added = add_configured_source(
            Request(
                "source",
                project=project_root,
                user_home=home,
                source_family="registry",
                source_action="add",
                source_alias=draft.alias,
                source_kind=draft.kind,
                source_location=draft.location,
                source_make_default=draft.make_default,
                ref=draft.ref or None,
            )
        )
        if isinstance(added, DomainErr):
            return added
        return reread(draft.alias)

    def registry_refresh(alias: str) -> DomainResult[RegistryConnectionSnapshot]:
        # The same authority once more: `consume registry sync` and screen 21c refresh a subscription
        # through one transaction (B-084).  It writes no configuration, so a consumer may run it
        # with none of the authority `add` needs, and a failed fetch leaves the last known good
        # snapshot exactly where it was.
        from .commands.source import sync_configured_sources

        synchronized = sync_configured_sources(
            Request(
                "source",
                project=project_root,
                user_home=home,
                source_family="registry",
                source_action="sync",
                source_alias=alias,
            )
        )
        if isinstance(synchronized, DomainErr):
            return synchronized
        return reread(alias)

    def registry_removal(
        source: ConfiguredSource,
    ) -> DomainResult[RegistryConnectionSnapshot]:
        # Disconnect is the reviewed TUI face of the same unsubscribe transaction as `consume
        # registry remove` and `maintain upstream remove`. The complete reviewed identity prevents
        # an alias repointed after Review from deleting a different managed snapshot.
        from .commands.source import remove_configured_source

        removed = remove_configured_source(
            Request(
                "source",
                project=project_root,
                user_home=home,
                # One port serves Registries and the Maintainer's Upstream repositories alike.
                source_family="registry" if source.is_registry else "upstream",
                source_action="remove",
                source_alias=source.alias.value,
            ),
            expected_source=source,
        )
        if isinstance(removed, DomainErr):
            return removed
        return reread(source.alias.value)

    def source_connection(draft: SourceDraft) -> DomainResult[RegistryConnectionSnapshot]:
        # The same authority again, with the kind the Maintainer form chose rather than a
        # hardcoded `registry-git`: 164.2's authoring Sources and approved registries are two
        # subscriptions through one transaction, not two transactions (B-083).
        from .commands.source import add_configured_source

        added = add_configured_source(
            Request(
                "source",
                project=project_root,
                user_home=home,
                source_family="upstream",
                source_action="add",
                source_alias=draft.alias,
                source_kind=draft.kind,
                source_location=draft.location,
                # An authoring Source is never the default registry; that flag is screen 21a's.
                source_make_default=False,
                ref=draft.ref or None,
            )
        )
        if isinstance(added, DomainErr):
            return added
        return reread()

    def registry_bootstrap(
        draft: RegistryInitDraft,
    ) -> DomainResult[RegistryBootstrapCompletion]:
        # The five canonical stages in their one meaningful order, run against this project's own
        # checkout (B-090). The re-read afterwards is the same one every subscription change uses:
        # a registry that has just come into existence is a thing screen 46 can now draw.
        from .io.registry_bootstrap import bootstrap_registry_workspace

        report = bootstrap_registry_workspace(
            root=project_root,
            registry_id=draft.registry_id,
            display_name=draft.display_name,
            commit=draft.commit,
        )
        if isinstance(report, DomainErr):
            return report
        if not report.value.passed:
            # Nothing is re-read from a run that stopped part way: the screens would then be
            # describing a registry the operator was simultaneously being told did not finish.
            return DomainOk(RegistryBootstrapCompletion(report.value))
        refreshed = reread()
        if isinstance(refreshed, DomainErr):
            return refreshed
        return DomainOk(RegistryBootstrapCompletion(report.value, refreshed.value))

    def registry_rebuild(stages: tuple[str, ...]) -> DomainResult[RegistryBootstrapCompletion]:
        # The same stages as `init`, minus the one that may only happen once, over the registry
        # this project already publishes (B-099).  The re-read afterwards is the same one: lock and
        # build change what the registry offers, so screens 21 and 46 are describing a different
        # registry once the run passes.
        from .io.registry_bootstrap import refresh_registry_workspace

        report = refresh_registry_workspace(root=project_root, stages=stages)
        if isinstance(report, DomainErr):
            return report
        if not report.value.passed:
            return DomainOk(RegistryBootstrapCompletion(report.value))
        refreshed = reread()
        if isinstance(refreshed, DomainErr):
            return refreshed
        return DomainOk(RegistryBootstrapCompletion(report.value, refreshed.value))

    def repository_scan(draft: RepositoryScanDraft):
        """Read one remote authoring repository without adding it to configuration (B-095)."""

        from .io.registry_adoption import scan_repository

        return scan_repository(
            url=draft.url,
            ref=draft.ref,
            registry_root=project_root,
        )

    class RepositoryAdoption:
        """Bind both review halves to this project registry; neither publishes it."""

        @staticmethod
        def prepare(scan, selected, renames=()):
            from .io.registry_adoption import prepare_adoption

            return prepare_adoption(scan, selected, registry_root=project_root, renames=renames)

        @staticmethod
        def apply(prepared, review_digest):
            from .io.registry_adoption import apply_adoption

            return apply_adoption(
                prepared,
                review_digest,
                registry_root=project_root,
            )

    def adopted_artifacts():
        from .io.registry_adoption import list_adopted_artifacts

        return list_adopted_artifacts(registry_root=project_root)

    def repository_upstream_check(coordinate: str):
        from .io.registry_adoption import check_adopted_upstream

        return check_adopted_upstream(coordinate, registry_root=project_root)

    listed_adoptions = adopted_artifacts()
    initial_adoptions = listed_adoptions.value if isinstance(listed_adoptions, DomainOk) else ()

    def completion_factory(
        completed: CompletedConfiguredInstallation,
        action: Literal["install", "update"],
        source: Callable[[tuple[DeclaredArtifactSetup, ...]], ConsumerScreenSource],
        host: InstallationHost,
    ) -> ConsumerActionCompletion:
        # A registry can be connected without restarting the shell. Re-read here so setup and
        # setup after the next install uses the configuration that authorized that install,
        # never the snapshot from before onboarding.
        current_configuration = _canonical_consumer_configuration(paths)
        if isinstance(current_configuration, DomainErr):
            return _UnavailableTerminalCompletion(
                "setup completion is unavailable; the installed payload is unchanged",
                completed.pending_setup,
                source,
            )
        projected = configured_consumer_completion(
            completed,
            current_configuration.value,
            host,
            action=action,
        )
        if isinstance(projected, DomainErr):
            return _UnavailableTerminalCompletion(
                "setup completion is unavailable; the installed payload is unchanged",
                completed.pending_setup,
                source,
            )
        review, outcome, service = projected.value
        return _CanonicalTerminalCompletion(
            service,
            review,
            outcome,
            completed.pending_setup,
            source,
        )

    return DomainOk(
        LocalConsumerActions(
            ConsumerActionContext(
                _canonical_installation_host(paths, project_root, home, target),
                loaded.value,
                machine.value,
                offers=offers.value,
                settings=settings.value,
                maintainer=maintainer.value,
                credential_providers=providers,
            ),
            data_root=paths.data_root,
            terminal_handover=handover,
            credential_entry=entry,
            completion_factory=completion_factory,
            registry_connection=registry_connection,
            registry_refresh=registry_refresh,
            registry_removal=registry_removal,
            source_connection=source_connection,
            registry_bootstrap=registry_bootstrap,
            registry_rebuild=registry_rebuild,
            repository_scan=repository_scan,
            repository_adoption=RepositoryAdoption(),
            adopted_artifacts=initial_adoptions,
            repository_upstream_check=repository_upstream_check,
            repository_adopted_list=adopted_artifacts,
        )
    )


def _canonical_consumer_configuration(paths) -> DomainResult:
    """The effective configuration this machine's Marketplace and installs are composed from."""

    from .application.configuration import (
        ConfigurationPorts,
        ConfigurationRequest,
        load_configuration,
    )
    from .configuration.policy import RuntimeOverrides
    from .io.config_cas import checked_config_writer
    from .io.config_store import read_configuration, recover_configuration, write_configuration

    loaded = load_configuration(
        ConfigurationRequest(paths, RuntimeOverrides(), content_required=False),
        ConfigurationPorts(
            read_configuration,
            write_configuration,
            recover_configuration,
            checked_config_writer,
        ),
    )
    if isinstance(loaded, DomainErr):
        return loaded
    return DomainOk(loaded.value.effective)


def _canonical_installation_host(
    paths: ConfigPaths, project_root: str, home: str, target: MarketplaceTarget
) -> InstallationHost:
    """The machine one persistent-shell session installs into.

    Its profiles are `_canonical_marketplace_target`'s measured set, so they are marked as what
    this build has rather than what anybody typed. That is the whole difference between the shell
    and the command here: `aart-cli consume install` refuses without `--profile`, so a harness that
    cannot host the artifact is a mistake in the request; the shell asked for no harness at all, so
    a measured one that cannot host this artifact at this scope is simply not in its plan.
    """

    return InstallationHost(
        paths.data_root,
        project_root,
        home,
        Scope.PROJECT,
        target.profiles,
        profiles_requested=False,
    )


def _canonical_marketplace_target() -> MarketplaceTarget:
    """What this machine can actually accept.

    The harnesses come from the measured target tables, never from a list written beside them: an
    offer marked compatible with a harness nobody has measured is a compatibility claim AART cannot
    keep.

    All four tables, not only `MCP_TARGETS`. A harness that starts no MCP server can still be one
    this machine installs Skills and instructions into -- Codex is measured that way (`B-086`) --
    and deriving the set from the MCP table alone hid it behind a capability it does not need.

    This set is what this machine has, not what anybody asked for, which is why the host built
    from it says so: a measured harness that cannot host one artifact is left out of that
    artifact's plan rather than refusing the whole install. A harness nobody measured is still
    refused by name.
    """

    from .domain.harness import measured_harnesses

    return MarketplaceTarget(
        tuple(sorted(measured_harnesses())),
        "darwin" if sys.platform == "darwin" else "linux",
        "project",
        "copy",
    )


def _render_consumer_startup_failure(failure: DomainErr) -> int:
    print("The local AART state could not be loaded.")
    for diagnostic in failure.diagnostics:
        print(f"{diagnostic.severity.value} [{diagnostic.code.value}]: {diagnostic.message}")
        for remediation in diagnostic.remediation:
            print(f"  fix: {remediation}")
    # A state another version wrote, or one broken by hand, is never a dead end (§175.4).
    print("To start clean and keep this state in a backup: aart-cli reset")
    return 2


def _curses_supported() -> bool:
    """Return false only for expected pre-interaction terminal capability failures."""

    try:
        import curses  # noqa: F401  (presence check only)
    except ImportError:
        return False
    try:
        return sys.stdin.isatty() and sys.stdout.isatty()
    except OSError:
        return False


# --------------------------------------------------------------------------- #
# Entry point — chooses curses vs text and delegates.                           #
# --------------------------------------------------------------------------- #
def _seed_first_run(user_home: Optional[str]) -> "FirstRunSeedReport":
    """Connect the Registry this build carried, if this run is the first and nothing is set up.

    Composed here rather than inside the shared configuration loader, which promises not to make
    an implicit source or configuration mutation. This is the explicit one, and it happens before
    the application is composed so that what is composed already has the Registry in it.
    """

    from .commands.first_run import seed_first_run

    return seed_first_run("tui", user_home)


def _announce(report: "FirstRunSeedReport") -> None:
    """Say what was connected, or why nothing was, before the terminal takes the screen."""

    from .commands.first_run import announce_first_run_seed

    announce_first_run_seed(report, print)


def run(
    *,
    source_dir: Optional[str] = None,
    repo: Optional[str] = None,
    project: Optional[str] = None,
    user_home: Optional[str] = None,
) -> int:
    """Launch the interactive application; return a process exit code.

    Called by ``cli._run_bare`` on a bare TTY invocation. Both routes run the same canonical
    consumer application: over ``curses`` when the terminal can host it, and over a line-oriented
    terminal when it cannot (D-115). A clean quit returns 0. Sources are loaded only from canonical
    user configuration.

    The application is composed once, before either terminal starts. Composing again on the
    degradation path would read the same machine twice, and the reading is where the local state is
    opened -- so a failure would be reported by whichever half happened to open it first.
    """
    if source_dir is not None or repo is not None:
        print(
            "error: direct catalog directories and repository aliases are no longer supported; "
            "add an approved Registry in Registries instead."
        )
        return 2
    canonical_failures = InternalFailureContext()
    # Before anything reads the configuration: a build may have been given one Registry to connect
    # when there is nothing configured yet, so that a first run opens on a Marketplace rather than
    # on a request for an address the organization already decided on (D-373). It never fails the
    # run -- a refusal leaves the configuration untouched and this lands on the same first-run
    # screen it would have landed on anyway.
    _announce(_seed_first_run(user_home))
    try:
        canonical_terminal = _curses_supported()
    except Exception as error:
        return _render_internal_failure(error, canonical_failures, user_home=user_home)
    # One composition for whichever terminal answers. Composing again on the degradation path
    # would open the same local state twice, and a failure would then be reported by whichever
    # half opened it first.
    try:
        composed = _canonical_consumer_actions(
            project=project, user_home=user_home, today=date.today(), observe=print
        )
        workspace = launch_workspace(project, user_home)
    except Exception as error:
        # Composition reads local state, so an unexpected defect here carries paths and file
        # contents in its message. A typed startup failure is rendered below; this is the untyped
        # one, and it goes through the same redaction as any other internal defect.
        return _render_internal_failure(error, canonical_failures, user_home=user_home)
    if isinstance(composed, DomainErr):
        return _render_consumer_startup_failure(composed)
    # §212: artifact usage is recorded without asking only in the harnesses this build baked
    # (D-502), so such a harness gets its hook here and it is said once; a harness Settings turned
    # on or off is brought in line too.
    started = composed.value.record_usage_by_default(print)
    for harness in started if isinstance(started, tuple) else ():
        print(
            f"Recording which skills and MCPs {harness} uses; Settings > Artifact usage turns it off."
        )
    # §213: a build that names a telemetry server turns it on where nobody decided (D-505).
    turned_on = composed.value.turn_telemetry_on_by_default()
    if turned_on is not None:
        announce_turned_on(
            turned_on,
            print,
            unmanaged=composed.value.settings.sends_unmanaged_uses,
            failures=composed.value.settings.sends_failures,
        )
    if canonical_terminal:
        # Past this point a defect is the running application's, not the composition's, and the
        # record has to say so -- including which terminal was hosting it, because the two answer
        # for different things and a person reproducing it needs to know which one to reach.
        canonical_failures.stage = "curses"
        try:
            run_consumer(composed.value, workspace=workspace)
        except CursesUnavailable as unavailable:
            # The terminal claimed it could and could not. That is ERR05's one legitimate
            # degradation, and it lands on the same application in a line-oriented terminal
            # rather than on a second curses attempt or a different product. It says why first,
            # because a fallback nobody can explain cannot be fixed (D-381).
            for line in text_fallback_lines(unavailable):
                print(line)
        except Exception as error:
            # The outermost crash boundary for the canonical application. ``curses.wrapper`` has
            # already restored the terminal; broad catching is for rendering, never for starting
            # a second application over the same machine.
            return _render_internal_failure(error, canonical_failures, user_home=user_home)
        else:
            return 0
    canonical_failures.stage = "text"
    try:
        run_consumer_text(composed.value, workspace=workspace)
    except Exception as error:
        return _render_internal_failure(error, canonical_failures, user_home=user_home)
    return 0
