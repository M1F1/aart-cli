"""Frozen domain values for user configuration and organization policy."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from urllib.parse import urlsplit

from aart_cli.domain.identifiers import SourceAlias, SourceId
from aart_cli.protocol.capabilities import Capability

_SCP_GIT_RE = re.compile(r"^(?P<user>git)@(?P<host>[A-Za-z0-9.-]+):(?P<path>[^\s?#]+)$")
_SLUG_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
_GIT_HOST_RE = re.compile(r"^(?:[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?)$")
TRUST_CLASSES = frozenset(
    {"unverified", "local", "direct-source", "registry-reviewed", "company-reviewed"}
)


class SourceKind(str, Enum):
    REGISTRY_GIT = "registry-git"
    #: A canonical Registry read out of a Git repository already on this machine (D-350). It is a
    #: Registry in every way that matters downstream -- admission, projection, resolution,
    #: installation -- and differs only in where its committed bytes are read from.
    REGISTRY_LOCAL = "registry-local"
    SOURCE_GIT = "source-git"
    SOURCE_LOCAL = "source-local"

    @property
    def command(self) -> str:
        """The command family that manages a connection of this kind (§175.2, INV-270).

        Joined from words because it is a prefix rather than a command: every hint built on it
        is checked whole by `tests.source_remediation_test`.
        """

        if self in {SourceKind.REGISTRY_GIT, SourceKind.REGISTRY_LOCAL}:
            return " ".join(("aart-cli", "consume", "registry"))
        return " ".join(("aart-cli", "maintain", "upstream"))


class SyncMode(str, Enum):
    AUTO = "auto"
    MANUAL = "manual"


@dataclass(frozen=True, slots=True)
class ConfiguredSource:
    alias: SourceAlias
    kind: SourceKind
    location: str
    ref: str | None
    enabled: bool

    def __post_init__(self) -> None:
        if not self.alias.value or not self.location:
            raise ValueError("configured source identity must be non-empty")
        if not isinstance(self.kind, SourceKind) or not isinstance(self.enabled, bool):
            raise ValueError("configured source kind/enabled value is invalid")
        if self.kind is SourceKind.SOURCE_LOCAL and self.ref is not None:
            raise ValueError("local sources do not have Git refs")
        if self.kind is not SourceKind.SOURCE_LOCAL and self.ref is None:
            raise ValueError("Git sources require a ref")

    @property
    def is_registry(self) -> bool:
        """Whether this source publishes approved Registry content, by either transport."""

        return self.kind in {SourceKind.REGISTRY_GIT, SourceKind.REGISTRY_LOCAL}

    @property
    def is_git(self) -> bool:
        """Whether this source has a remote Git origin -- a host and a repository path.

        This is what the organization policy's host allowlist and repository prefixes are applied
        to, so a local checkout is deliberately not one: it has a filesystem path where a host
        would be, and asking an allowlist about it can only produce a denial that means nothing.
        """

        return self.kind in {SourceKind.REGISTRY_GIT, SourceKind.SOURCE_GIT}

    @property
    def is_local_checkout(self) -> bool:
        """Whether this source is read out of a repository already on this machine (D-350)."""

        return self.kind is SourceKind.REGISTRY_LOCAL

    @property
    def tracks_one_origin(self) -> bool:
        """Whether two entries naming this location and ref would be one tracked origin.

        True for everything read through Git, remote or local: the source store keys a mirror and
        a pointer by origin and ref, so two aliases on one origin at one ref are one snapshot with
        two names and the second would move the first's pin.
        """

        return self.is_git or self.is_local_checkout


@dataclass(frozen=True, slots=True)
class SyncSettings:
    mode: SyncMode = SyncMode.AUTO
    max_age_seconds: int = 900

    def __post_init__(self) -> None:
        if (
            not isinstance(self.mode, SyncMode)
            or not isinstance(self.max_age_seconds, int)
            or isinstance(self.max_age_seconds, bool)
            or not 0 <= self.max_age_seconds <= 2**31 - 1
        ):
            raise ValueError("sync settings are invalid")


@dataclass(frozen=True, slots=True)
class UserConfiguration:
    schema_version: int
    sources: tuple[ConfiguredSource, ...]
    default_registry: SourceAlias | None
    sync: SyncSettings

    def __post_init__(self) -> None:
        if self.schema_version != 1:
            raise ValueError("user configuration schema version must be 1")
        ordered = tuple(sorted(self.sources, key=lambda item: item.alias.value))
        aliases = tuple(item.alias for item in ordered)
        if len(set(aliases)) != len(aliases):
            raise ValueError("configured source aliases must be unique")
        git_origins = tuple(
            (*git_origin_key(item.kind, item.location), item.ref or "")
            for item in ordered
            if item.tracks_one_origin
        )
        if len(set(git_origins)) != len(git_origins):
            # Source-store identity is ref-aware (SRC02), so one origin may be tracked at several
            # refs — but the same origin at the *same* ref would still resolve to one mirror and
            # one pointer.  Keep the invariant here as well as in first-run addition planning:
            # configuration may also arrive through a hand-authored file or a preprovisioned
            # installation.
            raise ValueError("each configured Git source origin and ref pair must be unique")
        object.__setattr__(self, "sources", ordered)

    @property
    def registries(self) -> tuple[ConfiguredSource, ...]:
        """The Registries a consumer reads, in alias order (§175.3)."""

        return tuple(source for source in self.sources if source.is_registry)

    @property
    def upstreams(self) -> tuple[ConfiguredSource, ...]:
        """The Upstream repositories a Registry maintainer connected, in alias order (§175.3)."""

        return tuple(source for source in self.sources if not source.is_registry)


@dataclass(frozen=True, slots=True, order=True)
class CompanyReviewedSource:
    """Exact organization-designated registry identity, independent of local alias."""

    source_id: SourceId
    git_host: str
    repository: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.source_id, SourceId)
            or not isinstance(self.git_host, str)
            or not isinstance(self.repository, str)
            or self.repository.startswith("/")
            or any(character in self.repository for character in "?#")
        ):
            raise ValueError("company-reviewed source identity is invalid")
        host = self.git_host.casefold()
        repository = _valid_repository_path(self.repository)
        if (
            _SLUG_RE.fullmatch(self.source_id.value) is None
            or _GIT_HOST_RE.fullmatch(host) is None
            or repository is None
        ):
            raise ValueError("company-reviewed source identity is invalid")
        object.__setattr__(self, "git_host", host)
        object.__setattr__(self, "repository", repository)


@dataclass(frozen=True, slots=True)
class OrganizationPolicy:
    schema_version: int
    recommended_registries: tuple[SourceAlias, ...] = ()
    required_registries: tuple[SourceAlias, ...] = ()
    allowed_git_hosts: tuple[str, ...] | None = None
    allowed_repository_prefixes: tuple[str, ...] | None = None
    minimum_trust_for_user_scope: str | None = None
    allowed_setup_capabilities: tuple[Capability, ...] | None = None
    allow_custom_setup_entrypoints: bool | None = None
    company_reviewed_registries: tuple[CompanyReviewedSource, ...] = ()

    def __post_init__(self) -> None:
        if self.schema_version != 1:
            raise ValueError("organization policy schema version must be 1")
        if self.allow_custom_setup_entrypoints is not None and not isinstance(
            self.allow_custom_setup_entrypoints, bool
        ):
            raise ValueError("organization policy switches must be boolean or absent")
        if (
            self.minimum_trust_for_user_scope is not None
            and self.minimum_trust_for_user_scope not in TRUST_CLASSES
        ):
            raise ValueError("organization policy minimum trust is invalid")
        if not all(
            isinstance(source, CompanyReviewedSource) for source in self.company_reviewed_registries
        ):
            raise ValueError("organization company-reviewed source identities are invalid")
        recommended = tuple(sorted(set(self.recommended_registries)))
        required = tuple(sorted(set(self.required_registries)))
        if set(recommended) & set(required):
            raise ValueError("recommended and required sources must not overlap")
        object.__setattr__(self, "recommended_registries", recommended)
        object.__setattr__(self, "required_registries", required)
        reviewed = tuple(sorted(set(self.company_reviewed_registries)))
        if len(reviewed) != len(self.company_reviewed_registries):
            raise ValueError("company-reviewed source identities must be unique")
        object.__setattr__(self, "company_reviewed_registries", reviewed)
        if self.allowed_git_hosts is not None:
            object.__setattr__(
                self,
                "allowed_git_hosts",
                tuple(sorted(set(self.allowed_git_hosts))),
            )
        if self.allowed_repository_prefixes is not None:
            object.__setattr__(
                self,
                "allowed_repository_prefixes",
                tuple(sorted(set(self.allowed_repository_prefixes))),
            )
        if self.allowed_setup_capabilities is not None:
            if not all(
                isinstance(capability, Capability) for capability in self.allowed_setup_capabilities
            ):
                raise ValueError("organization setup capabilities are invalid")
            object.__setattr__(
                self,
                "allowed_setup_capabilities",
                tuple(sorted(set(self.allowed_setup_capabilities))),
            )


def default_user_configuration() -> UserConfiguration:
    return UserConfiguration(1, (), None, SyncSettings())


def default_organization_policy() -> OrganizationPolicy:
    return OrganizationPolicy(1)


def _valid_repository_path(raw: str) -> str | None:
    path = raw.lstrip("/").removesuffix(".git")
    if (
        not path
        or path.endswith("/")
        or any(part in {"", ".", ".."} for part in path.split("/"))
        or any(character in "\\%" for character in path)
        or any(character.isspace() or ord(character) < 32 for character in path)
    ):
        return None
    return path


def parse_source_alias(raw: str) -> SourceAlias | None:
    """Return the alias if it is one configuration would accept, otherwise ``None``.

    The same grammar the configuration schema applies when it reads `config.json`. It lives here
    as well because a caller outside the parser -- the build-time Registry seed (D-373) -- has to
    ask the question before any JSON exists, and an alias the seed accepts but the store refuses
    would fail on the one run that has no configuration to fall back on.
    `configuration_default_registry_seed_test` holds the two spellings of the grammar together.
    """

    return SourceAlias(raw) if isinstance(raw, str) and _SLUG_RE.fullmatch(raw) else None


def is_local_location(location: str) -> bool:
    """Whether a repository location is a path or a `file:` URL rather than a remote one.

    Every remote form, SCP-style included, holds a colon.
    """

    return location.lower().startswith("file:") or ":" not in location


def git_location_parts(location: str) -> tuple[str, str] | None:
    """Return normalized host/repository path without ever returning URL credentials.

    Surrounding whitespace is refused before anything is parsed. `urlsplit` removes some of it on
    every interpreter and the rest only since 3.10.12/3.11.4/3.12, so a padded location is read as
    a relative path by one patch release and as a clean URL by the next. Refusing it here makes
    the answer the same everywhere, and costs nothing a maintainer wanted: the padding is a typo.
    """

    if location != location.strip():
        return None
    scp = _SCP_GIT_RE.fullmatch(location)
    if scp is not None:
        path = _valid_repository_path(scp.group("path"))
        return None if path is None else (scp.group("host").casefold(), path)
    try:
        parsed = urlsplit(location)
    except ValueError:
        return None
    if parsed.scheme not in {"https", "ssh"} or not parsed.hostname:
        return None
    if parsed.password is not None or parsed.query or parsed.fragment:
        return None
    if parsed.scheme == "https" and parsed.username is not None:
        return None
    if parsed.scheme == "ssh" and parsed.username not in {None, "git"}:
        return None
    path = _valid_repository_path(parsed.path)
    return None if path is None else (parsed.hostname.casefold(), path)


def git_origin_key(kind: SourceKind, location: str) -> tuple[str, ...]:
    """Return the configured-source identity for one Git transport location.

    HTTPS, SSH, SCP-style URLs, host casing, and an optional trailing ``.git`` all denote the
    same Git origin for the source-store invariant.  Keep ``kind`` in the key: a registry and a
    direct native source use different validation/publishing contracts even if hosted together.
    Invalid direct construction retains its raw location as a deterministic fallback; schema-safe
    callers always receive the normalized three-part key.
    """

    parsed = git_location_parts(location)
    return (kind.value, *parsed) if parsed is not None else (kind.value, location)
