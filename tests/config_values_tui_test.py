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
from tests.config_values_test import (
    AUTHORED_M365,
    CHOICES,
    NAME,
    SINGLE,
    TOOLS,
    _inputs,
    _setting,
)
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
            # D-550: the file exists, holding nothing, so any input can be set later.
            self.assertTrue(
                (env.project / ".claude/aart-cli/mcp/company/github/config/claude.conf").exists()
            )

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
            self.assertIn("tenant=VALUE", values["tenant"]["command"])
            self.assertIsNone(values["note"]["value"])
            self.assertFalse(values["note"]["is_default"])

    def test_an_input_that_stored_nothing_can_be_set(self) -> None:
        with _environment(authored=AUTHORED_DEFAULTED) as env:
            _install_storing_nothing(env)

            code, out = _inputs(env, "set", NAME, "tenant=contoso.com", "--yes")

            self.assertEqual(code, 0, out)
            self.assertEqual(json.loads(out)["from"], None)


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
        self.assertTrue(state.config_draft.ready)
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
        state = _form(_draft(_tools("teams-send")), _source(TOOLS_VIEW))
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

    def test_an_edited_or_kept_value_needs_no_enter(self) -> None:
        edited = _draft(_field("tenant", "organizations", default="organizations")).edit(
            "tenant", "fabrikam.com"
        )
        held = _draft(_field("tenant", "contoso.com", default="organizations"))

        for draft, value in ((edited, "fabrikam.com"), (held, "contoso.com")):
            with self.subTest(value=value):
                self.assertTrue(draft.ready)
                self.assertEqual(draft.submit().answers, (("tenant", value),))

    def test_a_required_field_without_value_or_default_blocks(self) -> None:
        draft = _draft(_field("tenant", "organizations", default="organizations"), _field("team"))

        self.assertFalse(draft.ready)

    def test_a_default_with_a_problem_blocks(self) -> None:
        self.assertFalse(_draft(_field("tenant", " x", default=" x")).ready)


PLAN_DRAFT = _draft(
    _field("tenant", "organizations", default="organizations"),
    _field("client", "contoso.com", default="abc", accepted=True),
    _field("chats", required=False),
    _field("team", "blue", accepted=True),
)
PLAN_SOURCE = _source(*(view for view in VIEWS if view.id != "note"))


def _reviewed(
    screen: ConsumerScreen,
    history: tuple[ConsumerScreen, ...],
    *,
    action: ConsumerActionKind = ConsumerActionKind.INSTALL,
    draft: InstallationConfigDraft = PLAN_DRAFT,
    default: bool = False,
) -> ConsumerUiState:
    """A screen showing the values of a plan that was reviewed, as the adapter left it."""

    return ConsumerUiState(
        ConsumerSession(
            screen,
            history=history,
            semantic_identity="semantic",
            selection_identity="selection",
            review_digest="digest-1",
        ),
        selection=("company/mcp/github@1.0.0",),
        targets=("claude",),
        action=action,
        edit_draft=draft,
        install_default=default,
    )


def _drawn(state: ConsumerUiState) -> ConsumerUiState:
    state, _ = reduce_consumer_ui(
        state, ConsumerUiEvent(ConsumerUiEventKind.SET_ROWS, rows=PLAN_SOURCE.rows(state))
    )
    return state


def _edit(state: ConsumerUiState) -> ConsumerUiState:
    return _drawn(_press(_drawn(state), "e"))


def _continue(state: ConsumerUiState):
    state = _at(state, CONFIG_CONTINUE_ROW)
    event = key_event("enter", state)
    assert event is not None
    return reduce_consumer_ui(state, event)


def _retype_team(state: ConsumerUiState) -> ConsumerUiState:
    state = _at(state, "team")
    for _ in "blue":
        state = _press(state, "backspace")
    for letter in "red":
        state = _press(state, letter)
    return _press(state, "enter")


