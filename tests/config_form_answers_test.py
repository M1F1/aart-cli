"""§172.4 as D-554 amends it: what is typed or ticked on the form is the answer.

The reproduction is m365-mcp on 0.35.0: a chat id typed into `send-chats` through `[e]` on Ready
never reached the configuration file. Continue did nothing without saying why, Esc dropped the
edit without a word, and Confirm installed the defaults.
"""

from __future__ import annotations

import os
import unittest
from dataclasses import replace
from unittest import mock

from aart_cli.application.consumer_ui import (
    CONFIG_CONTINUE_ROW,
    ConsumerActionKind,
    ConsumerUiCommandKind,
    ConsumerUiEvent,
    ConsumerUiEventKind,
    ConsumerUiState,
    InstallationConfigDraft,
    config_option_row,
    key_bindings,
    key_event,
    reduce_consumer_ui,
)
from aart_cli.application.consumer_views import ConsumerScreen, ConsumerSession
from aart_cli.tui_consumer import CanonicalScreenSource, frame, run_consumer_shell
from tests.config_values_test import AUTHORED_M365, _config_file
from tests.config_values_tui_test import (
    DOWN,
    ENTER,
    ESCAPE,
    SPACE,
    TOOLS_VIEW,
    _at,
    _draft,
    _drawn,
    _edit,
    _field,
    _form,
    _OutOfKeys,
    _prepare,
    _press,
    _retype_team,
    _reviewed,
    _source,
    _tools,
    _view,
)
from tests.configured_install_command_e2e_test import _environment
from tests.consumer_application_e2e_test import _actions
from tests.consumer_shell_test import FakeTerminal

UP = 259
CHATS = "19:abc@thread.v2"


def _drive(env, *codes: int) -> FakeTerminal:
    """Ready, reached through the real adapter with the defaults, then the keys of a person."""

    handler = _actions(env)
    form = handler.handle(_prepare()).event.config_draft
    assert form is not None
    prepared = handler.handle(replace(_prepare(), config_answers=form.submit().answers))
    event = prepared.event
    assert event.review_digest and event.edit_draft, prepared.source.screens.notice
    state = ConsumerUiState(
        ConsumerSession(
            ConsumerScreen.READY,
            history=(
                ConsumerScreen.MARKETPLACE,
                ConsumerScreen.INSTALL_PATH,
                ConsumerScreen.REVIEW_SELECTION,
            ),
            semantic_identity=event.semantic_identity,
            selection_identity=event.selection_identity,
            review_digest=event.review_digest,
        ),
        selection=("company/mcp/github@1.5.0",),
        targets=("claude",),
        action=ConsumerActionKind.INSTALL,
        edit_draft=event.edit_draft,
        config_draft=event.edit_draft,
    )

    class Scripted(FakeTerminal):
        rows = 200

        def key(self) -> int:
            if len(self._codes) <= 1:
                raise _OutOfKeys
            return super().key()

    terminal = Scripted(*codes)
    try:
        run_consumer_shell(
            CanonicalScreenSource(prepared.source.screens),
            terminal,
            state=state,
            action_handler=handler,
        )
    except _OutOfKeys:
        pass
    return terminal


#: `[e]`, down to send-chats, type the chat id, up to "Send", tick it. Enter on no field.
#: The plan's form lists the optional `note` above `send-chats`.
EDITS = (
    ord("e"),
    *(DOWN,) * 5,
    *(ord(letter) for letter in CHATS),
    UP,
    UP,
    SPACE,
)
#: From there: note, send-chats, Continue.
CONTINUE = (DOWN, DOWN, DOWN, ENTER)


