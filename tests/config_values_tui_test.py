"""§220 on screen 07 and 16: how the form and the summary say what each value is, the rows an
input with `choices` is drawn as, `[d]` Reset to default, and two fixes to the first part.

The reproduction is m365-mcp: `[organizations]` and `[]` did not say which was a default and which
was something to fill in, and `consume inputs list` found nothing to say about an installation
whose five optional inputs were all left at their defaults.
"""

from __future__ import annotations

import json
import os
import unittest
from dataclasses import replace
from unittest import mock

from aart_cli.application.consumer_ui import (
    CONFIG_CONTINUE_ROW,
    CONFIG_SET_LATER_ROW,
    ConsumerActionKind,
    ConsumerUiCommand,
    ConsumerUiCommandKind,
    ConsumerUiEvent,
    ConsumerUiEventKind,
    ConsumerUiState,
    InstallationConfigDraft,
    InstallationConfigField,
    config_option_row,
    key_bindings,
    key_event,
    reduce_consumer_ui,
)
from aart_cli.application.consumer_views import (
    ConfigInputView,
    ConsumerScreen,
    ConsumerSession,
    PresentationProfile,
    consumer_plan_to_data,
)
from aart_cli.domain.inputs import config_value_data, config_value_text
from aart_cli.tui_consumer import (
    CanonicalScreenSource,
    frame,
    render_installation_config_form,
    render_required_inputs,
)
from tests.artifact_installation_e2e_test import MANIFEST, SERVER_SOURCE
from tests.config_values_test import CHOICES, NAME, SINGLE, TOOLS, _inputs, _setting
from tests.configured_install_command_e2e_test import _environment
from tests.consumer_application_e2e_test import _actions
from tests.consumer_shell_test import screens

EMPTY_CHATS = "none: sending is off (enter chat ids to allow sending to them)"


def _view(identifier: str, **fields: object) -> ConfigInputView:
    values: dict[str, object] = {
        "id": identifier,
        "label": identifier.title(),
        "required": True,
        "binding": "environment",
        "exposure": "process",
        "description": "",
        "example": None,
        "format_hint": None,
        "obtain_from": None,
        "validation_hint": "",
        "default": None,
        "current": None,
        "configured": False,
        "source": None,
        **fields,
    }
    return ConfigInputView(**values)  # type: ignore[arg-type]


def _field(identifier: str, value: str = "", **fields: object) -> InstallationConfigField:
    return InstallationConfigField(identifier, value, **fields)  # type: ignore[arg-type]


def _draft(*fields: InstallationConfigField) -> InstallationConfigDraft:
    return InstallationConfigDraft(fields)


VIEWS = (
    _view("tenant", default="organizations"),
    _view("client", default="abc"),
    _view("chats", required=False, empty_means=EMPTY_CHATS),
    _view("note", required=False),
    _view("team"),
)
DRAFT = _draft(
    _field("tenant", "organizations", default="organizations"),
    _field("client", "contoso.com", default="abc"),
    _field("chats", required=False),
    _field("note", required=False),
    _field("team", "blue"),
)


def _source(*views: ConfigInputView) -> CanonicalScreenSource:
    return CanonicalScreenSource(replace(screens(), installation_inputs=views))


def _form(draft: InstallationConfigDraft, source: CanonicalScreenSource, at: str = ""):
    state = ConsumerUiState(
        ConsumerSession(ConsumerScreen.REQUIRED_INPUTS, history=(ConsumerScreen.MARKETPLACE,)),
        selection=("company/mcp/github@1.0.0",),
        action=ConsumerActionKind.INSTALL,
        config_draft=draft,
        config_form_active=True,
    )
    state, _ = reduce_consumer_ui(
        state, ConsumerUiEvent(ConsumerUiEventKind.SET_ROWS, rows=source.rows(state))
    )
    return _at(state, at) if at else state


def _at(state: ConsumerUiState, row: str) -> ConsumerUiState:
    """The cursor moved there by its keys, as a person does it."""

    for _ in range(len(state.rows)):
        if state.current_row == row:
            return state
        state = _press(state, "down")
    raise AssertionError(f"no row {row!r} in {state.rows}")


def _press(state: ConsumerUiState, key: str) -> ConsumerUiState:
    event = key_event(key, state)
    assert event is not None, key
    state, _ = reduce_consumer_ui(state, event)
    return state


def _legend(state: ConsumerUiState) -> tuple[str, ...]:
    return tuple(f"[{item.key}] {item.label}" for item in key_bindings(state))


