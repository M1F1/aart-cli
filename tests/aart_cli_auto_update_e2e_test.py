"""D-562: aart-cli updates itself to its Registry's pin before the command, and failing never blocks.

Two ways in. A real `python -m aart_cli` process runs from a copy of the package outside any
checkout, with a stub `pip` ahead of the real one that "installs" by rewriting the copy's version,
so the update, the check and the re-exec are the real ones. And the orchestration runs in this
process with the real installer edge and fake `pipx`/`uv` scripts, with the other edges injected.
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from dataclasses import dataclass
from unittest import mock

from aart_cli.application.aart_cli_update import (
    AUTO_UPDATE_NAME,
    GUARD_VARIABLE,
    NO_AUTO_UPDATE_VARIABLE,
    AutoUpdateState,
    Installer,
    RunningAartCli,
    clear_wait,
)
from aart_cli.application.consumer_views import ConsumerSettings
from aart_cli.commands import auto_update
from aart_cli.commands.auto_update import Edges
from aart_cli.io import aart_cli_pins
from aart_cli.io.aart_cli_auto_update import (
    acquire_update_lock,
    read_update_state,
    run_installer,
    write_update_state,
)
from aart_cli.io.consumer_settings import write_consumer_settings
from aart_cli.protocol.semver import SemVer, parse_semver
from tests.aart_cli_pins_e2e_test import NEXUS, _publish
from tests.configured_install_command_e2e_test import _environment

OLD, NEW = "0.36.0", "0.37.0"
SOURCE = f"{AUTO_UPDATE_NAME}=1\nAART_CLI_PIP_INDEX_URL={NEXUS}\nAART_CLI_PACKAGE=aart-cli=={{version}}\n"
REPO = pathlib.Path(__file__).resolve().parents[1]
PIP_STUB = """\
import json, os, re, sys
open(os.environ["FAKE_LOG"], "a").write(json.dumps(sys.argv[1:]) + "\\n")
mode = os.environ.get("FAKE_MODE", "install")
if mode == "fail":
    sys.exit(1)
if mode == "nop":
    sys.exit(0)
