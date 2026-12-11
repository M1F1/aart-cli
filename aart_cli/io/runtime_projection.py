"""The interpreter that writes a generated launcher into the artifact's own directory.

Two things happen here that the pure generator cannot do and must not be trusted to have done.
The path is checked against the artifact that owns it, so a projection built for one artifact
cannot be written over another's; and the file is read back and re-digested after the write, so
what the harness will execute is the same bytes that were reviewed rather than the bytes somebody
meant to write.
"""

from __future__ import annotations

import glob
import importlib
import os
from dataclasses import dataclass
from importlib import metadata
from typing import Protocol

from aart_cli.application.installation_verification import (
    DeliveryObservation,
    InstallationObservation,
    MergeObservation,
    PlacementObservation,
    SettingsObservation,
    settings_entry_digest,
)
from aart_cli.application.runtime_projection import RuntimeProjection
from aart_cli.domain.diagnostics import Diagnostic, DiagnosticCode, Severity
from aart_cli.domain.effects import DeliveryKind
from aart_cli.domain.harness import McpRegistration, settings_syntax, sibling_settings_paths
from aart_cli.domain.hooks import PLUGIN_INDEX, PluginEntry, plugin_index, settings_entry_at
from aart_cli.domain.identifiers import ObjectDigest
from aart_cli.domain.managed_blocks import managed_block_body
from aart_cli.domain.python_runtime import (
    ArtifactEnvironment,
    missing_distributions,
    normalize_distribution,
    requirement_distribution,
    requirements_distributions,
)
from aart_cli.domain.receipts import (
    ArtifactDelivery,
    ArtifactMerge,
    ArtifactSettingsEntry,
    InstallationReceipt,
    PlacedArtifactReceipt,
)
from aart_cli.domain.result import Err, Ok, Result
from aart_cli.domain.settings_text import parse_settings_text
from aart_cli.io.fs import write_atomic
from aart_cli.protocol.hashing import (
    directory_entry,
    file_entry,
    sha256_bytes,
    tree_digest,
)
from aart_cli.protocol.paths import SafeRelativePath, parse_relative_path

PROJECTION_REFUSED = DiagnosticCode("projection-refused")
PROJECTION_FAILED = DiagnosticCode("projection-failed")
PROJECTION_CORRUPTED = DiagnosticCode("projection-corrupted")

_LAUNCHER_MODE = 0o700


@dataclass(frozen=True, slots=True)
class ProjectionReceipt:
    """The launcher that now exists on disk, and the digest of what it actually contains."""

    path: str
    digest: ObjectDigest
    changed: bool


class ProjectionWriterPort(Protocol):
    def write(self, projection: RuntimeProjection) -> Result[ProjectionReceipt]: ...


def _error(code: DiagnosticCode, message: str) -> Err:
    return Err((Diagnostic(code, Severity.ERROR, message),))


class LocalProjectionWriter:
    """Writes launchers for exactly one artifact."""

    def __init__(self, environment: ArtifactEnvironment) -> None:
        if not isinstance(environment, ArtifactEnvironment):
            raise ValueError("a projection writer belongs to one artifact environment")
        self._environment = environment

    def write(self, projection: RuntimeProjection) -> Result[ProjectionReceipt]:
        if not isinstance(projection, RuntimeProjection):
            return _error(PROJECTION_REFUSED, "a projection is required")
        if not self._environment.owns(projection.path):
            return _error(
                PROJECTION_REFUSED,
                f"{projection.path} is outside {self._environment.artifact}; "
                "a launcher is only ever written inside the artifact that runs it",
            )

        content = projection.content.encode("utf-8")
        existing: bytes | bool = False
        try:
            if os.path.exists(projection.path):
                with open(projection.path, "rb") as handle:
                    existing = handle.read()
        except OSError as error:
            return _error(PROJECTION_FAILED, f"cannot read {projection.path}: {error.strerror}")
        if existing == content and os.access(projection.path, os.X_OK):
            return Ok(ProjectionReceipt(projection.path, projection.digest, changed=False))

        try:
            write_atomic(projection.path, content)
            os.chmod(projection.path, _LAUNCHER_MODE if projection.executable else 0o600)
            with open(projection.path, "rb") as handle:
                written = handle.read()
        except OSError as error:
            return _error(PROJECTION_FAILED, f"cannot write {projection.path}: {error.strerror}")

        digest = sha256_bytes(written)
        if str(digest) != str(projection.digest):
            return _error(
                PROJECTION_CORRUPTED,
                f"{projection.path} does not hold what was planned; expected "
                f"{projection.digest} and found {digest}",
            )
        return Ok(ProjectionReceipt(projection.path, digest, changed=True))


