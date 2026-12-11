"""§220: a `kind: config` input may declare `choices` and `help.empty_means`, and the CLI says
what each value is.

The reproduction is m365-mcp: a default looked like something to fill in, an empty value had no
words although the artifact gives it a meaning, and `tools` accepted two names nobody was told.
"""

from __future__ import annotations

import contextlib
import copy
import datetime
import io
import json
import os
import pathlib
import re
import shlex
import subprocess
import tempfile
import unittest
from dataclasses import replace
from unittest import mock

from aart_cli import __version__, cli
from aart_cli.application.configuration_edit import plan_configuration_edit
from aart_cli.application.consumer_ui import InstallationConfigField
from aart_cli.domain.identifiers import InputId
from aart_cli.domain.inputs import (
    ChoiceOption,
    ConfigInput,
    InputChoices,
    config_value_text,
    input_to_data,
    normalize_config_value,
    validate_config_value,
)
from aart_cli.domain.result import Err, Ok
from tests.artifact_installation_e2e_test import MANIFEST, SERVER_SOURCE
from tests.authoring_inputs_test import HOST, TOKEN, _parsed, _reason
from tests.configuration_edit_test import INPUT, _configured
from tests.configured_install_command_e2e_test import _environment

TOOLS = {
    "id": "tools",
    "kind": "config",
    "default": "teams-read",
    "inject": {"type": "environment", "variable": "TOOLS"},
    "choices": {
        "multiple": True,
        "options": [
            {"value": "teams-read", "label": "Read Teams chats"},
            {"value": "teams-send", "label": "Send to chosen Teams chats"},
        ],
    },
    "help": {"empty_means": "no tool group: the server offers no tools"},
}

CHOICES = InputChoices(
    True,
    (ChoiceOption("teams-read", "Read"), ChoiceOption("teams-send", "Send")),
)
SINGLE = InputChoices(False, CHOICES.options)


def _tools(**changes: object) -> dict[str, object]:
    document = copy.deepcopy(TOOLS)
    document.update(changes)
    return {key: value for key, value in document.items() if value is not None}


def _choices(**changes: object) -> dict[str, object]:
    return _tools(choices={**TOOLS["choices"], **changes}, default=None)


def _config(raw: dict[str, object]) -> ConfigInput:
    parsed = _parsed(inputs=[raw])
    assert isinstance(parsed, Ok), getattr(parsed, "diagnostics", ())
    item = parsed.value.inputs[0]
    assert isinstance(item, ConfigInput)
    return item


class ManifestTest(unittest.TestCase):
    def _refused(self, raw: dict[str, object], expected: str) -> None:
        parsed = _parsed(inputs=[raw])

        self.assertIsInstance(parsed, Err, raw)
        self.assertIn(expected, _reason(parsed))

    def test_choices_and_empty_means_are_declared_values(self) -> None:
        item = _config(TOOLS)

        assert item.choices is not None
        self.assertTrue(item.choices.multiple)
        self.assertEqual(item.choices.values, ("teams-read", "teams-send"))
        self.assertEqual(item.choices.options[1].label, "Send to chosen Teams chats")
        assert item.guidance is not None
        # `help` that says only what empty means is labelled by the input's own id.
        self.assertEqual(item.guidance.label, "tools")
        self.assertEqual(item.guidance.empty_means, "no tool group: the server offers no tools")
        data = input_to_data(item)
        self.assertEqual(data["choices"]["multiple"], True)
        self.assertEqual(data["guidance"]["empty_means"], item.guidance.empty_means)

    def test_a_manifest_without_the_new_fields_parses_as_before(self) -> None:
        parsed = _parsed()

        self.assertIsInstance(parsed, Ok, getattr(parsed, "diagnostics", ()))
        host = parsed.value.inputs[1]
        assert isinstance(host, ConfigInput)
        self.assertIsNone(host.choices)
        self.assertNotIn("choices", input_to_data(host))
        self.assertNotIn("empty_means", input_to_data(host)["guidance"])

    def test_choices_are_for_config_only(self) -> None:
        self._refused({**TOKEN, "choices": TOOLS["choices"]}, "choices is allowed only on")

    def test_empty_means_is_for_config_only(self) -> None:
        self._refused(
            {**TOKEN, "help": {"label": "Token", "empty_means": "none"}},
            "empty_means is allowed only on",
        )

    def test_choices_and_validation_are_two_rules(self) -> None:
        self._refused({**HOST, "choices": TOOLS["choices"]}, "validation")

    def test_each_option_rule_is_enforced(self) -> None:
        option = {"value": "a", "label": "A"}
        cases = (
            ([], "1 to 32"),
            ([{"value": f"v{index}", "label": "x"} for index in range(33)], "1 to 32"),
            ([{"value": "", "label": "A"}], "value"),
            ([{"value": "a\nb", "label": "A"}], "value"),
            ([{"value": "a,b", "label": "A"}], "comma"),
            ([option, option], "unique"),
            ([{"value": "a", "label": ""}], "label"),
            ([{"value": "a", "label": "x\ny"}], "label"),
            ([{"value": "a"}], "label"),
        )
        for options, expected in cases:
            with self.subTest(options=options):
                self._refused(_choices(options=options), expected)

    def test_multiple_is_a_required_boolean(self) -> None:
        self._refused(_choices(multiple="yes"), "multiple")
        raw = _choices()
        del raw["choices"]["multiple"]
        self._refused(raw, "multiple")

    def test_a_default_is_made_of_options(self) -> None:
        single = {**TOOLS["choices"], "multiple": False}
        cases = (
            _tools(default="teams-write"),
            _tools(default="teams-read,teams-read"),
            _tools(default="teams-read,"),
            _tools(default="teams-read,teams-send", choices=single),
        )
        for raw in cases:
            with self.subTest(default=raw["default"]):
                self._refused(raw, "default")

        self.assertEqual(
            _config(_tools(default="teams-send, teams-read")).default, "teams-read,teams-send"
        )
        self.assertEqual(
            _config(_tools(default="teams-send", choices=single)).default, "teams-send"
        )

    def test_empty_means_is_one_line_of_at_most_200_characters(self) -> None:
        self.assertEqual(
            _config(_tools(help={"empty_means": "x" * 200})).guidance.empty_means, "x" * 200
        )
        for value in ("x" * 201, "a\nb", ""):
            with self.subTest(value=value[:10]):
                self._refused(_tools(help={"empty_means": value}), "empty_means")

    def test_help_without_a_label_or_empty_means_is_still_refused(self) -> None:
        self._refused(_tools(help={"description": "x"}), "label")

    def test_an_unknown_field_says_a_newer_aart_cli_may_be_needed(self) -> None:
        self._refused(
            _tools(shiny=True),
            f"unknown field 'shiny' (it may need a newer aart-cli than {__version__})",
        )