target = sys.argv[-1].split("==")[1]
init = os.path.join(os.environ["FAKE_SITE"], "aart_cli", "__init__.py")
text = open(init).read()
text = re.sub(r'__version__ = "[^"]*"', '__version__ = "%s"' % target, text)
text += (
    "\\nimport os as _o\\nif _o.environ.get('FAKE_MARKER'):\\n"
    "    open(_o.environ['FAKE_MARKER'], 'a').write(__version__ + '\\\\n')\\n"
)
open(init, "w").write(text)
"""


def _semver(raw: str) -> SemVer:
    parsed = parse_semver(raw)
    assert not hasattr(parsed, "diagnostics"), raw
    return parsed.value  # type: ignore[union-attr]


@dataclass
class Machine:
    env: object
    site: pathlib.Path
    stubs: pathlib.Path
    log: pathlib.Path
    marker: pathlib.Path

    @property
    def data_root(self) -> str:
        return self.env.paths.data_root  # type: ignore[attr-defined]

    def run(self, *argv: str, **extra: str) -> subprocess.CompletedProcess[str]:
        environment = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": self.env.xdg["HOME"],  # type: ignore[attr-defined]
            "AART_CLI_HOME": self.env.xdg["AART_CLI_HOME"],  # type: ignore[attr-defined]
            "PYTHONPATH": os.pathsep.join((str(self.stubs), str(self.site))),
            "FAKE_LOG": str(self.log),
            "FAKE_SITE": str(self.site),
            "FAKE_MARKER": str(self.marker),
            **extra,
        }
        return subprocess.run(
            [sys.executable, "-m", "aart_cli", *argv],
            env=environment,
            cwd=str(self.env.project),  # type: ignore[attr-defined]
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )

    def calls(self) -> list[list[str]]:
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def versions_seen(self) -> list[str]:
        return self.marker.read_text().split() if self.marker.exists() else []


def _machine(env, root: pathlib.Path, source: str = SOURCE, pin: str = NEW) -> Machine:
    site = root / "site"
    shutil.copytree(
        REPO / "aart_cli", site / "aart_cli", ignore=shutil.ignore_patterns("__pycache__")
    )
    stubs = root / "stubs" / "pip"
    stubs.mkdir(parents=True)
    (stubs / "__init__.py").write_text("")
    (stubs / "__main__.py").write_text(PIP_STUB)
    _publish(env, {".aart-cli-version": f"{pin}\n".encode(), ".aart-cli-source": source.encode()})
    machine = Machine(env, site, stubs.parent, root / "pip.log", root / "marker.txt")
    # The pin was just read from a sync, so the day's refresh is not due and nothing reaches out.
    write_update_state(machine.data_root, AutoUpdateState({"company": 2**33}))
    return machine


def _stable(raw: str) -> object:
    """The JSON document without the ages it counts in seconds, which move between two runs."""

    def keep(value: object) -> object:
        if isinstance(value, dict):
            return {
                k: keep(v)
                for k, v in value.items()
                if not str(k).endswith("_seconds") and k != "aart_version"
            }
        if isinstance(value, list):
            return [keep(item) for item in value]
        return value

    return keep(json.loads(raw))


def _ran_old(case: unittest.TestCase, machine: Machine) -> None:
    init = (machine.site / "aart_cli" / "__init__.py").read_text()
    case.assertIn(f'__version__ = "{OLD}"', init)


class SubprocessTest(unittest.TestCase):
    def test_it_updates_then_runs_the_command_on_the_new_version(self) -> None:
        with _environment() as env, tempfile.TemporaryDirectory() as raw:
            machine = _machine(env, pathlib.Path(raw))
            args = ("consume", "list", "--json")
            baseline = machine.run(*args, **{NO_AUTO_UPDATE_VARIABLE: "1"})
            self.assertEqual(machine.calls(), [])

            done = machine.run(*args)

            self.assertEqual(done.returncode, baseline.returncode, done.stderr)
            self.assertEqual(_stable(done.stdout), _stable(baseline.stdout))
            self.assertEqual(json.loads(baseline.stdout)["aart_version"], OLD)
            self.assertEqual(json.loads(done.stdout)["aart_version"], NEW)
            lines = done.stderr.splitlines()
            self.assertEqual(lines[0], f"Updating aart-cli {OLD} → {NEW} (Registry company)…")
            self.assertEqual(
                lines[1], "run `aart-cli doctor` to refresh installations made by the older version"
            )
            [call] = machine.calls()
            self.assertEqual(call[:3], ["install", "--upgrade", "--no-deps"])
            self.assertEqual(call[-1], f"aart-cli=={NEW}")
            # The check, then the command itself, both on the new version, and nothing before.
            self.assertEqual(machine.versions_seen(), [NEW, NEW])
            self.assertEqual(read_update_state(machine.data_root).last.outcome, "updated")  # type: ignore[union-attr]

    def test_a_failing_installer_runs_the_old_version_with_one_line_and_the_same_exit(self) -> None:
        with _environment() as env, tempfile.TemporaryDirectory() as raw:
            machine = _machine(env, pathlib.Path(raw))
            for args in (
                ("consume", "list", "--json"),
                (
                    "consume",
                    "install",
                    "company/skill/nope@9.9.9",
                    "--profile",
                    "claude",
                    "--json",
                    "--project",
                    str(env.project),
                ),
            ):
                with self.subTest(args=args):
                    baseline = machine.run(*args, **{NO_AUTO_UPDATE_VARIABLE: "1"})
                    # Each command's own attempt, so the wait after the first one is let go.
                    kept = read_update_state(machine.data_root)
                    write_update_state(machine.data_root, clear_wait(kept))

                    done = machine.run(*args, FAKE_MODE="fail")

                    self.assertEqual(done.returncode, baseline.returncode, done.stderr)
                    self.assertEqual(_stable(done.stdout), _stable(baseline.stdout))
                    json.loads(done.stdout)
                    ours = [line for line in done.stderr.splitlines() if "was not updated" in line]
                    self.assertEqual(len(ours), 1, done.stderr)
                    self.assertIn("the installer exited with 1", ours[0])
                    self.assertIn("`aart-cli upgrade --how`", ours[0])
            _ran_old(self, machine)
            self.assertEqual(read_update_state(machine.data_root).last.outcome, "failed")  # type: ignore[union-attr]

    def test_a_failed_version_is_not_tried_again_within_the_hour(self) -> None:
        with _environment() as env, tempfile.TemporaryDirectory() as raw:
            machine = _machine(env, pathlib.Path(raw))

            first = machine.run("consume", "list", "--json", FAKE_MODE="fail")
            second = machine.run("consume", "list", "--json", FAKE_MODE="fail")

            self.assertEqual(len(machine.calls()), 1)
            self.assertIn("was not updated", first.stderr)
            self.assertNotIn("was not updated", second.stderr)
            self.assertNotIn("Updating aart-cli", second.stderr)
            self.assertIn(f"aart-cli {NEW} is available", second.stderr)
            self.assertIn("`aart-cli upgrade --how`", second.stderr)
            self.assertEqual(second.returncode, first.returncode)
            json.loads(second.stdout)
            kept = read_update_state(machine.data_root).last
            self.assertEqual((kept.outcome, kept.available), ("failed", NEW))  # type: ignore[union-attr]

    def test_asking_for_updating_again_clears_the_wait(self) -> None:
        with _environment() as env, tempfile.TemporaryDirectory() as raw:
            machine = _machine(env, pathlib.Path(raw))
            machine.run("consume", "list", "--json", FAKE_MODE="fail")

            on = machine.run("upgrade", "--auto-update", "on")
            again = machine.run("consume", "list", "--json", FAKE_MODE="fail")

            self.assertEqual(on.returncode, 0, on.stderr)
            self.assertEqual(len(machine.calls()), 2)
            self.assertIn("was not updated", again.stderr)

    def test_an_installer_that_changes_nothing_is_tried_once_and_the_command_runs_old(self) -> None:
        with _environment() as env, tempfile.TemporaryDirectory() as raw:
            machine = _machine(env, pathlib.Path(raw))

            done = machine.run("consume", "list", "--json", FAKE_MODE="nop")

            self.assertEqual(done.returncode, 0, done.stderr)
            json.loads(done.stdout)
            self.assertEqual(len(machine.calls()), 1)
            self.assertIn(f"it is still {OLD} after the installer finished", done.stderr)

    def test_the_loop_guard_announces_instead_of_trying_again(self) -> None:
        with _environment() as env, tempfile.TemporaryDirectory() as raw:
            machine = _machine(env, pathlib.Path(raw))

            done = machine.run("consume", "list", "--json", **{GUARD_VARIABLE: NEW})

            self.assertEqual(done.returncode, 0, done.stderr)
            json.loads(done.stdout)
            self.assertEqual(machine.calls(), [])
            self.assertIn(f"aart-cli is still {OLD} after it was updated to {NEW}", done.stderr)
            self.assertEqual(read_update_state(machine.data_root).last.outcome, "still-old")  # type: ignore[union-attr]

    def test_ci_and_the_environment_and_the_setting_and_the_commands_say_no(self) -> None:
        with _environment() as env, tempfile.TemporaryDirectory() as raw:
            machine = _machine(env, pathlib.Path(raw))
            for name, extra in (("CI", {"CI": "true"}), ("env", {NO_AUTO_UPDATE_VARIABLE: "1"})):
                with self.subTest(name):
                    done = machine.run("consume", "list", "--json", **extra)
                    self.assertEqual(done.returncode, 0, done.stderr)
                    self.assertEqual(machine.calls(), [])
                    self.assertNotIn("Updating", done.stderr)
            for argv in (("--version",), ("--help",), ("docs",), ("upgrade", "--how")):
                with self.subTest(argv=argv):
                    machine.run(*argv)
                    self.assertEqual(machine.calls(), [])
            write_consumer_settings(
                ConsumerSettings(auto_update_aart_cli=False), data_root=machine.data_root
            )
            done = machine.run("consume", "list", "--json")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(machine.calls(), [])
            _ran_old(self, machine)

    def test_a_registry_that_does_not_ask_is_left_alone(self) -> None:
        with _environment() as env, tempfile.TemporaryDirectory() as raw:
            machine = _machine(
                env, pathlib.Path(raw), source=SOURCE.replace(f"{AUTO_UPDATE_NAME}=1\n", "")
            )

            done = machine.run("consume", "list", "--json")

            self.assertEqual(machine.calls(), [])
            self.assertIn(f"aart-cli {NEW} is available", done.stderr)


def _running(version: str = OLD, installer: Installer = Installer.PIP) -> RunningAartCli:
    return RunningAartCli(_semver(version), sys.executable, installer)


class Spy:
    """Edges that remember what they were asked, with the version they report kept in one place."""

    def __init__(self, version: str = OLD, now: float = 1_800_000_000.0) -> None:
        self.version = version
        self.clock = now
        self.said: list[str] = []
        self.installed: list[tuple[str, ...]] = []
        self.execs: list[tuple[list[str], str, dict[str, str]]] = []
        self.refreshed: list[str] = []
        self.install_result: str | None = None
        self.new_version: str | None = NEW

    def edges(self, *, install=None, lock=None) -> Edges:
        def installer(argv, timeout):
            self.installed.append(tuple(argv))
            if install is not None:
                return install(argv, timeout)
            if self.install_result is None and self.new_version:
                self.version = self.new_version
            return self.install_result

        return Edges(
            installer,
            lambda python: _semver(self.version),
            lock or acquire_update_lock,
            lambda effective, alias, root, seconds: self.refreshed.append(alias) or True,
            lambda args, python, guard: self.execs.append((list(args), python, dict(guard))),
            lambda: self.clock,
            self.said.append,
        )


class InProcessTest(unittest.TestCase):
    def _run(self, env, spy: Spy, *, command="consume", environment=None, running=None, edges=None):
        with (
            mock.patch.dict(os.environ, env.xdg, clear=False),
            mock.patch.object(
                aart_cli_pins, "running_aart_cli", return_value=running or _running()
            ),
        ):
            auto_update.run(
                command,
                [command, "list"],
                env={} if environment is None else environment,
                edges=edges or spy.edges(),
            )

    def test_the_update_checks_says_hints_and_starts_the_command_again(self) -> None:
        with _environment() as env:
            _publish(
                env, {".aart-cli-version": f"{NEW}\n".encode(), ".aart-cli-source": SOURCE.encode()}
            )
            write_update_state(env.paths.data_root, AutoUpdateState({"company": 2**33}))
            spy = Spy()

            self._run(env, spy)

            self.assertEqual(
                spy.said,
                [
                    f"Updating aart-cli {OLD} → {NEW} (Registry company)…",
                    "run `aart-cli doctor` to refresh installations made by the older version",
                ],
            )
            [argv] = spy.installed
            self.assertEqual(argv[0], sys.executable)
            self.assertEqual(
                spy.execs, [(["consume", "list"], sys.executable, {GUARD_VARIABLE: NEW})]
            )

    def test_an_installer_that_does_not_finish_in_time_fails_into_one_line(self) -> None:
        with _environment() as env:
            _publish(
                env, {".aart-cli-version": f"{NEW}\n".encode(), ".aart-cli-source": SOURCE.encode()}
            )
            write_update_state(env.paths.data_root, AutoUpdateState({"company": 2**33}))
            spy = Spy()
            hang = [sys.executable, "-c", "import time; time.sleep(30)"]

            self._run(
                env, spy, edges=spy.edges(install=lambda argv, timeout: run_installer(hang, 1))
            )

            self.assertEqual(spy.execs, [])
            self.assertEqual(len(spy.said), 2)
            self.assertIn("did not finish in 1 seconds", spy.said[1])
            self.assertIn("`aart-cli upgrade --how`", spy.said[1])

    def test_the_installer_edge_says_why_it_failed_and_runs_no_shell(self) -> None:
        self.assertIsNone(run_installer([sys.executable, "-c", "pass"], 20))
        self.assertEqual(
            run_installer([sys.executable, "-c", "raise SystemExit(3)"], 20),
            "the installer exited with 3",
        )
        self.assertIn("is not installed here", run_installer(["no-such-installer-here"], 20) or "")
        # A metacharacter is a word, not a command: nothing is created by it.
        with tempfile.TemporaryDirectory() as raw:
            target = pathlib.Path(raw) / "made"
            run_installer([sys.executable, "-c", "pass", f"; touch {target}"], 20)
            self.assertFalse(target.exists())

    def test_a_lock_held_by_another_skips_the_update_and_runs_the_old_version(self) -> None:
        with _environment() as env:
            _publish(
                env, {".aart-cli-version": f"{NEW}\n".encode(), ".aart-cli-source": SOURCE.encode()}
            )
            write_update_state(env.paths.data_root, AutoUpdateState({"company": 2**33}))
            spy = Spy()

            with acquire_update_lock(env.paths.data_root) as held:
                self.assertTrue(held)
                self._run(
                    env,
                    spy,
                    edges=spy.edges(lock=lambda root: acquire_update_lock(root, wait_seconds=0.3)),
                )

            self.assertEqual((spy.installed, spy.execs), ([], []))
            self.assertEqual(len(spy.said), 1)
            self.assertIn("another aart-cli is updating it", spy.said[0])

    def test_what_the_other_one_finished_is_not_installed_again(self) -> None:
        with _environment() as env:
            _publish(
                env, {".aart-cli-version": f"{NEW}\n".encode(), ".aart-cli-source": SOURCE.encode()}
            )
            write_update_state(env.paths.data_root, AutoUpdateState({"company": 2**33}))
            spy = Spy(version=NEW)

            self._run(env, spy)

            self.assertEqual(spy.installed, [])
            self.assertEqual(len(spy.execs), 1)

    def test_nothing_is_asked_when_something_says_no(self) -> None:
        with _environment() as env:
            _publish(
                env, {".aart-cli-version": f"{NEW}\n".encode(), ".aart-cli-source": SOURCE.encode()}
            )
            for name, kwargs in (
                ("upgrade", {"command": "upgrade"}),
                ("docs", {"command": "docs"}),
                ("reset", {"command": "reset"}),
                ("ci", {"environment": {"CI": "1"}}),
                ("env", {"environment": {NO_AUTO_UPDATE_VARIABLE: "1"}}),
                ("checkout", {"running": _running(installer=Installer.EDITABLE)}),
                ("current", {"running": _running(NEW)}),
                ("newer", {"running": _running("0.38.0")}),
            ):
                with self.subTest(name):
                    spy = Spy()
                    self._run(env, spy, **kwargs)
                    self.assertEqual((spy.installed, spy.execs, spy.said), ([], [], []))

    def test_the_pin_is_refreshed_at_most_once_a_day_and_never_when_off(self) -> None:
        with _environment() as env:
            _publish(
                env, {".aart-cli-version": f"{NEW}\n".encode(), ".aart-cli-source": SOURCE.encode()}
            )
            spy = Spy()
            current = _running(NEW)

            self._run(env, spy, running=current)
            self._run(env, spy, running=current)
            spy.clock += 3600
            self._run(env, spy, running=current)
            self.assertEqual(spy.refreshed, ["company"])
            spy.clock += 24 * 3600
            self._run(env, spy, running=current)
            self.assertEqual(spy.refreshed, ["company", "company"])

            spy.clock += 48 * 3600
            self._run(env, spy, running=current, environment={NO_AUTO_UPDATE_VARIABLE: "1"})
            write_consumer_settings(
                ConsumerSettings(auto_update_aart_cli=False), data_root=env.paths.data_root
            )
            self._run(env, spy, running=current)
            self.assertEqual(len(spy.refreshed), 2)

    def test_pipx_and_uv_run_their_own_command_as_one_argv(self) -> None:
        for installer, tool, index in (
            (Installer.PIPX, "pipx", "--index-url"),
            (Installer.UV, "uv", "--default-index"),
        ):
            with self.subTest(tool), _environment() as env, tempfile.TemporaryDirectory() as raw:
                _publish(
                    env,
                    {".aart-cli-version": f"{NEW}\n".encode(), ".aart-cli-source": SOURCE.encode()},
                )
                write_update_state(env.paths.data_root, AutoUpdateState({"company": 2**33}))
                bin_dir = pathlib.Path(raw)
                log = bin_dir / "log"
                script = bin_dir / tool
                script.write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > "{log}"\n')
                script.chmod(script.stat().st_mode | stat.S_IXUSR)
                spy = Spy()

                with mock.patch.dict(
                    os.environ, {"PATH": f"{raw}{os.pathsep}{os.environ['PATH']}"}
                ):
                    self._run(
                        env,
                        spy,
                        running=_running(installer=installer),
                        edges=Spy.edges(
                            spy,
                            install=lambda argv, timeout, spy=spy: (
                                run_installer(argv, timeout) or setattr(spy, "version", NEW)
                            ),
                        ),
                    )

                words = log.read_text().split("\n")[:-1]
                head = (
                    ["install", "--force"]
                    if installer is Installer.PIPX
                    else ["tool", "install", "--force"]
                )
                self.assertEqual(words, [*head, index, NEXUS, f"aart-cli=={NEW}"])
                self.assertEqual(len(spy.execs), 1)


if __name__ == "__main__":
    unittest.main()
