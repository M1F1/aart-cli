"""The command-line side of an artifact that keeps its own sign-in (§219).

`consume setup` signs in, `consume status`, `consume inputs list` and `doctor` say whether each
installation is signed in, and `consume uninstall` signs out. Each of them comes here for the same
reading of the same exit codes, so no two surfaces can disagree about what a state means. What a
command prints is never seen here: the effect boundary hands back exit codes only.
"""

from __future__ import annotations

import os
import sys
from typing import Callable, Iterable

from aart_cli.application.artifact_account import (
    SignInView,
    change_check_data,
    change_check_lines,
    change_review_line,
    login_command,
    shared_artifact,
    shared_sign_ins,
    sign_in_line,
)
from aart_cli.application.installation_offer import ArtifactPlacement
from aart_cli.domain.artifact_account import SignInState
from aart_cli.domain.installation_owner import (
    InstallationOwner,
    describe_installation,
    installation_key,
)
from aart_cli.domain.receipts import InstalledRecord
from aart_cli.domain.result import Err
from aart_cli.io.artifact_account import (
    InstalledAccount,
    installed_account,
    observe_sign_in,
    run_login,
)
from aart_cli.io.configured_uninstall_action import SignedOut
from aart_cli.io.receipt_store import LocalReceiptStore
from aart_cli.io.terminal_briefing import terminal_present

__all__ = [
    "account_installations",
    "change_check",
    "change_review",
    "installation_accounts",
    "account_subjects",
    "installing_accounts",
    "shared_sign_in",
    "installation_sign_ins",
    "setup_sign_in",
    "setup_sign_in_report",
    "sign_out_report",
    "sign_out_review",
    "sign_in_section",
    "sign_in_views",
]

#: Looked up when called, so a test can say whether a person is at the terminal.
_terminal_present: Callable[[], bool] = terminal_present


def account_installations(
    records: Iterable[InstalledRecord], data_root: str
) -> tuple[InstalledAccount, ...]:
    """The installations among `records` whose artifact keeps its own sign-in, in order."""

    found = (installed_account(record, data_root) for record in records)
    return tuple(item for item in found if item is not None)


def sign_in_views(accounts: tuple[InstalledAccount, ...]) -> tuple[SignInView, ...]:
    """Edge: ask each installation's `status`."""

    return tuple(observe_sign_in(item) for item in accounts)


def sign_in_section(views: tuple[SignInView, ...]) -> tuple[str, ...]:
    """The text a report shows for its sign-ins, or nothing where no artifact keeps one."""

    if not views:
        return ()
    return (
        "Sign-in (kept by the artifact itself; aart-cli never sees it):",
        *(f"  {describe_installation(view.installation)}: {sign_in_line(view)}" for view in views),
    )


def _outcome(view: SignInView) -> str:
    if view.state is SignInState.SIGNED_IN:
        return "PASS"
    return "NOT CONFIGURED" if view.needs_person else "BLOCKED"


def setup_sign_in(
    accounts: tuple[InstalledAccount, ...], *, confirmed: bool
) -> tuple[list[dict[str, object]], tuple[str, ...], bool]:
    """Edge: review, or with `confirmed` carry out, the sign-in of each installation.

    Reviewed, each installation's state is asked and what `--yes` would do is said. Confirmed, an
    installation that is not signed in runs its `login` on this terminal and is asked again
    afterwards. Without a terminal nothing runs: it stays `NOT CONFIGURED`, with the exact command
    a person runs in one. The report says whether `login` ran and how it ended, never what it
    printed. The third value is whether every installation is signed in afterwards.
    """

    entries: list[dict[str, object]] = []
    lines: list[str] = []
    for account in accounts:
        before = observe_sign_in(account)
        after = before
        login: dict[str, object] = {"ran": False, "exit": None, "result": ""}
        if before.state is SignInState.NOT_SIGNED_IN:
            if not confirmed:
                login["result"] = "--yes runs it on this terminal"
            elif not _terminal_present():
                login["result"] = "not run: no terminal; a person runs the command in one"
            else:
                print(
                    f"Signing in: {before.summary} for {describe_installation(before.installation)}"
                    " (the artifact asks; aart-cli reads none of it)",
                    file=sys.stderr,
                    flush=True,
                )
                ran = run_login(account)
                login = {"ran": True, "exit": ran.exit_code, "result": ran.reason}
                after = observe_sign_in(account)
        entry = {
            **after.to_data(),
            "before": before.state.value,
            "login": login,
            "outcome": _outcome(after) if confirmed else "",
        }
        entries.append(entry)
        lines.append(f"  {describe_installation(after.installation)}: {sign_in_line(after)}")
        if login["result"]:
            lines.append(f"    login: {login['result']}")
    ok = all(item["state"] == SignInState.SIGNED_IN.value for item in entries)
    return entries, ("Sign-in:", *lines) if lines else (), ok


def installation_accounts(
    data_root: str, installations: frozenset[str]
) -> tuple[InstalledAccount, ...]:
    """Edge: each of these installations whose artifact keeps its own sign-in. Runs nothing."""

    records = LocalReceiptStore(os.path.join(data_root, "state")).installations()
    if isinstance(records, Err):
        return ()
    return account_installations(
        (
            record
            for record in records.value
            if installation_key(record.coordinate, record.receipt.owner) in installations
        ),
        data_root,
    )


def installation_sign_ins(data_root: str, installations: frozenset[str]) -> tuple[SignInView, ...]:
    """Edge: the sign-in of each of these installations whose artifact keeps its own (§219)."""

    return sign_in_views(installation_accounts(data_root, installations))


