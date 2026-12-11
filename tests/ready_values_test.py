"""Ready's list of configuration values that are not the default (D-554, D-555)."""

from __future__ import annotations

from unittest import TestCase

from aart_cli.application.consumer_ui import InstallationConfigDraft, InstallationConfigField
from aart_cli.domain.inputs import SKIPPED_INPUT
from aart_cli.tui_consumer import _values_block


def _draft(*pairs: tuple[str, str]) -> InstallationConfigDraft:
    return InstallationConfigDraft(
        tuple(
            InstallationConfigField(name, value, default="organizations") for name, value in pairs
        )
    )


class ReadyValuesTest(TestCase):
    def test_a_value_set_later_is_not_listed(self) -> None:
        draft = _draft(("github-org", SKIPPED_INPUT), ("tenant", "contoso.com"))

        self.assertEqual(draft.non_default, (("tenant", "contoso.com"),))

    def test_only_values_set_later_make_no_section(self) -> None:
        self.assertEqual(_values_block(_draft(("github-org", SKIPPED_INPUT))), ())

    def test_the_heading_is_a_bullet_with_the_values_indented_under_it(self) -> None:
        block = _values_block(_draft(("tenant", "contoso.com"), ("region", "eu")))

        self.assertEqual(
            [line for line in block if line],
            [
                "- configuration values that are not the default",
                "  - tenant = contoso.com",
                "  - region = eu",
            ],
        )