class ValuesTest(unittest.TestCase):
    def test_a_value_outside_a_single_choice_is_refused_with_the_allowed_ones(self) -> None:
        self.assertEqual(
            validate_config_value(SINGLE, "teams-write"),
            '"teams-write" is not one of teams-read, teams-send',
        )
        self.assertIsNotNone(validate_config_value(SINGLE, "teams-read,teams-send"))
        self.assertIsNone(validate_config_value(SINGLE, "teams-send"))

    def test_a_value_outside_a_multiple_choice_names_that_value(self) -> None:
        self.assertEqual(
            validate_config_value(CHOICES, "teams-read,teams-write"),
            '"teams-write" is not one of teams-read, teams-send',
        )
        self.assertIsNotNone(validate_config_value(CHOICES, ","))
        self.assertIsNone(validate_config_value(CHOICES, "teams-send,teams-read"))

    def test_order_spaces_and_repeats_are_normalized(self) -> None:
        for typed in ("teams-send, teams-read", " teams-read,teams-send,teams-read "):
            with self.subTest(typed=typed):
                self.assertEqual(normalize_config_value(CHOICES, typed), "teams-read,teams-send")
        # What cannot be normalized stays as typed, to be refused as typed.
        self.assertEqual(normalize_config_value(CHOICES, "b,a"), "b,a")
        self.assertEqual(normalize_config_value(None, "b, a"), "b, a")

    def test_the_form_refuses_an_outside_value_the_same_way(self) -> None:
        field = InstallationConfigField("tools", "teams-write", CHOICES)

        self.assertEqual(field.problem, '"teams-write" is not one of teams-read, teams-send')

    def test_an_edit_refuses_an_outside_value_and_names_the_input(self) -> None:
        receipt, files = _configured(("claude",))

        refused = plan_configuration_edit(
            receipt,
            input_id=INPUT,
            harnesses=("claude",),
            value="teams-write",
            current_files=files,
            validation=CHOICES,
        )

        self.assertIsInstance(refused, Err)
        self.assertIn(
            'github-org: "teams-write" is not one of teams-read, teams-send',
            refused.diagnostics[0].message,
        )

    def test_each_value_says_what_it_is(self) -> None:
        cases = (
            (("organizations", "organizations", None), "organizations (default)"),
            (
                ("contoso.com", "organizations", None),
                "contoso.com (changed, default: organizations)",
            ),
            ((None, None, "no chat"), "(empty: no chat)"),
            ((None, None, None), None),
            (("x", None, "no chat"), "x"),
            (("AART_NOT_SET", "organizations", None), "AART_NOT_SET"),
        )
        for given, expected in cases:
            with self.subTest(given=given):
                self.assertEqual(config_value_text(*given), expected)


def _setting(identifier: str, variable: str, **fields: object) -> dict[str, object]:
    return {
        "id": identifier,
        "kind": "config",
        "inject": {"type": "environment", "variable": variable},
        **fields,
    }


_M365 = {
    **MANIFEST,
    "inputs": [
        _setting("tenant", "TENANT", default="organizations"),
        _setting("client-id", "CLIENT_ID", default="abc"),
        TOOLS,
        _setting("send-chats", "SEND_CHATS", required=False, help={"empty_means": "no chat"}),
        _setting("note", "NOTE", required=False),
    ],
}

AUTHORED_M365 = (
    ("github/aart-cli.json", json.dumps(_M365)),
    ("github/server.py", SERVER_SOURCE),
    ("github/requirements.txt", "# no third-party packages\n"),
)

NAME = "company/mcp/github"
INSTALL = ("consume", "install", NAME, "--profile", "claude")


def _answer(text: str) -> tuple[str, str]:
    return ("--input", f"{NAME}:{text}")


def _by_input(items: list[dict]) -> dict[str, dict]:
    return {item["input"]: item for item in items}


def _inputs(env, *argv: str, as_json: bool = True) -> tuple[int, str]:
    out = io.StringIO()
    with (
        mock.patch.dict(os.environ, env.xdg, clear=False),
        mock.patch("os.getcwd", return_value=str(env.project)),
        mock.patch("aart_cli.commands.marketplace._credential_providers", lambda: ()),
        contextlib.redirect_stdout(out),
    ):
        code = cli.main(
            [
                "consume",
                "inputs",
                *argv,
                "--project",
                str(env.project),
                *(("--json",) if as_json else ()),
            ]
        )
    return code, out.getvalue()


