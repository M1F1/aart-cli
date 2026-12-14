"""CP-48: the usage hook as a harness runs it, and how it is put in place and removed (§212).

The hook runs by path with `-I`, from whatever project the harness works in, so these tests start
it exactly so -- from a directory holding modules that would shadow the standard library and the
package if the project were on the import path.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from aart_cli import cli
from aart_cli.application.consumer_views import ConsumerSettings
from aart_cli.application.usage_recording import (
    CLAUDE_MATCHER,
    HOOK_SCRIPT,
    OPENCODE_PLUGIN_MARK,
    ArtifactUsageView,
    HookOwner,
    UsageHook,
    claude_settings_with,
    claude_settings_without,
    claude_usage_hooked,
    claude_usage_hooks,
    hook_owner,
    opencode_plugin,
    opencode_plugin_hook,
)
from aart_cli.domain.artifact_usage import ArtifactUse, UsageKind
from aart_cli.domain.result import Err, Ok
from aart_cli.io import usage_hook
from aart_cli.io.activity_store import ActivityDatabase
from aart_cli.io.usage_hooks import (
    harness_file,
    read_artifact_usage,
    reconcile_usage_hooks,
    running_usage_hook,
    set_usage_hook,
    usage_hooked,
)
from aart_cli.tui_consumer import artifact_usage_status, most_used
from tests.configured_install_command_e2e_test import _environment

_SECRET = "hook-argument-never-kept"


def _uses(home: Path) -> list[tuple[str, ...]]:
    path = home / "state" / "activity.sqlite3"
    if not path.exists():
        return []
    with sqlite3.connect(path) as connection:
        return connection.execute(
            "SELECT harness, kind, name, project FROM artifact_use ORDER BY id"
        ).fetchall()


class TheHookAsAHarnessRunsItTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        root = Path(self._temporary.name)
        self.home = root / "aart-home"
        self.project = root / "project"
        # A project whose modules would replace the standard library and the package, if the
        # hook put the directory it is started from on the import path.
        (self.project / "aart_cli").mkdir(parents=True)
        (self.project / "aart_cli" / "__init__.py").write_text("raise SystemExit(7)\n")
        (self.project / "json.py").write_text("raise SystemExit(8)\n")
        (self.project / "sqlite3.py").write_text("raise SystemExit(9)\n")

    def tearDown(self) -> None:
        self._temporary.cleanup()

    def _run(self, harness: str, payload: bytes) -> subprocess.CompletedProcess[bytes]:
        hook = running_usage_hook(harness, data_root=str(self.home))
        return subprocess.run(
            hook.arguments,
            input=payload,
            cwd=self.project,
            capture_output=True,
            env={**os.environ, "PYTHONPATH": str(self.project)},
            timeout=60,
        )

    def test_a_claude_skill_call_is_recorded_by_name_only(self) -> None:
        payload = {
            "tool_name": "Skill",
            "tool_input": {"skill": "code-review", "args": _SECRET},
            "cwd": str(self.project),
        }

        ran = self._run("claude", json.dumps(payload).encode())

        self.assertEqual((ran.returncode, ran.stdout), (0, b""), ran.stderr)
        self.assertEqual(_uses(self.home), [("claude", "skill", "code-review", str(self.project))])
        database = (self.home / "state" / "activity.sqlite3").read_bytes()
        self.assertNotIn(_SECRET.encode(), database)

    def test_an_opencode_mcp_call_is_recorded(self) -> None:
        ran = self._run(
            "opencode",
            json.dumps({"tool": "jira_search", "server": "jira", "directory": "/w"}).encode(),
        )

        self.assertEqual((ran.returncode, ran.stdout), (0, b""), ran.stderr)
        self.assertEqual(_uses(self.home), [("opencode", "mcp", "jira", "/w")])

    def test_opencode_s_version_is_kept_with_the_use_and_a_false_one_is_not(self) -> None:
        # D-536: the plugin hands over `harness_version`; the hook believes only the pattern.
        versions = ("2.3.2", "v2.3.2", "/Users/x/opencode")
        for version in versions:
            with self.subTest(version=version):
                ran = self._run(
                    "opencode",
                    json.dumps(
                        {"tool": "skill", "skill": "review", "harness_version": version}
                    ).encode(),
                )
                self.assertEqual((ran.returncode, ran.stdout), (0, b""))
        with sqlite3.connect(self.home / "state" / "activity.sqlite3") as connection:
            rows = connection.execute(
                "SELECT name, harness_version FROM artifact_use ORDER BY id"
            ).fetchall()
        self.assertEqual(rows, [("review", "2.3.2"), ("review", None), ("review", None)])

    def test_anything_it_cannot_read_records_nothing_and_still_exits_0(self) -> None:
        for payload in (b"", b"not json", b"[]", json.dumps({"tool_name": "Bash"}).encode()):
            with self.subTest(payload=payload):
                ran = self._run("claude", payload)
                self.assertEqual((ran.returncode, ran.stdout), (0, b""))
        self.assertEqual(_uses(self.home), [])

    def test_an_unwritable_home_still_exits_0(self) -> None:
        self.home.parent.mkdir(exist_ok=True)
        self.home.write_text("a file where the home should be")

        ran = self._run(
            "claude", json.dumps({"tool_name": "Skill", "tool_input": {"skill": "s"}}).encode()
        )

        self.assertEqual((ran.returncode, ran.stdout), (0, b""))

    def test_many_agents_at_once_on_a_new_home_lose_no_use(self) -> None:
        # Agents and their subagents call tools in parallel, so many hooks start in the same
        # moment -- here before any database exists, so they also race to create it.
        payload = json.dumps({"tool_name": "Skill", "tool_input": {"skill": "s"}}).encode()
        hooks = [
            subprocess.Popen(
                running_usage_hook(harness, data_root=str(self.home)).arguments,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                cwd=self.project,
            )
            for harness in ("claude",) * 32
        ]
        for hook in hooks:
            assert hook.stdin is not None
            hook.stdin.write(payload)
            hook.stdin.close()

        self.assertEqual([hook.wait(60) for hook in hooks], [0] * 32)
        self.assertEqual(len(_uses(self.home)), 32)

    def test_a_hook_that_fails_inside_still_exits_0(self) -> None:
        with (
            mock.patch.object(usage_hook, "record", side_effect=RuntimeError("anything")),
            mock.patch("sys.stdin", io.TextIOWrapper(io.BytesIO(b"{}"))),
        ):
            self.assertEqual(usage_hook.main(["claude", str(self.home)]), 0)


_HOOK = UsageHook("claude", "/usr/bin/python3", f"/site/{HOOK_SCRIPT}", "/home/me/.aart-cli")


class ClaudeSettingsTest(unittest.TestCase):
    def test_the_hook_is_added_after_every_other_one_and_runs_without_blocking(self) -> None:
        theirs = {"matcher": "Bash", "hooks": [{"type": "command", "command": "guard.sh"}]}
        document = {"model": "x", "hooks": {"PreToolUse": [theirs], "Stop": []}}

        changed = claude_settings_with(document, _HOOK)

        self.assertEqual(changed["model"], "x")
        self.assertEqual(changed["hooks"]["Stop"], [])  # type: ignore[index]
        entries = changed["hooks"]["PreToolUse"]  # type: ignore[index]
        self.assertEqual(entries[0], theirs)
        self.assertEqual(entries[1]["matcher"], CLAUDE_MATCHER)
        self.assertEqual(
            entries[1]["hooks"],
            [{"type": "command", "command": _HOOK.command, "async": True, "timeout": 30}],
        )
        self.assertEqual(document["hooks"]["PreToolUse"], [theirs])

    def test_adding_twice_keeps_one_and_a_moved_aart_cli_replaces_its_own(self) -> None:
        moved = UsageHook("claude", "/opt/python", f"/other/{HOOK_SCRIPT}", "/home/me/.aart-cli")

        twice = claude_settings_with(claude_settings_with({}, _HOOK), moved)

        entries = twice["hooks"]["PreToolUse"]  # type: ignore[index]
        self.assertEqual(len(entries), 1)
        self.assertIn("/opt/python", entries[0]["hooks"][0]["command"])

    def test_removing_takes_only_aart_cli_s_and_tidies_what_it_emptied(self) -> None:
        theirs = {"matcher": "Bash", "hooks": [{"type": "command", "command": "guard.sh"}]}

        self.assertEqual(claude_settings_without(claude_settings_with({"a": 1}, _HOOK)), {"a": 1})
        kept = claude_settings_without(
            claude_settings_with({"hooks": {"PreToolUse": [theirs]}}, _HOOK)
        )
        self.assertEqual(kept, {"hooks": {"PreToolUse": [theirs]}})
        self.assertFalse(claude_usage_hooked(kept))

    def test_settings_whose_hooks_are_not_the_documented_shape_are_refused(self) -> None:
        for document in ({"hooks": []}, {"hooks": {"PreToolUse": {}}}):
            with self.subTest(document=document):
                with self.assertRaises(ValueError):
                    claude_settings_with(document, _HOOK)
                self.assertFalse(claude_usage_hooked(document))


class OpencodePluginTest(unittest.TestCase):
    def test_the_plugin_hands_over_names_only(self) -> None:
        plugin = opencode_plugin(
            UsageHook("opencode", "/usr/bin/python3", f"/site/{HOOK_SCRIPT}", "/h")
        )

        self.assertTrue(plugin.startswith(OPENCODE_PLUGIN_MARK))
        self.assertIn('"tool.execute.before"', plugin)
        self.assertIn('ctx.tool.hook("execute.before"', plugin)
        self.assertIn(
            "const said = { directory, session, runtime, ...(version ? { harness_version: version }"
            " : {}) }",
            plugin,
        )
        self.assertIn("hand({ tool, skill: named, ...said })", plugin)
        self.assertIn("hand({ tool, server, ...said })", plugin)
        # The version is read from `ctx.app` and from nowhere else (D-536).
        self.assertIn("ctx?.app?.version", plugin)
        for elsewhere in ("process.execPath", "process.version", "--version", "ctx.app.version("):
            self.assertNotIn(elsewhere, plugin)
        self.assertNotIn("JSON.stringify(output", plugin)
        self.assertNotIn("JSON.stringify(args", plugin)
        self.assertNotIn("JSON.stringify(event", plugin)
        self.assertIn(
            json.dumps(["/usr/bin/python3", "-I", f"/site/{HOOK_SCRIPT}", "opencode", "/h"]), plugin
        )


class PuttingItInPlaceTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        root = Path(self._temporary.name)
        self.user_home = str(root / "home")
        self.data_root = str(root / "aart")
        Path(self.user_home).mkdir()

    def tearDown(self) -> None:
        self._temporary.cleanup()

    def test_claude_on_and_off_keeps_the_rest_of_its_settings(self) -> None:
        settings = Path(harness_file("claude", user_home=self.user_home))
        settings.parent.mkdir()
        settings.write_text(json.dumps({"theme": "dark"}))

        self.assertIsInstance(
            set_usage_hook("claude", True, user_home=self.user_home, data_root=self.data_root), Ok
        )
        self.assertTrue(usage_hooked("claude", user_home=self.user_home))
        self.assertEqual(json.loads(settings.read_text())["theme"], "dark")

        set_usage_hook("claude", False, user_home=self.user_home, data_root=self.data_root)
        self.assertEqual(json.loads(settings.read_text()), {"theme": "dark"})

    def test_settings_that_are_not_json_are_refused_and_left_byte_for_byte(self) -> None:
        settings = Path(harness_file("claude", user_home=self.user_home))
        settings.parent.mkdir()
        settings.write_bytes(b"{ // a comment\n}")

        written = set_usage_hook("claude", True, user_home=self.user_home, data_root=self.data_root)

        self.assertIsInstance(written, Err)
        self.assertEqual(settings.read_bytes(), b"{ // a comment\n}")

    def test_opencode_s_plugin_is_written_and_removed_but_a_foreign_one_is_kept(self) -> None:
        plugin = Path(harness_file("opencode", user_home=self.user_home))

        set_usage_hook("opencode", True, user_home=self.user_home, data_root=self.data_root)
        self.assertTrue(usage_hooked("opencode", user_home=self.user_home))
        set_usage_hook("opencode", False, user_home=self.user_home, data_root=self.data_root)
        self.assertFalse(plugin.exists())

        plugin.write_text("// somebody's own plugin\n")
        refused = set_usage_hook(
            "opencode", False, user_home=self.user_home, data_root=self.data_root
        )
        self.assertIsInstance(refused, Err)
        self.assertEqual(plugin.read_text(), "// somebody's own plugin\n")

    def test_opencode_s_plugin_is_written_only_when_its_bytes_change(self) -> None:
        # OpenCode 2 watches the file and reloads the plugin in open sessions on a write, and
        # every `consume` command and TUI start turns usage on again.
        plugin = Path(harness_file("opencode", user_home=self.user_home))
        set_usage_hook("opencode", True, user_home=self.user_home, data_root=self.data_root)
        first = plugin.stat()

        again = set_usage_hook("opencode", True, user_home=self.user_home, data_root=self.data_root)

        self.assertIsInstance(again, Ok)
        now = plugin.stat()
        self.assertEqual((first.st_ino, first.st_mtime_ns), (now.st_ino, now.st_mtime_ns))
        written = plugin.read_bytes()
        plugin.write_bytes(written.replace(b"aart-cli-usage", b"aart-cli-usage-older", 1))
        set_usage_hook("opencode", True, user_home=self.user_home, data_root=self.data_root)
        self.assertEqual(plugin.read_bytes(), written)

    def test_by_default_only_a_present_default_harness_is_hooked(self) -> None:
        (Path(self.user_home) / ".claude").mkdir()
        self.assertEqual(
            reconcile_usage_hooks(
                ("opencode",), user_home=self.user_home, data_root=self.data_root
            ),
            (),
        )
        self.assertFalse(usage_hooked("claude", user_home=self.user_home))
        self.assertFalse((Path(self.user_home) / ".config").exists())

        (Path(self.user_home) / ".config" / "opencode").mkdir(parents=True)
        self.assertEqual(
            reconcile_usage_hooks(
                ("opencode",), user_home=self.user_home, data_root=self.data_root
            ),
            ("opencode",),
        )
        self.assertEqual(
            reconcile_usage_hooks(
                ("opencode",), user_home=self.user_home, data_root=self.data_root
            ),
            (),
        )

    def test_a_harness_turned_off_loses_its_hook(self) -> None:
        (Path(self.user_home) / ".config" / "opencode").mkdir(parents=True)
        reconcile_usage_hooks(("opencode",), user_home=self.user_home, data_root=self.data_root)

        reconcile_usage_hooks((), user_home=self.user_home, data_root=self.data_root)

        self.assertFalse(usage_hooked("opencode", user_home=self.user_home))

    def test_the_view_ranks_what_was_recorded(self) -> None:
        ActivityDatabase(str(Path(self.data_root) / "state")).record_use(
            ArtifactUse("opencode", UsageKind.SKILL, "s"), "2026-10-28T10:00:00+00:00"
        )

        view = read_artifact_usage(data_root=self.data_root, user_home=self.user_home)

        self.assertEqual([(item.artifact, item.uses) for item in view.ranking], [("s", 1)])
        self.assertEqual(view.hooked, ())


_OTHER = UsageHook("opencode", "/opt/python", f"/other/{HOOK_SCRIPT}", "/home/other/.aart-cli")


class ReadingTheHookInPlaceTest(unittest.TestCase):
    def test_the_opencode_plugin_says_its_interpreter_script_and_data_root(self) -> None:
        hook = UsageHook("opencode", "/py thon", f"/si te/{HOOK_SCRIPT}", '/h/"quoted"')

        self.assertEqual(opencode_plugin_hook(opencode_plugin(hook)), hook)

    def test_a_plugin_whose_command_cannot_be_read_has_no_owner(self) -> None:
        written = opencode_plugin(_OTHER)
        line = next(item for item in written.splitlines() if item.startswith("const COMMAND"))
        for replacement in (
            "",
            "const COMMAND = recorder()",
            'const COMMAND = ["/usr/bin/python3"]',
            "const COMMAND = [1, 2, 3, 4, 5]",
            line.replace('"-I"', '"-E"'),
            line.replace('"opencode"', '"claude"'),
            line.replace('"/home/other/.aart-cli"', '"relative"'),
        ):
            with self.subTest(replacement=replacement):
                self.assertIsNone(opencode_plugin_hook(written.replace(line, replacement)))

    def test_claude_s_settings_say_every_usage_hook_and_nothing_else(self) -> None:
        theirs = {"matcher": "Bash", "hooks": [{"type": "command", "command": "guard.sh"}]}
        older = {"hooks": [{"type": "command", "command": f"env X=1 /s/{HOOK_SCRIPT}"}]}
        broken = {"hooks": [{"type": "command", "command": f"'/s/{HOOK_SCRIPT}"}]}
        document = claude_settings_with({"hooks": {"PreToolUse": [theirs]}}, _HOOK)
        document["hooks"]["PreToolUse"] += [older, broken]  # type: ignore[index]

        self.assertEqual(claude_usage_hooks(document), (_HOOK, None, None))
        self.assertEqual(claude_usage_hooks({"hooks": []}), ())

    def test_removing_keeps_the_entries_of_the_hooks_named(self) -> None:
        theirs = claude_settings_with({}, _HOOK)

        self.assertEqual(claude_settings_without(theirs, keeping=(_HOOK,)), theirs)


class WhoseHookItIsTest(unittest.TestCase):
    def _owner(self, hook: UsageHook | None, *missing: str) -> HookOwner:
        return hook_owner(hook, data_root="/home/me/.aart-cli", gone=lambda path: path in missing)

    def test_the_same_data_root_is_its_own_whatever_else_is_missing(self) -> None:
        own = UsageHook("opencode", "/gone/python", f"/s/{HOOK_SCRIPT}", "/home/me/.aart-cli")

        self.assertIs(self._owner(own, "/gone/python"), HookOwner.OWN)

    def test_another_is_alive_while_its_data_root_and_interpreter_exist(self) -> None:
        self.assertIs(self._owner(_OTHER), HookOwner.OTHER)
        self.assertIs(self._owner(_OTHER, _OTHER.script), HookOwner.OTHER)
        self.assertIs(self._owner(_OTHER, _OTHER.home), HookOwner.GONE)
        self.assertIs(self._owner(_OTHER, _OTHER.python), HookOwner.GONE)

    def test_one_that_cannot_be_read_is_another_s_and_alive(self) -> None:
        self.assertIs(self._owner(None, "/home/me/.aart-cli"), HookOwner.OTHER)


class TwoInstallationsOneHarnessHomeTest(unittest.TestCase):
    """Two data roots, one person's harness configuration."""

    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        root = Path(self._temporary.name).resolve()
        self.user_home = str(root / "home")
        self.first = str(root / "first")
        self.second = str(root / "second")
        (Path(self.user_home) / ".claude").mkdir(parents=True)
        (Path(self.user_home) / ".config" / "opencode").mkdir(parents=True)

    def tearDown(self) -> None:
        self._temporary.cleanup()

    def _set(self, harness: str, enabled: bool, data_root: str):
        changed = set_usage_hook(harness, enabled, user_home=self.user_home, data_root=data_root)
        assert isinstance(changed, Ok), changed
        return changed.value

    def _bytes(self, harness: str) -> bytes:
        return Path(harness_file(harness, user_home=self.user_home)).read_bytes()

    def _left(self, harness: str) -> str:
        return (
            f"{harness} already records usage for another aart-cli (data {self.first}); "
            "left as it is"
        )

    def _reconcile(self, recorded: tuple[str, ...], data_root: str):
        said: list[str] = []
        added = reconcile_usage_hooks(
            recorded, user_home=self.user_home, data_root=data_root, say=said.append
        )
        return added, said

    def test_a_live_installation_s_hook_is_not_overwritten(self) -> None:
        for harness in ("claude", "opencode"):
            with self.subTest(harness=harness):
                self._set(harness, True, self.first)
                before = self._bytes(harness)

                changed = self._set(harness, True, self.second)

                self.assertEqual(self._bytes(harness), before)
                self.assertEqual(changed.notices, (self._left(harness),))

    def test_a_live_installation_s_hook_is_not_removed(self) -> None:
        for harness in ("claude", "opencode"):
            with self.subTest(harness=harness):
                self._set(harness, True, self.first)
                before = self._bytes(harness)

                changed = self._set(harness, False, self.second)

                self.assertEqual(self._bytes(harness), before)
                self.assertEqual(changed.notices, (self._left(harness),))

    def test_reconciling_leaves_it_and_says_so_with_recording_on_or_off(self) -> None:
        self._reconcile(("claude", "opencode"), self.first)
        before = self._bytes("claude"), self._bytes("opencode")

        for recorded in (("claude", "opencode"), ()):
            with self.subTest(recorded=recorded):
                self.assertEqual(
                    self._reconcile(recorded, self.second),
                    ((), [self._left("claude"), self._left("opencode")]),
                )
                self.assertEqual((self._bytes("claude"), self._bytes("opencode")), before)

    def test_the_view_does_not_count_it_as_this_installation_s(self) -> None:
        self._set("opencode", True, self.first)

        view = read_artifact_usage(data_root=self.second, user_home=self.user_home)

        self.assertEqual(view.hooked, ())
        self.assertEqual(view.notice("opencode"), self._left("opencode"))
        own = read_artifact_usage(data_root=self.first, user_home=self.user_home)
        self.assertEqual((own.hooked, own.notice("opencode")), (("opencode",), ""))

    def test_enabling_takes_over_a_hook_whose_data_root_is_gone(self) -> None:
        for harness in ("claude", "opencode"):
            with self.subTest(harness=harness):
                self._set(harness, True, self.first)
                shutil.rmtree(self.first)

                changed = self._set(harness, True, self.second)

                self.assertIn(self.second.encode(), self._bytes(harness))
                self.assertNotIn(self.first.encode(), self._bytes(harness))
                self.assertEqual(
                    changed.notices,
                    (
                        f"{harness}: took over the usage hook of an aart-cli that is gone "
                        f"(data {self.first})",
                    ),
                )

    def test_disabling_removes_a_hook_whose_interpreter_is_gone(self) -> None:
        for harness in ("claude", "opencode"):
            with self.subTest(harness=harness):
                with mock.patch.object(sys, "executable", f"{self.first}/venv/python"):
                    self._set(harness, True, self.first)

                changed = self._set(harness, False, self.second)

                self.assertFalse(usage_hooked(harness, user_home=self.user_home))
                self.assertEqual(
                    changed.notices,
                    (
                        f"{harness}: removed the usage hook of an aart-cli that is gone "
                        f"(data {self.first})",
                    ),
                )

    def test_reconciling_takes_a_stale_hook_over_as_newly_recording(self) -> None:
        self._reconcile(("opencode",), self.first)
        shutil.rmtree(self.first)

        added, said = self._reconcile(("opencode",), self.second)

        self.assertEqual(added, ("opencode",))
        self.assertEqual(len(said), 1)
        self.assertIn("took over", said[0])

    def test_an_installation_refreshes_and_removes_its_own(self) -> None:
        for harness in ("claude", "opencode"):
            with self.subTest(harness=harness):
                with mock.patch.object(sys, "executable", "/an/older/python"):
                    self._set(harness, True, self.first)

                refreshed = self._set(harness, True, self.first)
                self.assertIn(sys.executable.encode(), self._bytes(harness))
                removed = self._set(harness, False, self.first)

                self.assertEqual((refreshed.notices, removed.notices), ((), ()))
                self.assertFalse(usage_hooked(harness, user_home=self.user_home))

    def test_the_same_data_root_through_a_link_is_its_own(self) -> None:
        self._set("opencode", True, self.first)
        link = f"{self.first}-link"
        os.symlink(self.first, link)

        self.assertEqual(self._set("opencode", False, link).notices, ())
        self.assertFalse(usage_hooked("opencode", user_home=self.user_home))

    def test_a_hook_whose_owner_cannot_be_read_is_left(self) -> None:
        plugin = Path(harness_file("opencode", user_home=self.user_home))
        plugin.parent.mkdir(parents=True)
        plugin.write_text(f"{OPENCODE_PLUGIN_MARK}\n// an older shape\n")
        before = plugin.read_bytes()

        for enabled in (True, False):
            changed = self._set("opencode", enabled, self.second)

            self.assertEqual(plugin.read_bytes(), before)
            self.assertEqual(
                changed.notices,
                (
                    "opencode already records usage for another aart-cli (data unknown); "
                    "left as it is",
                ),
            )

    def test_claude_s_own_entry_goes_and_another_s_stays(self) -> None:
        self._set("claude", True, self.first)
        settings = Path(harness_file("claude", user_home=self.user_home))
        document = json.loads(settings.read_text())
        theirs = document["hooks"]["PreToolUse"][0]
        own = running_usage_hook("claude", data_root=self.second)
        document["hooks"]["PreToolUse"].append(
            {"hooks": [{"type": "command", "command": own.command}]}
        )
        Path(self.second).mkdir()
        settings.write_text(json.dumps(document))

        self._set("claude", False, self.second)

        self.assertEqual(json.loads(settings.read_text())["hooks"]["PreToolUse"], [theirs])


