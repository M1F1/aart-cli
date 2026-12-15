"""D-388: a Candidate is promoted into a local Registry checkout from the Maintainer screens.

The operator could not update a Registry connected as `registry-local`: Upstream sync found the
bumped version and every review screen drew, and then Registry Diff refused with "target registry
company is not configured and enabled", because promotion looked for its target among `registry-git`
subscriptions only (B-180). The CLI route (`registry scan` / `registry promote`) already worked, so
this walks the TUI one on a real machine: a Registry initialized and published with Git, connected by
its local path, an authoring Source beside it with a version bump, and the screens from Upstream sync
to the commit.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from aart_cli import cli, tui
from aart_cli.application.consumer_ui import ConsumerUiState, SourceDraft, opening_state
from aart_cli.application.consumer_views import ConsumerSession
from aart_cli.application.maintainer_views import MaintainerScreen
from aart_cli.domain.result import Ok
from tests.consumer_shell_test import DOWN, ENTER, ESCAPE, FakeTerminal
from tests.settings_navigation import down_to_setting

TODAY = dt.date(2026, 10, 15)

_MAINTAINER_MODE = down_to_setting("Registry Maintainer Mode")

_SOURCE = (
    "--source-alias",
    "authors",
    "--source-url",
    "https://git.example.test/authors.git",
    "--target-registry",
    "company",
)


def _git(root: Path, *arguments: str) -> str:
    return subprocess.run(
        ("git", "-C", str(root), *arguments), check=True, capture_output=True, text=True
    ).stdout.strip()


def _manifest(summary: str) -> str:
    return json.dumps(
        {
            "schema": "aart-cli.dev/mcp/v1",
            "artifact": {"name": "github-mcp", "kind": "mcp", "summary": summary},
            "payload": {"include": ["server.py"]},
            "transport": {"type": "stdio"},
            "runtime": {"type": "python", "version": ">=3.11"},
            "launch": {"type": "python", "entrypoint": "server.py"},
        }
    )


def _cli(*argv: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = cli.main(list(argv))
    return code, out.getvalue()


class _Terminal(FakeTerminal):
    """Answers the quit prompt a pending selection asks on the way out."""

    def __init__(self, *codes: int) -> None:
        super().__init__(*codes)
        self._codes.append(ord("y"))


class LocalRegistryPromotionTest(unittest.TestCase):
    @contextlib.contextmanager
    def _machine(self, *, default: bool = True):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            home, author, registry, project = (
                root / name for name in ("home", "author", "reg", "proj")
            )
            for path in (home, author / "gh", registry, project):
                path.mkdir(parents=True)
            environment = {
                "AART_CLI_HOME": str(home / ".aart-cli"),
                "HOME": str(home),
                "GIT_AUTHOR_NAME": "AART Test",
                "GIT_AUTHOR_EMAIL": "aart@example.invalid",
                "GIT_COMMITTER_NAME": "AART Test",
                "GIT_COMMITTER_EMAIL": "aart@example.invalid",
                "XDG_CONFIG_HOME": str(home / ".config"),
                "XDG_DATA_HOME": str(home / ".local" / "share"),
                "XDG_STATE_HOME": str(home / ".local" / "state"),
                "XDG_CACHE_HOME": str(home / ".cache"),
            }
            with mock.patch.dict(os.environ, environment, clear=False):
                _git(author, "init", "-q", "-b", "main")
                (author / "gh" / "aart-cli.json").write_text(
                    _manifest("GitHub MCP server."), encoding="utf-8"
                )
                (author / "gh" / "server.py").write_text("print('v1')\n", encoding="utf-8")
                _git(author, "add", "-A")
                _git(author, "commit", "-qm", "v1")

                _git(registry, "init", "-q", "-b", "main")
                # The commit runs with a scrubbed environment, so the identity is the repository's,
                # as in every other promotion test; CI containers cannot auto-detect one.
                _git(registry, "config", "user.name", "AART Test")
                _git(registry, "config", "user.email", "aart@example.invalid")
                common = ("--source", str(registry), "--checkout", str(author), *_SOURCE)
                steps = (
                    (
                        "maintain",
                        "registry",
                        "init",
                        "--source",
                        str(registry),
                        "--source-id",
                        "company",
                        "--display-name",
                        "Company",
                        "--yes",
                    ),
                )
                for step in steps:
                    code, said = _cli(*step)
                    self.assertEqual(code, 0, said)
                _git(registry, "add", "-A")
                _git(registry, "commit", "-qm", "init")
                code, scan = _cli("maintain", "upstream", "scan", *common, "--json")
                self.assertEqual(code, 0, scan)
                candidate = json.loads(scan)["candidates"][0]["candidate_id"]
                for step in (
                    (
                        "maintain",
                        "candidate",
                        "promote",
                        *common,
                        "--candidate",
                        candidate,
                        "--yes",
                    ),
                    ("maintain", "registry", "publish", "--source", str(registry), "--yes"),
                    (
                        "consume",
                        "registry",
                        "add",
                        "--alias",
                        "company",
                        "--kind",
                        "local",
                        "--location",
                        str(registry),
                        "--ref",
                        "main",
                        "--default" if default else "--no-default",
                    ),
                    (
                        "maintain",
                        "upstream",
                        "add",
                        "--alias",
                        "authors",
                        "--kind",
                        "local",
                        "--location",
                        str(author),
                    ),
                ):
                    code, said = _cli(*step)
                    self.assertEqual(code, 0, said)

                (author / "gh" / "aart-cli.json").write_text(
                    _manifest("GitHub MCP server, with issues."), encoding="utf-8"
                )
                _git(author, "commit", "-qam", "describe issues")
                yield home, registry, author

    def _shell(
        self, home: Path, registry: Path, *codes: int, draft: SourceDraft | None = None
    ) -> _Terminal:
        composed = tui._canonical_consumer_actions(
            project=str(registry), user_home=str(home), today=TODAY
        )
        assert isinstance(composed, Ok), composed
        handler = composed.value
        terminal = _Terminal(*codes)
        state = opening_state(handler.settings)
        if draft is not None:
            # The Add upstream form, filled in, with the cursor on its submit row.
            state = ConsumerUiState(
                ConsumerSession(MaintainerScreen.SOURCE_ADD),
                settings=handler.settings,
                source_draft=draft,
                rows=("alias", "kind", "location", "ref", "connect"),
                cursor=4,
            )
        tui.run_consumer_shell(
            handler.source(),
            terminal,
            state=state,
            action_handler=handler,
            settings_writer=handler.save_settings,
        )
        return terminal

    def test_a_changed_artifact_is_committed_as_the_registry_s_next_version(self) -> None:
        """§173.2 end to end: the author changes the manifest, and the Registry numbers it."""

        with self._machine() as (home, registry, _author):
            before = _git(registry, "rev-parse", "HEAD")
            # Settings → Registry Maintainer Mode on.
            self._shell(home, registry, *(DOWN,) * 7, ENTER, *_MAINTAINER_MODE, ENTER, ESCAPE)
            # Registry Maintainer Dashboard → Sources → the authoring Source → Upstream sync, confirmed.
            synced = self._shell(home, registry, *(DOWN,) * 8, ENTER, ENTER, ord("s"), ENTER)
            self.assertTrue(synced.screen_containing("/ Upstream sync result"), synced.last)
            # Candidates → the changed Candidate → its review walk, through to the commit.
            walked = self._shell(
                home,
                registry,
                *(DOWN,) * 8,
                ENTER,
                DOWN,
                ENTER,
                ENTER,
                ord("d"),
                *(ENTER,) * 9,
            )

            drawn = "\n".join("\n".join(frame) for frame in walked.frames)
            self.assertNotIn("is not configured and enabled", drawn)
            self.assertNotEqual(_git(registry, "rev-parse", "HEAD"), before, walked.last)
            self.assertTrue(
                (registry / "registry" / "versions" / "mcp" / "github-mcp" / "1.0.1.json").is_file()
            )
            self.assertEqual(_git(registry, "status", "--porcelain=v1"), "")

    def test_source_sync_targets_the_only_registry_when_none_is_the_default(self) -> None:
        # D-390: disconnecting the default Registry left the other one connected but no default,
        # and Upstream sync refused with no way to name one. One enabled Registry is unambiguous.
        with self._machine(default=False) as (home, registry, _author):
            self._shell(home, registry, *(DOWN,) * 7, ENTER, *_MAINTAINER_MODE, ENTER, ESCAPE)
            synced = self._shell(home, registry, *(DOWN,) * 8, ENTER, ENTER, ord("s"), ENTER)

            drawn = "\n".join("\n".join(frame) for frame in synced.frames)
            self.assertNotIn("explicit default target registry", drawn)
            self.assertTrue(synced.screen_containing("/ Upstream sync result"), synced.last)
            before = _git(registry, "rev-parse", "HEAD")
            walked = self._shell(
                home, registry, *(DOWN,) * 8, ENTER, DOWN, ENTER, ENTER, ord("d"), *(ENTER,) * 9
            )
            self.assertNotEqual(_git(registry, "rev-parse", "HEAD"), before, walked.last)

    def test_a_source_is_removed_from_maintainer_sources_and_added_again(self) -> None:
        # D-391: a Source entered wrong had no way out of the TUI; the CLI's remove did.
        with self._machine() as (home, registry, author):
            self._shell(home, registry, *(DOWN,) * 7, ENTER, *_MAINTAINER_MODE, ENTER, ESCAPE)
            synced = self._shell(home, registry, *(DOWN,) * 8, ENTER, ENTER, ord("s"), ENTER)
            self.assertTrue(synced.screen_containing("/ Upstream sync result"), synced.last)

            removed = self._shell(home, registry, *(DOWN,) * 8, ENTER, ENTER, ord("d"), ENTER)
            review = removed.screen_containing("remove upstream review")
            self.assertIn("[d] Remove", removed.screen_containing("/ Upstream repositories"))
            self.assertIn("Upstream: authors", review)
            self.assertIn("its Candidates", review)
            code, listed = _cli("maintain", "upstream", "list")
            self.assertEqual(code, 0, listed)
            self.assertNotIn("authors", listed)
            code, listed = _cli("consume", "registry", "list")
            self.assertEqual(code, 0, listed)
            self.assertIn("company", listed)

            added = self._shell(
                home,
                registry,
                ENTER,
                ENTER,
                draft=SourceDraft("authors", "source-local", str(author), ""),
            )
            self.assertTrue(added.screen_containing("upstream authors added"), added.last)
            before = _git(registry, "rev-parse", "HEAD")
            self._shell(home, registry, *(DOWN,) * 8, ENTER, ENTER, ord("s"), ENTER)
            walked = self._shell(
                home, registry, *(DOWN,) * 8, ENTER, DOWN, ENTER, ENTER, ord("d"), *(ENTER,) * 9
            )
            self.assertNotEqual(_git(registry, "rev-parse", "HEAD"), before, walked.last)


if __name__ == "__main__":  # pragma: no cover - unittest entry point
    unittest.main()