class ValuesAreSaidTest(unittest.TestCase):
    def test_the_form_marks_default_changed_and_empty_values(self) -> None:
        drawn = "\n".join(render_installation_config_form(VIEWS, DRAFT, ""))

        self.assertIn("Tenant (tenant): organizations (default)", drawn)
        self.assertIn("Client (client): contoso.com (changed, default: abc)", drawn)
        self.assertIn(f"Chats (chats, optional): (empty: {EMPTY_CHATS})", drawn)
        # Without a default or a meaning for empty the row is as it was.
        self.assertIn("Note (note, optional): []", drawn)
        self.assertIn("Team (team): [blue]", drawn)

    def test_a_placeholder_and_a_credential_shaped_value_are_shown_as_before(self) -> None:
        draft = _draft(_field("tenant", "AART_NOT_SET", default="organizations"))

        drawn = "\n".join(render_installation_config_form(VIEWS, draft, ""))

        self.assertIn("[AART_NOT_SET]", drawn)

    def test_the_summary_marks_default_changed_and_empty_values(self) -> None:
        views = (
            _view("tenant", default="organizations"),
            _view("client", default="abc", current="contoso.com", configured=True),
            _view("chats", required=False, empty_means=EMPTY_CHATS),
            _view("note", required=False),
            _view("team", current="blue", configured=True),
        )

        drawn = render_required_inputs(views, PresentationProfile.LESS_INFO)

        self.assertIn("  organizations (default)", drawn)
        self.assertIn("  contoso.com (changed, default: abc)", drawn)
        self.assertIn(f"  (empty: {EMPTY_CHATS})", drawn)
        self.assertIn("  []", drawn)
        self.assertIn("  [blue]", drawn)


class UnconfiguredDefaultTest(unittest.TestCase):
    """Part 1 said `is_default: false` of a value the installation takes from the default."""

    def test_nothing_stored_is_the_default(self) -> None:
        self.assertEqual(
            config_value_data(None, "organizations", None),
            {"default": "organizations", "is_default": True},
        )
        self.assertEqual(config_value_text(None, "organizations", None), "organizations (default)")
        self.assertEqual(config_value_data(None, None, None)["is_default"], False)
        self.assertEqual(config_value_data("", "organizations", None)["is_default"], False)


_DEFAULTED = {
    **MANIFEST,
    "inputs": [
        _setting("tenant", "TENANT", default="organizations", required=False),
        {**TOOLS, "required": False},
        _setting("send-chats", "SEND_CHATS", required=False, help={"empty_means": "no chat"}),
        _setting("note", "NOTE", required=False),
    ],
}

AUTHORED_DEFAULTED = (
    ("github/aart-cli.json", json.dumps(_DEFAULTED)),
    ("github/server.py", SERVER_SOURCE),
    ("github/requirements.txt", "# no third-party packages\n"),
)


def _prepare() -> ConsumerUiCommand:
    return ConsumerUiCommand(
        ConsumerUiCommandKind.PREPARE_ACTION,
        action=ConsumerActionKind.INSTALL,
        selection=("company/mcp/github@1.5.0",),
        targets=("claude",),
    )


def _install_storing_nothing(env) -> None:
    """The TUI's install of an artifact it has nothing to ask about: no value is written."""

    with mock.patch.dict(os.environ, env.xdg, clear=False):
        _install(env)


def _install(env) -> None:
    handler = _actions(env)
    prepared = handler.handle(_prepare())
    assert prepared.event.review_digest, prepared.source.screens.notice
    recorded = handler.handle(
        ConsumerUiCommand(
            ConsumerUiCommandKind.EXECUTE_ACTION,
            action=ConsumerActionKind.INSTALL,
            review_digest=prepared.event.review_digest,
            targets=("claude",),
        )
    )
    assert recorded.event.kind is ConsumerUiEventKind.ACTION_RECORDED, (
        recorded.source.screens.notice
    )


class UnconfiguredReviewTest(unittest.TestCase):
    def test_the_review_json_of_an_unconfigured_input_is_default(self) -> None:
        with _environment(authored=AUTHORED_DEFAULTED) as env:
            prepared = _actions(env).handle(_prepare())
            plan = prepared.source.screens.plan

        assert plan is not None
        data = {item["id"]: item for item in consumer_plan_to_data(plan)["inputs"]}
        self.assertIsNone(data["tenant"]["current"])
        self.assertTrue(data["tenant"]["is_default"])
        self.assertFalse(data["note"]["is_default"])
        drawn = render_required_inputs(plan.inputs, PresentationProfile.LESS_INFO)
        self.assertIn("  organizations (default)", drawn)