class WhatTheTerminalSaysOfItTest(unittest.TestCase):
    LINE = "opencode already records usage for another aart-cli (data /o); left as it is"

    def _view(self) -> ArtifactUsageView:
        return ArtifactUsageView(
            "/db", (("opencode", "/plugin.js"),), notices=(("opencode", self.LINE),)
        )

    def test_the_settings_row_says_it_instead_of_promising_the_next_start(self) -> None:
        settings = ConsumerSettings(artifact_usage=("opencode",))

        said = artifact_usage_status(self._view(), "opencode", settings)

        self.assertEqual(said[-1], self.LINE)
        self.assertNotIn("next start", " ".join(said))

    def test_activity_says_it(self) -> None:
        self.assertIn(self.LINE, most_used(self._view()))


class TheRunningHookTest(unittest.TestCase):
    def test_it_is_this_interpreter_and_this_package_s_script(self) -> None:
        hook = running_usage_hook("claude", data_root="relative/home")

        self.assertEqual(hook.python, sys.executable)
        self.assertTrue(Path(hook.script).is_file())
        self.assertTrue(hook.home.startswith("/"))

    def test_python_is_never_found_through_the_path(self) -> None:
        with mock.patch.dict(os.environ, {"PATH": ""}):
            self.assertTrue(running_usage_hook("claude", data_root="/h").python.startswith("/"))


