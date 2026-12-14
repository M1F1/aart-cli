"""The runtime input algebra: what an executable needs, and how it accepts it.

Three axes stay separate here on purpose. `SecretInput` and `ConfigInput` differ in lifecycle and
persistence; `ProcessBinding` says only how the process receives a value; `InputValueSource` says
only where the value comes from. A `SecretInput` can therefore be delivered on stdin, in a file, in
the environment or on the command line without any of those choices implying where it is stored —
and no combination of them produces a domain value holding the secret itself.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, replace
from enum import IntEnum
from typing import TypeAlias

from aart_cli.redaction import contains_credential_shape, redact_text

from .credentials import (
    CredentialLength,
    CredentialProviderRef,
    CredentialReference,
    credential_provider_to_data,
)
from .identifiers import InputId

__all__ = [
    "SKIPPED_INPUT",
    "is_input_id",
    "BindingExposure",
    "BoundInput",
    "BoundInputs",
    "ChoiceOption",
    "InputChoices",
    "config_value_data",
    "config_value_text",
    "is_default_value",
    "normalize_config_value",
    "CliArgumentBinding",
    "ConfigInput",
    "EnvironmentBinding",
    "FileBinding",
    "InputGuidance",
    "InputId",
    "InputValidation",
    "InputValueSource",
    "ObtainFrom",
    "PersistedConfigValue",
    "PolicyProvidedValue",
    "ProcessBinding",
    "PromptedConfigValue",
    "RuntimeInput",
    "SecretInput",
    "SecretProviderReference",
    "StdinBinding",
    "binding_kind",
    "bound_inputs_to_data",
    "documentation_url",
    "documented",
    "input_to_data",
    "is_skipped_value",
    "validate_config_value",
]

_ID_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
_ENV_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
_ARGUMENT_RE = re.compile(r"^--[a-z0-9]+(?:-[a-z0-9]+)*$")
# Characters a host allow-list must never have to interpret: a backslash or a quote is how a
# lenient parser is talked into reading the authority as something else. DEL joins the control
# characters, which the `<= " "` test covers.
_REFUSED_CHARACTERS = frozenset('\\"<>^`{|}\x7f')
_HOST_CHARACTERS = frozenset("abcdefghijklmnopqrstuvwxyz0123456789-.")
_VALIDATION_KINDS = ("identifier", "pattern", "url")
_MAX_OPTIONS = 32
_MAX_EMPTY_MEANS = 200


def _line(value: object, label: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or any(character in value for character in "\r\n")
    ):
        raise ValueError(f"{label} must be one safe non-empty line")
    return value


def _safe(value: str, label: str) -> str:
    # Registry guidance is reviewed metadata, but a reviewer is not a scanner: refuse anything
    # credential-shaped so approved help can never carry a usable value (INV-161).
    if contains_credential_shape(value):
        raise ValueError(f"{label} must not contain a credential shape")
    # Guidance is written to a real terminal, including the one lent to a credential prompt, so a
    # control or format character is a command to that terminal rather than text. An escape, a C1
    # CSI or a bidi override could repaint, retitle or reorder the words a person is about to act
    # on. None of them is needed to explain an input, so they are refused (D-263).
    if any(unicodedata.category(character) in {"Cc", "Cf", "Cs"} for character in value):
        raise ValueError(f"{label} must not contain terminal control or format characters")
    return value


def is_input_id(value: str) -> bool:
    """Whether `value` is spelled as a declared input id can be."""

    return isinstance(value, str) and _ID_RE.fullmatch(value) is not None


def _input_id(value: object, label: str) -> InputId:
    if not isinstance(value, InputId) or _ID_RE.fullmatch(value.value) is None:
        raise ValueError(f"{label} must be a canonical input id")
    return value


class BindingExposure(IntEnum):
    """How widely the delivered value is observable once the process is running.

    Ordering is the point: a stricter policy caps this, and a plan can say why a binding is
    weaker without the domain having to guess at platform specifics.
    """

    PRIVATE = 0
    OWNED_FILE = 10
    INHERITED_ENVIRONMENT = 20
    PROCESS_TABLE = 30


@dataclass(frozen=True, slots=True)
class CliArgumentBinding:
    """Weakest binding: argv is observable through process inspection on many systems."""

    argument: str
    exposure: BindingExposure = BindingExposure.PROCESS_TABLE

    def __post_init__(self) -> None:
        if _ARGUMENT_RE.fullmatch(_line(self.argument, "cli argument")) is None:
            raise ValueError("cli argument must be a long option")
        if self.exposure is not BindingExposure.PROCESS_TABLE:
            raise ValueError("cli argument exposure is fixed")


@dataclass(frozen=True, slots=True)
class EnvironmentBinding:
    variable: str
    exposure: BindingExposure = BindingExposure.INHERITED_ENVIRONMENT

    def __post_init__(self) -> None:
        if _ENV_RE.fullmatch(_line(self.variable, "environment variable")) is None:
            raise ValueError("environment variable must be a canonical upper-case name")
        if self.exposure is not BindingExposure.INHERITED_ENVIRONMENT:
            raise ValueError("environment exposure is fixed")


@dataclass(frozen=True, slots=True)
class FileBinding:
    path: str
    exposure: BindingExposure = BindingExposure.OWNED_FILE

    def __post_init__(self) -> None:
        _line(self.path, "file binding path")
        if self.exposure is not BindingExposure.OWNED_FILE:
            raise ValueError("file exposure is fixed")


@dataclass(frozen=True, slots=True)
class StdinBinding:
    exposure: BindingExposure = BindingExposure.PRIVATE

    def __post_init__(self) -> None:
        if self.exposure is not BindingExposure.PRIVATE:
            raise ValueError("stdin exposure is fixed")


ProcessBinding: TypeAlias = CliArgumentBinding | EnvironmentBinding | FileBinding | StdinBinding


def binding_kind(binding: ProcessBinding) -> str:
    if isinstance(binding, CliArgumentBinding):
        return "cli-argument"
    if isinstance(binding, EnvironmentBinding):
        return "environment"
    if isinstance(binding, FileBinding):
        return "file"
    return "stdin"


@dataclass(frozen=True, slots=True)
class ObtainFrom:
    """Where or how a value is obtained.

    The label is the instruction and is always present. The URL is optional, because a manually
    issued credential ("ask the platform team") has no self-service page, and inventing one would
    send people somewhere wrong (D-263).
    """

    label: str
    url: str | None = None

    def __post_init__(self) -> None:
        _safe(_line(self.label, "obtain-from label"), "obtain-from label")
        if self.url is None:
            return
        _safe(_line(self.url, "obtain-from url"), "obtain-from url")
        if _url_host(self.url) is None:
            raise ValueError("obtain-from url must be a plain http or https url")


@dataclass(frozen=True, slots=True)
class InputGuidance:
    """Human-facing help. It explains an input; it never decides how one is delivered."""

    label: str
    description: str = ""
    example: str | None = None
    format_hint: str | None = None
    obtain_from: ObtainFrom | None = None
    validation_hint: str = ""
    #: The declaring artifact's documentation (§197). An author does not write it per input: it is
    #: the artifact's `documentation`, attached when the package is read, so every place that
    #: explains an input can point to the page that explains it at length.
    documentation: str | None = None
    #: What leaving a configuration value empty means to the artifact (§220).
    empty_means: str | None = None

    def __post_init__(self) -> None:
        _safe(_line(self.label, "guidance label"), "guidance label")
        for name in ("description", "validation_hint"):
            value = getattr(self, name)
            if not isinstance(value, str) or any(character in value for character in "\r\n"):
                raise ValueError(f"guidance {name} must be one line")
            _safe(value, f"guidance {name}")
        for name in ("example", "format_hint"):
            value = getattr(self, name)
            if value is not None:
                _safe(_line(value, f"guidance {name}"), f"guidance {name}")
        if self.obtain_from is not None and not isinstance(self.obtain_from, ObtainFrom):
            raise ValueError("guidance obtain-from is invalid")
        if self.documentation is not None:
            documentation_url(self.documentation)
        if self.empty_means is not None:
            _safe(_line(self.empty_means, "guidance empty_means"), "guidance empty_means")
            if len(self.empty_means) > _MAX_EMPTY_MEANS:
                raise ValueError(
                    f"guidance empty_means must be at most {_MAX_EMPTY_MEANS} characters"
                )


@dataclass(frozen=True, slots=True)
class InputValidation:
    """The authoritative rule. Guidance may describe it; only this decides."""

    kind: str
    pattern: str | None = None
    allowed_hosts: tuple[str, ...] = ()
    message: str = ""

    def __post_init__(self) -> None:
        if self.kind not in _VALIDATION_KINDS:
            raise ValueError("input validation kind is unsupported")
        if self.kind == "pattern":
            _line(self.pattern, "validation pattern")
            try:
                re.compile(str(self.pattern))
            except re.error as error:
                raise ValueError(f"validation pattern is invalid: {error}") from error
        elif self.pattern is not None:
            raise ValueError("only a pattern validation carries a pattern")
        if self.kind == "url":
            if not self.allowed_hosts:
                raise ValueError("url validation requires at least one allowed host")
        elif self.allowed_hosts:
            raise ValueError("only a url validation carries allowed hosts")
        hosts = tuple(sorted({_line(host, "allowed host").lower() for host in self.allowed_hosts}))
        object.__setattr__(self, "allowed_hosts", hosts)
        if not isinstance(self.message, str) or any(
            character in self.message for character in "\r\n"
        ):
            raise ValueError("validation message must be one line")


@dataclass(frozen=True, slots=True)
class ChoiceOption:
    """One value a person may choose, and the words it is offered in (§220)."""

    value: str
    label: str

    def __post_init__(self) -> None:
        _safe(_line(self.value, "option value"), "option value")
        if "," in self.value:
            raise ValueError("option value must not contain a comma")
        _safe(_line(self.label, "option label"), "option label")


@dataclass(frozen=True, slots=True)
class InputChoices:
    """The closed set a configuration value is made of: one of them, or several comma-joined."""

    multiple: bool
    options: tuple[ChoiceOption, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.multiple, bool):
            raise ValueError("choices multiple must be true or false")
        if (
            not isinstance(self.options, tuple)
            or not 1 <= len(self.options) <= _MAX_OPTIONS
            or any(not isinstance(item, ChoiceOption) for item in self.options)
        ):
            raise ValueError(f"choices take 1 to {_MAX_OPTIONS} options")
        if len(set(self.values)) != len(self.options):
            raise ValueError("option values must be unique")

    @property
    def values(self) -> tuple[str, ...]:
        return tuple(item.value for item in self.options)

    def parts(self, value: str) -> tuple[str, ...]:
        """The options a value names: the whole value, or each comma-separated part of it."""

        if not self.multiple:
            return (value,)
        return tuple(part.strip() for part in value.split(",") if part.strip())


def _url_host(value: str) -> str | None:
    """The lowercase host of a plain http(s) URL, or None when the URL is not plainly one.

    Parsed here rather than with `urllib.parse` for two reasons. `domain` imports no module whose
    package can reach the network, and `urlsplit` is lenient in exactly the places a host allow-list
    is attacked: it accepts userinfo, backslashes and control characters, and different consumers
    then disagree about which host was named. Anything unusual is refused instead of interpreted.
    """

    if not isinstance(value, str) or not value or len(value) > 2048:
        return None
    if any(character in _REFUSED_CHARACTERS or character <= " " for character in value):
        return None
    scheme, separator, rest = value.partition("://")
    if not separator or scheme.lower() not in {"http", "https"}:
        return None
    authority = rest
    for delimiter in ("/", "?", "#"):
        authority = authority.partition(delimiter)[0]
    if not authority or "@" in authority or "[" in authority or "]" in authority:
        return None
    host = authority
    if ":" in authority:
        host, _, port = authority.rpartition(":")
        if not host or not port.isdigit():
            return None
    if not host or host.startswith(".") or host.endswith(".") or ".." in host:
        return None
    if any(character not in _HOST_CHARACTERS for character in host.lower()):
        return None
    return host.lower()


#: What a skipped input is stored as, ordinary or secret, in each installation it belongs to
#: (§172.3). It is something to set later, never a refusal: nothing blocks on it.
SKIPPED_INPUT = "AART_NOT_SET"


def documentation_url(value: object) -> str:
    """`value` when it is a link an artifact may give as its documentation (§197, INV-298).

    It follows `help.obtain_from.url`'s rules -- one plain http(s) URL a terminal can show as
    written, with nothing credential-shaped and nothing a terminal would read as a command -- and
    one more: nothing redaction would hide, such as a token in the query. The link is printed
    whole wherever the artifact is explained, so it must be safe to print whole.
    """

    url = _safe(_line(value, "documentation url"), "documentation url")
    if _url_host(url) is None:
        raise ValueError("documentation url must be a plain http or https url")
    if redact_text(url) != url:
        raise ValueError("documentation url must not carry a credential")
    return url


def documented(item: RuntimeInput, documentation: str | None) -> RuntimeInput:
    """`item` carrying its artifact's documentation link, which only the artifact declares."""

    if documentation is None:
        return item
    guidance = item.guidance or InputGuidance(item.id.value)
    return replace(item, guidance=replace(guidance, documentation=documentation))