def _config_file(env) -> str:
    path = env.project / ".claude/aart-cli/mcp/company/github/config/claude.conf"
    return path.read_text(encoding="utf-8")


class InstallReviewTest(unittest.TestCase):
    def test_review_and_result_say_what_each_value_is(self) -> None:
        with _environment(authored=AUTHORED_M365) as env:
            answered = _answer("tenant=contoso.com")

            code, text = env.run_text(*INSTALL, *answered)
            self.assertEqual(code, 0, text)
            expected = (
                f"{NAME}: client-id = abc (default)",
                f"{NAME}: tenant = contoso.com (changed, default: organizations)",
                f"{NAME}: tools = teams-read (default)",
                f"{NAME}: send-chats = (empty: no chat)",
            )
            for line in expected:
                self.assertIn(line, text)
            self.assertNotIn("note =", text)

            code, payload = env.run(*INSTALL, *answered)
            self.assertEqual(code, 0, payload)
            values = _by_input(payload["review"]["configuration"])
            self.assertEqual(
                values["tenant"],
                {
                    "artifact": NAME,
                    "input": "tenant",
                    "value": "contoso.com",
                    "default": "organizations",
                    "is_default": False,
                },
            )
            self.assertTrue(values["client-id"]["is_default"])
            self.assertEqual(
                values["send-chats"],
                {
                    "artifact": NAME,
                    "input": "send-chats",
                    "value": None,
                    "default": None,
                    "is_default": False,
                    "empty_means": "no chat",
                },
            )
            listed = {item["id"]: item for item in payload["review"]["inputs"]}
            self.assertTrue(listed["client-id"]["is_default"])
            self.assertFalse(listed["tenant"]["is_default"])
            self.assertEqual(listed["send-chats"]["empty_means"], "no chat")
            self.assertNotIn("empty_means", listed["tenant"])

            code, done = env.run(*INSTALL, *answered, "--yes")
            self.assertEqual(code, 0, done)
            self.assertEqual(_by_input(done["configuration"]), values)

    def test_the_result_text_says_it_too(self) -> None:
        with _environment(authored=AUTHORED_M365) as env:
            code, text = env.run_text(*INSTALL, "--yes")

            self.assertEqual(code, 0, text)
            self.assertIn(f"{NAME}: tenant = organizations (default)", text)
            self.assertIn(f"{NAME}: send-chats = (empty: no chat)", text)

    def test_an_answer_is_normalized(self) -> None:
        with _environment(authored=AUTHORED_M365) as env:
            code, payload = env.run(*INSTALL, *_answer("tools=teams-send, teams-read"), "--yes")

            self.assertEqual(code, 0, payload)
            self.assertIn("tools=teams-read,teams-send\n", _config_file(env))

    def test_an_outside_answer_is_refused_with_the_allowed_list(self) -> None:
        with _environment(authored=AUTHORED_M365) as env:
            code, payload = env.run(*INSTALL, *_answer("tools=teams-write"), "--yes")

            self.assertNotEqual(code, 0, payload)
            self.assertIn(
                'tools: "teams-write" is not one of teams-read, teams-send',
                payload["diagnostics"][0]["message"],
            )
            self.assertEqual(list(env.project.iterdir()), [])


class InputsCommandTest(unittest.TestCase):
    def test_list_says_what_each_value_is(self) -> None:
        with _environment(authored=AUTHORED_M365) as env:
            code, payload = env.run(*INSTALL, *_answer("tenant=contoso.com"), "--yes")
            self.assertEqual(code, 0, payload)

            code, text = _inputs(env, "list", as_json=False)
            self.assertEqual(code, 0, text)
            self.assertIn("client-id = abc (default)\n", text)
            self.assertIn("tenant = contoso.com (changed, default: organizations)\n", text)
            self.assertIn("tools = teams-read (default)\n", text)
            self.assertIn("send-chats = (empty: no chat)\n", text)
            # Every declared input is listed, one with nothing to say about it too.
            self.assertIn("note = (empty)\n", text)

            code, out = _inputs(env, "list")
            [installation] = json.loads(out)["installations"]
            values = _by_input(installation["configuration"])
            self.assertEqual(values["tenant"]["default"], "organizations")
            self.assertFalse(values["tenant"]["is_default"])
            self.assertTrue(values["client-id"]["is_default"])
            self.assertIsNone(values["send-chats"]["value"])
            self.assertEqual(values["send-chats"]["empty_means"], "no chat")
            # B-291 (D-550): an input holding nothing can be set, so a command is offered.
            self.assertIn("send-chats=VALUE", values["send-chats"]["command"])
            self.assertNotIn("empty_means", values["tenant"])

    def test_set_refuses_an_outside_value_and_normalizes_a_valid_one(self) -> None:
        with _environment(authored=AUTHORED_M365) as env:
            code, payload = env.run(*INSTALL, "--yes")
            self.assertEqual(code, 0, payload)
            before = _config_file(env)

            code, out = _inputs(env, "set", NAME, "tools=teams-write", "--yes")
            self.assertNotEqual(code, 0, out)
            self.assertIn(
                'tools: "teams-write" is not one of teams-read, teams-send',
                " ".join(json.loads(out)["diagnostics"][0]["remediation"]),
            )
            self.assertEqual(_config_file(env), before)

            code, out = _inputs(env, "set", NAME, "tools=teams-send, teams-read", "--yes")
            self.assertEqual(code, 0, out)
            self.assertEqual(json.loads(out)["to"], "teams-read,teams-send")
            self.assertIn("tools=teams-read,teams-send\n", _config_file(env))


