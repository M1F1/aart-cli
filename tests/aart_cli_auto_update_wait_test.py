"""D-564: after a failed attempt the same pinned version is not tried again for an hour.

The decision is pure, with the clock passed in: the wait holds, it expires, a newer pin and a
clear bypass it, and screen 30 says when the next try is.
"""

from __future__ import annotations

import unittest
from datetime import datetime

from hypothesis import given
from hypothesis import strategies as st

from aart_cli.application.aart_cli_update import (
    AUTO_UPDATE_NAME,
    RETRY_AFTER_FAILURE_SECONDS,
    AutoUpdateDecision,
    AutoUpdateFacts,
    AutoUpdateReason,
    AutoUpdateState,
    Installer,
    LastResult,
    RegistryPin,
    RunningAartCli,
    auto_update_status,
    clear_wait,
    decide_auto_update,
    retry_at,
    state_from_bytes,
    state_to_bytes,
)
from aart_cli.domain.result import Ok
from aart_cli.protocol.semver import parse_semver

NOW = 1_800_000_000
SOURCE = (
    f"{AUTO_UPDATE_NAME}=1\nAART_CLI_PIP_INDEX_URL=https://nexus.example.test/simple\n"
    "AART_CLI_PACKAGE=aart-cli=={version}\n"
)
FACTS = AutoUpdateFacts("consume", True, False, False, False)


def _running() -> RunningAartCli:
    parsed = parse_semver("0.36.0")
    assert isinstance(parsed, Ok)
    return RunningAartCli(parsed.value, "/venv/bin/python", Installer.PIP)


def _failed(at: int, available: str = "0.37.0") -> LastResult:
    return LastResult(at, "failed", "0.36.0", available, "the installer exited with 1")


def _decide(last: LastResult | None, now: int, pin: str = "0.37.0") -> AutoUpdateDecision:
    pins = (RegistryPin("corp", pin, "https://ghe.example.test/o/r.git", SOURCE.encode()),)
    return decide_auto_update(pins, _running(), FACTS, default_alias="", last=last, now=now)


class WaitTest(unittest.TestCase):
    def test_the_wait_holds_for_an_hour_after_a_failure_of_the_same_version(self) -> None:
        for passed in (0, 1, 1800, RETRY_AFTER_FAILURE_SECONDS - 1):
            with self.subTest(passed=passed):
                decision = _decide(_failed(NOW - passed), NOW)
                self.assertIs(decision.reason, AutoUpdateReason.WAITING)
                self.assertEqual(decision.argv, ())
                self.assertFalse(decision.update)
                self.assertEqual(decision.retry_at, NOW - passed + RETRY_AFTER_FAILURE_SECONDS)

    def test_the_wait_expires_after_an_hour(self) -> None:
        for passed in (RETRY_AFTER_FAILURE_SECONDS, RETRY_AFTER_FAILURE_SECONDS + 1, 10**6):
            with self.subTest(passed=passed):
                self.assertTrue(_decide(_failed(NOW - passed), NOW).update)

    def test_a_newer_pin_bypasses_the_wait(self) -> None:
        decision = _decide(_failed(NOW - 60, "0.37.0"), NOW, pin="0.38.0")
        self.assertTrue(decision.update)
        self.assertEqual(decision.available, "0.38.0")

    def test_only_a_failure_waits(self) -> None:
        for outcome in ("updated", "still-old"):
            with self.subTest(outcome=outcome):
                last = LastResult(NOW - 60, outcome, "0.36.0", "0.37.0")
                self.assertTrue(_decide(last, NOW).update)
        self.assertTrue(_decide(None, NOW).update)

    def test_a_clock_that_went_back_does_not_hold_the_wait(self) -> None:
        self.assertTrue(_decide(_failed(NOW + 60), NOW).update)

    def test_waiting_still_counts_as_updating_being_on(self) -> None:
        self.assertTrue(_decide(_failed(NOW), NOW).enabled)

    @given(st.integers(0, 10**7), st.integers(-10, 10**7))
    def test_retry_at_is_only_ever_in_the_future_within_the_hour(
        self, at: int, passed: int
    ) -> None:
        until = retry_at(_failed(at), "0.37.0", at + passed)
        if until is not None:
            self.assertGreater(until, at + passed)
            self.assertLessEqual(until - (at + passed), RETRY_AFTER_FAILURE_SECONDS)


class ClearTest(unittest.TestCase):
    def test_clearing_drops_a_failure_and_keeps_the_rest(self) -> None:
        state = AutoUpdateState({"corp": 5}, _failed(NOW))
        self.assertEqual(clear_wait(state), AutoUpdateState({"corp": 5}))
        self.assertTrue(_decide(clear_wait(state).last, NOW).update)

    def test_clearing_leaves_other_results_alone(self) -> None:
        done = AutoUpdateState({}, LastResult(NOW, "updated", "0.36.0", "0.37.0"))
        self.assertEqual(clear_wait(done), done)

    def test_the_failure_time_and_version_survive_the_kept_state(self) -> None:
        state = AutoUpdateState({}, _failed(NOW))
        self.assertEqual(state_from_bytes(state_to_bytes(state)), state)


class StatusTest(unittest.TestCase):
    def test_screen_30_says_when_the_next_try_is(self) -> None:
        decision = _decide(_failed(NOW - 600), NOW)
        lines = auto_update_status(decision, _failed(NOW - 600))
        clock = f"{datetime.fromtimestamp(NOW - 600 + RETRY_AFTER_FAILURE_SECONDS):%H:%M}"
        self.assertIn("on: Registry corp", lines[0])
        self.assertTrue(lines[1].endswith(f"Next try after {clock}."), lines[1])

    def test_without_a_wait_it_says_no_next_try(self) -> None:
        old = _failed(NOW - 2 * RETRY_AFTER_FAILURE_SECONDS)
        self.assertNotIn("Next try", auto_update_status(_decide(old, NOW), old)[1])


if __name__ == "__main__":
    unittest.main()