class InputsListTest(unittest.TestCase):
    def test_an_installation_that_stored_nothing_lists_every_declared_input(self) -> None:
        with _environment(authored=AUTHORED_DEFAULTED) as env:
            _install_storing_nothing(env)
            self.assertFalse((env.project / ".claude/aart-cli/mcp/company/github/config").exists())

            code, text = _inputs(env, "list", as_json=False)
            self.assertEqual(code, 0, text)
            self.assertIn(NAME, text)
            self.assertIn("  tenant = organizations (default)\n", text)
            self.assertIn("  tools = teams-read (default)\n", text)
            self.assertIn("  send-chats = (empty: no chat)\n", text)
            self.assertIn("  note = (empty)\n", text)

            code, out = _inputs(env, "list")
            [installation] = json.loads(out)["installations"]
            values = {item["input"]: item for item in installation["configuration"]}
            self.assertEqual(values["tenant"]["value"], "organizations")
            self.assertTrue(values["tenant"]["is_default"])
            self.assertIsNone(values["tenant"]["command"])
            self.assertIsNone(values["note"]["value"])
            self.assertFalse(values["note"]["is_default"])

    def test_set_says_the_installation_holds_no_value_rather_than_that_it_is_not_there(
        self,
    ) -> None:
        with _environment(authored=AUTHORED_DEFAULTED) as env:
            _install_storing_nothing(env)

            code, out = _inputs(env, "set", NAME, "tenant=contoso.com", "--yes")

            self.assertNotEqual(code, 0, out)
            self.assertIn("holds no value for tenant", out)


TOOLS_VIEW = _view("tools", default="teams-read", validation=CHOICES)
MODE_VIEW = _view("mode", validation=SINGLE)


def _tools(value: str = "teams-read", **fields: object) -> InstallationConfigField:
    return _field("tools", value, validation=CHOICES, default="teams-read", **fields)


class ChoiceRowsTest(unittest.TestCase):
    def test_each_option_is_a_row_under_the_label(self) -> None:
        source = _source(TOOLS_VIEW, MODE_VIEW)
        state = _form(_draft(_tools(), _field("mode", "teams-send", validation=SINGLE)), source)

        self.assertEqual(
            state.rows,
            (
                CONFIG_SET_LATER_ROW,
                config_option_row("tools", "teams-read"),
                config_option_row("tools", "teams-send"),
                config_option_row("mode", "teams-read"),
                config_option_row("mode", "teams-send"),
                CONFIG_CONTINUE_ROW,
            ),
        )
        drawn = "\n".join(frame(source, state))
        self.assertIn("Tools (tools): teams-read (default)", drawn)
        self.assertIn(">   [x] Read", drawn)
        self.assertIn("    [ ] Send", drawn)
        self.assertIn("    ( ) Read", drawn)
        self.assertIn("    (•) Send", drawn)

    def test_the_cursor_moves_between_options_as_between_rows(self) -> None:
        state = _form(_draft(_tools()), _source(TOOLS_VIEW))

        self.assertEqual(state.current_row, config_option_row("tools", "teams-read"))
        state = _press(state, "down")
        self.assertEqual(state.current_row, config_option_row("tools", "teams-send"))
        state = _press(state, "up")
        self.assertEqual(state.current_row, config_option_row("tools", "teams-read"))

    def test_space_toggles_a_multiple_choice_in_manifest_order(self) -> None:
        state = _form(_draft(_tools("teams-send")), _source(TOOLS_VIEW))
        self.assertIn("[Space] Toggle", _legend(state))

        state = _press(state, " ")

        self.assertEqual(state.config_draft.value("tools"), "teams-read,teams-send")
        self.assertFalse(state.config_draft.ready)
        state = _press(state, " ")
        self.assertEqual(state.config_draft.value("tools"), "teams-send")
        state = _press(_at(state, config_option_row("tools", "teams-send")), " ")
        self.assertEqual(state.config_draft.value("tools"), "")
        self.assertEqual(state.config_draft.problem("tools"), "a value is needed")

    def test_enter_accepts_a_toggled_field_and_goes_past_its_options(self) -> None:
        state = _form(_draft(_tools()), _source(TOOLS_VIEW))
        state = _press(_press(state, "down"), " ")
        state = _press(_press(state, "up"), "enter")

        self.assertTrue(state.config_draft.ready)
        self.assertEqual(state.current_row, CONFIG_CONTINUE_ROW)
        self.assertEqual(state.config_draft.answers, (("tools", "teams-read,teams-send"),))

    def test_space_selects_one_of_a_single_choice_and_never_clears_it(self) -> None:
        source = _source(MODE_VIEW)
        state = _form(_draft(_field("mode", "teams-read", validation=SINGLE)), source)
        self.assertIn("[Space] Select", _legend(state))

        state = _press(state, " ")
        self.assertEqual(state.config_draft.value("mode"), "teams-read")
        state = _press(_press(state, "down"), " ")
        self.assertEqual(state.config_draft.value("mode"), "teams-send")

    def test_a_single_choice_cannot_be_left_without_an_option(self) -> None:
        for required in (True, False):
            with self.subTest(required=required):
                draft = _draft(_field("mode", validation=SINGLE, required=required))
                self.assertFalse(draft.ready)
                self.assertEqual(draft.answers, ())
                self.assertIn("choose", draft.problem("mode") or "")
        # Set later still skips it: nothing blocks on the way past (§172.3).
        later = _draft(_field("mode", validation=SINGLE, required=False)).set_later()
        self.assertTrue(later.ready)
        self.assertEqual(later.answers, ())

    def test_typed_text_cannot_reach_a_choice_field(self) -> None:
        state = _form(_draft(_tools()), _source(TOOLS_VIEW))

        for key in ("x", "backspace", "pasted text"):
            self.assertIsNone(key_event(key, state), key)
        self.assertNotIn("[Type] Edit", _legend(state))
        quit_event = key_event("q", state)
        assert quit_event is not None
        self.assertIs(quit_event.kind, ConsumerUiEventKind.QUIT)


