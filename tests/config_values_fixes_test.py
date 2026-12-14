"""D-557: what `consume inputs` and `upstream adopt` say about a value, a choice and a path."""

from __future__ import annotations

import contextlib
import io
import json
import os
import pathlib
import sys
import unittest
from unittest import mock

from aart_cli import cli
from aart_cli.application.consumer_ui import (
    ConsumerActionKind,
    ConsumerUiCommand,
    ConsumerUiCommandKind,
    ConsumerUiState,
    InstallationConfigDraft,
    InstallationConfigField,
)
from aart_cli.application.consumer_views import (
    ConsumerScreen,
    ConsumerSession,
)
from aart_cli.configuration.model import is_local_location
from aart_cli.domain.inputs import (
    ChoiceOption,
    InputChoices,
    already_empty_text,
    choices_hint,
    config_review_from,
    config_review_to,
)
from aart_cli.domain.result import Ok
from aart_cli.io.python_runtime import LocalPythonRuntime, ProcessOutcome
from tests.artifact_installation_e2e_test import MANIFEST, SERVER_SOURCE
from tests.configured_install_command_e2e_test import _environment
from tests.consumer_application_e2e_test import _actions
from tests.registry_repository_scan_test import _Lab

# This module stays clear of `config_values_test`, which needs Hypothesis to be imported.
NAME = "company/mcp/github"
INSTALL = ("consume", "install", NAME, "--profile", "claude")


def _fake_python(runtime: LocalPythonRuntime, argv: tuple[str, ...], *_: object) -> Ok:
    """Stand in for `venv` and pip: these tests are about values, and `ensurepip` can fail (B-297)."""

    if argv[1:3] == ("-m", "venv"):
        binaries = pathlib.Path(argv[3]) / "bin"
        binaries.mkdir(parents=True, exist_ok=True)
        (binaries / "python").symlink_to(sys.executable)
    return Ok(ProcessOutcome(0, "", ""))


_NO_PIP = mock.patch.object(LocalPythonRuntime, "_execute", _fake_python)


def setUpModule() -> None:
    _NO_PIP.start()


def tearDownModule() -> None:
    _NO_PIP.stop()


def _setting(identifier: str, variable: str, **fields: object) -> dict[str, object]:
    return {
        "id": identifier,
        "kind": "config",
        "inject": {"type": "environment", "variable": variable},
        **fields,
    }


def _choices(multiple: bool, *values: str) -> dict[str, object]:
    return {"multiple": multiple, "options": [{"value": v, "label": v} for v in values]}


def _inputs(env, *argv: str, as_json: bool = True) -> tuple[int, str]:
    out = io.StringIO()
    with (
        mock.patch.dict(os.environ, env.xdg, clear=False),
        mock.patch("os.getcwd", return_value=str(env.project)),
        mock.patch("aart_cli.commands.marketplace._credential_providers", lambda: ()),
        contextlib.redirect_stdout(out),
    ):
        flags = ("--json",) if as_json else ()
        code = cli.main(["consume", "inputs", *argv, "--project", str(env.project), *flags])
    return code, out.getvalue()


def _config_file(env) -> str:
    path = env.project / ".claude/aart-cli/mcp/company/github/config/claude.conf"
    return path.read_text(encoding="utf-8")


_INPUTS = [
    _setting("tenant", "TENANT", required=False, default="organizations"),
    _setting("client-id", "CLIENT_ID", default="abc"),
    _setting(
        "tools",
        "TOOLS",
        required=False,
        default="teams-read",
        choices=_choices(True, "teams-read", "teams-send"),
        help={"empty_means": "no tool group: the server offers no tools"},
    ),
    _setting("note", "NOTE", required=False),
    _setting("mode", "MODE", required=False, choices=_choices(False, "read", "write")),
]