def is_skipped_value(value: str) -> bool:
    """Whether a stored ordinary value is still the placeholder a skip left behind."""

    return value == SKIPPED_INPUT


def normalize_config_value(rule: InputValidation | InputChoices | None, value: str) -> str:
    """`value` as it is stored: chosen options in the manifest's order, each once, comma-joined.

    Anything that is not made of options is returned as typed, so it is refused as typed.
    """

    if not isinstance(rule, InputChoices) or not rule.multiple:
        return value
    chosen = rule.parts(value)
    if not chosen or any(part not in rule.values for part in chosen):
        return value
    return ",".join(option for option in rule.values if option in chosen)


def is_default_value(value: str | None, default: str | None) -> bool:
    """Whether the installation runs with the default: it holds that, or nothing at all."""

    return default is not None and (value is None or value == default)


def config_value_text(
    value: str | None, default: str | None, empty_means: str | None
) -> str | None:
    """What one configuration value is, in words (§220).

    A `value` of None is one nobody stored, so the default is what runs; "" is empty. None where
    nothing is held and the artifact gives empty no meaning: the caller says what it said
    before. The `AART_NOT_SET` placeholder is not an answer, so it is not compared.
    """

    if value is None:
        value = default
    if not value:
        return None if empty_means is None else f"(empty: {empty_means})"
    if default is None or is_skipped_value(value):
        return value
    if is_default_value(value, default):
        return f"{value} (default)"
    return f"{value} (changed, default: {default})"


