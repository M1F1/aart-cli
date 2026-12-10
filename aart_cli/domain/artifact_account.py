"""An MCP that keeps its own sign-in, and what aart-cli may know about it (§219).

Some servers sign a person in themselves -- a device-code OAuth whose tokens the server keeps in
the login Keychain and refreshes on its own. Such a token is no credential input: nobody types it at
install, it changes on every refresh, and it must never be in the server's environment. aart-cli
therefore never holds it. What an artifact declares instead is three commands of its own entry
point -- `status`, `login`, `logout` -- and aart-cli drives the life cycle through them.

Everything aart-cli learns comes from an exit code. The meanings are fixed here, not declared, so
there is one contract to implement and one to review:

| exit | `status` | `login` | `logout` |
|---|---|---|---|
| 0 | signed in | signed in | the sign-in is gone (also when there was none) |
| 3 | not signed in | the person did not finish | -- |
| 2 | configuration error | configuration error | configuration error |
| anything else | unknown | failed | failed |

No output of any command is read, kept or shown: a status line may name a person, and a careless
server's may hold a token. A command that cannot be started, or does not finish in time, has no exit
code, and that is `unknown` as well.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

__all__ = [
    "ACCOUNT_COMMAND_LIMIT",
    "AccountDeclaration",
    "SignInState",
    "account_argv",
    "logout_succeeded",
    "sign_in_state",
]

#: How many words one account command may have, and how long each may be. Generous for any real
#: CLI, and small enough that a declaration cannot smuggle a script into an argument vector.
ACCOUNT_COMMAND_LIMIT = 8
_WORD_LIMIT = 128
_SUMMARY_LIMIT = 200

SIGNED_IN_EXIT = 0
CONFIGURATION_ERROR_EXIT = 2
NOT_SIGNED_IN_EXIT = 3

_HARNESS = re.compile(r"^[a-z0-9-]+$")


class SignInState(str, Enum):
    """What `status` answered, as a person reads it."""

    SIGNED_IN = "signed in"
    NOT_SIGNED_IN = "not signed in"
    CONFIGURATION_ERROR = "configuration error"
    UNKNOWN = "unknown"


def sign_in_state(exit_code: int | None) -> SignInState:
    """The state one `status` exit code means; `None` is a command that never answered."""

    if exit_code == SIGNED_IN_EXIT:
        return SignInState.SIGNED_IN
    if exit_code == NOT_SIGNED_IN_EXIT:
        return SignInState.NOT_SIGNED_IN
    if exit_code == CONFIGURATION_ERROR_EXIT:
        return SignInState.CONFIGURATION_ERROR
    return SignInState.UNKNOWN


def logout_succeeded(exit_code: int | None) -> bool:
    """Whether `logout` left no sign-in behind. Only 0 says so."""

    return exit_code == SIGNED_IN_EXIT


def _command(value: object, label: str) -> tuple[str, ...]:
    if not isinstance(value, tuple) or not value or len(value) > ACCOUNT_COMMAND_LIMIT:
        raise ValueError(
            f"account command {label} is one to {ACCOUNT_COMMAND_LIMIT} arguments of the "
            "artifact's own entry point"
        )
    for word in value:
        if (
            not isinstance(word, str)
            or not word
            or word != word.strip()
            or len(word) > _WORD_LIMIT
            or any(character in word for character in "\r\n\x00")
        ):
            raise ValueError(
                f"each argument of account command {label} is one unpadded line of at most "
                f"{_WORD_LIMIT} characters"
            )
    return value


@dataclass(frozen=True, slots=True)
class AccountDeclaration:
    """The three account commands an artifact declares, as arguments to its own entry point."""

    summary: str
    status: tuple[str, ...]
    login: tuple[str, ...]
    logout: tuple[str, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.summary, str)
            or not self.summary
            or self.summary != self.summary.strip()
            or len(self.summary) > _SUMMARY_LIMIT
            or any(character in self.summary for character in "\r\n\x00")
        ):
            raise ValueError(f"account summary is one line of at most {_SUMMARY_LIMIT} characters")
        _command(self.status, "status")
        _command(self.login, "login")
        _command(self.logout, "logout")


def account_argv(launcher: str, harness: str, arguments: tuple[str, ...]) -> tuple[str, ...]:
    """The exact argument vector one account command is run as.

    The installed launcher, the harness it was registered with, then the declared arguments: the
    same interpreter, entry file and environment the harness starts the server with, because the
    configuration a launcher reads (a tenant, the enabled tools) decides which sign-in is meant.
    """

    if not isinstance(launcher, str) or not launcher.startswith("/"):
        raise ValueError("an account command runs an installed launcher by its absolute path")
    if not isinstance(harness, str) or _HARNESS.fullmatch(harness) is None:
        raise ValueError("an account command names the harness its launcher was registered with")
    return (launcher, harness, *_command(arguments, "arguments"))