AUTHORED = (
    ("github/aart-cli.json", json.dumps({**MANIFEST, "inputs": _INPUTS})),
    ("github/server.py", SERVER_SOURCE),
    ("github/requirements.txt", "# no third-party packages\n"),
)

OPTIONS = (ChoiceOption("a", "A"), ChoiceOption("b", "B"))


def _unset(env, name: str) -> None:
    """Clear a stored value, so the installation runs a default nobody set."""

    code, out = _inputs(env, "set", NAME, f"{name}=", "--yes")
    assert code == 0, out


class WordsTest(unittest.TestCase):
    def test_from_marks_a_default_nobody_set(self) -> None:
        self.assertEqual(config_review_from(None, "d"), "d (default)")
        self.assertEqual(config_review_from("d", "d"), "d (default)")
        self.assertEqual(config_review_from("x", "d"), "x")
        self.assertEqual(config_review_from(None, None), "(empty)")

    def test_to_says_what_empty_means(self) -> None:
        self.assertEqual(config_review_to("x", "d", "m"), "x")
        self.assertEqual(config_review_to("", "d", "m"), "(empty: m)")
        self.assertEqual(config_review_to("", "d", None), "d (default)")
        self.assertEqual(config_review_to("", None, None), "(empty)")

    def test_already_empty(self) -> None:
        self.assertEqual(
            already_empty_text("tenant", "organizations", None),
            "tenant is already empty, which means its default: organizations",
        )
        self.assertEqual(
            already_empty_text("chats", None, "no chat"),
            "chats is already empty, which means: no chat",
        )
        self.assertEqual(already_empty_text("note", None, None), "note is already empty")

    def test_choices_hint(self) -> None:
        self.assertEqual(
            choices_hint(InputChoices(True, OPTIONS)), "one or more of: a, b, comma separated"
        )
        self.assertEqual(choices_hint(InputChoices(False, OPTIONS)), "one of: a, b")

    def test_what_is_a_local_location(self) -> None:
        for local in ("/work/repo", "./repo", "../repo", ".", "~/repo", "work/repo", "file:///r"):
            self.assertTrue(is_local_location(local), local)
        for remote in (
            "https://host.example/o/r.git",
            "ssh://git@host.example/o/r.git",
            "git@host.example:o/r.git",
            "http://host.example/o/r.git",
        ):
            self.assertFalse(is_local_location(remote), remote)


class SetReviewTest(unittest.TestCase):
    def test_from_shows_the_default_nobody_set(self) -> None:
        with _environment(authored=AUTHORED) as env:
            code, payload = env.run(*INSTALL, "--yes")
            self.assertEqual(code, 0, payload)
            _unset(env, "tools")

            code, text = _inputs(env, "set", NAME, "tools=teams-send,teams-read", as_json=False)

            self.assertEqual(code, 0, text)
            self.assertIn("from: teams-read (default)\n", text)
            self.assertIn("to:   teams-read,teams-send\n", text)

    def test_clearing_a_set_value_says_what_empty_means(self) -> None:
        with _environment(authored=AUTHORED) as env:
            code, payload = env.run(*INSTALL, "--yes")
            self.assertEqual(code, 0, payload)

            code, text = _inputs(env, "set", NAME, "tenant=", as_json=False)
            self.assertEqual(code, 0, text)
            self.assertIn("to:   organizations (default)\n", text)
            code, text = _inputs(env, "set", NAME, "tools=", "--yes", as_json=False)
            self.assertEqual(code, 0, text)
            self.assertIn("(empty: no tool group: the server offers no tools)", text)
            self.assertNotIn("tools=", _config_file(env))

    def test_clearing_what_is_already_empty_changes_nothing(self) -> None:
        with _environment(authored=AUTHORED) as env:
            code, payload = env.run(*INSTALL, "--yes")
            self.assertEqual(code, 0, payload)
            _unset(env, "tenant")
            before = _config_file(env)
            said = "tenant is already empty, which means its default: organizations"

            for flags in ((), ("--yes",)):
                code, text = _inputs(env, "set", NAME, "tenant=", *flags, as_json=False)
                self.assertEqual(code, 0, text)
                self.assertIn(said, text)
                self.assertNotIn("error", text)
            code, out = _inputs(env, "set", NAME, "tenant=", "--yes")
            self.assertEqual(code, 0, out)
            document = json.loads(out)
            self.assertTrue(document["ok"])
            self.assertFalse(document["changed"])
            self.assertFalse(document["finalized"])
            self.assertIn(said, document["message"])
            self.assertEqual(_config_file(env), before)

    def test_a_required_input_still_refuses_empty(self) -> None:
        with _environment(authored=AUTHORED) as env:
            code, payload = env.run(*INSTALL, "--yes")
            self.assertEqual(code, 0, payload)
            code, out = _inputs(env, "set", NAME, "client-id=", "--yes")
            self.assertNotEqual(code, 0, out)


