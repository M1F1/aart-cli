"""Running an installed artifact's own account commands (§219). The effect boundary.

An artifact that keeps its own sign-in declares `status`, `login` and `logout` as arguments of its
entry point. They are run here, and only here, through the installed launcher with the harness it
was registered with -- the interpreter, entry file and environment the harness starts the server
with -- and only after the launcher on disk is shown to be the one its receipt records.

Nothing a command prints is read. `status` and `logout` run with no terminal and their output is
discarded; `login` is lent the person's terminal, with its standard output sent to standard error
so a `--json` report on standard output stays one document. What comes back is an exit code, or
none, and aart-cli's own sentence about it -- never a token, an account name or a line of output.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from aart_cli.application.artifact_account import (
    AccountRun,
    SignInView,
    login_command,
    setup_command,
)
from aart_cli.domain.artifact_account import AccountDeclaration, account_argv, sign_in_state
from aart_cli.domain.installation_owner import installation_key
from aart_cli.domain.receipts import InstallationReceipt, InstalledRecord
from aart_cli.domain.result import Err
from aart_cli.io.object_store import read_object
from aart_cli.protocol.authoring import AUTHORING_EXTENSION, account_from_intent
from aart_cli.protocol.json import JsonValue
from aart_cli.protocol.native_schema import parse_artifact_manifest
from aart_cli.protocol.native_tree import SnapshotEntryKind
from aart_cli.store.model import ObjectReadRequest, object_store_paths

__all__ = [
    "STATUS_TIMEOUT_SECONDS",
    "InstalledAccount",
    "installed_account",
    "installed_intent",
    "observe_sign_in",
    "run_login",
    "run_logout",
    "run_status",
]

#: The process's own standard error, by descriptor: `sys.stderr` may be replaced by a buffer.
_STANDARD_ERROR = 2

#: Long enough for a server that refreshes its token over a slow network before it answers.
STATUS_TIMEOUT_SECONDS = 30.0


def installed_intent(
    record: InstalledRecord, data_root: str
) -> tuple[JsonValue | None, str | None]:
    """The authoring intent the installed content carries, or why it cannot be read."""

    receipt = record.receipt
    if not isinstance(receipt, InstallationReceipt):
        return None, "the installation record is not an installed MCP"
    if receipt.object_digest is None:
        return None, "the installation record does not identify its immutable content"
    loaded = read_object(ObjectReadRequest(object_store_paths(data_root), receipt.object_digest))
    if isinstance(loaded, Err) or loaded.value is None:
        return None, "the installed canonical content is unavailable"
    entry = next(
        (
            item
            for item in loaded.value.candidate.entries
            if str(item.path) == "artifact.json" and item.kind is SnapshotEntryKind.FILE
        ),
        None,
    )
    if entry is None:
        return None, "the installed canonical content has no artifact manifest"
    parsed = parse_artifact_manifest(entry.content, path="artifact.json")
    if isinstance(parsed, Err):
        return None, "the installed canonical artifact manifest is invalid"
    return dict(parsed.value.extensions).get(AUTHORING_EXTENSION), None


@dataclass(frozen=True, slots=True)
class InstalledAccount:
    """One installation of an artifact that keeps its own sign-in, and how to reach it."""

    record: InstalledRecord
    declaration: AccountDeclaration

    @property
    def receipt(self) -> InstallationReceipt:
        receipt = self.record.receipt
        assert isinstance(receipt, InstallationReceipt) and receipt.owner is not None
        return receipt

    @property
    def installation(self) -> str:
        return installation_key(self.record.coordinate, self.receipt.owner)

    def argv(self, arguments: tuple[str, ...]) -> tuple[str, ...]:
        owner = self.receipt.owner
        assert owner is not None
        return account_argv(self.receipt.launcher, owner.harness, arguments)


def installed_account(record: InstalledRecord, data_root: str) -> InstalledAccount | None:
    """The account this installation's content declares, or `None` for every other one."""

    receipt = record.receipt
    if (
        record.coordinate.artifact.kind != "mcp"
        or not isinstance(receipt, InstallationReceipt)
        or receipt.owner is None
    ):
        return None
    intent, _ = installed_intent(record, data_root)
    declaration = account_from_intent(intent)
    return None if declaration is None else InstalledAccount(record, declaration)


def _launcher_problem(receipt: InstallationReceipt) -> str | None:
    """Why the launcher on disk may not be run, or `None` when it is the one recorded."""

    if not os.path.isfile(receipt.launcher) or not os.access(receipt.launcher, os.X_OK):
        return "the installed launcher is absent or not executable"
    try:
        content = Path(receipt.launcher).read_bytes()
    except OSError:
        return "the installed launcher cannot be read"
    if hashlib.sha256(content).hexdigest() != receipt.launcher_digest.value:
        return "the installed launcher differs from its receipt"
    if not os.path.isdir(receipt.root):
        return "the installation root is unavailable"
    return None


def _run(account: InstalledAccount, arguments: tuple[str, ...], *, timeout: float) -> AccountRun:
    """Edge: one account command with no terminal, its output discarded unread."""

    problem = _launcher_problem(account.receipt)
    if problem is not None:
        return AccountRun(None, problem)
    try:
        completed = subprocess.run(
            account.argv(arguments),
            cwd=account.receipt.root,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            start_new_session=True,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return AccountRun(None, f"did not finish within {timeout:g} s")
    except OSError:
        return AccountRun(None, "could not be started")
    return AccountRun(completed.returncode, f"exited {completed.returncode}")


def run_status(account: InstalledAccount, *, timeout: float = STATUS_TIMEOUT_SECONDS) -> AccountRun:
    """Edge: the artifact's `status`."""

    return _run(account, account.declaration.status, timeout=timeout)


def run_logout(account: InstalledAccount, *, timeout: float = STATUS_TIMEOUT_SECONDS) -> AccountRun:
    """Edge: the artifact's `logout`."""

    return _run(account, account.declaration.logout, timeout=timeout)


def run_login(account: InstalledAccount) -> AccountRun:
    """Edge: the artifact's `login`, attached to the person's terminal.

    The person reads a code and opens a page, which takes as long as it takes, so there is no
    deadline; Ctrl-C ends it. Its standard output goes to standard error, so nothing it prints
    can enter a JSON report, and nothing it prints is read.
    """

    problem = _launcher_problem(account.receipt)
    if problem is not None:
        return AccountRun(None, problem)
    try:
        sys.stderr.flush()
        completed = subprocess.run(
            account.argv(account.declaration.login),
            cwd=account.receipt.root,
            stdout=_STANDARD_ERROR,
            check=False,
        )
    except KeyboardInterrupt:
        return AccountRun(None, "was interrupted")
    except (OSError, ValueError):
        return AccountRun(None, "could not be started")
    return AccountRun(completed.returncode, f"exited {completed.returncode}")


def observe_sign_in(account: InstalledAccount, *, run: AccountRun | None = None) -> SignInView:
    """Edge: run `status` (unless `run` already holds its answer) and say what it means."""

    answered = run_status(account) if run is None else run
    owner = account.receipt.owner
    assert owner is not None
    return SignInView(
        account.installation,
        str(account.record.coordinate),
        owner.label,
        account.declaration.summary,
        sign_in_state(answered.exit_code),
        answered.reason,
        setup_command(str(account.record.coordinate), owner),
        login_command(account.argv(account.declaration.login)),
    )
