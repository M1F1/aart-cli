from __future__ import annotations

import unittest

from aart_cli.application.consumer_views import SETTING_ROWS
from tests.consumer_shell_test import DOWN
from tests.settings_navigation import down_to_setting, settings_row_labels


class SettingsNavigationTest(unittest.TestCase):
    def test_rows_are_drawn_in_the_order_the_cursor_walks_them(self) -> None:
        self.assertEqual(len(settings_row_labels()), len(SETTING_ROWS))

    def test_a_row_is_reached_by_its_label(self) -> None:
        self.assertEqual(down_to_setting("Detail level"), ())
        self.assertEqual(
            down_to_setting("Registry Maintainer Mode"),
            (DOWN,) * SETTING_ROWS.index("maintainer-mode"),
        )
        self.assertEqual(
            down_to_setting("Update aart-cli automatically"),
            (DOWN,) * SETTING_ROWS.index("auto-update"),
        )

    def test_an_unknown_label_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            down_to_setting("No such row")


if __name__ == "__main__":
    unittest.main()
