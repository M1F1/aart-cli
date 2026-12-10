"""§219: the launcher of an artifact that keeps its own sign-in passes the account commands on.

Generated launchers run for real here, so these are integration tests; the rules are in
`tests/artifact_account_test.py`.
"""

from __future__ import annotations

import pathlib
import tempfile
import unittest

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from aart_cli.application.runtime_projection import generate_launcher
from aart_cli.domain.configuration_files import render_configuration_file
from aart_cli.domain.launch import LaunchContract
from aart_cli.domain.python_runtime import ArtifactEnvironment
from aart_cli.domain.result import Ok
from tests.artifact_account_test import _WORD
from tests.runtime_projection_test import _configured, _started


class ForwardingLauncherTest(unittest.TestCase):
    @given(st.lists(_WORD, max_size=4))
    @settings(
        max_examples=15,
        deadline=None,
        suppress_health_check=(HealthCheck.differing_executors,),
    )
    def test_a_forwarding_launcher_passes_every_argument_after_the_harness(self, words) -> None:
        contract = LaunchContract("server.py", forwards_arguments=True)
        with tempfile.TemporaryDirectory() as directory:
            ran = _started(
                pathlib.Path(directory), _configured(), "claude", *words, contract=contract
            )
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertEqual(
            ran.stdout.split("\n"), ["env=unset", *(f"arg={word}" for word in words), ""]
        )

    def test_a_configured_forwarding_launcher_reads_its_harness_file_and_forwards(self) -> None:
        contract = LaunchContract("server.py", forwards_arguments=True)
        bound = _configured(org="acme")
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory) / "mcp" / "github"
            (root / "config").mkdir(parents=True)
            (root / "config" / "claude.conf").write_text(
                render_configuration_file("mcp/github", "claude", bound.config_values),
                encoding="utf-8",
            )
            ran = _started(root, bound, "claude", "status", "--json", contract=contract)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertEqual(ran.stdout.splitlines(), ["env=acme", "arg=status", "arg=--json"])

    def test_a_launcher_that_does_not_forward_is_unchanged(self) -> None:
        environment = ArtifactEnvironment("mcp/github", "/work")
        plain = generate_launcher(environment, LaunchContract("server.py"), _configured())
        assert isinstance(plain, Ok)
        self.assertNotIn('"$@"', plain.value.content)
        self.assertNotIn("shift", plain.value.content)
        forwarding = generate_launcher(
            environment, LaunchContract("server.py", forwards_arguments=True), _configured()
        )
        assert isinstance(forwarding, Ok)
        self.assertIn('"$@"', forwarding.value.content)
        self.assertIn("shift", forwarding.value.content)

    def test_forwarding_must_be_a_boolean(self) -> None:
        with self.assertRaises(ValueError):
            LaunchContract("server.py", forwards_arguments="yes")  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