CHATS = "19:abc@thread.v2"


def _root(env):
    return env.project / ".claude/aart-cli/mcp/company/github"


def _launcher(env) -> str:
    return (_root(env) / "launch.sh").read_text(encoding="utf-8")


def _launched(env, workdir: str, arguments: tuple[str, ...] = ("claude",)) -> dict[str, str]:
    """Run the installed launcher with an interpreter that prints the server's environment."""

    root = pathlib.Path(workdir)
    probe = root / "probe.sh"
    probe.write_text(
        "#!/bin/sh\nfor name in SEND_CHATS NOTE TOOLS TENANT; do\n"
        '  eval "if [ \\"\\${$name+set}\\" ]; then printf \'%s=%s\\\\n\' $name \\"\\$$name\\"; fi"\n'
        "done\n",
        encoding="utf-8",
    )
    probe.chmod(0o700)
    text = re.sub(
        r"^AART_CLI_INTERPRETER=.*$", f"AART_CLI_INTERPRETER={probe}", _launcher(env), flags=re.M
    )
    script = root / "launch.sh"
    script.write_text(text, encoding="utf-8")
    ran = subprocess.run(
        ["/bin/sh", str(script), *arguments],
        capture_output=True,
        text=True,
        check=True,
        env={"PATH": "/usr/bin:/bin"},
    )
    return dict(line.split("=", 1) for line in ran.stdout.splitlines())


class EditPlanTest(unittest.TestCase):
    def test_an_option_input_absent_from_the_file_is_normalized_and_checked(self) -> None:
        receipt_value, contents = _configured(("claude",))

        planned = plan_configuration_edit(
            receipt_value,
            input_id=InputId("mode"),
            harnesses=("claude",),
            value="teams-send, teams-read",
            current_files=contents,
            validation=CHOICES,
        )
        self.assertIsInstance(planned, Ok, getattr(planned, "diagnostics", ()))
        assert isinstance(planned, Ok)
        self.assertIn(b"mode=teams-read,teams-send\n", planned.value.files[0].content)

        refused = plan_configuration_edit(
            receipt_value,
            input_id=InputId("mode"),
            harnesses=("claude",),
            value="teams-write",
            current_files=contents,
            validation=CHOICES,
        )
        self.assertIsInstance(refused, Err)

    def test_clearing_needs_an_optional_input(self) -> None:
        receipt_value, contents = _configured(("claude",))
        for required, expected in ((False, Ok), (True, Err)):
            with self.subTest(required=required):
                planned = plan_configuration_edit(
                    receipt_value,
                    input_id=INPUT,
                    harnesses=("claude",),
                    value="",
                    current_files=contents,
                    required=required,
                )
                self.assertIsInstance(planned, expected)
                if required is False:
                    assert isinstance(planned, Ok)
                    self.assertNotIn(b"github-org=", planned.value.files[0].content)