class EditValuesTest(unittest.TestCase):
    def test_07_as_a_summary_offers_the_form_with_the_plans_values(self) -> None:
        state = _drawn(_reviewed(ConsumerScreen.REQUIRED_INPUTS, (ConsumerScreen.INSTALL_PATH,)))
        self.assertIn("[e] Edit values", _legend(state))

        state = _edit(state)

        self.assertTrue(state.config_form_active)
        self.assertEqual(state.config_draft, PLAN_DRAFT)
        self.assertNotIn("[e] Edit values", _legend(state))
        self.assertEqual(state.session.review_digest, "digest-1")
        drawn = "\n".join(
            render_installation_config_form(
                PLAN_SOURCE.screens.installation_inputs, state.config_draft, state.current_row
            )
        )
        self.assertIn("Tenant (tenant): organizations (default)", drawn)
        self.assertIn("Client (client): contoso.com (changed, default: abc)", drawn)

    def test_continue_prepares_again_with_the_new_answer(self) -> None:
        state = _retype_team(_edit(_reviewed(ConsumerScreen.REQUIRED_INPUTS, ())))

        state, commands = _continue(state)

        [prepare, load] = commands
        self.assertIs(prepare.kind, ConsumerUiCommandKind.PREPARE_ACTION)
        self.assertIs(prepare.action, ConsumerActionKind.INSTALL)
        self.assertIn(("team", "red"), prepare.config_answers)
        self.assertIn(("tenant", "organizations"), prepare.config_answers)
        self.assertEqual(prepare.targets, ("claude",))
        self.assertIsNone(state.session.review_digest)
        self.assertIsNone(state.session.semantic_identity)
        self.assertIsNone(state.session.selection_identity)
        self.assertFalse(state.config_form_active)
        self.assertIs(load.kind, ConsumerUiCommandKind.LOAD_SCREEN)

    def test_continue_with_nothing_changed_still_prepares_again(self) -> None:
        state, commands = _continue(_edit(_reviewed(ConsumerScreen.REQUIRED_INPUTS, ())))

        self.assertIs(commands[0].kind, ConsumerUiCommandKind.PREPARE_ACTION)
        self.assertIsNone(state.session.review_digest)

    def test_escape_changes_nothing_and_the_plan_stays_valid(self) -> None:
        before = _reviewed(ConsumerScreen.REQUIRED_INPUTS, (ConsumerScreen.INSTALL_PATH,))
        state = _retype_team(_edit(before))

        state = _press(_press(state, "escape"), "d")

        self.assertFalse(state.config_form_active)
        self.assertIs(state.session.screen, ConsumerScreen.REQUIRED_INPUTS)
        self.assertEqual(state.session, before.session)
        self.assertEqual(state.edit_draft, PLAN_DRAFT)
        self.assertEqual(state.config_draft, PLAN_DRAFT)
        self.assertIn("[e] Edit values", _legend(_drawn(state)))
        # The form opens on the plan's values again, not on what was typed and left.
        self.assertEqual(_edit(state).config_draft, PLAN_DRAFT)

    def test_the_default_path_does_the_same_and_prepares_on_the_default_path(self) -> None:
        history = (ConsumerScreen.MARKETPLACE, ConsumerScreen.INSTALL_PATH)
        opened = _retype_team(
            _edit(_reviewed(ConsumerScreen.REQUIRED_INPUTS, history, default=True))
        )

        state, commands = _continue(opened)

        prepare = commands[0]
        self.assertIs(prepare.kind, ConsumerUiCommandKind.PREPARE_ACTION)
        self.assertTrue(prepare.default_path)
        self.assertIn(("team", "red"), prepare.config_answers)
        self.assertIsNone(state.session.review_digest)
        self.assertIs(state.session.screen, ConsumerScreen.INSTALL_PATH)

        left = _press(_press(opened, "escape"), "d")
        self.assertIs(left.session.screen, ConsumerScreen.REQUIRED_INPUTS)
        self.assertEqual(left.session.review_digest, "digest-1")

    def test_ready_offers_the_form_and_escape_returns_to_ready(self) -> None:
        history = (
            ConsumerScreen.MARKETPLACE,
            ConsumerScreen.INSTALL_PATH,
            ConsumerScreen.REQUIRED_INPUTS,
        )
        ready = _drawn(_reviewed(ConsumerScreen.READY, history, default=True))
        self.assertIn("[e] Edit values", _legend(ready))

        opened = _edit(ready)

        self.assertIs(opened.session.screen, ConsumerScreen.REQUIRED_INPUTS)
        self.assertTrue(opened.config_form_active)
        self.assertEqual(opened.config_draft, PLAN_DRAFT)
        left = _press(_press(_retype_team(opened), "escape"), "d")
        self.assertIs(left.session.screen, ConsumerScreen.READY)
        self.assertEqual(left.session, ready.session)
        self.assertFalse(left.config_form_active)

        state, commands = _continue(_retype_team(opened))
        prepare = commands[0]
        self.assertIs(prepare.kind, ConsumerUiCommandKind.PREPARE_ACTION)
        self.assertIn(("team", "red"), prepare.config_answers)
        self.assertIsNone(state.session.review_digest)

    def test_update_inputs_offers_the_form_and_prepares_the_update_again(self) -> None:
        state = _drawn(
            _reviewed(
                ConsumerScreen.UPDATE_INPUTS,
                (ConsumerScreen.UPDATES,),
                action=ConsumerActionKind.UPDATE,
            )
        )
        self.assertIn("[e] Edit values", _legend(state))
        opened = _retype_team(_edit(state))
        self.assertIs(opened.session.screen, ConsumerScreen.UPDATE_INPUTS)

        left = _press(_press(opened, "escape"), "d")
        self.assertIs(left.session.screen, ConsumerScreen.UPDATE_INPUTS)
        self.assertEqual(left.session, state.session)

        done, commands = _continue(opened)
        [prepare] = commands
        self.assertIs(prepare.action, ConsumerActionKind.UPDATE)
        self.assertIn(("team", "red"), prepare.config_answers)
        self.assertIsNone(done.session.review_digest)

    def test_nothing_to_edit_offers_no_key(self) -> None:
        for screen in (
            ConsumerScreen.REQUIRED_INPUTS,
            ConsumerScreen.READY,
            ConsumerScreen.UPDATE_INPUTS,
        ):
            with self.subTest(screen=screen):
                state = _drawn(
                    _reviewed(
                        screen, (ConsumerScreen.MARKETPLACE,), draft=InstallationConfigDraft()
                    )
                )
                self.assertNotIn("[e] Edit values", _legend(state))
                self.assertIsNone(key_event("e", state))

    def test_the_key_is_not_offered_before_a_plan_exists(self) -> None:
        state = _reviewed(ConsumerScreen.REQUIRED_INPUTS, (ConsumerScreen.REVIEW_SELECTION,))
        state = replace(state, session=replace(state.session, review_digest=None))

        self.assertNotIn("[e] Edit values", _legend(state))
        self.assertIsNone(key_event("e", state))

    def test_the_letter_is_text_while_the_form_is_open(self) -> None:
        state = _at(_edit(_reviewed(ConsumerScreen.REQUIRED_INPUTS, ())), "team")

        state = _press(state, "e")

        self.assertEqual(state.config_draft.value("team"), "bluee")


