"""D-562: aart-cli updates itself to its Registry's pin when the Registry asks and nothing says no (§211).

The decision is a pure function over the pins, the running aart-cli, the person's setting, the
environment and the command. It never produces anything but the route's own argv.
"""

from __future__ import annotations

import shlex
import unittest

from hypothesis import given
from hypothesis import strategies as st

from aart_cli.application.aart_cli_update import (
    AUTO_UPDATE_NAME,
    REFRESH_EVERY_SECONDS,
    SKIPPED_COMMANDS,
    SOURCE_NAMES,
    AutoUpdateDecision,
    AutoUpdateFacts,
    AutoUpdateReason,
    AutoUpdateState,
    Installer,
    LastResult,
    RegistryPin,
    RunningAartCli,
    aart_cli_update,
    auto_update_status,
    decide_auto_update,
    parse_aart_cli_source,
    refresh_due,
    state_from_bytes,
    state_to_bytes,
)
from aart_cli.domain.result import Err, Ok
from aart_cli.protocol.semver import parse_semver

PYTHON = "/venv/bin/python"
NEXUS = "https://nexus.example.test/simple"
ROUTE = f"AART_CLI_PIP_INDEX_URL={NEXUS}\nAART_CLI_PACKAGE=aart-cli=={{version}}\n"
OPTED_IN = f"{AUTO_UPDATE_NAME}=1\n{ROUTE}"
FACTS = AutoUpdateFacts("consume", True, False, False, False)


def _version(raw: str):
    parsed = parse_semver(raw)
    assert isinstance(parsed, Ok), raw
    return parsed.value


def _running(version: str = "0.36.0", installer: Installer = Installer.PIP) -> RunningAartCli:
    return RunningAartCli(
        _version(version), PYTHON, installer, "/code" if installer is Installer.EDITABLE else ""
    )


def _pin(pin: str = "0.37.0", source: str | None = OPTED_IN, alias: str = "corp") -> RegistryPin:
    return RegistryPin(
        alias, pin, "https://ghe.example.test/o/r.git", None if source is None else source.encode()
    )


def _decide(
    pins: tuple[RegistryPin, ...] = (),
    running: RunningAartCli | None = None,
    facts: AutoUpdateFacts = FACTS,
    default: str = "",
) -> AutoUpdateDecision:
    return decide_auto_update(
        pins or (_pin(),), running or _running(), facts, default_alias=default
    )


_versions = st.tuples(*[st.integers(min_value=0, max_value=3)] * 3).map(
    lambda parts: ".".join(map(str, parts))
)
_installers = st.sampled_from(list(Installer))
_commands = st.sampled_from([None, "consume", "doctor", "marketplace", *sorted(SKIPPED_COMMANDS)])


class ParserTest(unittest.TestCase):
    def test_the_name_is_known_and_only_one_is_accepted(self) -> None:
        self.assertIn(AUTO_UPDATE_NAME, SOURCE_NAMES)
        parsed = parse_aart_cli_source(OPTED_IN.encode())
        assert isinstance(parsed, Ok)
        self.assertEqual(parsed.value[AUTO_UPDATE_NAME], "1")

    @given(st.text(alphabet=st.characters(min_codepoint=32, max_codepoint=126), max_size=6))
    def test_any_other_value_refuses_the_whole_file(self, value: str) -> None:
        parsed = parse_aart_cli_source(f"{AUTO_UPDATE_NAME}={value}\n{ROUTE}".encode())
        if value.strip() == "1":
            self.assertIsInstance(parsed, Ok)
        else:
            self.assertIsInstance(parsed, Err)

    def test_it_alone_does_not_change_the_route_that_is_offered(self) -> None:
        pins = (_pin(source=OPTED_IN),)
        plain = (_pin(source=ROUTE),)
        left = aart_cli_update(pins, _running(), default_alias="")
        right = aart_cli_update(plain, _running(), default_alias="")
        assert left is not None and right is not None
        self.assertEqual(left.steps, right.steps)