def config_value_data(
    value: str | None, default: str | None, empty_means: str | None
) -> dict[str, object]:
    """The machine form of the same facts, added to each configuration value's JSON."""

    data: dict[str, object] = {"default": default, "is_default": is_default_value(value, default)}
    if empty_means is not None:
        data["empty_means"] = empty_means
    return data


def config_review_from(value: str | None, default: str | None) -> str:
    """What a change review says an input holds now: a default is marked, stored or not (§220)."""

    if is_default_value(value, default):
        return f"{default} (default)"
    return value or "(empty)"


def config_review_to(value: str, default: str | None, empty_means: str | None) -> str:
    """What a change review says an input will hold; for empty, what empty means (§220)."""

    if value:
        return value
    if empty_means is not None:
        return f"(empty: {empty_means})"
    return "(empty)" if default is None else f"{default} (default)"


def already_empty_text(input_id: str, default: str | None, empty_means: str | None) -> str:
    """Why clearing an input that holds nothing changes nothing."""

    said = f"{input_id} is already empty"
    if empty_means is not None:
        return f"{said}, which means: {empty_means}"
    return said if default is None else f"{said}, which means its default: {default}"


def choices_hint(choices: InputChoices) -> str:
    """The values an input with options takes, said beside the command that sets it."""

    allowed = ", ".join(choices.values)
    if choices.multiple:
        return f"one or more of: {allowed}, comma separated"
    return f"one of: {allowed}"