class ListHintTest(unittest.TestCase):
    def test_the_hint_lists_the_choices(self) -> None:
        with _environment(authored=AUTHORED) as env:
            code, payload = env.run(*INSTALL, "--yes")
            self.assertEqual(code, 0, payload)
            _unset(env, "tools")

            code, text = _inputs(env, "list", as_json=False)

            self.assertEqual(code, 0, text)
            self.assertIn(
                "tools=VALUE (one or more of: teams-read, teams-send, comma separated)\n", text
            )
            self.assertIn("mode=VALUE (one of: read, write)\n", text)
            self.assertNotIn("note=VALUE (", text)
            # The command line itself stays one that can be copied.
            for line in text.splitlines():
                if "aart-cli consume inputs set" in line:
                    self.assertNotIn("(", line)


class TuiReviewTest(unittest.TestCase):
    """Screen 22d says the same as the command line's review."""

    def test_the_review_shows_the_default_and_what_empty_means(self) -> None:
        from aart_cli.tui_consumer import _review_facts

        with _environment(authored=AUTHORED) as env:
            code, payload = env.run(*INSTALL, "--yes")
            self.assertEqual(code, 0, payload)
            _unset(env, "tools")
            handler = _actions(env)
            [key] = handler.source().screens.user_input_artifacts()
            prepared = handler.handle(
                ConsumerUiCommand(
                    ConsumerUiCommandKind.PREPARE_ACTION,
                    action=ConsumerActionKind.CONFIGURE,
                    focus=key,
                    config_answers=(("tools", "teams-send"),),
                    targets=("claude",),
                )
            )
            self.assertTrue(prepared.event.review_digest, prepared.source.screens.notice)
            draft = InstallationConfigDraft((InstallationConfigField("tools", "teams-send"),))
            state = ConsumerUiState(
                ConsumerSession(ConsumerScreen.CONFIGURATION_REVIEW),
                user_inputs_artifact=key,
                configuration_input="tools",
                configuration_draft=draft.accept("tools"),
            )

            drawn = "\n".join(_review_facts(state, prepared.source.screens))

            self.assertIn("claude: teams-read (default) → teams-send", drawn)


class AdoptLocalCheckoutTest(_Lab):
    def test_a_local_path_or_file_url_points_to_scan_and_promote(self) -> None:
        for url in (str(self.author.path), self.author.path.as_uri()):
            for extra in ((), ("--json",)):
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                    code = cli.main(
                        [
                            "maintain",
                            "upstream",
                            "adopt",
                            "--source",
                            str(self.registry),
                            "--url",
                            url,
                            "--ref",
                            "main",
                            *extra,
                        ]
                    )
                text = out.getvalue()
                self.assertNotEqual(code, 0, text)
                self.assertIn("maintain upstream scan --source", text)
                self.assertIn("maintain candidate promote", text)
                self.assertIn("--checkout DIR", text)


if __name__ == "__main__":
    unittest.main()