class DecisionTest(unittest.TestCase):
    def test_a_newer_pin_of_a_registry_that_asks_is_installed_by_the_routes_argv(self) -> None:
        decision = _decide()

        self.assertTrue(decision.update)
        self.assertEqual(
            (decision.registry, decision.current, decision.available), ("corp", "0.36.0", "0.37.0")
        )
        self.assertEqual(
            decision.argv,
            (
                PYTHON,
                "-m",
                "pip",
                "install",
                "--upgrade",
                "--no-deps",
                "--index-url",
                NEXUS,
                "aart-cli==0.37.0",
            ),
        )

    def test_each_installer_gets_its_own_command(self) -> None:
        for installer, head in ((Installer.PIPX, "pipx"), (Installer.UV, "uv")):
            with self.subTest(installer=installer):
                decision = _decide(running=_running(installer=installer))
                self.assertEqual(decision.argv[0], head)

    def test_the_skip_reasons(self) -> None:
        cases = {
            AutoUpdateReason.COMMAND: _decide(
                facts=AutoUpdateFacts("upgrade", True, False, False, False)
            ),
            AutoUpdateReason.ENV: _decide(
                facts=AutoUpdateFacts("consume", True, True, False, False)
            ),
            AutoUpdateReason.SETTING: _decide(
                facts=AutoUpdateFacts("consume", False, False, False, False)
            ),
            AutoUpdateReason.CI: _decide(
                facts=AutoUpdateFacts("consume", True, False, True, False)
            ),
            AutoUpdateReason.GUARD: _decide(
                facts=AutoUpdateFacts("consume", True, False, False, True)
            ),
            AutoUpdateReason.NOT_OPTED_IN: _decide((_pin(source=ROUTE),)),
            AutoUpdateReason.CHECKOUT: _decide(running=_running(installer=Installer.EDITABLE)),
            AutoUpdateReason.UP_TO_DATE: _decide(running=_running("0.37.0")),
        }
        for reason, decision in cases.items():
            with self.subTest(reason=reason):
                self.assertIs(decision.reason, reason)
                self.assertEqual(decision.argv, ())

    def test_a_route_that_is_not_one_command_runs_nothing(self) -> None:
        for source in (
            f"{AUTO_UPDATE_NAME}=1\nAART_CLI_TOOL_PATH=/runner/aart\n",
            f"{AUTO_UPDATE_NAME}=1\n",
            f"{AUTO_UPDATE_NAME}=1\nAART_CLI_REPOSITORY=o/r\n",
        ):
            with self.subTest(source=source):
                decision = _decide((RegistryPin("corp", "0.37.0", "/local/dir", source.encode()),))
                self.assertIs(decision.reason, AutoUpdateReason.NO_ROUTE)
                self.assertEqual(decision.argv, ())

    def test_a_file_that_is_refused_is_no_opt_in(self) -> None:
        decision = _decide((_pin(source=f"{AUTO_UPDATE_NAME}=1\nFOO=bar\n"),))
        self.assertIs(decision.reason, AutoUpdateReason.NOT_OPTED_IN)

    def test_no_pin_no_registry_and_build_metadata_is_not_newer(self) -> None:
        self.assertIs(
            decide_auto_update((), _running(), FACTS, default_alias="").reason,
            AutoUpdateReason.NO_REGISTRY,
        )
        self.assertIs(_decide((_pin("0.36.0+corp"),)).reason, AutoUpdateReason.UP_TO_DATE)

    def test_only_the_governing_registry_decides(self) -> None:
        asking = _pin("0.40.0", OPTED_IN, "side")
        quiet = _pin("0.37.0", ROUTE, "main")
        self.assertIs(
            _decide((asking, quiet), default="main").reason, AutoUpdateReason.NOT_OPTED_IN
        )
        self.assertTrue(_decide((asking, quiet)).update)
        self.assertEqual(_decide((asking, quiet)).registry, "side")

    @given(
        pin=_versions,
        running=_versions,
        installer=_installers,
        command=_commands,
        person=st.booleans(),
        env_off=st.booleans(),
        ci=st.booleans(),
        guarded=st.booleans(),
        opted=st.booleans(),
    )
    def test_the_decision_table(
        self, pin, running, installer, command, person, env_off, ci, guarded, opted
    ) -> None:
        facts = AutoUpdateFacts(command, person, env_off, ci, guarded)
        decision = _decide(
            (_pin(pin, OPTED_IN if opted else ROUTE),), _running(running, installer), facts
        )
        newer = _version(pin) > _version(running)
        off = command in SKIPPED_COMMANDS or env_off or not person or ci
        should = (
            (not off) and opted and installer is not Installer.EDITABLE and newer and not guarded
        )

        # Off wins, whatever the Registry says and whatever pin it has.
        if off:
            self.assertFalse(decision.update)
            self.assertFalse(decision.enabled)
        self.assertEqual(decision.update, should)
        # Never a downgrade or a repeat.
        if decision.update:
            self.assertGreater(_version(decision.available), _version(running))
            self.assertEqual(decision.available, str(_version(pin)))
        # An argv exactly when it updates, and it is the route's, never one shell string.
        self.assertEqual(bool(decision.argv), decision.update)
        self.assertTrue(all(isinstance(word, str) and word for word in decision.argv))
        if decision.update:
            update = aart_cli_update(
                (_pin(pin, OPTED_IN),), _running(running, installer), default_alias=""
            )
            assert update is not None
            self.assertEqual(shlex.join(decision.argv), update.steps[0].commands[0])
            self.assertNotIn(decision.argv[0], ("sh", "bash", "cmd", "powershell"))
            self.assertFalse(any(word == "-c" for word in decision.argv))

    @given(version=_versions)
    def test_build_metadata_never_makes_a_pin_newer(self, version: str) -> None:
        decision = _decide((_pin(f"{version}+tesco"),), _running(version))
        self.assertFalse(decision.update)