def _declared_in_pyproject(text: str) -> tuple[str, ...] | None:
    """The project and every unconditional dependency `pyproject.toml` declares, or None."""

    try:
        tomllib = importlib.import_module("tomllib")
    except ImportError:  # Python 3.10 has no TOML reader, and nothing is guessed in its place.
        return None
    try:
        project = tomllib.loads(text).get("project")
    except ValueError:  # TOMLDecodeError is a ValueError.
        return None
    if not isinstance(project, dict) or "dependencies" in project.get("dynamic", ()):
        return None
    name = project.get("name")
    entries = project.get("dependencies", [])
    if not isinstance(name, str) or not isinstance(entries, list):
        return None
    names = {normalize_distribution(name)}
    for entry in entries:
        found = requirement_distribution(entry) if isinstance(entry, str) else None
        if found is None:
            return None
        if found:
            names.add(found)
    return tuple(sorted(names))


def _missing_distributions(
    receipt: InstallationReceipt,
) -> tuple[str, ...] | None:
    """Which declared distributions the environment lacks, read from its own site-packages (§217).

    Read from the files, not by running the environment's interpreter: listing distributions
    imports nothing, so a broken package cannot make the check fail, and doctor stays quick.
    """

    if receipt.dependencies is None:
        return None
    descriptor, kind, _installer = receipt.dependencies
    try:
        with open(descriptor, encoding="utf-8") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError):
        return None
    declared = (
        requirements_distributions(text) if kind == "requirements" else _declared_in_pyproject(text)
    )
    if declared is None:
        return None
    environment = ArtifactEnvironment(receipt.artifact, receipt.root).environment
    paths = [
        *glob.glob(os.path.join(glob.escape(environment), "lib", "python*", "site-packages")),
        *glob.glob(os.path.join(glob.escape(environment), "Lib", "site-packages")),
    ]
    if not paths:
        return declared
    installed = (
        item.metadata["Name"]
        for item in metadata.distributions(path=paths)
        if item.metadata and item.metadata["Name"]
    )
    return missing_distributions(declared, installed)


def observe_installation(
    receipt: InstallationReceipt,
    *,
    registry: object | None = None,
) -> InstallationObservation:
    """Measure what `receipt` claims, on this machine, right now.

    Every failure to measure is reported as a fact rather than raised. A launcher that cannot be
    read is not a launcher that matches, and saying so is the point of verifying.
    """

    if not isinstance(receipt, InstallationReceipt):
        raise ValueError("observing an installation needs a receipt")

    present = os.path.isfile(receipt.launcher)
    digest: ObjectDigest | None = None
    if present:
        try:
            with open(receipt.launcher, "rb") as handle:
                digest = sha256_bytes(handle.read())
        except OSError:
            digest = None

    commands: list[tuple[str, str, str | None]] = []
    arguments: list[tuple[str, str, tuple[str, ...] | None]] = []
    for registration in receipt.registrations:
        harness, server = registration.target.harness, registration.server
        command: str | None = None
        if registry is not None:
            command = _observed_command(registry, registration)
            if command is not None:
                arguments.append((harness, server, _observed_arguments(registry, registration)))
        commands.append((harness, server, command))

    configuration: list[tuple[str, bool, ObjectDigest | None]] = []
    for record in receipt.configuration_files:
        held = os.path.isfile(record.path)
        measured: ObjectDigest | None = None
        if held:
            try:
                with open(record.path, "rb") as handle:
                    measured = sha256_bytes(handle.read())
            except OSError:
                measured = None
        configuration.append((record.harness, held, measured))

    interpreter = os.access(receipt.interpreter, os.X_OK)
    return InstallationObservation(
        configuration_files=tuple(configuration),
        payload_present=os.path.isdir(ArtifactEnvironment(receipt.artifact, receipt.root).payload),
        launcher_present=present,
        launcher_executable=present and os.access(receipt.launcher, os.X_OK),
        launcher_digest=digest,
        interpreter_present=interpreter,
        registered_commands=tuple(commands),
        registered_arguments=tuple(arguments),
        missing_distributions=_missing_distributions(receipt) if interpreter else None,
    )