def validate_config_value(
    validation: InputValidation | InputChoices | None, value: str
) -> str | None:
    """Return why the value is unacceptable, or None when it satisfies the rule.

    The placeholder is not an answer, so it is not judged as one (§172.3).
    """

    if validation is None or is_skipped_value(value):
        return None
    if isinstance(validation, InputChoices):
        parts = validation.parts(value)
        outside = next((part for part in parts if part not in validation.values), None)
        if parts and outside is None:
            return None
        named = value if outside is None else outside
        return f'"{named}" is not one of {", ".join(validation.values)}'
    if validation.kind == "identifier":
        return None if _ID_RE.fullmatch(value) else validation.message or "expected an identifier"
    if validation.kind == "pattern":
        if re.fullmatch(str(validation.pattern), value):
            return None
        return validation.message or f"expected {validation.pattern}"
    host = _url_host(value)
    if host is None:
        return validation.message or "expected an http or https url"
    if host not in validation.allowed_hosts:
        return validation.message or f"host {host} is not an allowed host"
    return None


@dataclass(frozen=True, slots=True)
class SecretInput:
    """Confidential input. It has no value or default field, and never gains one."""

    id: InputId
    binding: ProcessBinding
    required: bool = True
    guidance: InputGuidance | None = None
    #: The length the manifest says the credential has, checked against what the provider stores
    #: without the value ever being read here (§204). Absent, nothing about the value is judged.
    validation: CredentialLength | None = None

    def __post_init__(self) -> None:
        _input_id(self.id, "secret input id")
        if not isinstance(self.binding, ProcessBinding) or not isinstance(self.required, bool):
            raise ValueError("secret input is invalid")
        if self.validation is not None and not isinstance(self.validation, CredentialLength):
            raise ValueError("secret input validation is invalid")
        if self.guidance is not None:
            if not isinstance(self.guidance, InputGuidance):
                raise ValueError("secret input guidance is invalid")
            # A plausible example trains people to treat credentials as copyable configuration.
            if self.guidance.example is not None:
                raise ValueError("secret guidance uses a format hint, never an example value")
            if self.guidance.empty_means is not None:
                raise ValueError("empty_means is allowed only on kind: config")