class TypedValuesReachTheFileTest(unittest.TestCase):
    def _installed(self, *codes: int) -> tuple[str, FakeTerminal]:
        with _environment(authored=AUTHORED_M365) as env:
            with mock.patch.dict(os.environ, env.xdg, clear=False):
                terminal = _drive(env, *codes)
            return _config_file(env), terminal

    def assertEdited(self, written: str) -> None:
        self.assertIn(f"send-chats={CHATS}", written)
        self.assertIn("tools=teams-read,teams-send", written)

    def test_typed_and_ticked_values_are_installed_without_enter_on_any_field(self) -> None:
        written, terminal = self._installed(*EDITS, *CONTINUE, ENTER)

        self.assertEdited(written)
        ready = terminal.screen_containing(f"send-chats = {CHATS}")
        self.assertIn("ready to install", ready)
        self.assertIn("tools = teams-read,teams-send", ready)
        self.assertNotIn("tenant =", ready)

    def test_escape_asks_and_keep_installs_the_changes(self) -> None:
        written, terminal = self._installed(*EDITS, ESCAPE, ord("k"), ENTER)

        asked = terminal.screen_containing("Keep the changes")
        self.assertIn("Discard them", asked)
        self.assertIn("Stay", asked)
        self.assertEdited(written)

    def test_escape_and_discard_installs_the_defaults(self) -> None:
        written, terminal = self._installed(*EDITS, ESCAPE, ord("d"), ENTER)

        self.assertTrue(terminal.screen_containing("Keep the changes"))
        self.assertNotIn("send-chats", written)
        self.assertNotIn("teams-send", written)
        self.assertIn("tools=teams-read", written)

    def test_escape_on_the_question_stays_on_the_form_with_the_edits(self) -> None:
        written, _ = self._installed(*EDITS, ESCAPE, ESCAPE, *CONTINUE, ENTER)

        self.assertEdited(written)


SOURCE = _source(_view("tenant", default="organizations"), TOOLS_VIEW, _view("team"))


def _enter_on_continue(state: ConsumerUiState):
    state = _at(state, CONFIG_CONTINUE_ROW)
    event = key_event("enter", state)
    assert event is not None
    return reduce_consumer_ui(state, event)


class ContinueSaysWhatIsMissingTest(unittest.TestCase):
    def test_a_bad_value_is_named_and_the_cursor_moves_to_it(self) -> None:
        draft = _draft(
            _field("tenant", "organizations", default="organizations"), _field("team", " x")
        )
        state = _form(draft, SOURCE)

        state, commands = _enter_on_continue(state)

        self.assertEqual(commands, ())
        self.assertEqual(state.current_row, "team")
        self.assertIn(f"team: {draft.problem('team')}", "\n".join(frame(SOURCE, state)))

    def test_a_single_choice_with_nothing_chosen_is_the_first_named(self) -> None:
        from tests.config_values_test import SINGLE

        draft = _draft(_field("tools", validation=SINGLE), _field("team"))
        state, commands = _enter_on_continue(_form(draft, SOURCE))

        self.assertEqual(commands, ())
        self.assertEqual(state.current_row, config_option_row("tools", "teams-read"))
        self.assertIn("tools: choose one option", "\n".join(frame(SOURCE, state)))

    def test_the_statement_goes_once_the_value_is_fixed(self) -> None:
        state, _ = _enter_on_continue(_form(_draft(_field("team")), SOURCE))
        self.assertIn("team: a value is needed", "\n".join(frame(SOURCE, state)))

        state = _press(state, "x")

        self.assertNotIn("a value is needed", "\n".join(frame(SOURCE, state)))

    def test_22c_continue_takes_a_typed_value_and_names_a_missing_one(self) -> None:
        state = ConsumerUiState(
            ConsumerSession(ConsumerScreen.CONFIGURATION_VALUE),
            action=None,
            configuration_input="team",
            configuration_targets=("claude",),
            configuration_draft=_draft(_field("team")),
            rows=("team", CONFIG_CONTINUE_ROW),
        )

        refused, commands = _enter_on_continue(replace(state, cursor=1))
        self.assertEqual(commands, ())
        self.assertEqual(refused.current_row, "team")

        typed = _press(refused, "x")
        _, commands = _enter_on_continue(typed)
        self.assertIs(commands[0].kind, ConsumerUiCommandKind.PREPARE_ACTION)
        self.assertEqual(commands[0].config_answers, (("team", "x"),))