class SetLaterTest(unittest.TestCase):
    """B-291 (D-550): an input left empty at install can be set afterwards."""

    def test_an_empty_input_is_set_exported_and_reviewed_as_empty_to_value(self) -> None:
        with _environment(authored=AUTHORED_M365) as env, tempfile.TemporaryDirectory() as work:
            code, payload = env.run(*INSTALL, "--yes")
            self.assertEqual(code, 0, payload)
            self.assertNotIn("SEND_CHATS", _launched(env, work))

            code, out = _inputs(env, "set", NAME, f"send-chats={CHATS}")
            self.assertEqual(code, 0, out)
            self.assertIsNone(json.loads(out)["from"])
            code, text = _inputs(env, "set", NAME, f"send-chats={CHATS}", as_json=False)
            self.assertIn("from: (empty)", text)
            self.assertIn(f"to:   {CHATS}", text)

            code, out = _inputs(env, "set", NAME, f"send-chats={CHATS}", "--yes")
            self.assertEqual(code, 0, out)

            self.assertIn(f"send-chats={CHATS}\n", _config_file(env))
            self.assertIn("AART_CLI_CONFIG_SEND_CHATS", _launcher(env))
            self.assertEqual(_launched(env, work)["SEND_CHATS"], CHATS)
            # The receipt knows the file: a second edit is not drift.
            code, out = _inputs(env, "set", NAME, "tools=teams-send", "--yes")
            self.assertEqual(code, 0, out)

    def test_the_launcher_exports_every_declared_input_and_leaves_an_empty_one_unset(self) -> None:
        with _environment(authored=AUTHORED_M365) as env, tempfile.TemporaryDirectory() as work:
            code, payload = env.run(*INSTALL, "--yes")
            self.assertEqual(code, 0, payload)

            launcher = _launcher(env)
            for variable in ("SEND_CHATS", "NOTE"):
                self.assertIn(f"AART_CLI_CONFIG_{variable}", launcher)
            exported = _launched(env, work)
            self.assertNotIn("SEND_CHATS", exported)
            self.assertNotIn("NOTE", exported)
            self.assertEqual(exported["TENANT"], "organizations")

    def test_an_option_value_set_later_is_validated_and_normalized(self) -> None:
        with _environment(authored=AUTHORED_M365) as env:
            code, payload = env.run(*INSTALL, "--yes")
            self.assertEqual(code, 0, payload)
            code, out = _inputs(env, "set", NAME, "tools=teams-write", "--yes")
            self.assertNotEqual(code, 0, out)
            self.assertIn("is not one of teams-read, teams-send", out)

    def test_clearing_an_optional_value_works_and_a_required_one_is_refused(self) -> None:
        with _environment(authored=AUTHORED_M365) as env, tempfile.TemporaryDirectory() as work:
            code, payload = env.run(*INSTALL, *_answer(f"send-chats={CHATS}"), "--yes")
            self.assertEqual(code, 0, payload)
            self.assertEqual(_launched(env, work)["SEND_CHATS"], CHATS)

            code, out = _inputs(env, "set", NAME, "send-chats=", "--yes")
            self.assertEqual(code, 0, out)
            self.assertNotIn("send-chats=", _config_file(env))
            self.assertNotIn("SEND_CHATS", _launched(env, work))
            self.assertEqual(json.loads(out)["to"], "")

            before = _config_file(env)
            code, out = _inputs(env, "set", NAME, "client-id=", "--yes")
            self.assertNotEqual(code, 0, out)
            self.assertEqual(_config_file(env), before)

    def test_an_installation_whose_launcher_predates_the_fix_gets_it_in_the_reviewed_edit(
        self,
    ) -> None:
        from aart_cli.application import artifact_installation

        real = artifact_installation.generate_launcher

        def as_before(environment, contract, bound, **kwargs):
            kwargs.pop("declared", None)
            return real(environment, contract, bound, **kwargs)

        with _environment(authored=AUTHORED_M365) as env, tempfile.TemporaryDirectory() as work:
            with mock.patch.object(artifact_installation, "generate_launcher", as_before):
                code, payload = env.run(*INSTALL, "--yes")
            self.assertEqual(code, 0, payload)
            self.assertNotIn("SEND_CHATS", _launcher(env))

            code, out = _inputs(env, "set", NAME, f"send-chats={CHATS}")
            self.assertEqual(code, 0, out)
            review = json.loads(out)
            self.assertTrue(review["launcher_rewritten"], review)
            code, out = _inputs(env, "set", NAME, f"send-chats={CHATS}", "--yes")
            self.assertEqual(code, 0, out)

            self.assertEqual(_launched(env, work)["SEND_CHATS"], CHATS)
            code, out = _inputs(env, "set", NAME, "tools=teams-send", "--yes")
            self.assertEqual(code, 0, out)


#: Only optional inputs: an installation of it on 0.34 stored nothing, so it wrote no file.
_OPTIONAL = {
    **MANIFEST,
    "inputs": [
        _setting("tenant", "TENANT", required=False, default="organizations"),
        _setting("send-chats", "SEND_CHATS", required=False, help={"empty_means": "no chat"}),
        _setting("note", "NOTE", required=False),
    ],
}

#: As m365-mcp: an `account` makes the launcher forwarding (§219), so 0.34 named the harness.
_ACCOUNT = {
    "summary": "Signs in to the server's service",
    "commands": {"status": ["status"], "login": ["login"], "logout": ["logout"]},
}
AUTHORED_OPTIONAL = (
    ("github/aart-cli.json", json.dumps({**_OPTIONAL, "account": _ACCOUNT})),
    *AUTHORED_M365[1:],
)
#: The same without an account: 0.34 gave neither the launcher nor the registration a harness.
AUTHORED_OPTIONAL_PLAIN = (("github/aart-cli.json", json.dumps(_OPTIONAL)), *AUTHORED_M365[1:])


