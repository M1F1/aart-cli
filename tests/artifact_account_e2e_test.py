"""§219: an MCP that keeps its own sign-in, driven through its own commands, end to end.

Every step is the public command against a real installation of a fake server
(`tests/fake_account_artifact.py`): a real launcher, a real virtual environment, the server's own
`status`, `login` and `logout` run through that launcher. Its "sign-in" is a file in a temporary
directory; nothing here reaches a network or the Keychain. The server prints a token-shaped string
from every command, and no report may contain it.
"""

from __future__ import annotations

import json
import os
import pathlib
import pty
import select
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from tests.command_line_credentials_and_variables_test import _PromptingStore, _run
from tests.configured_install_command_e2e_test import _environment
from tests.fake_account_artifact import COORDINATE, FAKE_TOKEN, authored

ROOT = pathlib.Path(__file__).resolve().parents[1]


class _Account:
    """The fake server's sign-in directory, and what its commands were asked to do."""

    def __init__(self, directory: pathlib.Path) -> None:
        self.directory = directory

    def sign_in(self) -> None:
        (self.directory / "signed-in").write_text("by hand", encoding="utf-8")

    @property
    def signed_in(self) -> bool:
        return (self.directory / "signed-in").exists()

    def answer(self, command: str, code: int) -> None:
        (self.directory / f"{command}-exit").write_text(str(code), encoding="utf-8")

    def calls(self) -> list[str]:
        path = self.directory / "calls"
        if not path.exists():
            return []
        return [line.split(" ")[0] for line in path.read_text(encoding="utf-8").splitlines()]

    def forget_calls(self) -> None:
        (self.directory / "calls").unlink(missing_ok=True)