class EditValuesInstallTest(unittest.TestCase):
    def test_the_next_install_writes_the_new_value(self) -> None:
        with _environment(authored=AUTHORED_M365) as env:
            handler = _actions(env)
            asked = handler.handle(_prepare())
            form = asked.event.config_draft
            assert form is not None
            # Continue on the form takes the untouched defaults (D-546), and the plan is reviewed.
            prepared = handler.handle(replace(_prepare(), config_answers=form.submit().answers))
            assert prepared.event.review_digest, prepared.source.screens.notice
            held = prepared.event.edit_draft
            assert held is not None
            self.assertEqual(
                {item.id: item.value for item in held.fields},
                {
                    "tenant": "organizations",
                    "client-id": "abc",
                    "tools": "teams-read",
                    "send-chats": "",
                    "note": "",
                },
            )
            state = _reviewed(
                ConsumerScreen.REQUIRED_INPUTS,
                (ConsumerScreen.INSTALL_PATH,),
                draft=held,
                default=True,
            )
            state = replace(state, selection=("company/mcp/github@1.5.0",))
            source = CanonicalScreenSource(prepared.source.screens)
            state, _ = reduce_consumer_ui(
                state, ConsumerUiEvent(ConsumerUiEventKind.SET_ROWS, rows=source.rows(state))
            )
            state = _press(state, "e")
            state, _ = reduce_consumer_ui(
                state, ConsumerUiEvent(ConsumerUiEventKind.SET_ROWS, rows=source.rows(state))
            )
            state = _at(state, next(row for row in state.rows if row.endswith("tenant")))
            for _ in "organizations":
                state = _press(state, "backspace")
            for letter in "contoso.com":
                state = _press(state, letter)
            state, commands = _continue(_press(state, "enter"))
            prepare = commands[0]
            self.assertTrue(any(value == "contoso.com" for _, value in prepare.config_answers))

            again = handler.handle(replace(prepare, targets=("claude",), default_path=False))
            assert again.event.review_digest, again.source.screens.notice
            pending = handler._pending  # noqa: SLF001 - the held reviewed install is the subject
            sources = pending.prepared.draft.inputs.sources  # type: ignore[union-attr]
            self.assertEqual(
                {item.source.value for item in sources if hasattr(item.source, "value")},
                {"contoso.com", "abc", "teams-read"},
            )
            self.assertEqual(
                {item.id: item.value for item in again.event.edit_draft.fields}["tenant"],
                "contoso.com",
            )
            recorded = handler.handle(
                ConsumerUiCommand(
                    ConsumerUiCommandKind.EXECUTE_ACTION,
                    action=ConsumerActionKind.INSTALL,
                    review_digest=again.event.review_digest,
                    targets=("claude",),
                )
            )
            self.assertIs(recorded.event.kind, ConsumerUiEventKind.ACTION_RECORDED)


