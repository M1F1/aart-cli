"""Pure generation of the runtime projection: the launcher an installed artifact is started by.

The projection is derived, never authored. It comes from the artifact's own environment, its launch
contract and its bound inputs, and it exists so that nothing else has to be present at run time --
not AART, not a package installer, not a network. A harness records one path and executes it.

Three rules decide the shape of the file. A secret is never written: the script holds the command
that asks the provider for it, and the value exists only inside the launched process. A
configuration value is not written either: it lives in the configuration file of the harness that
started the launcher, beside the artifact (D-264), and is read line by line with `read -r`, so it is
text in a variable and never a word the shell interprets. Everything the script does hold -- paths,
argument names -- is quoted, once, by the domain's quoter, and never concatenated by hand.

Configuration is per harness, and the launcher is shared, so a launcher that reads configuration is
started with one argument: the harness that started it. Each harness registration passes its own
name. A launcher for an artifact with no configuration takes no argument and reads no file.

An artifact that keeps its own sign-in (§219) is the one exception to "one argument": its launcher
always takes the harness, configured or not, and passes every further argument on to the entry
point after the declared ones, so `launch.sh <harness> login` signs in through the very interpreter,
entry file and environment the harness starts the server with.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from aart_cli.domain.configuration_files import (
    CONFIGURATION_DIRECTORY,
    CONFIGURATION_FILE_INVALID,
    CONFIGURATION_SUFFIX,
    ConfigurationFileRecord,
    configuration_file_path,
    render_configuration_file,
)
from aart_cli.domain.credentials import CredentialReference
from aart_cli.domain.diagnostics import Diagnostic, DiagnosticCode, Severity
from aart_cli.domain.identifiers import InputId, ObjectDigest
from aart_cli.domain.inputs import (
    BoundInput,
    BoundInputs,
    CliArgumentBinding,
    ConfigInput,
    EnvironmentBinding,
    FileBinding,
    RuntimeInput,
    SecretInput,
    SecretProviderReference,
    StdinBinding,
)
from aart_cli.domain.launch import LaunchContract, launcher_path, shell_quote
from aart_cli.domain.python_runtime import ArtifactEnvironment
from aart_cli.domain.result import Err, Ok, Result
from aart_cli.protocol.hashing import sha256_bytes

LAUNCHER_BINDING_UNSUPPORTED = DiagnosticCode("launcher-binding-unsupported")
LAUNCHER_INVALID = DiagnosticCode("launcher-invalid")
LAUNCHER_PROVIDER_UNRESOLVABLE = DiagnosticCode("launcher-provider-unresolvable")
LAUNCHER_TRANSPORT_CONFLICT = DiagnosticCode("launcher-transport-conflict")
#: The provider's resolution command does not name the service anywhere, so this launcher cannot
#: parameterise it by harness. Refused: one fixed address for every harness is the defect (D-354).

# Distinct enough to tell apart in a harness log: the environment is missing versus the provider
# would not answer. Both are ordinary repair cases, and neither is the artifact failing.
MISSING_ENVIRONMENT_STATUS = 78
UNRESOLVED_CREDENTIAL_STATUS = 77
MISSING_CONFIGURATION_STATUS = 76

_SECRET_VARIABLE_PREFIX = "AART_CLI_SECRET_"
_CONFIG_VARIABLE_PREFIX = "AART_CLI_CONFIG_"

#: The variable the launcher validates as a canonical slug before it composes anything from it.
_HARNESS_VARIABLE = "AART_CLI_HARNESS"


class CredentialResolutionPort(Protocol):
    """A provider that can say how a reference is read, without reading it here."""

    provider: str

    def resolution_argv(self, reference: CredentialReference) -> tuple[str, ...]: ...


@dataclass(frozen=True, slots=True)
class RuntimeProjection:
    """One generated file and the command a harness records to start the artifact."""

    path: str
    content: str
    digest: ObjectDigest
    executable: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.path, str) or not self.path.startswith("/"):
            raise ValueError("a runtime projection is written to an absolute path")
        if not isinstance(self.content, str) or not self.content:
            raise ValueError("a runtime projection has content")

    @property
    def command(self) -> str:
        return self.path


@dataclass(frozen=True, slots=True)
class ConfigurationProjection:
    """One harness's configuration file for one installed artifact, with the digest it must have."""

    harness: str
    path: str
    content: str
    digest: ObjectDigest

    def __post_init__(self) -> None:
        # The record's own checks: a harness slug, and the path of that harness's file.
        ConfigurationFileRecord(self.harness, self.path, self.digest)
        if not isinstance(self.content, str) or not self.content:
            raise ValueError("a configuration projection has content")

    @property
    def record(self) -> ConfigurationFileRecord:
        return ConfigurationFileRecord(self.harness, self.path, self.digest)