def observe_placement(receipt: PlacedArtifactReceipt) -> PlacementObservation:
    """Measure what `receipt` claims about an artifact a harness reads, right now.

    Every failure to measure is reported as a fact rather than raised, and reported as its own
    fact: a destination that could not be read comes back present with no digest, which is not the
    same answer as one that is not there.
    """

    if not isinstance(receipt, PlacedArtifactReceipt):
        raise ValueError("observing a placement needs a placed artifact receipt")

    observed = []
    for delivery in receipt.deliveries:
        present = os.path.lexists(delivery.destination)
        digest = _delivered_digest(delivery) if present else None
        observed.append(DeliveryObservation(delivery.harness, present, digest))
    merged = [
        MergeObservation(merge.harness, body is not None, body)
        for merge, body in ((item, _merged_digest(item)) for item in receipt.merges)
    ]
    entries = [
        SettingsObservation(item.harness, found is not None, found)
        for item, found in ((entry, _entry_digest(entry)) for entry in receipt.settings)
    ]
    payload = (
        ArtifactEnvironment(receipt.artifact, receipt.root).payload
        if receipt.payload is None
        else receipt.payload
    )
    present = os.path.isdir(payload)
    return PlacementObservation(
        payload_present=present,
        # Measured, not merely counted. A payload directory left over from the version being
        # replaced is present and wrong, and an update that read presence as "already correct"
        # would skip the copy and then deliver the old content under the new version's name.
        payload_digest=tree_digest_at(payload) if present else None,
        deliveries=tuple(observed),
        merges=tuple(merged),
        settings=tuple(entries),
    )


def _entry_digest(entry: ArtifactSettingsEntry) -> ObjectDigest | None:
    """How the settings file spells this artifact's entry now, or `None` when it holds none.

    What the file says, not what was written. An entry somebody edited comes back as the edit and
    reads as drift; a file that is unreadable, or not the JSON object the harness expects, comes
    back the same as an entry that is not there. That is weaker than it could be and deliberate for
    the same reason the merged region's measurement is: the write that follows refuses damage by
    name rather than acting on this measurement.
    """

    found = _settings_entry_in(entry.destination, entry)
    if found is None:
        # Only in another file the harness reads (§218): there, and not where it should be, which
        # a repair moves and an uninstall still takes out.
        for sibling in sibling_settings_paths(entry.harness, entry.destination):
            elsewhere = _settings_entry_in(sibling, entry)
            if elsewhere is not None:
                return settings_entry_digest({"entry": elsewhere, "only": sibling})
        return None
    if not _indexed(entry):
        # The entry is there and loads nothing it should: drift, which a repair rewrites (D-521).
        return settings_entry_digest({"entry": found, "index": "missing or changed"})
    for sibling in sibling_settings_paths(entry.harness, entry.destination):
        if _settings_entry_in(sibling, entry) is not None:
            # Also still in another file the harness reads (§218): drift, and the repair that
            # writes the entry again takes it out of there.
            return settings_entry_digest({"entry": found, "also": sibling})
    return settings_entry_digest(found)


def _settings_entry_in(path: str, entry: ArtifactSettingsEntry) -> object | None:
    """How the settings file at `path` spells this entry, or `None` when it holds none."""

    try:
        if not os.path.isfile(path) or os.path.islink(path):
            return None
        with open(path, "r", encoding="utf-8") as handle:
            raw = handle.read()
        document = parse_settings_text(raw, settings_syntax(entry.harness)) if raw.strip() else {}
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    found = settings_entry_at(document, entry.path, entry.entry)
    if isinstance(found, Err):
        return None
    return found.value


