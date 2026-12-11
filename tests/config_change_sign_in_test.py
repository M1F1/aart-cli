"""A config value of an artifact that keeps its own sign-in may invalidate it (D-559).

aart-cli does not know which inputs a sign-in depends on, so it never guesses: the review of any
change to a config value of such an installation says the sign-in may need redoing, and after the
change it asks the artifact's own `status`. The fake server's `status` depends on the `tenant` value
the way m365-mcp's sign-in belongs to one tenant, so changing it turns "signed in" into "not signed
in". Nothing here reaches a network or the Keychain.
"""

from __future__ import annotations

import contextlib
import json
import os
import pathlib
import tempfile
import unittest
from datetime import date
from unittest import mock

from aart_cli.application.artifact_account import (
    SignInView,
    change_check_data,
    change_check_lines,
    change_review_line,
)
from aart_cli.application.consumer_ui import (
    ConsumerActionKind,
    ConsumerUiCommand,
    ConsumerUiCommandKind,
    ConsumerUiEventKind,
)
from aart_cli.domain.artifact_account import SignInState
from aart_cli.tui import _canonical_consumer_actions
from tests.command_line_credentials_and_variables_test import _PromptingStore, _run
from tests.configured_install_command_e2e_test import _environment
from tests.fake_account_artifact import COORDINATE, FAKE_TOKEN, authored

SETUP = (
    "aart-cli consume setup company/mcp/teams --profile claude --scope project "
    "--project {project} --yes"
)


def _view(state: SignInState, reason: str = "exited 3") -> SignInView:
    return SignInView(
        "company/mcp/teams@1.0.0#claude",
        "company/mcp/teams@1.0.0",
        "claude",
        "Fake sign-in (device code)",
        state,
        reason,
        "aart-cli consume setup company/mcp/teams --profile claude --scope user --yes",
        "launch login",
    )