def _ask(state: ConsumerUiState) -> ConsumerUiState:
    return _press(state, "escape")


class LeavingTheFormTest(unittest.TestCase):
    def test_nothing_changed_leaves_without_asking(self) -> None:
        state = _ask(_edit(_reviewed(ConsumerScreen.REQUIRED_INPUTS, ())))

        self.assertFalse(state.leave_pending)
        self.assertFalse(state.config_form_active)

    def test_the_question_takes_only_its_three_keys(self) -> None:
        state = _ask(_retype_team(_edit(_reviewed(ConsumerScreen.REQUIRED_INPUTS, ()))))

        self.assertTrue(state.leave_pending)
        self.assertEqual(
            tuple(item.label for item in key_bindings(state)),
            ("Keep the changes", "Discard them", "Stay"),
        )
        for key in ("q", "e", "enter", "x", "up"):
            self.assertIsNone(key_event(key, state), key)
        stayed = _press(state, "escape")
        self.assertFalse(stayed.leave_pending)
        self.assertEqual(stayed.config_draft.value("team"), "red")

    def test_16_asks_too_and_keep_prepares_the_update_again(self) -> None:
        state = _drawn(
            _reviewed(
                ConsumerScreen.UPDATE_INPUTS,
                (ConsumerScreen.UPDATES,),
                action=ConsumerActionKind.UPDATE,
            )
        )
        asked = _ask(_retype_team(_edit(state)))
        self.assertTrue(asked.leave_pending)

        event = key_event("k", asked)
        assert event is not None
        kept, commands = reduce_consumer_ui(asked, event)

        self.assertFalse(kept.leave_pending)
        self.assertIs(commands[0].action, ConsumerActionKind.UPDATE)
        self.assertIn(("team", "red"), commands[0].config_answers)

    def test_keep_with_a_problem_stays_and_names_it(self) -> None:
        opened = _at(_edit(_reviewed(ConsumerScreen.REQUIRED_INPUTS, ())), "team")
        for _ in "blue":
            opened = _press(opened, "backspace")

        event = key_event("k", _ask(opened))
        assert event is not None
        state, commands = reduce_consumer_ui(_ask(opened), event)

        self.assertEqual(commands, ())
        self.assertFalse(state.leave_pending)
        self.assertTrue(state.config_form_active)
        self.assertEqual(state.current_row, "team")
        self.assertEqual(state.session.review_digest, "digest-1")

    def test_a_toggle_that_is_toggled_back_is_not_a_change(self) -> None:
        state = _reviewed(ConsumerScreen.REQUIRED_INPUTS, (), draft=_draft(_tools()))
        state = _press(state, "e")
        source = _source(TOOLS_VIEW)
        state, _ = reduce_consumer_ui(
            state, ConsumerUiEvent(ConsumerUiEventKind.SET_ROWS, rows=source.rows(state))
        )
        state = _press(_press(_press(state, "down"), " "), " ")

        self.assertFalse(_ask(state).leave_pending)


class AnswersTest(unittest.TestCase):
    def test_a_value_without_a_problem_is_ready_and_submitted(self) -> None:
        draft: InstallationConfigDraft = _draft(
            _field("tenant", "organizations", default="organizations"),
            _field("team"),
            _field("chats", required=False),
        )
        draft = draft.edit("team", "red").edit("chats", CHATS)

        self.assertTrue(draft.ready)
        self.assertEqual(
            draft.submit().answers,
            (("tenant", "organizations"), ("team", "red"), ("chats", CHATS)),
        )


if __name__ == "__main__":
    unittest.main()