def change_review(accounts: tuple[InstalledAccount, ...]) -> tuple[str, ...]:
    """The review line of a config change for each installation that keeps its own sign-in."""

    return tuple(
        change_review_line(str(item.record.coordinate).partition("@")[0]) for item in accounts
    )


def change_check(
    accounts: tuple[InstalledAccount, ...],
) -> tuple[list[dict[str, object]], tuple[str, ...]]:
    """Edge: ask `status` of each installation after a config change, and say what it answered.

    Reuses what `doctor` and the setup flow run. Nothing it does can undo the change (D-559).
    """

    views = sign_in_views(accounts)
    lines = tuple(line for view in views for line in change_check_lines(view))
    return [change_check_data(view) for view in views], lines


def sign_out_review(
    sign_out: tuple[InstalledAccount, ...], kept: tuple[tuple[str, tuple[str, ...]], ...]
) -> tuple[dict[str, object], tuple[str, ...]]:
    """What an uninstall's review says about sign-ins, or nothing where none is involved."""

    if not sign_out and not kept:
        return {}, ()
    planned = [
        {
            "installation": item.installation,
            "summary": item.declaration.summary,
            "command": login_command(item.argv(item.declaration.logout)),
        }
        for item in sign_out
    ]
    staying = [{"installation": key, "shared_with": list(others)} for key, others in kept]
    lines: list[str] = []
    if planned:
        lines.append("Signed out before removal, by the artifact's own logout:")
        lines.extend(
            f"  - {describe_installation(str(item['installation']))}: {item['summary']}"
            for item in planned
        )
    for key, others in kept:
        lines.append(
            f"Sign-in kept for {describe_installation(key)}: "
            + ", ".join(describe_installation(other) for other in others)
            + " may use it and stays installed"
        )
    return {"planned": planned, "kept": staying}, tuple(lines)


def sign_out_report(
    results: tuple[SignedOut, ...],
) -> tuple[list[dict[str, object]], tuple[str, ...]]:
    """How each sign-out ended. A failed one is said plainly, with the command that failed."""

    data: list[dict[str, object]] = [
        {
            "installation": item.installation,
            "summary": item.summary,
            "outcome": "signed out" if item.succeeded else "failed",
            "reason": item.reason,
            "command": item.command,
        }
        for item in results
    ]
    lines: list[str] = []
    for item in results:
        name = describe_installation(item.installation)
        if item.succeeded:
            lines.append(f"Signed out: {name} ({item.summary}).")
        else:
            lines.append(
                f"warning: signing out of {name} failed: logout {item.reason}. Its sign-in "
                f"({item.summary}) may remain where the artifact keeps it; the artifact's "
                f"documentation says how to remove it by hand. The command was: {item.command}"
            )
    return data, tuple(lines)


def account_subjects(accounts: tuple[InstalledAccount, ...]) -> tuple[tuple[str, str], ...]:
    """The `(installation key, artifact)` pair of each installation a setup signs in."""

    return tuple(
        (
            installation_key(item.record.coordinate, item.record.receipt.owner),
            shared_artifact(item.record.coordinate),
        )
        for item in accounts
    )


def installing_accounts(
    placements: tuple[ArtifactPlacement, ...], owners: tuple[InstallationOwner, ...]
) -> tuple[tuple[str, str], ...]:
    """The `(installation key, artifact)` pair of each installation an install creates whose
    artifact keeps its own sign-in: the ones whose launcher forwards its arguments (§219)."""

    return tuple(
        (
            installation_key(placement.artifact.version.coordinate, owner),
            shared_artifact(placement.artifact.version.coordinate),
        )
        for placement, owner in zip(placements, owners, strict=False)
        if placement.description.contract is not None
        and placement.description.contract.forwards_arguments
    )


def shared_sign_in(
    data_root: str, subjects: tuple[tuple[str, str], ...]
) -> tuple[list[dict[str, object]], tuple[str, ...]]:
    """Edge: ask `status` of each other installation whose sign-in the `subjects` share (D-542).

    Said in the uninstall's style -- which installation, and its state -- so a person installing
    or setting up a second installation knows it signs in, and is later signed out, as one with
    them. Nothing is said, and nothing is run, where no other installation shares it.
    """

    if not subjects:
        return [], ()
    records = LocalReceiptStore(os.path.join(data_root, "state")).installations()
    if isinstance(records, Err):
        return [], ()
    artifacts = {artifact for _, artifact in subjects}
    accounts = account_installations(
        (record for record in records.value if shared_artifact(record.coordinate) in artifacts),
        data_root,
    )
    by_key = dict(zip((key for key, _ in account_subjects(accounts)), accounts, strict=True))
    others = shared_sign_ins(
        subjects,
        tuple((key, shared_artifact(item.record.coordinate)) for key, item in by_key.items()),
    )
    views = sign_in_views(tuple(by_key[key] for key in others))
    return [view.to_data() for view in views], tuple(
        f"Sign-in shared with {describe_installation(view.installation)}: {view.state.value}"
        for view in views
    )


def setup_sign_in_report(
    accounts: tuple[InstalledAccount, ...], data_root: str, *, confirmed: bool
) -> tuple[dict[str, object], tuple[str, ...], bool]:
    """Edge: what `consume setup` reports about sign-ins, as payload fields, lines and whether
    every installation is signed in: `setup_sign_in`, then who else shares it (D-542). Nothing,
    and nothing run, where no installation keeps its own sign-in."""

    if not accounts:
        return {}, (), True
    signing, lines, signed_in = setup_sign_in(accounts, confirmed=confirmed)
    shared, shared_lines = shared_sign_in(data_root, account_subjects(accounts))
    fields: dict[str, object] = {"sign_in": signing}
    if shared:
        fields["shared_sign_in"] = shared
    return fields, lines + shared_lines, signed_in