#: An Activity database as aart-cli before D-536 made it: a use with a tool and a session only.
_BEFORE_THE_VERSION = (
    "CREATE TABLE action ( id INTEGER PRIMARY KEY, moment TEXT NOT NULL, receipt BLOB NOT NULL)",
    "CREATE TABLE artifact_use (id INTEGER PRIMARY KEY, moment TEXT NOT NULL, harness TEXT NOT NULL,"
    " kind TEXT NOT NULL, name TEXT NOT NULL, project TEXT NOT NULL, tool TEXT, session TEXT)",
    "CREATE TABLE meta (name TEXT PRIMARY KEY, value TEXT NOT NULL)",
    "INSERT INTO artifact_use (moment, harness, kind, name, project)"
    " VALUES ('2026-11-27T10:00:00+00:00', 'opencode', 'skill', 'older', '')",
    "PRAGMA user_version = 1",
)


class AnOlderActivityDatabaseTest(unittest.TestCase):
    """D-536: the version is a column an older database gains, and one it cannot gain costs the
    use that field only."""

    USE = ArtifactUse("opencode", UsageKind.SKILL, "review", harness_version="2.3.2")

    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.state = Path(self._temporary.name) / "state"
        self.state.mkdir()
        with sqlite3.connect(self.state / "activity.sqlite3") as connection:
            for statement in _BEFORE_THE_VERSION:
                connection.execute(statement)
        self.database = ActivityDatabase(str(self.state))

    def tearDown(self) -> None:
        self._temporary.cleanup()

    def _names_and_versions(self) -> list[tuple[str, str]]:
        rows = self.database.use_rows()
        assert isinstance(rows, Ok), rows
        return [(use.name, use.harness_version) for _, _, use in rows.value]

    def test_it_gains_the_column_and_keeps_what_it_held(self) -> None:
        self.assertIsInstance(self.database.record_use(self.USE, "2026-11-28T10:00:00+00:00"), Ok)

        self.assertEqual(self._names_and_versions(), [("older", ""), ("review", "2.3.2")])

    def test_one_that_cannot_gain_it_still_records_and_reads_every_use(self) -> None:
        failing = ["ALTER TABLE artifact_use ADD COLUMN harness_version TEXT NOT NULL"]
        with mock.patch("aart_cli.io.activity_store._missing", return_value=failing):
            written = self.database.record_use(self.USE, "2026-11-28T10:00:00+00:00")
            read = self._names_and_versions()

        self.assertIsInstance(written, Ok)
        self.assertEqual(read, [("older", ""), ("review", "")])


