"""Reaching a Settings row by what it says, not by how many rows sit above it."""

from __future__ import annotations

import curses

from aart_cli.application.consumer_views import ConsumerSettings
from aart_cli.tui_consumer import render_settings


def settings_row_labels() -> tuple[str, ...]:
    """The text of each Settings row in drawn order, headings and blank lines left out."""

    return tuple(
        line.strip() for line in render_settings(ConsumerSettings()) if line.startswith("  ")
    )


def down_to_setting(label: str) -> tuple[int, ...]:
    """The Down presses from the first Settings row to the one whose text starts with `label`."""

    labels = settings_row_labels()
    matches = [index for index, text in enumerate(labels) if text.startswith(label)]
    if len(matches) != 1:
        raise ValueError(f"expected one Settings row starting with {label!r}, found {matches}")
    return (curses.KEY_DOWN,) * matches[0]