def _indexed(entry: ArtifactSettingsEntry) -> bool:
    """Whether a plugin entry naming its tree finds the `index.js` aart-cli wrote there."""

    plugin = entry.entry
    if not isinstance(plugin, PluginEntry) or plugin.module is None:
        return True
    tree = os.path.normpath(os.path.join(os.path.dirname(entry.destination), plugin.reference))
    index = os.path.join(tree, PLUGIN_INDEX)
    try:
        if os.path.islink(index) or not os.path.isfile(index):
            return False
        with open(index, "rb") as handle:
            return handle.read() == plugin_index(plugin).encode("utf-8")
    except OSError:
        return False


def _merged_digest(merge: ArtifactMerge) -> ObjectDigest | None:
    """What this artifact's region of a shared file says now, or `None` when it is not there.

    The region is digested, never the file. Digesting the file would report every note the user
    added to their own `CLAUDE.md` as drift in an artifact that has not changed at all.

    A file nobody could read, and one whose markers are damaged, both come back as `None` -- the
    same answer as a region that is absent. That is weaker than it could be, and deliberate here:
    the merge that follows refuses damage by name rather than acting on this measurement, so
    reporting the region as present-but-unmeasurable would only offer a repair that then refuses.
    """

    try:
        if not os.path.isfile(merge.destination) or os.path.islink(merge.destination):
            return None
        with open(merge.destination, "rb") as handle:
            text = handle.read().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    body = managed_block_body(text, merge.region)
    if isinstance(body, Err) or body.value is None:
        return None
    return sha256_bytes(body.value.encode("utf-8"))


def _delivered_digest(delivery: ArtifactDelivery) -> ObjectDigest | None:
    """What is at the destination now, measured the way the package measured it."""

    if delivery.kind is DeliveryKind.FILE:
        try:
            if not os.path.isfile(delivery.destination):
                return None
            with open(delivery.destination, "rb") as handle:
                return sha256_bytes(handle.read())
        except OSError:
            return None
    return tree_digest_at(delivery.destination)


def tree_digest_at(root: str) -> ObjectDigest | None:
    """Hash the directory at `root` the way a package's payload tree was hashed when it was built.

    The same construction as `_payload_digest`: every file relative to the root, plus an entry for
    each directory holding one. That correspondence is the point -- it is what lets a tree on disk
    be compared against a digest a registry attested, rather than merely checked for existence.
    Anything that cannot be read comes back as `None`, which is "nobody could measure this" and not
    "there is nothing there".
    """

    records = []
    try:
        if not os.path.isdir(root):
            return None
        for current, directories, files in os.walk(root):
            relative = os.path.relpath(current, root)
            for name in sorted(directories):
                path = _relative_entry(relative, name)
                if path is None:
                    return None
                records.append(directory_entry(path))
            for name in sorted(files):
                path = _relative_entry(relative, name)
                if path is None:
                    return None
                target = os.path.join(current, name)
                with open(target, "rb") as handle:
                    content = handle.read()
                records.append(file_entry(path, content, executable=os.access(target, os.X_OK)))
    except OSError:
        return None
    digest = tree_digest(records)
    return None if isinstance(digest, Err) else digest.value


def _relative_entry(directory: str, name: str) -> SafeRelativePath | None:
    joined = name if directory == "." else f"{directory}/{name}"
    parsed = parse_relative_path(joined)
    return None if isinstance(parsed, Err) else parsed.value


def _observed_command(registry: object, registration: McpRegistration) -> str | None:
    """Ask whoever writes this harness's servers what it currently has for one of them.

    Reading the file here instead would mean knowing every harness's format and spelling, and a
    reader that knows only one reports every other harness's correct registration as missing --
    which looks like drift that repair rewrites identically forever.
    """

    return registry.observed_command(registration)  # type: ignore[attr-defined]


def _observed_arguments(registry: object, registration: McpRegistration) -> tuple[str, ...] | None:
    return registry.observed_arguments(registration)  # type: ignore[attr-defined]