class StateTest(unittest.TestCase):
    @given(
        st.dictionaries(
            st.text(min_size=1, max_size=5), st.integers(min_value=0, max_value=2**40), max_size=4
        ),
        st.one_of(
            st.none(),
            st.builds(
                LastResult,
                st.integers(min_value=0, max_value=2**40),
                st.sampled_from(["updated", "failed", "still-old"]),
                st.text(max_size=8),
                st.text(max_size=8),
                st.text(max_size=20),
            ),
        ),
    )
    def test_it_round_trips(self, refreshed, last) -> None:
        state = AutoUpdateState(refreshed, last)
        self.assertEqual(state_from_bytes(state_to_bytes(state)), state)

    @given(st.binary(max_size=60))
    def test_whatever_cannot_be_read_is_nothing(self, raw: bytes) -> None:
        state = state_from_bytes(raw)
        self.assertIsInstance(state, AutoUpdateState)

    @given(
        st.integers(min_value=0, max_value=10**9), st.integers(min_value=-(10**6), max_value=10**6)
    )
    def test_a_refresh_is_due_after_a_day_and_never_before(self, then: int, passed: int) -> None:
        state = AutoUpdateState({"corp": then})
        now = then + passed
        self.assertEqual(
            refresh_due(state, "corp", now), passed < 0 or passed >= REFRESH_EVERY_SECONDS
        )
        self.assertTrue(refresh_due(state, "other", now))


class StatusTest(unittest.TestCase):
    def test_it_says_who_turned_it_on_or_why_it_is_off_and_the_last_result(self) -> None:
        on = auto_update_status(_decide(), None)
        self.assertIn("on: Registry corp", on[0])
        self.assertEqual(on[1], "Last result: none yet.")
        reasons = {
            "setting": _decide(facts=AutoUpdateFacts(None, False, False, False, False)),
            "AART_CLI_NO_AUTO_UPDATE": _decide(
                facts=AutoUpdateFacts(None, True, True, False, False)
            ),
            "CI is set": _decide(facts=AutoUpdateFacts(None, True, False, True, False)),
            "Git checkout": _decide(running=_running(installer=Installer.EDITABLE)),
            "names no command": _decide(
                (RegistryPin("corp", "0.37.0", "/x", f"{AUTO_UPDATE_NAME}=1\n".encode()),)
            ),
            "has not turned it on": _decide((_pin(source=ROUTE),)),
        }
        for word, decision in reasons.items():
            with self.subTest(word=word):
                self.assertIn("off", auto_update_status(decision, None)[0])
                self.assertIn(
                    word, auto_update_status(decision, None)[0].replace("Settings", "setting")
                )
        done = LastResult(1, "updated", "0.36.0", "0.37.0")
        self.assertIn("updated 0.36.0 → 0.37.0", auto_update_status(_decide(), done)[1])
        failed = LastResult(1, "failed", "0.36.0", "0.37.0", "the installer exited with 1")
        self.assertIn("exited with 1", auto_update_status(_decide(), failed)[1])


if __name__ == "__main__":
    unittest.main()