ESCAPE, ENTER, DOWN, SPACE = 27, 10, 258, 32

#: A reviewed plan's values as m365-mcp has them: a required default, choices, an optional empty.
SHELL_DRAFT = _draft(
    _field("tenant", "organizations", default="organizations"),
    _tools(),
    _field("chats", required=False),
)
SHELL_SOURCE = _source(
    _view("tenant", default="organizations"),
    TOOLS_VIEW,
    _view("chats", required=False, empty_means=EMPTY_CHATS),
)


class _OutOfKeys(Exception):
    """The script ended: what was drawn so far is what the test reads."""


class _Handler:
    def __init__(self) -> None:
        self.commands: list[ConsumerUiCommand] = []

    def handle(self, command: ConsumerUiCommand):
        from aart_cli.tui_consumer import ConsumerActionUpdate

        self.commands.append(command)
        return ConsumerActionUpdate(
            SHELL_SOURCE,
            ConsumerUiEvent(ConsumerUiEventKind.ACTION_PREPARED, action=command.action),
        )


def _run(state: ConsumerUiState, *codes: int):
    from aart_cli.tui_consumer import run_consumer_shell
    from tests.consumer_shell_test import FakeTerminal

    class Scripted(FakeTerminal):
        def key(self) -> int:
            if len(self._codes) <= 1:
                raise _OutOfKeys
            return super().key()

    terminal = Scripted(*codes)
    handler = _Handler()
    try:
        run_consumer_shell(SHELL_SOURCE, terminal, state=state, action_handler=handler)
    except _OutOfKeys:
        pass
    return terminal, handler


def _marked(frame_lines: tuple[str, ...]) -> list[str]:
    return [line for line in frame_lines if line.startswith(">")]


