"""What each surface says and does about an artifact that keeps its own sign-in (§219). Pure.

The effects -- running the installed launcher with an account command -- are `aart_cli.io`'s. This
module turns what came back (an exit code, or none) into the words, stages and plans the commands
show, and decides which installations an uninstall signs out of. It never sees a command's output,
because the effect boundary never hands it over.
"""

from __future__ import annotations

import hashlib
import shlex
from dataclasses import dataclass

from aart_cli.application.mcp_smoke import SmokeOutcome, SmokeStage, SmokeStageResult
from aart_cli.domain.artifact_account import SignInState
from aart_cli.domain.identifiers import ArtifactCoordinate, ObjectDigest
from aart_cli.domain.installation_owner import InstallationOwner

__all__ = [
    "AccountRun",
    "SignInView",
    "SignOutPlan",
    "account_stage",
    "change_check_data",
    "change_check_lines",
    "change_review_line",
    "login_command",
    "plan_sign_outs",
    "setup_command",
    "shared_artifact",
    "shared_sign_ins",
    "sign_in_line",
    "sign_out_review_digest",
]


@dataclass(frozen=True, slots=True)
class AccountRun:
    """How one account command ended: its exit code, or none, and that said in words.

    `reason` is aart-cli's own sentence (`exited 3`, `did not finish within 30 s`), never anything
    the command printed.
    """

    exit_code: int | None
    reason: str


def setup_command(coordinate: str, owner: InstallationOwner) -> str:
    """The command that signs this one installation in, ready to copy into a terminal."""

    words = [
        "aart-cli",
        "consume",
        "setup",
        coordinate.partition("@")[0],
        "--profile",
        owner.label,
        "--scope",
        owner.scope.value,
    ]
    if owner.scope.value == "project":
        words += ["--project", owner.root]
    words.append("--yes")
    return " ".join(shlex.quote(word) for word in words)


def login_command(argv: tuple[str, ...]) -> str:
    """The artifact's own login, through its installed launcher, as one shell line."""

    return " ".join(shlex.quote(word) for word in argv)


@dataclass(frozen=True, slots=True)
class SignInView:
    """One installation's sign-in, as status, doctor, inputs and setup show it."""

    installation: str
    coordinate: str
    harness: str
    summary: str
    state: SignInState
    reason: str
    setup: str
    login: str

    @property
    def needs_person(self) -> bool:
        """Whether a person still owes something before the server can work."""

        return self.state in {SignInState.NOT_SIGNED_IN, SignInState.CONFIGURATION_ERROR}

    def to_data(self) -> dict[str, object]:
        return {
            "installation": self.installation,
            "coordinate": self.coordinate,
            "harness": self.harness,
            "summary": self.summary,
            "state": self.state.value,
            "reason": self.reason,
            "command": self.setup if self.needs_person else "",
            "login": self.login,
        }


def sign_in_line(view: SignInView) -> str:
    """One line a person reads: whose sign-in, its state, and what fixes it."""

    head = f"{view.summary}: {view.state.value}"
    if view.state is SignInState.NOT_SIGNED_IN:
        return f"{head}; sign in with `{view.setup}`"
    if view.state is SignInState.CONFIGURATION_ERROR:
        return (
            f"{head} ({view.reason}); check its configuration with `aart-cli consume inputs list`"
        )
    if view.state is SignInState.UNKNOWN:
        return f"{head} ({view.reason})"
    return head


def change_review_line(artifact: str) -> str:
    """What the review of a config change says about an artifact that keeps its own sign-in.

    aart-cli does not know which inputs a sign-in depends on and does not guess, so the line is
    the same for every change to a config value of such an installation (D-559).
    """

    return (
        f"{artifact} has its own sign-in; this change may need signing in again. "
        "aart-cli checks after the change."
    )


def change_check_lines(view: SignInView) -> tuple[str, ...]:
    """What the result says once `status` was asked after a config change.

    A state nobody could establish (`status` failed, timed out or never started) is said to be
    unchecked, with the command that signs in, and says the change itself stays done (D-559).
    """

    if view.state is SignInState.SIGNED_IN:
        return (f"Sign-in: {view.summary}: still signed in after the change.",)
    if view.state is SignInState.UNKNOWN:
        return (
            f"Sign-in: {view.summary}: could not be checked after the change (status "
            f"{view.reason}). The change itself is done. If it is needed, sign in with "
            f"`{view.setup}`",
        )
    return (f"Sign-in: {sign_in_line(view)} (after the change)",)


def change_check_data(view: SignInView) -> dict[str, object]:
    """The report's sign-in entry after a change: the view, and whether `status` answered."""

    command = view.setup if view.needs_person or view.state is SignInState.UNKNOWN else ""
    return {
        **view.to_data(),
        "checked": view.state is not SignInState.UNKNOWN,
        "command": command,
    }