def configuration_projection(
    environment: ArtifactEnvironment, harness: str, values: tuple[tuple[InputId, str], ...]
) -> Result[ConfigurationProjection]:
    """The file `harness` reads `values` from. Pure; a value unfit for the file is refused here."""

    try:
        content = render_configuration_file(environment.artifact, harness, values)
        return Ok(
            ConfigurationProjection(
                harness,
                configuration_file_path(environment.root, harness),
                content,
                sha256_bytes(content.encode("utf-8")),
            )
        )
    except ValueError as error:
        return _error(CONFIGURATION_FILE_INVALID, f"{environment.artifact}: {error}")


def _error(code: DiagnosticCode, message: str) -> Err:
    return Err((Diagnostic(code, Severity.ERROR, message),))


def _secret_variable(bound: BoundInput) -> str:
    return _SECRET_VARIABLE_PREFIX + bound.input.id.value.upper().replace("-", "_")


def _config_variable(item: ConfigInput) -> str:
    return _CONFIG_VARIABLE_PREFIX + item.id.value.upper().replace("-", "_")


def launcher_reads(content: str, input_id: InputId) -> bool:
    """Whether a launcher's text reads `input_id` from the configuration file (D-550)."""

    variable = _CONFIG_VARIABLE_PREFIX + input_id.value.upper().replace("-", "_")
    return f"{variable}=" in content


def _harness_preamble(environment: ArtifactEnvironment, *, forwards: bool = False) -> list[str]:
    """Take the harness this launcher was started with, and refuse anything that is not one.

    Everything composed from it afterwards -- the configuration file it reads and the credential
    item it asks the provider for -- is composed from a value already held to a canonical slug, so
    neither a path nor a shell expression can reach either. A forwarding launcher then shifts it
    off, so what remains is exactly what the entry point is given (§219).
    """

    artifact = shell_quote(environment.artifact)
    return [
        f'{_HARNESS_VARIABLE}="${{1-}}"',
        f'case "${_HARNESS_VARIABLE}" in',
        "  ''|*[!a-z0-9-]*)",
        "    printf 'aart: %s was started without the harness it belongs to; "
        f"repair the installation\\n' {artifact} >&2",
        f"    exit {MISSING_CONFIGURATION_STATUS}",
        "    ;;",
        "esac",
        *(("shift",) if forwards else ()),
    ]


def _configuration_reader(environment: ArtifactEnvironment, items: list[ConfigInput]) -> list[str]:
    """Read each configured value from the starting harness's file, or stop saying which is missing.

    Nothing read is evaluated: `IFS= read -r` keeps the line exactly, a `case` pattern matches the
    literal input id, and the value is taken with a prefix removal into a variable that is only ever
    expanded inside double quotes.
    """

    artifact = shell_quote(environment.artifact)
    directory = shell_quote(f"{environment.root}/{CONFIGURATION_DIRECTORY}/")
    status = MISSING_CONFIGURATION_STATUS
    lines = [
        f'AART_CLI_CONFIGURATION={directory}"${_HARNESS_VARIABLE}"'
        f"{shell_quote(CONFIGURATION_SUFFIX)}",
        'if [ ! -r "$AART_CLI_CONFIGURATION" ]; then',
        "  printf 'aart: %s has no configuration for %s; set it in AART under User variables "
        f'and credentials\\n\' {artifact} "${_HARNESS_VARIABLE}" >&2',
        f"  exit {status}",
        "fi",
    ]
    for item in items:
        variable = _config_variable(item)
        lines.append(f"{variable}=")
    lines.append('while IFS= read -r aart_line || [ -n "$aart_line" ]; do')
    lines.append('  case "$aart_line" in')
    for item in items:
        identifier = item.id.value
        variable = _config_variable(item)
        lines.extend(
            [
                f"    {shell_quote(identifier + '=')}*)",
                f'      if [ -n "${variable}" ]; then',
                f"        printf 'aart: %s sets %s twice in %s\\n' {artifact} "
                f'{shell_quote(identifier)} "$AART_CLI_CONFIGURATION" >&2',
                f"        exit {status}",
                "      fi",
                f'      {variable}="${{aart_line#{identifier}=}}"',
                "      ;;",
            ]
        )
    lines.extend(["  esac", 'done < "$AART_CLI_CONFIGURATION"'])
    for item in items:
        if not item.required:
            # An optional input left empty, or absent from the file, is not passed on: the one
            # rule for an empty value (D-550).
            continue
        variable = _config_variable(item)
        lines.extend(
            [
                f'if [ -z "${variable}" ]; then',
                f"  printf 'aart: %s has no value for %s in %s\\n' {artifact} "
                f'{shell_quote(item.id.value)} "$AART_CLI_CONFIGURATION" >&2',
                f"  exit {status}",
                "fi",
            ]
        )
    return lines