class ChangeWordsTest(unittest.TestCase):
    def test_the_review_line_names_the_artifact_and_says_aart_cli_checks(self) -> None:
        self.assertEqual(
            change_review_line("company/mcp/teams"),
            "company/mcp/teams has its own sign-in; this change may need signing in again. "
            "aart-cli checks after the change.",
        )

    def test_signed_in_is_reported_without_a_command(self) -> None:
        lines = change_check_lines(_view(SignInState.SIGNED_IN, "exited 0"))
        self.assertEqual(len(lines), 1)
        self.assertIn("signed in", lines[0])
        self.assertNotIn("consume setup", " ".join(lines))
        self.assertTrue(change_check_data(_view(SignInState.SIGNED_IN))["checked"])

    def test_not_signed_in_gives_the_setup_command(self) -> None:
        view = _view(SignInState.NOT_SIGNED_IN)
        self.assertIn(view.setup, " ".join(change_check_lines(view)))
        self.assertEqual(change_check_data(view)["command"], view.setup)

    def test_a_status_that_failed_says_it_could_not_be_checked_and_gives_the_command(self) -> None:
        for reason in ("exited 1", "did not finish within 30 s", "could not be started"):
            with self.subTest(reason=reason):
                view = _view(SignInState.UNKNOWN, reason)
                text = " ".join(change_check_lines(view))
                self.assertIn("could not be checked", text)
                self.assertIn(reason, text)
                self.assertIn(view.setup, text)
                self.assertIn("change itself is done", text)
                data = change_check_data(view)
                self.assertFalse(data["checked"])
                self.assertEqual(data["command"], view.setup)


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = pathlib.Path(temporary.name).resolve()
        patcher = mock.patch.dict(os.environ, {"FAKE_ACCOUNT_DIR": str(self.directory)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.store = _PromptingStore()
        self.outputs: list[str] = []

    def tearDown(self) -> None:
        for output in self.outputs:
            self.assertNotIn(FAKE_TOKEN, output)

    def run_cli(self, env, *argv: str, as_json: bool = True):
        code, out, err = _run(env, self.store, *argv, as_json=as_json)
        self.outputs.extend((out, err))
        return code, out, err

    def install_signed_in(self, env) -> str:
        code, out, _ = self.run_cli(
            env, "consume", "install", COORDINATE, "--profile", "claude", "--yes"
        )
        self.assertEqual(code, 0, out)
        (self.directory / "tenant-bound").write_text("", encoding="utf-8")
        (self.directory / "signed-in").write_text("organizations", encoding="utf-8")
        _, out, _ = self.run_cli(env, "consume", "inputs", "list")
        [installation] = json.loads(out)["installations"]
        self.assertEqual(installation["sign_in"]["state"], "signed in", out)
        return installation["installation"]

    def calls(self) -> list[str]:
        path = self.directory / "calls"
        return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


class InputsSetTest(_Base):
    def test_the_review_says_so_and_runs_no_status(self) -> None:
        with _environment(authored=authored()) as env:
            self.install_signed_in(env)
            (self.directory / "calls").unlink(missing_ok=True)
            code, out, _ = self.run_cli(env, "consume", "inputs", "set", COORDINATE, "tenant=x")
            self.assertEqual(code, 0, out)
            payload = json.loads(out)
            self.assertFalse(payload["finalized"])
            self.assertIn("has its own sign-in; this change may need", payload["sign_in_review"])
            _, text, _ = self.run_cli(
                env, "consume", "inputs", "set", COORDINATE, "tenant=x", as_json=False
            )
            self.assertIn(
                "company/mcp/teams has its own sign-in; this change may need signing in again. "
                "aart-cli checks after the change.",
                text,
            )
            self.assertEqual(self.calls(), [])

    def test_signed_in_before_and_not_after_a_tenant_change(self) -> None:
        with _environment(authored=authored()) as env:
            key = self.install_signed_in(env)
            code, out, _ = self.run_cli(
                env, "consume", "inputs", "set", COORDINATE, "tenant=contoso", "--yes"
            )
            self.assertEqual(code, 0, out)
            payload = json.loads(out)
            self.assertTrue(payload["finalized"])
            self.assertEqual(payload["sign_in"]["installation"], key)
            self.assertEqual(payload["sign_in"]["state"], "not signed in")
            self.assertEqual(payload["sign_in"]["command"], SETUP.format(project=env.project))
            _, text, _ = self.run_cli(
                env,
                "consume",
                "inputs",
                "set",
                COORDINATE,
                "tenant=fabrikam",
                "--yes",
                as_json=False,
            )
            self.assertIn("not signed in", text)
            self.assertIn(SETUP.format(project=env.project), text)

    def test_a_tenant_that_keeps_the_sign_in_says_signed_in(self) -> None:
        with _environment(authored=authored()) as env:
            self.install_signed_in(env)
            (self.directory / "signed-in").write_text("fabrikam", encoding="utf-8")
            code, out, _ = self.run_cli(
                env, "consume", "inputs", "set", COORDINATE, "tenant=fabrikam", "--yes"
            )
            self.assertEqual(code, 0, out)
            payload = json.loads(out)
            self.assertEqual(payload["sign_in"]["state"], "signed in")
            self.assertEqual(payload["sign_in"]["command"], "")

    def test_a_status_that_fails_is_reported_and_the_change_stays_done(self) -> None:
        with _environment(authored=authored()) as env:
            self.install_signed_in(env)
            (self.directory / "status-exit").write_text("1", encoding="utf-8")
            code, out, _ = self.run_cli(
                env, "consume", "inputs", "set", COORDINATE, "tenant=contoso", "--yes"
            )
            self.assertEqual(code, 0, out)
            payload = json.loads(out)
            self.assertTrue(payload["ok"])
            self.assertTrue(payload["finalized"])
            self.assertFalse(payload["sign_in"]["checked"])
            self.assertEqual(payload["sign_in"]["command"], SETUP.format(project=env.project))
            _, text, _ = self.run_cli(env, "consume", "inputs", "list", as_json=False)
            self.assertIn("contoso", text)

    def test_an_artifact_without_an_account_gets_no_line(self) -> None:
        with _environment(authored=authored(account=None)) as env:
            code, out, _ = self.run_cli(
                env, "consume", "install", COORDINATE, "--profile", "claude", "--yes"
            )
            self.assertEqual(code, 0, out)
            for flags in ((), ("--yes",)):
                _, out, _ = self.run_cli(
                    env, "consume", "inputs", "set", COORDINATE, "tenant=contoso", *flags
                )
                self.assertNotIn("sign_in", out)


class TuiConfigurationTest(_Base):
    """22d: the screens' handler, which `inputs set` drives too, says it in the review and result."""

    @contextlib.contextmanager
    def actions(self, env):
        with (
            mock.patch.dict(os.environ, env.xdg, clear=False),
            mock.patch("os.getcwd", return_value=str(env.project)),
        ):
            composed = _canonical_consumer_actions(
                project=str(env.project),
                user_home=None,
                today=date.today(),
                credential_providers=(self.store,),
            )
            yield composed.value

    def command(self, kind: ConsumerUiCommandKind, key: str, digest: str = ""):
        if kind is ConsumerUiCommandKind.EXECUTE_ACTION:
            return ConsumerUiCommand(
                kind, action=ConsumerActionKind.CONFIGURE, review_digest=digest
            )
        return ConsumerUiCommand(
            kind,
            action=ConsumerActionKind.CONFIGURE,
            focus=key,
            config_answers=(("tenant", "contoso"),),
            targets=("claude",),
        )

    def test_the_22d_review_and_result_carry_the_sign_in(self) -> None:
        with _environment(authored=authored()) as env:
            key = self.install_signed_in(env)
            with self.actions(env) as actions:
                prepared = actions.handle(self.command(ConsumerUiCommandKind.PREPARE_ACTION, key))
                self.assertIs(prepared.event.kind, ConsumerUiEventKind.ACTION_PREPARED)
                self.assertIn(
                    "has its own sign-in; this change may need signing in again. "
                    "aart-cli checks after the change.",
                    " ".join(prepared.source.screens.notice),
                )
                recorded = actions.handle(
                    self.command(
                        ConsumerUiCommandKind.EXECUTE_ACTION, key, prepared.event.review_digest
                    )
                )
                self.assertIs(recorded.event.kind, ConsumerUiEventKind.ACTION_RECORDED)
                notice = " ".join(recorded.source.screens.notice)
                self.assertIn("not signed in", notice)
                self.assertIn(SETUP.format(project=env.project), notice)

    def test_the_22d_result_says_a_failed_status_could_not_be_checked(self) -> None:
        with _environment(authored=authored()) as env:
            key = self.install_signed_in(env)
            (self.directory / "status-exit").write_text("1", encoding="utf-8")
            with self.actions(env) as actions:
                prepared = actions.handle(self.command(ConsumerUiCommandKind.PREPARE_ACTION, key))
                recorded = actions.handle(
                    self.command(
                        ConsumerUiCommandKind.EXECUTE_ACTION, key, prepared.event.review_digest
                    )
                )
                self.assertIs(recorded.event.kind, ConsumerUiEventKind.ACTION_RECORDED)
                notice = " ".join(recorded.source.screens.notice)
                self.assertIn("could not be checked", notice)
                self.assertIn(SETUP.format(project=env.project), notice)


if __name__ == "__main__":
    unittest.main()