@dataclass(frozen=True, slots=True)
class ConfigInput:
    id: InputId
    binding: ProcessBinding
    required: bool = True
    validation: InputValidation | None = None
    guidance: InputGuidance | None = None
    default: str | None = None
    #: The closed set the value is chosen from (§220); one input has one rule, so never both.
    choices: InputChoices | None = None

    def __post_init__(self) -> None:
        _input_id(self.id, "config input id")
        if not isinstance(self.binding, ProcessBinding) or not isinstance(self.required, bool):
            raise ValueError("config input is invalid")
        if self.validation is not None and not isinstance(self.validation, InputValidation):
            raise ValueError("config input validation is invalid")
        if self.guidance is not None and not isinstance(self.guidance, InputGuidance):
            raise ValueError("config input guidance is invalid")
        if self.choices is not None:
            if not isinstance(self.choices, InputChoices):
                raise ValueError("config input choices are invalid")
            if self.validation is not None:
                raise ValueError("an input declares choices or validation, never both")
        if self.default is not None:
            _line(self.default, "config default")
            failure = validate_config_value(self.rule, self.default)
            if failure is not None:
                raise ValueError(f"config default is invalid: {failure}")
            if self.choices is not None and self.choices.multiple:
                parts = [part.strip() for part in self.default.split(",")]
                if "" in parts or len(set(parts)) != len(parts):
                    raise ValueError("config default is invalid: name each option once")
                object.__setattr__(
                    self, "default", normalize_config_value(self.choices, self.default)
                )

    @property
    def rule(self) -> InputValidation | InputChoices | None:
        """The one rule a value of this input has to satisfy."""

        return self.choices if self.validation is None else self.validation


RuntimeInput: TypeAlias = SecretInput | ConfigInput


@dataclass(frozen=True, slots=True)
class SecretProviderReference:
    """The only source a secret input may bind to."""

    input: InputId
    provider: CredentialProviderRef

    def __post_init__(self) -> None:
        _input_id(self.input, "secret source input")
        if not isinstance(self.provider, CredentialProviderRef):
            raise ValueError("secret provider reference is invalid")

    @property
    def reference(self) -> CredentialReference:
        return CredentialReference(self.input, self.provider)


@dataclass(frozen=True, slots=True)
class PersistedConfigValue:
    input: InputId
    value: str

    def __post_init__(self) -> None:
        _input_id(self.input, "persisted config input")
        _line(self.value, "persisted config value")


@dataclass(frozen=True, slots=True)
class PromptedConfigValue:
    input: InputId
    value: str

    def __post_init__(self) -> None:
        _input_id(self.input, "prompted config input")
        _line(self.value, "prompted config value")


@dataclass(frozen=True, slots=True)
class PolicyProvidedValue:
    input: InputId
    value: str

    def __post_init__(self) -> None:
        _input_id(self.input, "policy provided input")
        _line(self.value, "policy provided value")


InputValueSource: TypeAlias = (
    SecretProviderReference | PersistedConfigValue | PromptedConfigValue | PolicyProvidedValue
)


def _source_kind(source: InputValueSource) -> str:
    if isinstance(source, SecretProviderReference):
        return "secret-provider"
    if isinstance(source, PersistedConfigValue):
        return "persisted"
    if isinstance(source, PromptedConfigValue):
        return "prompted"
    return "policy"