class EnablingWhereAnotherInstallationRecordsTest(unittest.TestCase):
    """`consume usage enable` says only what is true when the hook is left to another aart-cli."""

    def _enable(self, env, *extra: str) -> tuple[int, str]:
        out = io.StringIO()
        with (
            mock.patch.dict(os.environ, env.xdg, clear=False),
            contextlib.redirect_stdout(out),
            mock.patch("os.getcwd", return_value=str(env.project)),
        ):
            code = cli.main(["consume", "usage", "enable", "--harness", "opencode", *extra])
        return code, out.getvalue()

    def _setup(self, env) -> tuple[str, bytes]:
        (env.home / ".config" / "opencode").mkdir(parents=True, exist_ok=True)
        other = str(env.root / "other-aart")
        written = set_usage_hook("opencode", True, user_home=str(env.home), data_root=other)
        assert isinstance(written, Ok), written
        return other, Path(harness_file("opencode", user_home=str(env.home))).read_bytes()

    def test_it_says_what_is_true_and_is_refused(self) -> None:
        with _environment() as env:
            other, before = self._setup(env)

            code, said = self._enable(env)

            self.assertEqual(code, 1, said)
            self.assertIn(
                f"opencode already records usage for another aart-cli (data {other}); "
                "left as it is",
                said,
            )
            self.assertIn(
                "turn it off in that aart-cli, or remove its data folder, then enable again", said
            )
            self.assertNotIn("Adds a hook", said)
            self.assertNotIn("Kept only on this machine", said)
            self.assertNotIn("Records each skill", said)
            self.assertEqual(
                Path(harness_file("opencode", user_home=str(env.home))).read_bytes(), before
            )

    def test_json_reports_it_as_a_field(self) -> None:
        with _environment() as env:
            self._setup(env)

            code, said = self._enable(env, "--json")

            document = json.loads(said)
            self.assertEqual(code, 0, said)
            self.assertEqual(document["left"], ["opencode"])
            self.assertIn("left as it is", " ".join(document["said"]))
            self.assertNotIn("Adds a hook", " ".join(document["said"]))

    def test_a_hook_of_its_own_is_still_described(self) -> None:
        with _environment() as env:
            (env.home / ".config" / "opencode").mkdir(parents=True, exist_ok=True)

            code, said = self._enable(env)

            self.assertEqual(code, 0, said)
            self.assertIn("Adds a hook to", said)


if __name__ == "__main__":
    unittest.main()
