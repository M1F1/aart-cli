"""D-541: an uninstall leaves no empty directory of AART's own behind it, and nothing else goes.

The installation tree is `<harness root>/aart-cli/<kind>/<alias>/<name>`. Removing it used to
leave `aart-cli/<kind>/<alias>/` empty in every harness directory (found by the m365-mcp
enterprise test, and present on 0.33 for every artifact).
"""

from __future__ import annotations

import os
import tempfile
import unittest
from unittest import mock

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from aart_cli.domain.identifiers import ArtifactCoordinate, ArtifactIdentity, SourceAlias
from aart_cli.domain.installation_tree import (
    MANAGED_TREE_DIRECTORY,
    installation_tree_root,
    managed_parents,
)
from tests.configured_install_command_e2e_test import _environment
from tests.fake_account_artifact import COORDINATE, authored

_EXECUTORS = settings(suppress_health_check=(HealthCheck.differing_executors,))
_SLUG = st.from_regex(r"[a-z][a-z0-9]{0,6}(-[a-z0-9]{1,4})?", fullmatch=True)
_ROOT = (
    st.lists(st.from_regex(r"[A-Za-z0-9._-]{1,8}", fullmatch=True), max_size=4)
    .map(lambda parts: "/" + "/".join(part for part in parts if part not in {".", ".."}))
    .map(lambda path: path.rstrip("/") or "/")
)


class ManagedParentsTest(unittest.TestCase):
    def test_the_three_directories_above_an_installation_tree(self) -> None:
        self.assertEqual(
            managed_parents("/p/.opencode/aart-cli/mcp/lab/m365-mcp"),
            (
                "/p/.opencode/aart-cli/mcp/lab",
                "/p/.opencode/aart-cli/mcp",
                "/p/.opencode/aart-cli",
            ),
        )

    @_EXECUTORS
    @given(_ROOT, _SLUG, _SLUG, _SLUG)
    def test_never_above_the_managed_directory(self, harness, kind, alias, name) -> None:
        coordinate = ArtifactCoordinate(SourceAlias(alias), ArtifactIdentity(kind, name), "1.0.0")
        root = installation_tree_root(coordinate, harness_root=harness)

        parents = managed_parents(root)

        managed = os.path.join(harness, MANAGED_TREE_DIRECTORY)
        self.assertEqual(parents[-1], managed)
        self.assertEqual(len(parents), 3)
        for parent in parents:
            self.assertTrue(parent == managed or parent.startswith(managed + "/"))
            self.assertTrue(root.startswith(parent + "/"))

    def test_a_tree_of_any_other_shape_has_none(self) -> None:
        for root in (
            "/p/.opencode/mcp/lab/m365-mcp",
            "/p/aart-cli/lab/m365-mcp",
            "/aart-cli/mcp/lab/m365-mcp/extra",
            "/p/aart-cli/mcp/../m365-mcp",
            "/p/aart-cli/mcp/Lab/m365-mcp",
            "relative/aart-cli/mcp/lab/m365-mcp",
            "/p/aart-cli/mcp/lab/m365-mcp/",
            "",
        ):
            with self.subTest(root=root):
                self.assertEqual(managed_parents(root), ())


class UninstallLeavesNothingEmptyTest(unittest.TestCase):
    """Public commands: install and uninstall for opencode at project and at user scope."""

    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        patcher = mock.patch.dict(os.environ, {"FAKE_ACCOUNT_DIR": directory.name})
        patcher.start()
        self.addCleanup(patcher.stop)

    def _uninstall(self, env, scope: str) -> None:
        argv = ("consume", "uninstall", COORDINATE, "--profile", "opencode", "--scope", scope)
        code, review = env.run(*argv)
        self.assertEqual(code, 0, review)
        code, done = env.run(*argv, "--yes", "--expect", review["review_digest"])
        self.assertEqual(code, 0, done)

    def _install(self, env, scope: str) -> None:
        code, done = env.run(
            "consume", "install", COORDINATE, "--profile", "opencode", "--scope", scope, "--yes"
        )
        self.assertEqual(code, 0, done)

    def test_no_managed_directory_is_left_at_either_scope(self) -> None:
        with _environment(authored=authored(account=None)) as env:
            for scope in ("project", "user"):
                self._install(env, scope)
            managed = (
                env.project / ".opencode" / MANAGED_TREE_DIRECTORY,
                env.home / ".config" / "opencode" / MANAGED_TREE_DIRECTORY,
            )
            self.assertTrue(all(path.is_dir() for path in managed))

            for scope in ("project", "user"):
                self._uninstall(env, scope)

            self.assertEqual([path for path in managed if path.exists()], [])
            # The harness's own directories are left: whether a person had them is not known.
            self.assertTrue((env.project / ".opencode").is_dir())
            self.assertTrue((env.home / ".config" / "opencode").is_dir())

    def test_what_is_still_in_a_managed_directory_stays_with_it(self) -> None:
        with _environment(authored=authored(account=None)) as env:
            self._install(env, "project")
            alias = env.project / ".opencode" / MANAGED_TREE_DIRECTORY / "mcp" / "company"
            kept = env.project / ".opencode" / MANAGED_TREE_DIRECTORY / "notes.txt"
            kept.write_text("a person's file", encoding="utf-8")

            self._uninstall(env, "project")

            self.assertFalse(alias.exists())
            self.assertFalse(alias.parent.exists())
            self.assertEqual(kept.read_text(encoding="utf-8"), "a person's file")

    def test_a_directory_the_person_made_there_beforehand_is_never_removed(self) -> None:
        with _environment(authored=authored(account=None)) as env:
            before = env.project / ".opencode" / MANAGED_TREE_DIRECTORY / "mcp" / "company" / "x"
            before.mkdir(parents=True)

            self._install(env, "project")
            self._uninstall(env, "project")

            self.assertTrue(before.is_dir())


if __name__ == "__main__":
    unittest.main()