def account_stage(view: SignInView) -> SmokeStageResult | None:
    """What the installation stage of `mcp test` is when the sign-in is not in place, or `None`.

    Not signed in and a configuration error are `NOT CONFIGURED`: a person owes a step, and the
    reason names it. A state nobody could establish is `BLOCKED`: the server may be fine, and so
    may the sign-in, so it is neither a pass nor a broken server (D-538).
    """

    if view.state is SignInState.SIGNED_IN:
        return None
    if view.state is SignInState.NOT_SIGNED_IN:
        return SmokeStageResult(
            SmokeStage.INSTALLATION,
            SmokeOutcome.NOT_CONFIGURED,
            f"not signed in ({view.summary}); a person signs in with `{view.setup}`",
        )
    if view.state is SignInState.CONFIGURATION_ERROR:
        return SmokeStageResult(
            SmokeStage.INSTALLATION,
            SmokeOutcome.NOT_CONFIGURED,
            f"the sign-in is not configured ({view.summary}: status {view.reason}); check the "
            "installation's configuration with `aart-cli consume inputs list`",
        )
    return SmokeStageResult(
        SmokeStage.INSTALLATION,
        SmokeOutcome.BLOCKED,
        f"the sign-in state is unknown ({view.summary}: status {view.reason}); test again "
        "later, or sign in with `" + view.setup + "`",
    )


@dataclass(frozen=True, slots=True)
class SignOutPlan:
    """Which removed installations an uninstall signs out of, and which keep their sign-in.

    `sign_out` and `kept` hold installation keys. A sign-in is the artifact's, not one
    installation's -- m365-mcp keeps one per tenant and client -- so signing out while another
    installation of the same artifact stays would sign that one out too (§219, INV-313's rule that
    an uninstall leaves what it does not remove as it was).
    """

    sign_out: tuple[str, ...]
    kept: tuple[tuple[str, tuple[str, ...]], ...]


def plan_sign_outs(
    removed: tuple[tuple[str, str], ...], remaining: tuple[tuple[str, str], ...]
) -> SignOutPlan:
    """Plan the sign-outs of an uninstall.

    `removed` and `remaining` are `(installation key, artifact)` pairs, where `artifact` names the
    artifact without its version: the account-declaring installations this uninstall removes, and
    every installation it leaves. A removed installation is signed out exactly when nothing that
    remains is the same artifact; otherwise it is kept, naming the installations that remain.
    """

    sign_out: list[str] = []
    kept: list[tuple[str, tuple[str, ...]]] = []
    for key, artifact in sorted(set(removed)):
        others = tuple(sorted({other for other, name in remaining if name == artifact}))
        if others:
            kept.append((key, others))
        else:
            sign_out.append(key)
    return SignOutPlan(tuple(sign_out), tuple(kept))


def sign_out_review_digest(base: ObjectDigest, sign_outs: tuple[str, ...]) -> ObjectDigest:
    """The digest an uninstall's review is confirmed by, covering the sign-outs it will run.

    With none it is `base` itself, so an uninstall of anything that keeps no sign-in is reviewed
    and confirmed exactly as before. With some, it is the SHA-256 of the base digest and each
    installation key, one per line, in order: confirming it runs exactly the sign-outs reviewed.
    """

    if not sign_outs:
        return base
    text = "\n".join((str(base), *sign_outs)) + "\n"
    return ObjectDigest("sha256", hashlib.sha256(text.encode("utf-8")).hexdigest())


def shared_artifact(coordinate: ArtifactCoordinate) -> str:
    """An artifact's kind and name, the same from any Registry: what one sign-in may be shared by."""

    return f"{coordinate.artifact.kind}/{coordinate.artifact.name}"


def _unversioned(key: str) -> str:
    """An installation key without its version: the same installation before and after an update."""

    coordinate, separator, owner = key.partition("#")
    return coordinate.partition("@")[0] + separator + owner


def shared_sign_ins(
    subjects: tuple[tuple[str, str], ...], installed: tuple[tuple[str, str], ...]
) -> tuple[str, ...]:
    """The installed installations whose sign-in the `subjects` would share, sorted (D-542).

    Both are `(installation key, artifact)` pairs, as for `plan_sign_outs`: `subjects` are the
    account-declaring installations an install or setup acts on, `installed` the account-declaring
    installations already on this machine. Another installation of a subject's artifact shares its
    sign-in, because the sign-in is the artifact's; a subject itself, at whatever version, does not.
    """

    artifacts = {artifact for _, artifact in subjects}
    own = {_unversioned(key) for key, _ in subjects}
    return tuple(
        sorted(
            {
                key
                for key, artifact in installed
                if artifact in artifacts and _unversioned(key) not in own
            }
        )
    )