def _resolution_argv(
    source: SecretProviderReference,
    resolvers: tuple[CredentialResolutionPort, ...],
) -> tuple[str, ...] | None:
    for resolver in resolvers:
        if resolver.provider == source.provider.provider:
            return tuple(resolver.resolution_argv(source.reference))
    return None


def generate_launcher(
    environment: ArtifactEnvironment,
    contract: LaunchContract,
    bound: BoundInputs,
    *,
    declared: tuple[RuntimeInput, ...] = (),
    resolvers: tuple[CredentialResolutionPort, ...] = (),
) -> Result[RuntimeProjection]:
    """Derive the launcher for one installed artifact. Pure: nothing here touches a filesystem.

    One launcher, one installation, one credential item. It was briefly otherwise: while a
    placement spanned every harness it registered with, one launcher had to compose its item from
    the harness it was started with (D-355). §169.3 makes each harness its own installation with
    its own tree and its own launcher, so the address is concrete again and nothing is composed at
    run time.

    The launcher reads every `kind: config` input the artifact `declared`, not only those that held
    a value at install (D-550), so a value written later reaches the server on its next start. An
    optional input that is empty or absent from the file is not passed on at all. Without
    `declared`, the bound inputs are what is declared.
    """

    if (
        not isinstance(environment, ArtifactEnvironment)
        or not isinstance(contract, LaunchContract)
        or not isinstance(bound, BoundInputs)
    ):
        return _error(LAUNCHER_INVALID, "launcher generation needs an environment and a contract")
    sources = {item.input.id: item for item in bound.inputs}
    named = {item.id for item in declared}
    ordered: list[RuntimeInput] = [
        *declared,
        *(item.input for item in bound.inputs if item.input.id not in named),
    ]
    taken = {
        item.binding.variable for item in ordered if isinstance(item.binding, EnvironmentBinding)
    }
    exports: list[str] = []
    assignments: list[str] = []
    optional_arguments: list[tuple[str, str]] = []
    arguments: list[str] = [shell_quote(argument) for argument in contract.arguments]
    configured = [item for item in ordered if isinstance(item, ConfigInput)]
    for config in configured:
        if _config_variable(config) in taken:
            return _error(
                LAUNCHER_INVALID,
                f"input {config.id} needs the shell variable {_config_variable(config)}, which "
                "another input already binds to the environment",
            )

    for declaration in ordered:
        binding = declaration.binding
        if isinstance(binding, StdinBinding):
            return _error(
                LAUNCHER_TRANSPORT_CONFLICT,
                f"input {declaration.id} binds to stdin, which the "
                f"{contract.transport.value} transport already uses",
            )
        if isinstance(binding, FileBinding):
            return _error(
                LAUNCHER_BINDING_UNSUPPORTED,
                f"input {declaration.id} binds to a file, which a generated launcher does not "
                "write; bind it to the environment or an argument instead",
            )

        if isinstance(declaration, ConfigInput):
            variable = _config_variable(declaration)
            value = f'"${variable}"'
            if isinstance(binding, EnvironmentBinding):
                if declaration.required:
                    assignments.append(f"{binding.variable}={value}")
                else:
                    assignments.append(
                        f'if [ -n "${variable}" ]; then {binding.variable}={value}; fi'
                    )
                exports.append(f"export {binding.variable}")
            elif isinstance(binding, CliArgumentBinding):
                if declaration.required:
                    arguments.extend([shell_quote(binding.argument), value])
                else:
                    optional_arguments.append((shell_quote(binding.argument), variable))
            else:
                return _error(
                    LAUNCHER_BINDING_UNSUPPORTED,
                    f"input {declaration.id} uses a binding this launcher cannot render",
                )
            continue

        item = sources.get(declaration.id)
        if item is None or not isinstance(item.source, SecretProviderReference):
            # A secret nobody bound has no provider item to ask for.
            continue
        argv = _resolution_argv(item.source, resolvers)
        if argv is None:
            return _error(
                LAUNCHER_PROVIDER_UNRESOLVABLE,
                f"no interpreter can resolve {item.source.provider.provider} at launch, so "
                f"input {item.input.id} would have no value",
            )
        if not isinstance(binding, (EnvironmentBinding, CliArgumentBinding)):
            return _error(
                LAUNCHER_BINDING_UNSUPPORTED,
                f"input {item.input.id} uses a binding this launcher cannot render",
            )
        variable = (
            binding.variable if isinstance(binding, EnvironmentBinding) else _secret_variable(item)
        )
        if not isinstance(binding, EnvironmentBinding) and variable in taken:
            return _error(
                LAUNCHER_INVALID,
                f"input {item.input.id} needs the shell variable {variable}, which another "
                "input already binds to the environment",
            )
        unreadable = f"aart: could not read {item.source.reference} from its provider"
        said = f"'%s\\n' {shell_quote(unreadable)}"
        command = " ".join(shell_quote(part) for part in argv)
        assignments.append(
            f'if ! {variable}="$({command})"; then\n'
            f"  printf {said} >&2\n"
            f"  exit {UNRESOLVED_CREDENTIAL_STATUS}\n"
            "fi"
        )
        if isinstance(binding, EnvironmentBinding):
            exports.append(f"export {variable}")
        else:
            arguments.extend([shell_quote(binding.argument), f'"${variable}"'])

    # An optional argument goes in front of what the entry point is given. The harness this
    # launcher was started with is not needed after the file is read, so it is shifted off first.
    if optional_arguments:
        if not contract.forwards_arguments:
            assignments.append("shift")
        assignments.extend(
            f'if [ -n "${variable}" ]; then set -- {argument} "${variable}" "$@"; fi'
            for argument, variable in reversed(optional_arguments)
        )
    # A forwarding launcher always takes the harness first, configured or not, so the arguments
    # after it are the entry point's whichever harness or test started it (§219).
    preamble = (
        _harness_preamble(environment, forwards=contract.forwards_arguments)
        if configured or contract.forwards_arguments
        else []
    )
    reader = _configuration_reader(environment, configured) if configured else []
    content = _render(
        environment,
        contract,
        preamble + reader + assignments,
        exports,
        arguments,
        rest=contract.forwards_arguments or bool(optional_arguments),
    )
    try:
        return Ok(
            RuntimeProjection(
                launcher_path(environment), content, sha256_bytes(content.encode("utf-8"))
            )
        )
    except ValueError as error:
        return _error(LAUNCHER_INVALID, f"generated launcher is invalid: {error}")


