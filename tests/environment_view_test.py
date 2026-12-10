"""What an environment-wide view holds (D-549): this project's, and every user-scope one."""

from __future__ import annotations

import unittest

from aart_cli.domain.harness import Scope
from aart_cli.domain.identifiers import ArtifactIdentity, SourceAlias
from aart_cli.domain.installation_owner import (
    InstallationOwner,
    environment_roots,
    owner_in_environment,
)

PROJECT = "/work/A"
OTHER = "/work/B"
HOME = "/home/u"


def _owner(scope: Scope, root: str) -> InstallationOwner:
    return InstallationOwner(
        SourceAlias("company"), ArtifactIdentity("mcp", "teams"), scope, root, "claude"
    )


class EnvironmentRootsTest(unittest.TestCase):
    def test_without_a_chosen_scope_both_roots_are_held(self) -> None:
        self.assertEqual(
            environment_roots(project_root=PROJECT, user_home=HOME, scope=None),
            {Scope.PROJECT: PROJECT, Scope.USER: HOME},
        )

    def test_a_chosen_scope_holds_only_its_own_root(self) -> None:
        self.assertEqual(
            environment_roots(project_root=PROJECT, user_home=HOME, scope=Scope.USER),
            {Scope.USER: HOME},
        )
        self.assertEqual(
            environment_roots(project_root=PROJECT, user_home=HOME, scope=Scope.PROJECT),
            {Scope.PROJECT: PROJECT},
        )


class OwnerInEnvironmentTest(unittest.TestCase):
    def setUp(self) -> None:
        self.roots = environment_roots(project_root=PROJECT, user_home=HOME, scope=None)

    def test_this_projects_installation_and_the_users_are_held(self) -> None:
        self.assertTrue(owner_in_environment(_owner(Scope.PROJECT, PROJECT), self.roots))
        self.assertTrue(owner_in_environment(_owner(Scope.USER, HOME), self.roots))

    def test_another_projects_installation_is_not_held(self) -> None:
        self.assertFalse(owner_in_environment(_owner(Scope.PROJECT, OTHER), self.roots))

    def test_a_scope_is_measured_under_its_own_root_only(self) -> None:
        self.assertFalse(owner_in_environment(_owner(Scope.USER, PROJECT), self.roots))
        self.assertFalse(owner_in_environment(_owner(Scope.PROJECT, HOME), self.roots))

    def test_a_receipt_with_no_owner_is_held_nowhere(self) -> None:
        self.assertFalse(owner_in_environment(None, self.roots))

    def test_a_chosen_scope_leaves_the_other_scope_out(self) -> None:
        roots = environment_roots(project_root=PROJECT, user_home=HOME, scope=Scope.PROJECT)
        self.assertFalse(owner_in_environment(_owner(Scope.USER, HOME), roots))
        self.assertTrue(owner_in_environment(_owner(Scope.PROJECT, PROJECT), roots))