ORIGINS = (
    (ConsumerScreen.REQUIRED_INPUTS, (ConsumerScreen.INSTALL_PATH,), ConsumerActionKind.INSTALL),
    (
        ConsumerScreen.READY,
        (ConsumerScreen.INSTALL_PATH, ConsumerScreen.REQUIRED_INPUTS),
        ConsumerActionKind.INSTALL,
    ),
    (ConsumerScreen.UPDATE_INPUTS, (ConsumerScreen.UPDATES,), ConsumerActionKind.UPDATE),
)


class EditValuesInTheTerminalTest(unittest.TestCase):
    """The same path the terminal takes: the adapter loads the rows, the reducer reads the keys."""

    def test_the_form_e_opens_has_rows_keys_and_a_legend(self) -> None:
        for screen, history, action in ORIGINS:
            with self.subTest(screen=screen):
                state = _reviewed(screen, history, action=action, draft=SHELL_DRAFT)
                terminal, _ = _run(state, ord("e"), DOWN, SPACE, ESCAPE, ord("d"))
                [_, opened, moved, toggled, _, closed, *_] = terminal.frames
                self.assertIn("[e] Edit values", "\n".join(terminal.frames[0]))
                self.assertTrue(_marked(opened), opened)
                self.assertIn("Tenant", _marked(opened)[0])
                self.assertNotEqual(_marked(moved), _marked(opened))
                self.assertIn("Read", "\n".join(moved))
                self.assertNotEqual(toggled, moved)
                self.assertIn("[ ] Read", "\n".join(toggled))
                self.assertIn("[e] Edit values", "\n".join(closed))

    def test_the_legend_has_continue_and_reset_where_they_apply(self) -> None:
        state = _reviewed(
            ConsumerScreen.REQUIRED_INPUTS,
            (ConsumerScreen.INSTALL_PATH,),
            draft=_draft(_field("tenant", "contoso.com", default="organizations")),
        )
        state = replace(state, session=replace(state.session))
        opened = _drawn_for(state, SHELL_SOURCE, "e")
        legend = _legend(opened)
        self.assertIn("[d] Reset to default", legend)
        self.assertTrue(any("Continue" in item or "Enter" in item for item in legend), legend)

    def test_space_toggles_the_option_and_continue_prepares_with_it(self) -> None:
        for screen, history, action in ORIGINS:
            with self.subTest(screen=screen):
                state = _reviewed(screen, history, action=action, draft=SHELL_DRAFT)
                # tenant, Read, Send, chats, Continue
                terminal, handler = _run(state, ord("e"), DOWN, DOWN, SPACE, ENTER, DOWN, ENTER)
                [prepare, *_] = handler.commands
                self.assertIs(prepare.kind, ConsumerUiCommandKind.PREPARE_ACTION)
                self.assertIn(("tools", "teams-read,teams-send"), prepare.config_answers)

    def test_escape_returns_with_the_plan_untouched(self) -> None:
        for screen, history, action in ORIGINS:
            with self.subTest(screen=screen):
                state = _reviewed(screen, history, action=action, draft=SHELL_DRAFT)
                terminal, handler = _run(state, ord("e"), DOWN, DOWN, SPACE, ESCAPE, ord("d"))
                self.assertEqual(handler.commands, [])
                self.assertIn("[e] Edit values", "\n".join(terminal.frames[6]))
                self.assertNotIn("Send", "\n".join(terminal.frames[6]))


def _drawn_for(
    state: ConsumerUiState, source: CanonicalScreenSource, *keys: str
) -> ConsumerUiState:
    state, _ = reduce_consumer_ui(
        state, ConsumerUiEvent(ConsumerUiEventKind.SET_ROWS, rows=source.rows(state))
    )
    for key in keys:
        state = _press(state, key)
        state, _ = reduce_consumer_ui(
            state, ConsumerUiEvent(ConsumerUiEventKind.SET_ROWS, rows=source.rows(state))
        )
    return state