def regenerate_launcher(
    environment: ArtifactEnvironment,
    contract: LaunchContract,
    declared: tuple[RuntimeInput, ...],
    credentials: tuple[CredentialReference, ...],
    *,
    resolvers: tuple[CredentialResolutionPort, ...] = (),
) -> Result[RuntimeProjection]:
    """The launcher an installation would be given today, from what its receipt records (D-550).

    The credential items an installation holds are its receipt's; each is bound to the secret input
    of the same name. Configuration values are not part of a launcher, so none are needed.
    """

    secrets = {item.id: item for item in declared if isinstance(item, SecretInput)}
    try:
        bound = BoundInputs(
            tuple(
                BoundInput(
                    secrets[reference.input],
                    SecretProviderReference(reference.input, reference.provider),
                )
                for reference in credentials
                if reference.input in secrets
            )
        )
    except ValueError as error:
        return _error(LAUNCHER_INVALID, f"the installation's inputs cannot be bound: {error}")
    return generate_launcher(environment, contract, bound, declared=declared, resolvers=resolvers)


def _render(
    environment: ArtifactEnvironment,
    contract: LaunchContract,
    assignments: list[str],
    exports: list[str],
    arguments: list[str],
    *,
    rest: bool,
) -> str:
    interpreter = shell_quote(environment.interpreter)
    entrypoint = shell_quote(environment.payload_path(contract.entrypoint))
    missing = shell_quote(
        f"aart: {environment.artifact} has no runtime environment; repair the installation"
    )
    lines = [
        "#!/bin/sh",
        f"# Generated by AART for {environment.artifact}. Do not edit: repairing or updating this",
        "# artifact rewrites this file. It is a projection of the installation, not its source.",
        "# It holds no secret and no configuration value: secrets are read from their provider and",
        "# configuration from the starting harness's file under config/ when this script runs.",
        "set -eu",
        "",
        f"AART_CLI_INTERPRETER={interpreter}",
        f"AART_CLI_ENTRYPOINT={entrypoint}",
        "",
        'if [ ! -x "$AART_CLI_INTERPRETER" ]; then',
        f"  printf '%s\\n' {missing} >&2",
        f"  exit {MISSING_ENVIRONMENT_STATUS}",
        "fi",
    ]
    if assignments:
        lines.extend(["", *assignments])
    if exports:
        lines.extend(["", *exports])
    invocation = [
        'exec "$AART_CLI_INTERPRETER" "$AART_CLI_ENTRYPOINT"',
        *arguments,
        *(('"$@"',) if rest else ()),
    ]
    lines.extend(["", " ".join(invocation), ""])
    return "\n".join(lines)
