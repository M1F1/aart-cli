"""B-295: screen 22c edits a configuration value with the install form's field (D-558).

The report: `tools` showed `tools [teams-read,teams-send]`, with no toggles for its choices, no
mark saying what the value is, nothing for what empty means and no way back to the default.
"""

from __future__ import annotations

import json
import os
import unittest
from unittest import mock

from aart_cli.application.consumer_ui import (
    CONFIG_CONTINUE_ROW,
    ConsumerUiState,
    InstallationConfigDraft,
    configuration_edit_field,
)
from aart_cli.application.consumer_views import ConsumerScreen, ConsumerSession
from aart_cli.domain.identifiers import InputId
from aart_cli.domain.inputs import (
    ChoiceOption,
    ConfigInput,
    EnvironmentBinding,
    InputChoices,
)
from aart_cli.tui_consumer import CanonicalScreenSource, run_consumer_shell

# `config_values_fixes_test` stands in for `venv` and pip (B-297) and needs no Hypothesis.
from tests.config_values_fixes_test import (
    _INPUTS,
    AUTHORED,
    INSTALL,
    NAME,
    _config_file,
    _inputs,
    setUpModule,
    tearDownModule,
)
from tests.configured_install_command_e2e_test import _environment
from tests.consumer_application_e2e_test import _actions
from tests.consumer_shell_test import FakeTerminal

__all__ = ["setUpModule", "tearDownModule"]

ENTER, ESCAPE, SPACE, UP, DOWN, BACKSPACE = 10, 27, 32, 259, 258, 263
EMPTY_TOOLS = "(empty: no tool group: the server offers no tools)"
QUESTION = "Keep the changes / Discard them / Stay"
#: The fixes' artifact, with words for what an empty `note` means.
_MANIFEST = json.loads(AUTHORED[0][1])
_MANIFEST["inputs"] = [
    {**item, "help": {"empty_means": "nothing is noted"}} if item["id"] == "note" else item
    for item in _INPUTS
]
NOTED = ((AUTHORED[0][0], json.dumps(_MANIFEST)), *AUTHORED[1:])
#: 22a lists the inputs by id: client-id, mode, note, tenant, tools.
CLIENT_ID, MODE, NOTE, TENANT, TOOLS = range(5)


def _open(row: int) -> tuple[int, ...]:
    """From User Variables And Credentials: the installation, its value, every harness."""

    return (ENTER, *(DOWN,) * row, ENTER, ENTER)


class _OutOfKeys(Exception):
    pass


class _Scripted(FakeTerminal):
    rows = 200

    def key(self) -> int:
        if len(self._codes) <= 1:
            raise _OutOfKeys
        return super().key()


def _drive(env, *codes: int) -> list[str]:
    """Every frame the real shell draws for these keys, over the real adapter."""

    handler = _actions(env)
    terminal = _Scripted(*codes)
    try:
        run_consumer_shell(
            CanonicalScreenSource(handler.source().screens),
            terminal,
            state=ConsumerUiState(ConsumerSession(ConsumerScreen.CREDENTIALS)),
            action_handler=handler,
        )
    except _OutOfKeys:
        pass
    return ["\n".join(item) for item in terminal.frames]


class _Installed(unittest.TestCase):
    def setUp(self) -> None:
        environment = _environment(authored=NOTED)
        self.env = environment.__enter__()
        self.addCleanup(environment.__exit__, None, None, None)
        code, out = self.env.run(*INSTALL, "--yes")
        self.assertEqual(code, 0, out)

    def drive(self, *codes: int) -> list[str]:
        with mock.patch.dict(os.environ, self.env.xdg, clear=False):
            return _drive(self.env, *codes)

    def stored(self, assignment: str) -> None:
        code, out = _inputs(self.env, "set", NAME, assignment, "--yes")
        self.assertEqual(code, 0, out)

    def written(self) -> list[str]:
        return _config_file(self.env).splitlines()


class TickAChoiceTest(_Installed):
    def test_ticking_an_option_reaches_the_configuration_file(self) -> None:
        # read, send, Continue; then 22d is confirmed.
        frames = self.drive(*_open(TOOLS), DOWN, SPACE, DOWN, ENTER, ENTER)

        opened = frames[len(_open(TOOLS))]
        self.assertIn("(tools, optional): teams-read (default)", opened)
        self.assertIn("[x] teams-read", opened)
        self.assertIn("[ ] teams-send", opened)
        self.assertIn("[Space] Toggle", opened)
        self.assertNotIn("[d] Reset to default", opened)
        self.assertIn("tools=teams-read,teams-send", self.written(), frames[-1])


class ResetToDefaultTest(_Installed):
    def test_a_changed_choice_is_marked_and_reset(self) -> None:
        self.stored("tools=teams-send")

        # d on the first option, then down to Continue.
        frames = self.drive(*_open(TOOLS), ord("d"), DOWN, DOWN, ENTER, ENTER)

        opened = frames[len(_open(TOOLS))]
        self.assertIn("teams-send (changed, default: teams-read)", opened)
        self.assertIn("[d] Reset to default", opened)
        self.assertIn("tools=teams-read", self.written(), frames[-1])

    def test_a_changed_text_value_is_reset(self) -> None:
        self.stored("tenant=contoso.com")

        frames = self.drive(*_open(TENANT), ord("d"), DOWN, ENTER, ENTER)

        opened = frames[len(_open(TENANT))]
        self.assertIn("contoso.com (changed, default: organizations)", opened)
        self.assertIn("[d] Reset to default", opened)
        self.assertIn("tenant=organizations", self.written(), frames[-1])