class OptionalEmptyTest(unittest.TestCase):
    def test_an_optional_empty_field_has_no_problem_and_does_not_block(self) -> None:
        for empty_means in (EMPTY_CHATS, None):
            with self.subTest(empty_means=empty_means):
                draft = _draft(
                    _field("tenant", "organizations", default="organizations"),
                    _field("chats", required=False),
                )
                self.assertIsNone(draft.problem("chats"))
                self.assertTrue(draft.ready)
                view = _view("chats", required=False, empty_means=empty_means)
                lines = render_installation_config_form(
                    (_view("tenant", default="organizations"), view), draft, ""
                )
                self.assertNotIn("Problem", "\n".join(lines))

    def test_a_required_empty_field_without_a_default_keeps_its_problem_and_blocks(self) -> None:
        draft = _draft(_field("tenant", "organizations", default="organizations"), _field("team"))
        self.assertIsNotNone(draft.problem("team"))
        self.assertFalse(draft.ready)
        lines = render_installation_config_form((_view("team"),), draft, "")
        self.assertIn("Problem: a value is needed", "\n".join(lines))

    def test_the_form_the_terminal_draws_shows_no_problem_under_the_optional_fields(self) -> None:
        state = _reviewed(ConsumerScreen.REQUIRED_INPUTS, (), draft=SHELL_DRAFT)
        terminal, _ = _run(state, ord("e"))
        self.assertNotIn("Problem", terminal.frames[0][0] + "\n".join(terminal.frames[1]))


class SetLaterInTheTuiTest(unittest.TestCase):
    """B-291 (D-550): screens 22/22a list an empty input like `inputs list` and edit it."""

    def test_the_empty_input_is_listed_marked_and_set(self) -> None:
        from aart_cli.application.credentials_and_variables import configuration_identifiers
        from aart_cli.tui_consumer import (
            configuration_review_status,
            render_artifact_user_inputs,
        )

        chats = "19:abc@thread.v2"
        with _environment(authored=AUTHORED_DEFAULTED) as env:
            with mock.patch.dict(os.environ, env.xdg, clear=False):
                _install(env)
            handler = _actions(env)
            screens = handler.source().screens
            [key] = screens.user_input_artifacts()
            files = screens.configurations_for(key)
            self.assertIn("send-chats", configuration_identifiers(files))
            self.assertIn("note", configuration_identifiers(files))

            drawn = "\n".join(
                render_artifact_user_inputs(key, files, (), "", PresentationProfile.LESS_INFO)
            )
            self.assertIn("send-chats", drawn)
            self.assertIn("(empty: no chat)", drawn)
            self.assertIn("(default)", drawn)

            prepared = handler.handle(
                ConsumerUiCommand(
                    ConsumerUiCommandKind.PREPARE_ACTION,
                    action=ConsumerActionKind.CONFIGURE,
                    focus=key,
                    config_answers=(("send-chats", chats),),
                    targets=("claude",),
                )
            )
            self.assertTrue(prepared.event.review_digest, prepared.source.screens.notice)
            assert prepared.source.screens.lifecycle is not None
            review = "\n".join(
                configuration_review_status(
                    prepared.source.screens.lifecycle,
                    "send-chats",
                    screens.held_configuration(key, "send-chats"),
                    chats,
                    PresentationProfile.LESS_INFO,
                )
            )
            self.assertIn(f"claude: (empty) → {chats}", review)

            done = handler.handle(
                ConsumerUiCommand(
                    ConsumerUiCommandKind.EXECUTE_ACTION,
                    action=ConsumerActionKind.CONFIGURE,
                    review_digest=prepared.event.review_digest,
                )
            )
            self.assertIs(done.event.kind, ConsumerUiEventKind.ACTION_RECORDED)
            held = done.source.screens.held_configuration(key, "send-chats")
            self.assertEqual(held, (("claude", chats),))


if __name__ == "__main__":
    unittest.main()