def _as_034(env, *scope: str, forwards: bool = True) -> None:
    """Install, then leave the installation as 0.34 left one with nothing stored (B-298).

    No configuration file, none recorded, and the launcher reads no input. The registration names
    the harness when the artifact forwards arguments, and nothing otherwise.
    """

    from aart_cli.application import artifact_installation

    real = artifact_installation.generate_launcher

    def without_declared(environment, contract, bound, **kwargs):
        kwargs.pop("declared", None)
        return real(environment, contract, bound, **kwargs)

    with mock.patch.object(artifact_installation, "generate_launcher", without_declared):
        code, payload = env.run(*INSTALL, *scope, "--yes")
    assert code == 0, payload
    base = env.home if scope else env.project
    (base / ".claude/aart-cli/mcp/company/github/config/claude.conf").unlink()
    [receipt] = (env.home / ".aart-cli/state/installations").glob("*.json")
    document = json.loads(receipt.read_text(encoding="utf-8"))
    document["receipt"]["configuration_files"] = []
    [registration] = document["receipt"]["registrations"]
    if not forwards:
        registration["arguments"] = []
        settings = base / registration["settings_file"]
        entries = json.loads(settings.read_text(encoding="utf-8"))
        del entries["mcpServers"][registration["server"]]["args"]
        settings.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    receipt.write_text(
        json.dumps(document, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8"
    )


def _registered_arguments(env) -> list[str]:
    settings = json.loads((env.project / ".mcp.json").read_text(encoding="utf-8"))
    [entry] = settings["mcpServers"].values()
    return entry.get("args", [])


def _run_command(env, command: str) -> None:
    words = shlex.split(command)
    assert words[0] == "aart-cli", command
    code, payload = env.run(*words[1:])
    assert code == 0, (command, payload)


def _started_as_registered(env, workdir: str) -> dict[str, str]:
    """Start the server's launcher with the arguments the harness entry gives it."""

    return _launched(env, workdir, arguments=tuple(_registered_arguments(env)))


class NoConfigurationFileTest(unittest.TestCase):
    """B-298 (D-552): say that there is no configuration file, and what to run."""

    def test_set_says_why_and_its_command_makes_set_work(self) -> None:
        with _environment(authored=AUTHORED_OPTIONAL) as env, tempfile.TemporaryDirectory() as work:
            _as_034(env)
            self.assertEqual(_registered_arguments(env), ["claude"])
            words = ("set", NAME, f"send-chats={CHATS}")

            code, out = _inputs(env, *words, "--yes")

            self.assertNotEqual(code, 0, out)
            [diagnostic] = json.loads(out)["diagnostics"]
            self.assertEqual(
                diagnostic["message"],
                "company/mcp/github@1.5.0 · claude · project project was installed without a "
                "configuration file (by aart-cli 0.34 or older, with every value left empty), "
                "so `send-chats` cannot be set in place",
            )
            explanation, install = diagnostic["remediation"]
            self.assertIn("install it again over itself", explanation)
            self.assertNotIn("uninstall", out)
            self.assertNotIn("does not start", out)
            self.assertTrue(install.startswith("aart-cli consume install "), install)
            code, text = _inputs(env, *words, as_json=False)
            self.assertIn(f"  {install}\n", text)

            _run_command(env, install)
            code, out = _inputs(env, *words, "--yes")
            self.assertEqual(code, 0, out)
            self.assertEqual(_started_as_registered(env, work)["SEND_CHATS"], CHATS)

    def test_an_install_over_gives_a_registration_without_a_harness_one(self) -> None:
        """B-299: the new launcher requires the harness, so the entry must name it."""

        with (
            _environment(authored=AUTHORED_OPTIONAL_PLAIN) as env,
            tempfile.TemporaryDirectory() as work,
        ):
            _as_034(env, forwards=False)
            self.assertEqual(_registered_arguments(env), [])
            words = ("set", NAME, f"send-chats={CHATS}")
            code, out = _inputs(env, *words, "--yes")
            install = json.loads(out)["diagnostics"][0]["remediation"][-1]

            _run_command(env, install)

            self.assertEqual(_registered_arguments(env), ["claude"])
            code, out = _inputs(env, *words, "--yes")
            self.assertEqual(code, 0, out)
            self.assertEqual(_started_as_registered(env, work)["SEND_CHATS"], CHATS)

    def test_an_update_gives_a_registration_without_a_harness_one(self) -> None:
        for authored, forwards in ((AUTHORED_OPTIONAL, True), (AUTHORED_OPTIONAL_PLAIN, False)):
            with (
                self.subTest(forwards=forwards),
                _environment(authored=authored) as env,
                tempfile.TemporaryDirectory() as work,
            ):
                _as_034(env, forwards=forwards)

                code, payload = env.run("consume", "update", NAME, "--profile", "claude", "--yes")

                self.assertEqual(code, 0, payload)
                self.assertEqual(_registered_arguments(env), ["claude"])
                code, out = _inputs(env, "set", NAME, f"send-chats={CHATS}", "--yes")
                self.assertEqual(code, 0, out)
                self.assertEqual(_started_as_registered(env, work)["SEND_CHATS"], CHATS)

    def test_a_user_installation_gets_a_command_for_the_user_scope(self) -> None:
        with _environment(authored=AUTHORED_OPTIONAL) as env:
            _as_034(env, "--scope", "user")

            code, out = _inputs(env, "set", NAME, f"send-chats={CHATS}")

            _, install = json.loads(out)["diagnostics"][0]["remediation"]
            self.assertIn("--scope user", install)
            self.assertNotIn("--project", install)
            _run_command(env, install)
            code, out = _inputs(env, "set", NAME, f"send-chats={CHATS}", "--yes")
            self.assertEqual(code, 0, out)

    def test_an_undeclared_input_is_refused_as_before(self) -> None:
        with _environment(authored=AUTHORED_OPTIONAL) as env:
            _as_034(env)

            code, out = _inputs(env, "set", NAME, "colour=blue")

            self.assertNotEqual(code, 0, out)
            self.assertIn("has no configuration input colour", out)

    def test_list_shows_the_declared_inputs_and_the_way_out(self) -> None:
        with _environment(authored=AUTHORED_OPTIONAL) as env:
            _as_034(env)

            code, text = _inputs(env, "list", as_json=False)

            self.assertEqual(code, 0, text)
            self.assertIn("  tenant = organizations (default)\n", text)
            self.assertIn("  send-chats = (empty: no chat)\n", text)
            self.assertIn("  note = (empty)\n", text)
            self.assertNotIn("set it:", text)
            self.assertNotIn("uninstall", text)
            [line] = [item for item in text.splitlines() if "cannot be set in place" in item]
            install = line.partition(": run ")[2]
            self.assertTrue(install.startswith("aart-cli consume install "), line)

            code, out = _inputs(env, "list")
            [installation] = json.loads(out)["installations"]
            self.assertEqual(installation["reinstall"], install)
            values = _by_input(installation["configuration"])
            self.assertEqual(values["tenant"]["value"], "organizations")
            self.assertTrue(values["tenant"]["is_default"])
            self.assertEqual(values["send-chats"]["empty_means"], "no chat")
            self.assertIsNone(values["send-chats"]["command"])
            self.assertIsNone(values["send-chats"]["path"])


class RegistrationArgumentsHealTest(unittest.TestCase):
    """B-299: releases compared only the command, so a first config input left the entry as is."""

    def test_an_update_that_adds_the_first_config_input_names_the_harness(self) -> None:
        without = {**MANIFEST, "inputs": []}
        authored = (("github/aart-cli.json", json.dumps(without)), *AUTHORED_M365[1:])
        newer = {
            **MANIFEST,
            "artifact": {**MANIFEST["artifact"], "x-fixture-version": "1.6.0"},
            "inputs": [_setting("tenant", "TENANT", default="organizations")],
        }
        with _environment(authored=authored) as env, tempfile.TemporaryDirectory() as work:
            code, payload = env.run(*INSTALL, "--yes")
            self.assertEqual(code, 0, payload)
            self.assertEqual(_registered_arguments(env), [])
            env.publish((("github/aart-cli.json", json.dumps(newer)), *AUTHORED_M365[1:]))

            code, payload = env.run("consume", "update", NAME, "--profile", "claude", "--yes")

            self.assertEqual(code, 0, payload)
            self.assertEqual(_registered_arguments(env), ["claude"])
            self.assertEqual(_started_as_registered(env, work)["TENANT"], "organizations")


class ReinstallRuleTest(unittest.TestCase):
    """B-298: the pure rules behind what an installation without a file is told."""

    KEY = "c/mcp/m@1.0.1#opencode+work#project#/p/my project"

    def test_the_command_names_exactly_that_installation(self) -> None:
        from aart_cli.application.credentials_and_variables import reinstall_command

        flags = "c/mcp/m --profile opencode --scope project --project '/p/my project' --yes"
        self.assertEqual(reinstall_command(self.KEY), f"aart-cli consume install {flags}")

    def test_declared_inputs_without_a_file_hold_nothing(self) -> None:
        from aart_cli.application.credentials_and_variables import installation_inputs

        inputs = installation_inputs(self.KEY, (), (), declared=("note", "chats"))

        self.assertTrue(inputs.unfiled)
        self.assertEqual(
            [(item.input, item.value, item.state) for item in inputs.configuration],
            [("chats", None, "no-file"), ("note", None, "no-file")],
        )
        self.assertFalse(installation_inputs(self.KEY, (), ()).unfiled)


class RootRuleTest(unittest.TestCase):
    """D-551: the pure rule that an installation is in the view over some roots."""

    A = "c/mcp/m@1#opencode#project#/p/a"
    B = "c/mcp/m@1#opencode#project#/p/b"
    U = "c/mcp/m@1#opencode#user#/home"

    def test_roots_keep_this_project_and_the_user_ones(self) -> None:
        from aart_cli.application.credentials_and_variables import (
            InstallationSelector,
            in_this_environment,
            select_installations,
        )

        roots = (("project", "/p/a"), ("user", "/home"))
        keys = (self.A, self.B, self.U, "c/mcp/m@1")
        selected = select_installations(keys, InstallationSelector("c/mcp/m", roots=roots))
        self.assertEqual(selected, (self.A, self.U))
        only_user = InstallationSelector("", scope="user", roots=roots)
        self.assertEqual(select_installations(keys, only_user), (self.U,))
        self.assertEqual(select_installations(keys, InstallationSelector("")), keys)
        self.assertEqual([k for k in keys if in_this_environment(k, "/p/a")], [self.A, self.U])
        self.assertEqual([k for k in keys if in_this_environment(k, "")], list(keys))

    def test_the_edge_decides_which_spellings_are_one_directory(self) -> None:
        from aart_cli.application.credentials_and_variables import (
            InstallationSelector,
            select_installations,
        )

        selector = InstallationSelector("", roots=(("project", "/link/a"),))
        self.assertEqual(select_installations((self.A,), selector), ())
        same = select_installations((self.A,), selector, lambda r: r.replace("/link", "/p"))
        self.assertEqual(same, (self.A,))

    def test_this_environment_keeps_what_names_no_owner_and_follows_the_edge_spelling(self) -> None:
        from aart_cli.application.credentials_and_variables import (
            in_this_environment,
            listed_in_environment,
        )

        # An ownerless record cannot be placed elsewhere, so the view lists it (§210).
        self.assertTrue(listed_in_environment("c/mcp/m@1", "/p/a"))
        self.assertFalse(listed_in_environment("c/mcp/m@1#opencode#project#/p/b", "/p/a"))
        # 22/22a: a symlinked spelling of the project root is the same project (D-544).
        key = "c/mcp/m@1#opencode#project#/var/p/a"

        def resolve(root: str) -> str:
            return root.removeprefix("/private")

        self.assertFalse(in_this_environment(key, "/private/var/p/a"))
        self.assertTrue(in_this_environment(key, "/private/var/p/a", resolve))
        self.assertFalse(in_this_environment(key, "/private/var/p/b", resolve))


def _cli(env, cwd, *argv: str, project: bool = False) -> tuple[int, str]:
    """Run the command as typed from `cwd`, with `--project` only where the test says so."""

    out = io.StringIO()
    with (
        mock.patch.dict(os.environ, env.xdg, clear=False),
        mock.patch("os.getcwd", return_value=str(cwd)),
        mock.patch("aart_cli.commands.marketplace._credential_providers", lambda: ()),
        contextlib.redirect_stdout(out),
    ):
        code = cli.main([*argv, *(("--project", str(cwd)) if project else ())])
    return code, out.getvalue()


def _file(root: pathlib.Path) -> str:
    path = root / ".claude/aart-cli/mcp/company/github/config/claude.conf"
    return path.read_text(encoding="utf-8")


class ProjectSelectionTest(unittest.TestCase):
    """D-551: `inputs` names an installation by its root as well."""

    def _two_projects(self, env) -> pathlib.Path:
        other = env.root / "other"
        other.mkdir()
        for project in (env.project, other):
            code, out = _cli(env, project, *INSTALL, "--yes", "--json", project=True)
            self.assertEqual(code, 0, out)
        return other

    def test_set_changes_only_the_named_project_or_the_current_directory(self) -> None:
        with _environment(authored=AUTHORED_M365) as env:
            other = self._two_projects(env)
            words = ("consume", "inputs", "set", NAME, f"send-chats={CHATS}", "--yes", "--json")
            before = _file(other)

            code, out = _cli(env, other, *words, "--project", str(env.project))
            self.assertEqual(code, 0, out)
            self.assertIn(f"send-chats={CHATS}\n", _file(env.project))
            self.assertEqual(_file(other), before)

            code, out = _cli(env, other, *words)
            self.assertEqual(code, 0, out)
            self.assertIn(f"send-chats={CHATS}\n", _file(other))

    def test_list_shows_this_project_and_the_user_ones_not_another_project(self) -> None:
        with _environment(authored=AUTHORED_M365) as env:
            other = self._two_projects(env)
            code, out = _cli(env, env.project, *INSTALL, "--scope", "user", "--yes", "--json")
            self.assertEqual(code, 0, out)

            code, out = _cli(env, env.project, "consume", "inputs", "list", "--json")
            self.assertEqual(code, 0, out)
            shown = {(item["scope"], item["root"]) for item in json.loads(out)["installations"]}
            self.assertEqual(shown, {("project", str(env.project)), ("user", str(env.home))})

            code, out = _cli(
                env, other, "consume", "inputs", "list", "--scope", "project", "--json"
            )
            [only] = json.loads(out)["installations"]
            self.assertEqual(only["root"], str(other))

    def test_the_credentials_screens_list_only_this_project_and_the_user_ones(self) -> None:
        from aart_cli.tui import _canonical_consumer_actions

        with _environment(authored=AUTHORED_M365) as env:
            other = self._two_projects(env)
            code, out = _cli(env, env.project, *INSTALL, "--scope", "user", "--yes", "--json")
            self.assertEqual(code, 0, out)
            with mock.patch.dict(os.environ, env.xdg, clear=False):
                composed = _canonical_consumer_actions(
                    project=str(env.project),
                    user_home=str(env.home),
                    today=datetime.date(2026, 12, 11),
                    credential_providers=(),
                    credential_entry=(),
                )
            screens = composed.value.source().screens
            roots = {key.split("#")[-1] for key in screens.user_input_artifacts()}
            self.assertEqual(roots, {str(env.project), str(env.home)})
            self.assertNotIn(str(other), roots)

    def test_the_composed_screens_take_a_symlinked_spelling_as_the_same_project(self) -> None:
        from aart_cli.tui import _canonical_consumer_actions

        with _environment(authored=AUTHORED_M365) as env:
            self._two_projects(env)
            link = env.root / "link"
            link.symlink_to(env.project)
            with mock.patch.dict(os.environ, env.xdg, clear=False):
                composed = _canonical_consumer_actions(
                    project=str(env.project),
                    user_home=str(env.home),
                    today=datetime.date(2026, 12, 11),
                    credential_providers=(),
                    credential_entry=(),
                )
            # The edge hands the screens the resolver, so the other spelling lists the same rows.
            screens = replace(composed.value.source().screens, project_root=str(link))
            roots = {key.split("#")[-1] for key in screens.user_input_artifacts()}
            self.assertEqual(roots, {str(env.project)})

    def test_a_symlinked_spelling_selects_the_same_project(self) -> None:
        with _environment(authored=AUTHORED_M365) as env:
            other = self._two_projects(env)
            link = env.root / "link"
            link.symlink_to(env.project)
            words = ("consume", "inputs", "set", NAME, f"send-chats={CHATS}", "--yes", "--json")
            before = _file(other)
            code, out = _cli(env, other, *words, "--project", str(link))
            self.assertEqual(code, 0, out)
            self.assertIn(f"send-chats={CHATS}\n", _file(env.project))
            self.assertEqual(_file(other), before)

    def test_project_and_user_both_refuse_and_each_line_picks_one(self) -> None:
        with _environment(authored=AUTHORED_M365) as env:
            code, out = _cli(env, env.project, *INSTALL, "--yes", "--json", project=True)
            self.assertEqual(code, 0, out)
            code, out = _cli(env, env.project, *INSTALL, "--scope", "user", "--yes", "--json")
            self.assertEqual(code, 0, out)
            words = ("consume", "inputs", "set", NAME, f"send-chats={CHATS}", "--yes", "--json")

            code, out = _cli(env, env.project, *words)
            self.assertNotEqual(code, 0, out)
            lines = json.loads(out)["diagnostics"][0]["remediation"]
            self.assertEqual(len(lines), 2, lines)
            for line in lines:
                flags = shlex.split(line.partition(": ")[2])
                code, out = _cli(env, env.project, *words, *flags)
                self.assertEqual(code, 0, (line, out))
            self.assertIn(f"send-chats={CHATS}\n", _file(env.home))
            self.assertIn(f"send-chats={CHATS}\n", _file(env.project))


if __name__ == "__main__":
    unittest.main()