class EmptyValueTest(_Installed):
    def test_unticking_every_option_says_what_empty_means_and_clears(self) -> None:
        frames = self.drive(*_open(TOOLS), SPACE, DOWN, DOWN, ENTER, ENTER)

        self.assertIn(EMPTY_TOOLS, frames[len(_open(TOOLS)) + 1])
        self.assertIn(f"→ {EMPTY_TOOLS}", frames[-2])
        self.assertFalse([line for line in self.written() if line.startswith("tools=")])

    def test_an_empty_optional_value_opens_saying_what_it_means(self) -> None:
        # `note` declares no default, so holding nothing is empty rather than the default.
        frames = self.drive(*_open(NOTE), DOWN, ENTER)

        self.assertIn("(note, optional): (empty: nothing is noted)", frames[len(_open(NOTE))])
        self.assertNotIn("Problem", frames[len(_open(NOTE))])
        # Continue takes the empty value: what answers is the edit, which finds nothing to write.
        self.assertIn("already has that configuration value", frames[-1])

    def test_an_optional_text_value_can_be_cleared(self) -> None:
        self.stored("note=hello")

        self.drive(*_open(NOTE), *(BACKSPACE,) * 5, DOWN, ENTER, ENTER)

        self.assertFalse([line for line in self.written() if line.startswith("note=")])

    def test_a_required_value_names_its_problem(self) -> None:
        frames = self.drive(*_open(CLIENT_ID), *(BACKSPACE,) * 3, DOWN, ENTER)

        self.assertIn("Continue: client-id: a value is needed", frames[-1])
        self.assertIn("client-id=abc", self.written())


class LeavingTest(_Installed):
    def test_escape_without_a_change_leaves_at_once(self) -> None:
        frames = self.drive(*_open(TOOLS), ESCAPE)

        self.assertNotIn(QUESTION, frames[-1])
        self.assertIn("[x] claude", frames[-1])

    def test_escape_with_a_change_asks_and_escape_stays(self) -> None:
        frames = self.drive(*_open(TOOLS), DOWN, SPACE, ESCAPE, ESCAPE)

        self.assertIn(QUESTION, frames[-2])
        self.assertNotIn(QUESTION, frames[-1])
        self.assertIn("[x] teams-send", frames[-1])

    def test_discard_leaves_the_file_as_it_was(self) -> None:
        frames = self.drive(*_open(TOOLS), DOWN, SPACE, ESCAPE, ord("d"))

        self.assertIn("[x] claude", frames[-1])
        self.assertIn("tools=teams-read", self.written())

    def test_keep_goes_to_the_reviewed_edit(self) -> None:
        self.drive(*_open(TOOLS), DOWN, SPACE, ESCAPE, ord("k"), ENTER)

        self.assertIn("tools=teams-read,teams-send", self.written())

    def test_coming_back_from_the_review_keeps_what_was_ticked(self) -> None:
        frames = self.drive(*_open(TOOLS), DOWN, SPACE, DOWN, ENTER, ESCAPE)

        self.assertIn("[x] teams-send", frames[-1])
        self.assertIn("tools=teams-read", self.written())


def _declared(**fields: object) -> ConfigInput:
    return ConfigInput(
        InputId("tools"),
        EnvironmentBinding("TOOLS"),
        **fields,  # type: ignore[arg-type]
    )


OPTIONS = InputChoices(True, (ChoiceOption("a", "A"), ChoiceOption("b", "B")))


class EditFieldTest(unittest.TestCase):
    """What 22c's field opens holding, from the declaration and what the harnesses hold."""

    def test_the_declaration_makes_the_field(self) -> None:
        field = configuration_edit_field(
            "tools", _declared(required=False, default="a", choices=OPTIONS), ("b", "b")
        )

        self.assertEqual((field.value, field.default, field.required), ("b", "a", False))
        self.assertEqual(field.choices, OPTIONS)
        self.assertTrue(field.changed)

    def test_nothing_stored_is_the_default(self) -> None:
        declared = _declared(default="a")

        field = configuration_edit_field("tools", declared, (None, "a"))

        self.assertEqual(field.value, "a")
        self.assertIsNone(field.problem)

    def test_harnesses_that_disagree_choose_nothing_until_a_person_does(self) -> None:
        declared = _declared(required=False, choices=OPTIONS)
        field = configuration_edit_field("tools", declared, ("a", "b"))

        self.assertEqual(field.value, "")
        self.assertFalse(field.unset)
        self.assertEqual(field.problem, "the chosen harnesses hold different values")

        draft = InstallationConfigDraft((field,))
        self.assertFalse(draft.ready)
        row = field.rows[0]
        ticked = draft.toggle(row)
        self.assertTrue(ticked.ready)
        # Ticked and unticked again is a decision to hold nothing.
        self.assertTrue(ticked.toggle(row).ready)

    def test_an_input_no_longer_described_takes_text_and_needs_a_value(self) -> None:
        field = configuration_edit_field("tools", None, ("",))

        self.assertTrue(field.required)
        self.assertIsNotNone(field.problem)

    def test_a_draft_names_every_accepted_value_the_empty_one_too(self) -> None:
        draft = InstallationConfigDraft(
            (configuration_edit_field("tools", _declared(required=False), ("",)),)
        ).submit()

        self.assertEqual(draft.answers, ())
        self.assertEqual(draft.accepted_values, (("tools", ""),))
        self.assertNotIn(CONFIG_CONTINUE_ROW, dict(draft.accepted_values))


if __name__ == "__main__":
    unittest.main()
