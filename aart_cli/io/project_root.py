"""Edge: the one spelling of a project directory every command acts under (D-544)."""

from __future__ import annotations

import os

from aart_cli.domain.harness import Scope
from aart_cli.domain.installation_owner import recorded_spelling
from aart_cli.domain.result import Err
from aart_cli.io.receipt_store import LocalReceiptStore


def project_root_for(data_root: str, project: str | None) -> str:
    """The requested project (or the current directory), however it was spelled.

    Receipts are only read. An unreadable store yields the resolved path; the command that reads
    the receipts itself reports why.
    """

    resolved = os.path.realpath(project or os.getcwd())
    stored = LocalReceiptStore(os.path.join(data_root, "state")).installations()
    if isinstance(stored, Err):
        return resolved
    return recorded_spelling(
        tuple(
            (owner.root, os.path.realpath(owner.root))
            for item in stored.value
            if (owner := item.receipt.owner) is not None and owner.scope is Scope.PROJECT
        ),
        resolved,
    )
