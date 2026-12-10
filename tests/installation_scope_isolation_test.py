"""An installation is where it was installed: one project's view never holds another's.

The same MCP artifact installed into two projects is two installations (§169.3). Every command
that names one project (`status`, `update`, `doctor --repair`, `uninstall`) must act on and report
that project's installation only; the receipts of the other project, its files and its sign-in stay
exactly as they were. The sign-in cases use the fake account artifact, whose "sign-in" is a file
in a temporary directory.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import pathlib
import tempfile
import unittest
from unittest import mock

from aart_cli import cli
from aart_cli.domain.harness import Scope
from aart_cli.domain.identifiers import ArtifactIdentity, SourceAlias
from aart_cli.domain.installation_owner import (
    InstallationOwner,
    owner_in_view,
    recorded_spelling,
)
from tests.command_line_credentials_and_variables_test import _PromptingStore
from tests.configured_install_command_e2e_test import _environment
from tests.fake_account_artifact import COORDINATE, authored


def _owner(scope: Scope, root: str) -> InstallationOwner:
    return InstallationOwner(
        SourceAlias("company"), ArtifactIdentity("mcp", "teams"), scope, root, "claude"
    )


class OwnerInViewTest(unittest.TestCase):
    def test_only_the_requested_root_of_the_requested_scope_is_in_view(self) -> None:
        a, b = "/work/A", "/work/B"
        self.assertTrue(owner_in_view(_owner(Scope.PROJECT, a), scope=Scope.PROJECT, root=a))
        self.assertFalse(owner_in_view(_owner(Scope.PROJECT, a), scope=Scope.PROJECT, root=b))
        self.assertFalse(owner_in_view(_owner(Scope.PROJECT, a), scope=Scope.USER, root=a))
        self.assertTrue(
            owner_in_view(_owner(Scope.USER, "/home/u"), scope=Scope.USER, root="/home/u")
        )
        self.assertFalse(owner_in_view(_owner(Scope.USER, "/home/u"), scope=Scope.PROJECT, root=a))

    def test_a_receipt_with_no_owner_is_in_no_root_scoped_view(self) -> None:
        self.assertFalse(owner_in_view(None, scope=Scope.PROJECT, root="/work/A"))


class RecordedSpellingTest(unittest.TestCase):
    def test_a_directory_keeps_the_spelling_its_receipts_use_else_the_resolved_one(self) -> None:
        link = ("/tmp/x/A", "/private/tmp/x/A")
        real = ("/private/tmp/x/A", "/private/tmp/x/A")
        other = ("/work/B", "/work/B")
        resolved = "/private/tmp/x/A"
        self.assertEqual(recorded_spelling((), resolved), resolved)
        self.assertEqual(recorded_spelling((other,), resolved), resolved)
        self.assertEqual(recorded_spelling((link, other), resolved), "/tmp/x/A")
        self.assertEqual(recorded_spelling((link, real), resolved), resolved)


class InstallationScopeIsolationTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.account = pathlib.Path(temporary.name).resolve()
        patcher = mock.patch.dict(os.environ, {"FAKE_ACCOUNT_DIR": str(self.account)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.store = _PromptingStore()

    def cli(self, env, project: pathlib.Path, *argv: str, scope: str = "project", as_json=True):
        out = io.StringIO()
        with (
            mock.patch.dict(os.environ, env.xdg, clear=False),
            mock.patch("os.getcwd", return_value=str(project)),
            mock.patch(
                "aart_cli.commands.marketplace._credential_providers", lambda: (self.store,)
            ),
            mock.patch("aart_cli.cli_inputs._terminal_present", lambda: False),
            mock.patch("aart_cli.commands._artifact_account._terminal_present", lambda: False),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            code = cli.main(
                [
                    *argv,
                    "--scope",
                    scope,
                    "--project",
                    str(project),
                    *(("--json",) if as_json else ()),
                ]
            )
        return code, out.getvalue()

    def two_projects(self, env) -> tuple[pathlib.Path, pathlib.Path]:
        projects = []
        for name in ("A", "B"):
            project = env.root / name
            project.mkdir()
            code, out = self.cli(
                env, project, "consume", "install", COORDINATE, "--profile", "claude", "--yes"
            )
            self.assertEqual(code, 0, out)
            projects.append(project)
        return projects[0], projects[1]

    def listed(self, env, project: pathlib.Path, *, scope: str = "project") -> list[str]:
        code, out = self.cli(env, project, "consume", "status", "--profile", "claude", scope=scope)
        self.assertEqual(code, 0, out)
        return [item["key"] for item in json.loads(out)["items"]]

    @staticmethod
    def launchers(project: pathlib.Path) -> list[pathlib.Path]:
        return list(project.rglob("launch.sh"))

    @property
    def signed_in(self) -> bool:
        return (self.account / "signed-in").exists()

    def calls(self) -> list[str]:
        path = self.account / "calls"
        return path.read_text(encoding="utf-8").splitlines() if path.exists() else []

    def test_status_lists_only_the_requested_project(self) -> None:
        with _environment(authored=authored()) as env:
            a, b = self.two_projects(env)

            self.assertEqual(len(self.listed(env, a)), 1)
            self.assertEqual(len(self.listed(env, b)), 1)
            self.assertEqual(self.listed(env, env.root / "C"), [])

    def test_user_scope_lists_the_user_installation_and_no_project_one(self) -> None:
        with _environment(authored=authored()) as env:
            a, _ = self.two_projects(env)
            self.assertEqual(self.listed(env, a, scope="user"), [])
            code, out = self.cli(
                env,
                a,
                "consume",
                "install",
                COORDINATE,
                "--profile",
                "claude",
                "--yes",
                scope="user",
            )
            self.assertEqual(code, 0, out)

            self.assertEqual(len(self.listed(env, a, scope="user")), 1)
            self.assertEqual(
                len(self.listed(env, a)), 1, "the user installation is not a project's"
            )

    def test_uninstall_of_one_project_leaves_the_other_and_its_sign_in(self) -> None:
        with _environment(authored=authored()) as env:
            a, b = self.two_projects(env)
            (self.account / "signed-in").write_text("by hand", encoding="utf-8")
            a_launchers = self.launchers(a)
            self.assertEqual(len(a_launchers), 1)

            code, out = self.cli(
                env, b, "consume", "uninstall", COORDINATE, "--profile", "claude", as_json=False
            )
            self.assertEqual(code, 0, out)
            self.assertIn("Removing 1 artifact(s):", out)
            self.assertIn("project B", out)
            self.assertNotIn("project A:", out.split("Sign-in kept")[0])
            self.assertIn("Sign-in kept for", out)
            self.assertIn("project A", out)
            self.assertIn("may use it and stays installed", out)
            self.assertNotIn("Signed out before removal", out)

            code, out = self.cli(
                env, b, "consume", "uninstall", COORDINATE, "--profile", "claude", "--yes"
            )
            self.assertEqual(code, 0, out)
            self.assertEqual(len(json.loads(out)["items"]), 1)
            self.assertEqual(self.launchers(b), [])
            self.assertEqual(self.launchers(a), a_launchers)
            self.assertTrue(self.signed_in)
            self.assertNotIn("logout", [call.split(" ")[0] for call in self.calls()])
            self.assertEqual(self.listed(env, b), [])
            self.assertEqual(len(self.listed(env, a)), 1)

    def test_a_sole_installation_is_still_signed_out(self) -> None:
        with _environment(authored=authored()) as env:
            a, b = self.two_projects(env)
            (self.account / "signed-in").write_text("by hand", encoding="utf-8")
            for project in (b, a):
                code, out = self.cli(
                    env, project, "consume", "uninstall", COORDINATE, "--profile", "claude", "--yes"
                )
                self.assertEqual(code, 0, out)
            self.assertFalse(self.signed_in)
            self.assertEqual(self.listed(env, a), [])

    def test_update_acts_on_the_requested_project_only(self) -> None:
        with _environment(authored=authored()) as env:
            a, b = self.two_projects(env)

            code, out = self.cli(
                env, b, "consume", "update", COORDINATE, "--profile", "claude", "--yes"
            )

            self.assertEqual(code, 0, out)
            payload = json.loads(out)
            self.assertEqual(len(payload["items"]), 1, payload)

    def test_repair_and_doctor_see_only_the_requested_project(self) -> None:
        with _environment(authored=authored()) as env:
            a, b = self.two_projects(env)
            (self.account / "signed-in").write_text("by hand", encoding="utf-8")
            for launcher in self.launchers(a):
                launcher.unlink()

            code, out = self.cli(env, b, "doctor")
            report = json.loads(out)
            self.assertEqual(len(report["items"]), 1, report)
            self.assertEqual(report["repairs"], [], "A's missing launcher is not B's drift")
            self.assertEqual(code, 0, out)

            code, out = self.cli(env, b, "doctor", "--repair", COORDINATE)
            self.assertNotIn(str(a), out)
            self.assertEqual(self.launchers(a), [], "a repair of B did not rebuild A")

            code, out = self.cli(env, a, "doctor")
            self.assertEqual(len(json.loads(out)["items"]), 1)
            self.assertTrue(json.loads(out)["repairs"], "A's own doctor still sees its drift")

    def _linked_project(self, env) -> tuple[pathlib.Path, pathlib.Path]:
        real = env.root / "real"
        real.mkdir()
        link = env.root / "link"
        try:
            os.symlink(real, link)
        except (OSError, NotImplementedError, AttributeError):
            self.skipTest("symlinks are not available here")
        return real, link

    def test_a_symlinked_spelling_of_a_project_is_the_same_project(self) -> None:
        for first, second in ((1, 0), (0, 1)):
            with self.subTest(installed_through="link" if first else "real"):
                with _environment(authored=authored()) as env:
                    paths = self._linked_project(env)
                    other = env.root / "other"
                    other.mkdir()
                    for project in (paths[first], other):
                        code, out = self.cli(
                            env, project, "consume", "install", COORDINATE,
                            "--profile", "claude", "--yes",
                        )  # fmt: skip
                        self.assertEqual(code, 0, out)
                    (self.account / "signed-in").write_text("by hand", encoding="utf-8")

                    self.assertEqual(len(self.listed(env, paths[first])), 1, "listed first")
                    self.assertEqual(len(self.listed(env, paths[second])), 1, "listed second")
                    code, out = self.cli(env, paths[second], "doctor")
                    self.assertEqual(len(json.loads(out)["items"]), 1, out)

                    code, out = self.cli(
                        env, paths[second], "consume", "uninstall", COORDINATE,
                        "--profile", "claude", "--yes",
                    )  # fmt: skip
                    self.assertEqual(code, 0, out)
                    self.assertEqual(len(json.loads(out)["items"]), 1, out)
                    self.assertEqual(self.listed(env, paths[first]), [])
                    self.assertEqual(len(self.listed(env, other)), 1, "other project stays")
                    self.assertTrue(self.signed_in, "the other project still uses the sign-in")

    def test_a_receipt_that_kept_the_symlinked_spelling_is_acted_on_through_either(self) -> None:
        for through in (0, 1):
            with self.subTest(through="link" if through else "real"):
                with _environment(authored=authored()) as env:
                    paths = self._linked_project(env)
                    real, link = paths
                    # As installed before D-544: the root was made absolute, links kept.
                    with mock.patch("os.path.realpath", os.path.abspath):
                        code, out = self.cli(
                            env, link, "consume", "install", COORDINATE,
                            "--profile", "claude", "--yes",
                        )  # fmt: skip
                    self.assertEqual(code, 0, out)
                    project = paths[through]
                    self.assertEqual(len(self.listed(env, project)), 1, "status")

                    code, out = self.cli(
                        env, project, "consume", "update", COORDINATE,
                        "--profile", "claude", "--yes",
                    )  # fmt: skip
                    self.assertEqual(code, 0, out)
                    self.assertEqual(len(self.listed(env, project)), 1, "update adds none")

                    (self.account / "signed-in").write_text("by hand", encoding="utf-8")
                    code, out = self.cli(env, project, "doctor")
                    self.assertEqual(code, 0, out)
                    self.assertEqual(len(json.loads(out)["items"]), 1, out)
                    self.assertEqual(json.loads(out)["repairs"], [], "a spelling is not drift")

                    code, out = self.cli(
                        env, project, "consume", "uninstall", COORDINATE,
                        "--profile", "claude", "--yes",
                    )  # fmt: skip
                    self.assertEqual(code, 0, out)
                    self.assertEqual(self.launchers(real), [])
                    self.assertEqual(self.listed(env, link), [])
                    self.assertEqual(self.listed(env, real), [])


if __name__ == "__main__":
    unittest.main()