@dataclass(frozen=True, slots=True)
class BoundInput:
    input: RuntimeInput
    source: InputValueSource

    def __post_init__(self) -> None:
        if not isinstance(self.input, RuntimeInput) or not isinstance(
            self.source, InputValueSource
        ):
            raise ValueError("bound input is invalid")
        if self.input.id != self.source.input:
            raise ValueError("bound input and source must name the same input")
        if isinstance(self.input, SecretInput) != isinstance(self.source, SecretProviderReference):
            raise ValueError("only a secret input binds to a secret provider reference")

    @property
    def binding(self) -> ProcessBinding:
        return self.input.binding


@dataclass(frozen=True, slots=True)
class BoundInputs:
    inputs: tuple[BoundInput, ...] = ()

    def __post_init__(self) -> None:
        if any(not isinstance(item, BoundInput) for item in self.inputs):
            raise ValueError("bound inputs are invalid")
        ordered = tuple(sorted(self.inputs, key=lambda item: item.input.id.value))
        if len({item.input.id for item in ordered}) != len(ordered):
            raise ValueError("each input binds exactly once")
        object.__setattr__(self, "inputs", ordered)

    @property
    def credential_references(self) -> tuple[CredentialReference, ...]:
        return tuple(
            item.source.reference
            for item in self.inputs
            if isinstance(item.source, SecretProviderReference)
        )

    @property
    def config_values(self) -> tuple[tuple[InputId, str], ...]:
        return tuple(
            (item.input.id, item.source.value)
            for item in self.inputs
            if not isinstance(item.source, SecretProviderReference)
        )


def _guidance_data(guidance: InputGuidance | None) -> dict[str, object] | None:
    if guidance is None:
        return None
    # Only when declared, so every input declared before §220 keeps the digest it had.
    extra = {} if guidance.empty_means is None else {"empty_means": guidance.empty_means}
    return {
        **extra,
        "description": guidance.description,
        "example": guidance.example,
        "format_hint": guidance.format_hint,
        "label": guidance.label,
        "obtain_from": (
            None
            if guidance.obtain_from is None
            else {"label": guidance.obtain_from.label, "url": guidance.obtain_from.url}
        ),
        "validation_hint": guidance.validation_hint,
        "documentation": guidance.documentation,
    }


def _binding_data(binding: ProcessBinding) -> dict[str, object]:
    data: dict[str, object] = {
        "exposure": binding.exposure.name.lower().replace("_", "-"),
        "kind": binding_kind(binding),
    }
    if isinstance(binding, CliArgumentBinding):
        data["argument"] = binding.argument
    elif isinstance(binding, EnvironmentBinding):
        data["variable"] = binding.variable
    elif isinstance(binding, FileBinding):
        data["path"] = binding.path
    return data


def input_to_data(value: RuntimeInput) -> dict[str, object]:
    data: dict[str, object] = {
        "binding": _binding_data(value.binding),
        "guidance": _guidance_data(value.guidance),
        "id": value.id.value,
        "kind": "secret" if isinstance(value, SecretInput) else "config",
        "required": value.required,
    }
    if isinstance(value, SecretInput) and value.validation is not None:
        # Only when declared, so every secret declared before §204 keeps the digest it had.
        data["validation"] = {
            "max_length": value.validation.max_length,
            "message": value.validation.message,
            "min_length": value.validation.min_length,
        }
    if isinstance(value, ConfigInput):
        data["default"] = value.default
        data["validation"] = (
            None
            if value.validation is None
            else {
                "allowed_hosts": list(value.validation.allowed_hosts),
                "kind": value.validation.kind,
                "message": value.validation.message,
                "pattern": value.validation.pattern,
            }
        )
        if value.choices is not None:
            data["choices"] = {
                "multiple": value.choices.multiple,
                "options": [
                    {"label": item.label, "value": item.value} for item in value.choices.options
                ],
            }
    return data


def _source_data(source: InputValueSource) -> dict[str, object]:
    if isinstance(source, SecretProviderReference):
        return {
            "kind": _source_kind(source),
            "provider": credential_provider_to_data(source.provider),
        }
    return {"kind": _source_kind(source), "value": source.value}


def bound_inputs_to_data(bound: BoundInputs) -> dict[str, object]:
    return {
        "inputs": [
            {
                **input_to_data(item.input),
                "source": _source_data(item.source),
            }
            for item in bound.inputs
        ]
    }
