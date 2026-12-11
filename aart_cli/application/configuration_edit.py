"""Pure planning for changing ordinary per-harness configuration files.

The caller supplies the bytes it read.  This module validates the reviewed baseline, replaces one
declared input in exactly the chosen files, and returns the receipt/component projection needed by
the shared lifecycle planner.  It performs no filesystem I/O and never returns a diagnostic that
echoes the proposed value.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from aart_cli.domain.configuration_files import (
    ConfigurationFileRecord,
    configuration_value_problem,
    parse_configuration_file,
    render_configuration_file,
)
from aart_cli.domain.diagnostics import Diagnostic, DiagnosticCode, Severity
from aart_cli.domain.effects import WriteFile
from aart_cli.domain.identifiers import InputId, ObjectDigest
from aart_cli.domain.inputs import (
    InputChoices,
    InputValidation,
    normalize_config_value,
    validate_config_value,
)
from aart_cli.domain.receipts import InstallationReceipt
from aart_cli.domain.reconciliation import Component, ComponentId, DesiredComponent
from aart_cli.domain.result import Err, Ok, Result
from aart_cli.protocol.hashing import sha256_bytes

__all__ = [
    "CONFIGURATION_EDIT_INVALID",
    "ConfigurationEdit",
    "EditedConfigurationFile",
    "EditedLauncher",
    "plan_configuration_edit",
]

CONFIGURATION_EDIT_INVALID = DiagnosticCode("configuration-edit-invalid")


def _error(message: str) -> Err:
    return Err((Diagnostic(CONFIGURATION_EDIT_INVALID, Severity.ERROR, message),))


@dataclass(frozen=True, slots=True)
class EditedConfigurationFile:
    """One old record and the new bytes/record that replace it."""

    previous: ConfigurationFileRecord
    updated: ConfigurationFileRecord
    content: bytes

    def __post_init__(self) -> None:
        if (
            not isinstance(self.previous, ConfigurationFileRecord)
            or not isinstance(self.updated, ConfigurationFileRecord)
            or self.previous.harness != self.updated.harness
            or self.previous.path != self.updated.path
            or not isinstance(self.content, bytes)
            or sha256_bytes(self.content) != self.updated.digest
        ):
            raise ValueError("an edited configuration file is invalid")

    @property
    def harness(self) -> str:
        return self.updated.harness


@dataclass(frozen=True, slots=True)
class EditedLauncher:
    """A launcher that did not read the edited input, and the one that does (D-550)."""

    path: str
    previous: ObjectDigest
    updated: ObjectDigest
    content: bytes

    def __post_init__(self) -> None:
        if (
            not isinstance(self.path, str)
            or not self.path.startswith("/")
            or not isinstance(self.content, bytes)
            or sha256_bytes(self.content) != self.updated
            or self.previous == self.updated
        ):
            raise ValueError("an edited launcher is invalid")


@dataclass(frozen=True, slots=True)
class ConfigurationEdit:
    """The updated receipt and replacements for one reviewed edit.

    The replacements are the chosen harnesses' configuration files and, when the launcher did not
    yet read the input, the launcher (D-550).
    """

    receipt: InstallationReceipt
    replacements: tuple[DesiredComponent, ...]
    files: tuple[EditedConfigurationFile, ...]
    launcher: EditedLauncher | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.receipt, InstallationReceipt)
            or not self.files
            or any(not isinstance(item, EditedConfigurationFile) for item in self.files)
            or len({item.harness for item in self.files}) != len(self.files)
            or len(self.replacements) != len(self.files) + (self.launcher is not None)
            or any(
                item.id.component not in {Component.CONFIGURATION, Component.LAUNCHER}
                or len(item.effects) != 1
                or not isinstance(item.effects[0], WriteFile)
                for item in self.replacements
            )
        ):
            raise ValueError("a configuration edit is invalid")


def plan_configuration_edit(
    receipt: InstallationReceipt,
    *,
    input_id: InputId,
    harnesses: tuple[str, ...],
    value: str,
    current_files: tuple[tuple[str, bytes], ...],
    validation: InputValidation | InputChoices | None = None,
    required: bool = True,
    launcher: tuple[str, bytes] | None = None,
) -> Result[ConfigurationEdit]:
    """Replace ``input_id`` in exactly ``harnesses`` from an unchanged reviewed baseline.

    Any input the artifact declares can be set, whether or not the file holds it yet (D-550). An
    empty ``value`` clears an optional input: its line leaves the file. ``launcher`` is the path
    and text of a launcher that reads the input, offered when the installed one does not.
    """

    if not isinstance(receipt, InstallationReceipt) or not isinstance(input_id, InputId):
        return _error("editing configuration needs an installed runtime artifact and input")
    if not harnesses:
        return _error("choose at least one installed harness")
    if len(set(harnesses)) != len(harnesses):
        return _error("a configuration edit names the same harness more than once")
    if any(not isinstance(item, str) or not item for item in harnesses):
        return _error("a configuration edit contains an invalid harness")
    clearing = value == "" and not required
    if not clearing:
        value = normalize_config_value(validation, value)
    problem = None if clearing else configuration_value_problem(value)
    if problem is not None:
        return _error(f"the new configuration value is invalid: {problem}")
    validation_problem = None if clearing else validate_config_value(validation, value)
    if validation_problem is not None:
        assert validation is not None
        if isinstance(validation, InputChoices):
            # §220 names what was refused: it passed the credential-shape check above.
            return _error(f"{input_id}: {validation_problem}")
        # An author-provided message is reviewed metadata and cannot contain the candidate value.
        # The domain's default URL message can include the candidate host, so keep the fallback
        # structural: rejected input values never become diagnostics, Activity or durable state.
        reason = (
            validation.message
            if validation.message
            else f"it does not satisfy the declared {validation.kind} rule"
        )
        return _error(f"the new configuration value is invalid: {reason}")
    if (
        not isinstance(current_files, tuple)
        or len({item[0] for item in current_files if isinstance(item, tuple) and len(item) == 2})
        != len(current_files)
        or any(
            not isinstance(item, tuple)
            or len(item) != 2
            or not isinstance(item[0], str)
            or not isinstance(item[1], bytes)
            for item in current_files
        )
    ):
        return _error("the current configuration-file reading is invalid")

    records = {item.harness: item for item in receipt.configuration_files}
    stale = sorted(set(harnesses) - set(records))
    if stale:
        return _error(
            "the chosen harnesses are not installed for this artifact: " + ", ".join(stale)
        )
    content_by_harness = dict(current_files)
    missing_readings = sorted(set(harnesses) - set(content_by_harness))
    if missing_readings:
        return _error(
            "the chosen configuration files could not be read: " + ", ".join(missing_readings)
        )

    edited: list[EditedConfigurationFile] = []
    replacements: list[DesiredComponent] = []
    updated_records = dict(records)
    for harness in harnesses:
        previous = records[harness]
        content = content_by_harness[harness]
        if sha256_bytes(content) != previous.digest:
            return _error(
                f"{harness}'s configuration changed outside AART; inspect it before editing"
            )
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            return _error(f"{harness}'s configuration is not valid UTF-8 text")
        parsed = parse_configuration_file(text)
        if isinstance(parsed, Err):
            return _error(f"{harness}'s configuration is not in AART's supported format")
        values = dict(parsed.value)
        if clearing:
            values.pop(input_id, None)
        else:
            values[input_id] = value
        rendered = render_configuration_file(
            receipt.artifact,
            harness,
            tuple(values.items()),
        ).encode("utf-8")
        digest = sha256_bytes(rendered)
        if digest == previous.digest:
            return _error(f"{harness} already has that configuration value")
        updated = ConfigurationFileRecord(harness, previous.path, digest)
        file = EditedConfigurationFile(previous, updated, rendered)
        edited.append(file)
        updated_records[harness] = updated
        replacements.append(
            DesiredComponent(
                ComponentId(Component.CONFIGURATION, harness),
                (WriteFile(updated.path, str(updated.digest), False),),
            )
        )

    rewritten: EditedLauncher | None = None
    updated_receipt = replace(receipt, configuration_files=tuple(updated_records.values()))
    if launcher is not None:
        path, launcher_content = launcher
        digest = sha256_bytes(launcher_content)
        if path != receipt.launcher or digest == receipt.launcher_digest:
            return _error("the launcher offered for this edit is not a different launcher")
        rewritten = EditedLauncher(path, receipt.launcher_digest, digest, launcher_content)
        replacements.append(
            DesiredComponent(
                ComponentId(Component.LAUNCHER),
                (WriteFile(path, str(digest), True),),
            )
        )
        updated_receipt = replace(updated_receipt, launcher_digest=digest)

    try:
        return Ok(ConfigurationEdit(updated_receipt, tuple(replacements), tuple(edited), rewritten))
    except ValueError as error:
        return _error(f"the configuration edit cannot be planned: {error}")