class ArtifactAccountE2ETest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.account = _Account(pathlib.Path(temporary.name).resolve())
        patcher = mock.patch.dict(os.environ, {"FAKE_ACCOUNT_DIR": str(self.account.directory)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.store = _PromptingStore()
        self.outputs: list[str] = []

    def tearDown(self) -> None:
        for output in self.outputs:
            self.assertNotIn(FAKE_TOKEN, output, "a report carried what the server printed")

    def run_cli(self, env, *argv: str, terminal: bool = False, as_json: bool = True):
        with mock.patch("aart_cli.commands._artifact_account._terminal_present", lambda: terminal):
            code, out, err = _run(env, self.store, *argv, as_json=as_json)
        self.outputs.extend((out, err))
        return code, out, err

    def install(self, env, harnesses: str = "claude") -> None:
        code, out, _ = self.run_cli(
            env, "consume", "install", COORDINATE, "--profile", harnesses, "--yes"
        )
        self.assertEqual(code, 0, out)
        self.account.forget_calls()

    def mcp_test(self, env) -> tuple[int, list[dict]]:
        code, out, _ = self.run_cli(env, "consume", "mcp", "test", "--all", "--harness", "claude")
        [target] = json.loads(out)["targets"]
        return code, target["stages"]

    # -- consume mcp test ------------------------------------------------------------------

    def test_mcp_test_is_not_configured_before_the_sign_in_and_passes_after_it(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env)

            code, stages = self.mcp_test(env)
            self.assertEqual(code, 1)
            self.assertEqual(
                [(stage["stage"], stage["outcome"]) for stage in stages],
                [
                    ("installation-configuration", "NOT CONFIGURED"),
                    ("mcp-startup-and-protocol", "NOT RUN"),
                ],
            )
            self.assertIn("not signed in", stages[0]["reason"])
            self.assertIn(
                f"aart-cli consume setup {COORDINATE} --profile claude --scope project "
                f"--project {env.project} --yes",
                stages[0]["reason"],
            )
            self.assertEqual(self.account.calls(), ["status"], "the server was not started")

            self.account.sign_in()
            code, stages = self.mcp_test(env)
            self.assertEqual(code, 0, stages)
            self.assertEqual([stage["outcome"] for stage in stages], ["PASS", "PASS"])

    def test_mcp_test_reads_a_configuration_error_and_an_unknown_state(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env)
            self.account.sign_in()

            self.account.answer("status", 2)
            _, stages = self.mcp_test(env)
            self.assertEqual([s["outcome"] for s in stages], ["NOT CONFIGURED", "NOT RUN"])
            self.assertIn("not configured", stages[0]["reason"])

            for unknown in (1, 7):
                self.account.answer("status", unknown)
                _, stages = self.mcp_test(env)
                self.assertEqual([s["outcome"] for s in stages], ["BLOCKED", "NOT RUN"])
                self.assertIn(f"exited {unknown}", stages[0]["reason"])

    # -- consume setup ---------------------------------------------------------------------

    def test_setup_without_a_terminal_runs_nothing_and_names_the_command(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env)

            code, out, _ = self.run_cli(
                env, "consume", "setup", COORDINATE, "--profile", "claude", "--yes"
            )

            self.assertEqual(code, 1, out)
            [entry] = json.loads(out)["sign_in"]
            self.assertEqual(entry["outcome"], "NOT CONFIGURED")
            self.assertEqual(entry["state"], "not signed in")
            self.assertFalse(entry["login"]["ran"])
            self.assertIn("no terminal", entry["login"]["result"])
            self.assertTrue(entry["command"].startswith(f"aart-cli consume setup {COORDINATE} "))
            self.assertTrue(entry["login"] and entry["login"]["exit"] is None)
            self.assertEqual(self.account.calls(), ["status"], "login never ran")

    def test_setup_reviews_before_it_signs_in(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env)

            code, out, _ = self.run_cli(env, "consume", "setup", COORDINATE, "--profile", "claude")

            self.assertEqual(code, 0, out)
            payload = json.loads(out)
            self.assertFalse(payload["finalized"])
            self.assertEqual(payload["sign_in"][0]["state"], "not signed in")
            self.assertNotIn("login", self.account.calls())

    def test_setup_of_a_signed_in_installation_runs_no_login(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env)
            self.account.sign_in()

            code, out, _ = self.run_cli(
                env, "consume", "setup", COORDINATE, "--profile", "claude", "--yes", terminal=True
            )

            self.assertEqual(code, 0, out)
            self.assertEqual(json.loads(out)["sign_in"][0]["outcome"], "PASS")
            self.assertEqual(self.account.calls(), ["status"])

    def test_setup_on_a_terminal_runs_login_there_and_asks_status_again(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env)

            code, out, terminal = _setup_on_a_pseudo_terminal(env, answer=b"signed\n")
            # The terminal is the person's: what login says there is theirs to read.
            self.outputs.append(out)

            self.assertEqual(code, 0, out + terminal)
            [entry] = json.loads(out)["sign_in"]
            self.assertEqual(entry["before"], "not signed in")
            self.assertEqual(entry["state"], "signed in")
            self.assertEqual(entry["outcome"], "PASS")
            self.assertEqual(entry["login"], {"ran": True, "exit": 0, "result": "exited 0"})
            self.assertTrue(self.account.signed_in)
            self.assertEqual(self.account.calls(), ["status", "login", "status"])
            self.assertIn("enter the code", terminal, "login spoke to the person's terminal")

    def test_a_login_the_person_did_not_finish_leaves_it_not_configured(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env)

            code, out, _ = _setup_on_a_pseudo_terminal(env, answer=b"declined\n")

            self.assertEqual(code, 1, out)
            [entry] = json.loads(out)["sign_in"]
            self.assertEqual(entry["login"]["exit"], 3)
            self.assertEqual(entry["outcome"], "NOT CONFIGURED")

    # -- doctor, consume status and consume inputs list ------------------------------------

    def test_doctor_status_and_inputs_show_each_state(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env)
            for prepare, state, attention in (
                (lambda: None, "not signed in", True),
                (self.account.sign_in, "signed in", False),
                (lambda: self.account.answer("status", 2), "configuration error", True),
                (lambda: self.account.answer("status", 1), "unknown", False),
            ):
                with self.subTest(state=state):
                    prepare()
                    code, out, _ = self.run_cli(env, "doctor")
                    doctor = json.loads(out)
                    [signed] = doctor["sign_in"]
                    self.assertEqual(signed["state"], state)
                    self.assertEqual(doctor["ok"], not attention)
                    self.assertEqual(code, 1 if attention else 0)

                    _, out, _ = self.run_cli(env, "consume", "status", "--profile", "claude")
                    [item] = json.loads(out)["items"]
                    self.assertEqual(item["sign_in"]["state"], state)

                    _, out, _ = self.run_cli(env, "consume", "inputs", "list")
                    [installation] = json.loads(out)["installations"]
                    self.assertEqual(installation["sign_in"]["state"], state)

                    _, text, _ = self.run_cli(env, "doctor", as_json=False)
                    self.assertIn(f"Fake sign-in (device code): {state}", text)

    def test_a_launcher_that_is_not_the_one_recorded_is_never_run(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env)
            [launcher] = env.project.rglob("launch.sh")
            launcher.chmod(0o700)
            launcher.write_text(launcher.read_text(encoding="utf-8") + "# changed\n", "utf-8")

            _, out, _ = self.run_cli(env, "doctor")

            [signed] = json.loads(out)["sign_in"]
            self.assertEqual(signed["state"], "unknown")
            self.assertEqual(signed["reason"], "the installed launcher differs from its receipt")
            self.assertEqual(self.account.calls(), [])

    # -- consume uninstall -----------------------------------------------------------------

    def _uninstall(self, env) -> tuple[int, dict, dict]:
        code, out, _ = self.run_cli(env, "consume", "uninstall", COORDINATE, "--profile", "claude")
        self.assertEqual(code, 0, out)
        review = json.loads(out)
        code, out, _ = self.run_cli(
            env,
            "consume",
            "uninstall",
            COORDINATE,
            "--profile",
            "claude",
            "--yes",
            "--expect",
            review["review_digest"],
        )
        return code, review, json.loads(out)

    def test_uninstall_reviews_and_runs_logout_before_the_files_go(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env)
            self.account.sign_in()

            code, review, done = self._uninstall(env)

            self.assertEqual(code, 0, done)
            [planned] = review["review"]["sign_out"]["planned"]
            self.assertTrue(planned["installation"].startswith(f"{COORDINATE}@"))
            self.assertEqual(self.account.calls(), ["logout"])
            self.assertFalse(self.account.signed_in)
            [result] = done["sign_out"]
            self.assertEqual(result["outcome"], "signed out")
            self.assertEqual(list(env.project.rglob("launch.sh")), [])

    def test_a_failing_logout_is_reported_and_the_uninstall_goes_on(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env)
            self.account.sign_in()
            self.account.answer("logout", 1)

            code, _, done = self._uninstall(env)

            self.assertEqual(code, 0, done)
            [result] = done["sign_out"]
            self.assertEqual(result["outcome"], "failed")
            self.assertEqual(result["reason"], "exited 1")
            self.assertIn("launch.sh claude logout --json", result["command"])
            self.assertEqual(list(env.project.rglob("launch.sh")), [], "the files went anyway")
            _, text, _ = self.run_cli(
                env, "consume", "status", "--profile", "claude", as_json=False
            )
            self.assertNotIn("teams", text)

    def test_a_sign_in_another_installation_shares_is_kept(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env, harnesses="claude,opencode")
            self.account.sign_in()

            code, review, done = self._uninstall(env)

            self.assertEqual(code, 0, done)
            self.assertEqual(review["review"]["sign_out"]["planned"], [])
            [kept] = review["review"]["sign_out"]["kept"]
            self.assertIn("#opencode#", kept["shared_with"][0])
            self.assertNotIn("logout", self.account.calls())
            self.assertTrue(self.account.signed_in)

    # -- a sign-in shared with another installation (D-542) --------------------------------

    def _shared_line(self, env, harness: str, state: str) -> str:
        return (
            f"Sign-in shared with {COORDINATE}@1.0.0 · {harness} · project {env.project.name}: "
            f"{state}"
        )

    def test_install_names_the_installation_whose_sign_in_it_shares(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env)
            self.account.sign_in()
            argv = ("consume", "install", COORDINATE, "--profile", "opencode")

            code, out, _ = self.run_cli(env, *argv)
            self.assertEqual(code, 0, out)
            [shared] = json.loads(out)["shared_sign_in"]
            self.assertIn("#claude#", shared["installation"])
            self.assertEqual(shared["state"], "signed in")
            _, text, _ = self.run_cli(env, *argv, as_json=False)
            self.assertIn(self._shared_line(env, "claude", "signed in"), text.splitlines())

            code, out, _ = self.run_cli(env, *argv, "--yes")
            self.assertEqual(code, 0, out)
            [shared] = json.loads(out)["shared_sign_in"]
            self.assertIn("#claude#", shared["installation"])
            self.assertEqual(set(self.account.calls()), {"status"}, "status, and nothing else")

    def test_install_says_nothing_when_no_other_installation_shares_it(self) -> None:
        with _environment(authored=authored()) as env:
            code, out, _ = self.run_cli(
                env, "consume", "install", COORDINATE, "--profile", "claude", "--yes"
            )
            self.assertEqual(code, 0, out)
            self.assertNotIn("shared_sign_in", json.loads(out))

            # The same installation again is itself, not another one sharing its sign-in.
            code, out, _ = self.run_cli(
                env, "consume", "install", COORDINATE, "--profile", "claude", "--yes"
            )
            self.assertEqual(code, 0, out)
            self.assertNotIn("shared_sign_in", json.loads(out))
            self.assertEqual(self.account.calls(), [])

    def test_setup_names_the_installation_whose_sign_in_it_shares(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env, harnesses="claude,opencode")
            argv = ("consume", "setup", COORDINATE, "--profile", "opencode")

            code, out, _ = self.run_cli(env, *argv)
            self.assertEqual(code, 0, out)
            [shared] = json.loads(out)["shared_sign_in"]
            self.assertIn("#claude#", shared["installation"])
            self.assertEqual(shared["state"], "not signed in")
            _, text, _ = self.run_cli(env, *argv, as_json=False)
            self.assertIn(self._shared_line(env, "claude", "not signed in"), text.splitlines())

            self.account.sign_in()
            code, out, _ = self.run_cli(env, *argv, "--yes", terminal=True)
            self.assertEqual(code, 0, out)
            [shared] = json.loads(out)["shared_sign_in"]
            self.assertEqual(shared["state"], "signed in")
            self.assertNotIn("login", self.account.calls())

    # -- the launcher ----------------------------------------------------------------------

    def test_the_launcher_a_harness_runs_also_runs_the_account_commands(self) -> None:
        with _environment(authored=authored()) as env:
            self.install(env)
            [launcher] = env.project.rglob("launch.sh")

            ran = subprocess.run(
                [str(launcher), "claude", "logout", "--json"],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )

            self.assertEqual(ran.returncode, 0, ran.stderr)
            self.assertEqual(json.loads(ran.stdout)["signed_out"], True)
            self.assertEqual(self.account.calls(), ["logout"])


class WithoutAnAccountTest(unittest.TestCase):
    """Characterization: an artifact that declares no account is installed and judged as before."""

    def test_nothing_about_a_sign_in_appears_and_the_launcher_forwards_nothing(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        account = _Account(pathlib.Path(directory.name))
        store = _PromptingStore()
        with (
            mock.patch.dict(os.environ, {"FAKE_ACCOUNT_DIR": str(account.directory)}),
            _environment(authored=authored(account=None)) as env,
        ):
            code, out, _ = _run(
                env, store, "consume", "install", COORDINATE, "--profile", "claude", "--yes"
            )
            self.assertEqual(code, 0, out)
            [launcher] = env.project.rglob("launch.sh")
            content = launcher.read_text(encoding="utf-8")
            self.assertNotIn('"$@"', content)
            self.assertNotIn("shift", content)

            code, out, _ = _run(
                env, store, "consume", "install", COORDINATE, "--profile", "opencode", "--yes"
            )
            self.assertEqual(code, 0, out)
            self.assertNotIn("shared_sign_in", out)
            code, out, _ = _run(
                env, store, "consume", "mcp", "test", "--all", "--harness", "claude"
            )
            [target] = json.loads(out)["targets"]
            self.assertEqual(
                [(s["outcome"], s["reason"]) for s in target["stages"]],
                [
                    (
                        "PASS",
                        "receipt, launcher, configuration and credential references are usable",
                    ),
                    ("FAIL", "MCP result reports isError"),
                ],
            )
            for argv in (
                ("doctor",),
                ("consume", "status", "--profile", "claude"),
                ("consume", "inputs", "list"),
            ):
                _, out, _ = _run(env, store, *argv)
                self.assertNotIn("sign_in", out, argv)
            code, out, _ = _run(env, store, "consume", "setup", COORDINATE, "--profile", "claude")
            self.assertEqual(code, 1)
            self.assertIn("declare no setup", out)
            _, out, _ = _run(env, store, "consume", "uninstall", COORDINATE, "--profile", "claude")
            self.assertNotIn("sign_out", out)
            self.assertNotIn(
                "Signed out",
                _run(
                    env,
                    store,
                    "consume",
                    "uninstall",
                    COORDINATE,
                    "--profile",
                    "claude",
                    as_json=False,
                )[1],
            )
            self.assertEqual(account.calls(), ["serve"])


def _setup_on_a_pseudo_terminal(env, *, answer: bytes) -> tuple[int, str, str]:
    """`consume setup --yes` in a child process whose stdin and stderr are a pseudo-terminal.

    stdout stays a pipe holding the JSON report. What `login` asks appears on the terminal, and
    `answer` is typed there once it does.
    """

    controller, terminal = pty.openpty()
    environment = {
        **os.environ,
        **env.xdg,
        "PYTHONPATH": str(ROOT),
    }
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "aart_cli",
            "consume",
            "setup",
            COORDINATE,
            "--profile",
            "claude",
            "--project",
            str(env.project),
            "--yes",
            "--json",
        ],
        stdin=terminal,
        stdout=subprocess.PIPE,
        stderr=terminal,
        cwd=str(env.project),
        env=environment,
    )
    os.close(terminal)
    seen = b""
    answered = False
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        ready, _, _ = select.select([controller], [], [], 0.5)
        if ready:
            try:
                chunk = os.read(controller, 4096)
            except OSError:
                break
            if not chunk:
                break
            seen += chunk
            if not answered and b"enter the code" in seen:
                os.write(controller, answer)
                answered = True
        elif process.poll() is not None:
            break
    out, _ = process.communicate(timeout=60)
    code = process.returncode
    os.close(controller)
    return code, out.decode("utf-8"), seen.decode("utf-8", errors="replace")


if __name__ == "__main__":
    unittest.main()
