"""D-562: Settings and AART CLI Update say whether aart-cli updates itself, and `upgrade --auto-update` sets it."""

from __future__ import annotations

import contextlib
import dataclasses
import io
import os
import unittest
from unittest import mock

from aart_cli import cli
from aart_cli.application.aart_cli_update import AUTO_UPDATE_NAME, Installer, RunningAartCli
from aart_cli.application.consumer_ui import ConsumerUiState
from aart_cli.application.consumer_views import (
    AUTO_UPDATE_ROW,
    SETTING_ROWS,
    ConsumerScreen,
    ConsumerSession,
    ConsumerSettings,
    project_activity,
    project_dashboard,
    setting_purpose,
)
from aart_cli.io import aart_cli_pins
from aart_cli.io.consumer_settings import read_consumer_settings
from aart_cli.protocol.semver import parse_semver
from aart_cli.tui_consumer import (
    CanonicalScreenSource,
    ConsumerScreens,
    _reload,
    frame,
    render_settings,
)
from tests.aart_cli_pins_e2e_test import NEXUS, _effective, _publish
from tests.configured_install_command_e2e_test import _environment
from tests.consumer_shell_test import TODAY


def _drawn(lines: tuple[str, ...]) -> str:
    source = CanonicalScreenSource(
        ConsumerScreens(
            project_dashboard((), registry_count=1),
            (),
            project_activity((), today=TODAY),
            aart_cli_auto_update=lines,
        )
    )
    state = dataclasses.replace(
        ConsumerUiState(ConsumerSession(ConsumerScreen.AART_CLI_UPDATE)),
        viewport_columns=140,
        viewport_rows=50,
        workspace="/work/shop",
    )
    return "\n".join(frame(source, _reload(source, state, entering=True)))


class SettingTest(unittest.TestCase):
    def test_the_row_toggles_alone_is_drawn_and_explains_itself(self) -> None:
        self.assertIn(AUTO_UPDATE_ROW, SETTING_ROWS)
        off = ConsumerSettings().toggled(AUTO_UPDATE_ROW)
        self.assertFalse(off.auto_update_aart_cli)
        self.assertIn(
            "Update aart-cli automatically: on", "\n".join(render_settings(ConsumerSettings()))
        )
        self.assertIn("Update aart-cli automatically: off", "\n".join(render_settings(off)))
        self.assertIn("AART_CLI_NO_AUTO_UPDATE", setting_purpose(AUTO_UPDATE_ROW) or "")


class ScreenTest(unittest.TestCase):
    def test_screen_30_says_whether_who_and_the_last_result_even_with_nothing_newer(self) -> None:
        drawn = _drawn(("Automatic updating is off: CI is set.", "Last result: none yet."))

        self.assertIn("automatic updating is off: ci is set.", drawn.lower())
        self.assertIn("last result: none yet.", drawn.lower())

    def test_the_status_is_read_from_the_registry_the_setting_and_the_environment(self) -> None:
        with _environment() as env:
            source = (
                f"{AUTO_UPDATE_NAME}=1\nAART_CLI_PIP_INDEX_URL={NEXUS}\n"
                "AART_CLI_PACKAGE=aart-cli=={version}\n"
            )
            _publish(env, {".aart-cli-version": b"0.37.0\n", ".aart-cli-source": source.encode()})
            parsed = parse_semver("0.36.0")
            running = RunningAartCli(parsed.value, "/usr/bin/python3", Installer.PIP)  # type: ignore[union-attr]

            on = aart_cli_pins.read_auto_update_status(
                _effective(env), data_root=env.paths.data_root, running=running, env={}
            )
            off = aart_cli_pins.read_auto_update_status(
                _effective(env),
                data_root=env.paths.data_root,
                running=running,
                env={"AART_CLI_NO_AUTO_UPDATE": "1"},
            )

            self.assertIn("Registry company turned it on", on[0])
            self.assertIn("AART_CLI_NO_AUTO_UPDATE", off[0])


class CliSettingTest(unittest.TestCase):
    def test_upgrade_auto_update_keeps_the_choice_in_settings(self) -> None:
        with _environment() as env:
            for choice, expected in (("off", False), ("on", True)):
                out = io.StringIO()
                with (
                    mock.patch.dict(os.environ, env.xdg, clear=False),
                    contextlib.redirect_stdout(out),
                ):
                    code = cli.main(["upgrade", "--auto-update", choice])
                self.assertEqual(code, 0, out.getvalue())
                kept = read_consumer_settings(env.paths.data_root)
                self.assertEqual(kept.value.auto_update_aart_cli, expected)  # type: ignore[union-attr]
                self.assertIn(choice, out.getvalue())


if __name__ == "__main__":
    unittest.main()