class ResetTest(unittest.TestCase):
    def test_d_resets_a_changed_value(self) -> None:
        state = _form(
            _draft(_field("tenant", "contoso.com", default="organizations")),
            _source(_view("tenant", default="organizations")),
        )
        self.assertIn("[d] Reset to default", _legend(state))

        state = _press(state, "d")

        self.assertEqual(state.config_draft.value("tenant"), "organizations")
        self.assertTrue(state.config_draft.ready)
        self.assertNotIn("[d] Reset to default", _legend(state))

    def test_d_is_a_letter_while_the_value_is_being_typed(self) -> None:
        """A value holding a `d` must stay typable; reset is offered once the cursor comes back."""

        state = _form(
            _draft(_field("tenant", default="organizations")),
            _source(_view("tenant", default="organizations")),
        )
        for letter in "odd":
            state = _press(state, letter)
        self.assertEqual(state.config_draft.value("tenant"), "odd")
        self.assertNotIn("[d] Reset to default", _legend(state))

        state = _press(_press(state, "down"), "up")
        self.assertIn("[d] Reset to default", _legend(state))
        state = _press(state, "d")
        self.assertEqual(state.config_draft.value("tenant"), "organizations")

    def test_d_resets_a_choice(self) -> None:
        state = _form(_draft(_tools("teams-send", touched=True)), _source(TOOLS_VIEW))
        self.assertIn("[d] Reset to default", _legend(state))

        state = _press(state, "d")

        self.assertEqual(state.config_draft.value("tools"), "teams-read")
        self.assertNotIn("[d] Reset to default", _legend(state))
        self.assertIsNone(key_event("d", state))

    def test_d_is_not_offered_unchanged_or_without_a_default(self) -> None:
        for draft, view in (
            (
                _draft(_field("tenant", "organizations", default="organizations")),
                _view("tenant", default="organizations"),
            ),
            (_draft(_field("team", "blue")), _view("team")),
        ):
            with self.subTest(view=view.id):
                state = _form(draft, _source(view))
                self.assertNotIn("[d] Reset to default", _legend(state))
                state = _press(state, "d")
                self.assertEqual(state.config_draft.value(view.id), draft.value(view.id) + "d")


class ContinueTest(unittest.TestCase):
    def test_untouched_defaults_are_ready(self) -> None:
        draft = _draft(
            _field("tenant", "organizations", default="organizations"),
            _tools(),
            _field("note", required=False),
        )

        self.assertTrue(draft.ready)
        # Nothing is answered before Continue: preparing the form must not submit it.
        self.assertEqual(draft.answers, ())
        state = _at(
            _form(
                draft,
                _source(
                    _view("tenant", default="organizations"),
                    TOOLS_VIEW,
                    _view("note", required=False),
                ),
            ),
            CONFIG_CONTINUE_ROW,
        )
        event = key_event("enter", state)
        assert event is not None
        _, commands = reduce_consumer_ui(state, event)
        self.assertEqual(
            commands[0].config_answers, (("tenant", "organizations"), ("tools", "teams-read"))
        )

    def test_a_touched_or_non_default_value_still_needs_enter(self) -> None:
        edited = _draft(_field("tenant", "organizations", default="organizations")).edit(
            "tenant", "organizations"
        )
        held = _draft(_field("tenant", "contoso.com", default="organizations"))

        self.assertFalse(edited.ready)
        self.assertFalse(held.ready)

    def test_a_required_field_without_value_or_default_blocks(self) -> None:
        draft = _draft(_field("tenant", "organizations", default="organizations"), _field("team"))

        self.assertFalse(draft.ready)

    def test_a_default_with_a_problem_blocks(self) -> None:
        self.assertFalse(_draft(_field("tenant", " x", default=" x")).ready)


if __name__ == "__main__":
    unittest.main()
