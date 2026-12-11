"""One lowering behind the plan somebody reviews and the effects that actually run.

An install has to be described twice. A person confirms a review -- the Selection, the requirements,
the remediations, the risks and the mutations of §161.5 screens 05 to 09. A reconciler drives a
desired state -- the components of CP-11 that a later repair keeps true. Written separately those
two descriptions are free to disagree, and somebody then confirms one thing while another runs.

So they are not written separately. A :class:`PlannedInstallation` says what an installation is;
:func:`desired_state_for` lowers it into the state to converge on, and the effects the reconciler
selects against a real inspection are the effects the review names. An :class:`InstallationProposal`
refuses to exist when they differ, which makes "what you confirmed is what runs" a property of the
type rather than a discipline somebody has to remember.

Nothing here inspects, mutates or reads a secret value. Bound inputs reach this module as
references and rendered launcher content stays out of the plan: a review is written to disk,
printed and drawn in a terminal, so what it may carry about a launcher is the digest naming it.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TypeAlias

from aart_cli.domain.configuration_files import parse_configuration_file
from aart_cli.domain.credentials import CredentialCheck, CredentialReference
from aart_cli.domain.diagnostics import Diagnostic, DiagnosticCode, Severity
from aart_cli.domain.effects import Effect
from aart_cli.domain.harness import McpRegistration
from aart_cli.domain.identifiers import ArtifactCoordinate, ObjectDigest
from aart_cli.domain.inputs import BoundInputs, ConfigInput, RuntimeInput, SecretInput
from aart_cli.domain.inspection import EnvironmentFacts
from aart_cli.domain.installation_owner import InstallationOwner
from aart_cli.domain.launch import LaunchContract
from aart_cli.domain.plans import InstallPlan
from aart_cli.domain.plugin_members import PluginMember
from aart_cli.domain.policies import EffectivePolicy
from aart_cli.domain.python_runtime import ArtifactEnvironment, PythonInstaller
from aart_cli.domain.receipts import (
    ArtifactDelivery,
    ArtifactMerge,
    ArtifactReceipt,
    ArtifactSettingsEntry,
    InstallationReceipt,
    PlacedArtifactReceipt,
)
from aart_cli.domain.reconciliation import CurrentState, DesiredState
from aart_cli.domain.remediations import Remediation
from aart_cli.domain.requirements import Requirement
from aart_cli.domain.result import Err, Ok, Result
from aart_cli.domain.selection import (
    OwnershipReason,
    ResolvedArtifact,
    ResolvedSelection,
    artifact_coordinate_sort_key,
)

from .installation_planning import ArtifactInstallIntent, prepare_install_plan
from .installed_state import desired_state_from_placement, desired_state_from_receipt
from .intents import (
    LifecycleIntent,
    LifecyclePlan,
    install_intent,
    plan_lifecycle_intent,
    supersession_intent,
)
from .runtime_projection import ConfigurationProjection, RuntimeProjection

__all__ = [
    "PROPOSAL_INVALID",
    "InstallationProposal",
    "PlannedArtifact",
    "planned_installer",
    "PlannedInstallation",
    "PlannedPlacement",
    "artifact_desired_state",
    "artifact_receipt_for",
    "desired_state_for",
    "install_lifecycle_intent",
    "intended_placement_receipt",
    "intended_receipt",
    "placement_desired_state",
    "placement_lifecycle_intent",
    "propose_installation",
]

PROPOSAL_INVALID = DiagnosticCode("installation-proposal-invalid")


def _error(message: str) -> Err:
    return Err((Diagnostic(PROPOSAL_INVALID, Severity.ERROR, message),))


@dataclass(frozen=True, slots=True)
class PlannedInstallation:
    """Everything decided about one artifact's installation before anything is touched.

    The optional fields are the plan knowledge a receipt does not hold. Leaving one out leaves the
    component out rather than inventing it, which is what lets the same value describe a Skill with
    no runtime and an MCP server with an owned interpreter.
    """

    artifact: ResolvedArtifact
    environment: ArtifactEnvironment
    contract: LaunchContract
    launcher: RuntimeProjection
    bound: BoundInputs = BoundInputs()
    registrations: tuple[McpRegistration, ...] = ()
    payload_source: str | None = None
    base_interpreter: str | None = None
    dependencies: tuple[str, str, str] | None = None
    requirements: tuple[Requirement, ...] = ()
    runtime: str | None = None
    declared: tuple[RuntimeInput, ...] = ()
    #: One configuration file per harness when the artifact has configuration values (D-264).
    configuration: tuple[ConfigurationProjection, ...] = ()
    #: The real items this installation would need, one per harness that owns one (§169.4-6).
    #: Empty where a single set is addressed the same way for every harness, and the bound inputs
    #: already name it.
    credential_addresses: tuple[CredentialReference, ...] = ()
    #: Which installation this is (§169.3). It travels to the receipt, which is what the store is
    #: keyed by: the same artifact in two harnesses is two installations, two trees and two
    #: records, and without this they are one record written twice.
    owner: InstallationOwner | None = None

    @property
    def credentials(self) -> tuple[CredentialReference, ...]:
        """What a provider is asked about and what the receipt records.

        Each installation is one harness's (§169.3), so its addresses are concrete. They are still
        carried beside the bound inputs rather than read out of them, because the bound reference
        is launcher text and the address is what a provider is actually asked for.
        """

        return self.credential_addresses or self.bound.credential_references

    @property
    def credential_checks(self) -> tuple[CredentialCheck, ...]:
        """Each credential with the length its artifact declares for it, where one does (§204)."""

        lengths = {
            item.id: item.validation
            for item in (*self.declared, *(bound.input for bound in self.bound.inputs))
            if isinstance(item, SecretInput) and item.validation is not None
        }
        return tuple(
            CredentialCheck(reference, lengths[reference.input])
            for reference in self.credentials
            if reference.input in lengths
        )

    def __post_init__(self) -> None:
        if (
            not isinstance(self.artifact, ResolvedArtifact)
            or not isinstance(self.environment, ArtifactEnvironment)
            or not isinstance(self.contract, LaunchContract)
            or not isinstance(self.launcher, RuntimeProjection)
            or not isinstance(self.bound, BoundInputs)
        ):
            raise ValueError("a planned installation is invalid")
        if not self.launcher.path.startswith(f"{self.environment.root}/"):
            raise ValueError("a planned launcher belongs to the artifact root it is generated for")
        if any(not isinstance(item, McpRegistration) for item in self.registrations):
            raise ValueError("planned harness registrations are invalid")
        if any(not isinstance(item, ConfigurationProjection) for item in self.configuration):
            raise ValueError("planned configuration files are invalid")
        configured = {item.harness: item for item in self.configuration}
        if len(configured) != len(self.configuration):
            raise ValueError("one harness reads one configuration file of an artifact")
        for item in self.configuration:
            if not item.path.startswith(f"{self.environment.root}/"):
                raise ValueError("a configuration file belongs to the artifact root it configures")
        if (
            self.configuration
            or self.bound.config_values
            or any(isinstance(item, ConfigInput) for item in self.declared)
        ):
            # Each harness that starts the launcher must name the file it reads, and every file
            # must be read by a harness: a file nobody names configures nothing, and a harness
            # naming no file starts a launcher that stops for want of one.
            if {item.target.harness for item in self.registrations} != set(configured):
                raise ValueError("every harness starting a configured artifact has its own file")
            for item in self.configuration:
                # At install every harness starts from the values that were reviewed; a file
                # holding anything else would configure something nobody confirmed.
                if parse_configuration_file(item.content) != Ok(self.bound.config_values):
                    raise ValueError(
                        f"the configuration planned for {item.harness} is not the reviewed values"
                    )
            for registration in self.registrations:
                if registration.arguments != (registration.target.harness,):
                    raise ValueError(
                        f"harness {registration.target.harness} would not name the "
                        "configuration it starts with"
                    )
        for registration in self.registrations:
            # A harness entry that names anything else would start something this plan never
            # reviewed, and no later inspection of the launcher would notice.
            if registration.command != self.launcher.command:
                raise ValueError(
                    f"harness {registration.target.harness} would start "
                    "something other than the planned launcher"
                )
        for value, label in (
            (self.payload_source, "payload source"),
            (self.base_interpreter, "base interpreter"),
            (self.runtime, "runtime"),
        ):
            if value is not None and (
                not isinstance(value, str)
                or not value.strip()
                or any(character in value for character in "\r\n")
            ):
                raise ValueError(f"a planned installation {label} must be one non-empty line")
        if self.dependencies is not None:
            if (
                not isinstance(self.dependencies, tuple)
                or len(self.dependencies) != 3
                or any(not isinstance(item, str) or not item.strip() for item in self.dependencies)
            ):
                raise ValueError("planned dependencies are a descriptor, a kind and an installer")
            if self.base_interpreter is None:
                raise ValueError(
                    "dependencies need the base interpreter the environment holding them is "
                    "built from"
                )
        if any(not isinstance(item, Requirement) for item in self.requirements):
            raise ValueError("planned requirements are invalid")
        if any(not isinstance(item, (SecretInput, ConfigInput)) for item in self.declared):
            raise ValueError("planned declared inputs are invalid")
        if self.declared:
            # A value bound to an input the artifact never declared would be delivered to the
            # process without appearing on the screen that asked for it.
            declared = {item.id for item in self.declared}
            undeclared = sorted(
                str(item.input.id) for item in self.bound.inputs if item.input.id not in declared
            )
            if undeclared:
                raise ValueError(
                    "an installation binds inputs this artifact does not declare: "
                    + ", ".join(undeclared)
                )
        object.__setattr__(
            self,
            "registrations",
            tuple(sorted(self.registrations, key=lambda item: (item.target.harness, item.server))),
        )

    @property
    def coordinate(self) -> ArtifactCoordinate:
        return self.artifact.version.coordinate

    @property
    def transport(self) -> str:
        return self.contract.transport.value


def intended_receipt(planned: PlannedInstallation) -> InstallationReceipt:
    """The receipt this installation means to leave behind.

    Written before the install rather than after it, so the state to converge on and the state a
    later repair reads back are built by one function from one description.
    """

    if not isinstance(planned, PlannedInstallation):
        raise ValueError("an intended receipt needs a planned installation")
    return InstallationReceipt(
        planned.environment.artifact,
        planned.environment.root,
        planned.launcher.path,
        planned.launcher.digest,
        planned.environment.interpreter,
        planned.contract.transport,
        planned.registrations,
        planned.credentials,
        base_interpreter=planned.base_interpreter,
        # See `intended_placement_receipt`: which package this is, written down where the plan
        # already knows it.
        object_digest=planned.artifact.version.object_digest,
        # Where each harness's configuration is and its digest; never the values (D-264).
        configuration_files=tuple(item.record for item in planned.configuration),
        # Which installation this receipt belongs to, so the store can key by it (§169.3).
        owner=planned.owner,
        # The lengths its artifact declares, so a later reading judges what is stored (§204).
        credential_checks=planned.credential_checks,
        # Which packages the environment holds, so a later reading can check them (§217).
        dependencies=planned.dependencies,
    )


def desired_state_for(planned: PlannedInstallation) -> DesiredState:
    """The component-level state this installation converges on."""

    return desired_state_from_receipt(
        planned.coordinate,
        intended_receipt(planned),
        base_interpreter=planned.base_interpreter,
        dependencies=planned.dependencies,
        payload_source=planned.payload_source,
    )


def install_lifecycle_intent(planned: PlannedInstallation) -> LifecycleIntent:
    """The install intent, carrying who asked for the artifact through to the record."""

    return install_intent(desired_state_for(planned), ownership=planned.artifact.ownership)


@dataclass(frozen=True, slots=True)
class PlannedPlacement:
    """Everything decided about placing one artifact a harness reads, before anything is touched.

    The counterpart of `PlannedInstallation` for the four kinds that start no process. There is no
    contract, no launcher and no environment to build, and those are absent rather than optional:
    INV-010 keeps semantic kind separate from runtime protocol, and a placement carrying an empty
    launcher would converge on a component nobody installed.
    """

    artifact: ResolvedArtifact
    environment: ArtifactEnvironment
    payload_digest: ObjectDigest
    deliveries: tuple[ArtifactDelivery, ...] = ()
    payload_source: str | None = None
    requirements: tuple[Requirement, ...] = ()
    #: The regions of files this machine's user owns that this artifact writes into. A memory
    #: artifact has these and no deliveries; a Skill has deliveries and none of these.
    merges: tuple[ArtifactMerge, ...] = ()
    #: The entries in harness settings files this artifact owns. A hook has these beside the
    #: delivery of the script they run; nothing else has any.
    settings: tuple[ArtifactSettingsEntry, ...] = ()
    #: Which installation this is (§169.3). It travels to the receipt, which is what the store is
    #: keyed by: the same artifact in two harnesses is two installations, two trees and two
    #: records, and without this they are one record written twice.
    owner: InstallationOwner | None = None
    #: The canonical object's payload the deliveries and merges are made from, when this
    #: installation keeps no private copy of it (D-457). It and `payload_source` are exclusive:
    #: one names a tree to copy into `root`, the other says there is none to copy.
    payload: str | None = None
    #: The skills a plugin carries, which its receipt records (§214).
    members: tuple[PluginMember, ...] = ()

    def __post_init__(self) -> None:
        if self.payload is not None and (
            not isinstance(self.payload, str)
            or not self.payload.startswith("/")
            or self.payload_source is not None
        ):
            raise ValueError("a shared placement payload is one absolute path and is not copied")
        if (
            not isinstance(self.artifact, ResolvedArtifact)
            or not isinstance(self.environment, ArtifactEnvironment)
            or not isinstance(self.payload_digest, ObjectDigest)
            or not (self.owner is None or isinstance(self.owner, InstallationOwner))
        ):
            raise ValueError("a planned placement is invalid")
        if (
            any(not isinstance(item, ArtifactDelivery) for item in self.deliveries)
            or any(not isinstance(item, ArtifactMerge) for item in self.merges)
            or any(not isinstance(item, ArtifactSettingsEntry) for item in self.settings)
        ):
            raise ValueError("planned placement deliveries, merges or settings are invalid")
        if not self.deliveries and not self.merges and not self.settings:
            # Placed in its own tree and read by nobody is a download, not an installation.
            raise ValueError("a planned placement is read by at least one harness")
        if self.payload_source is not None and (
            not isinstance(self.payload_source, str)
            or not self.payload_source.strip()
            or any(character in self.payload_source for character in "\r\n")
        ):
            raise ValueError("a planned placement payload source must be one non-empty line")
        if any(not isinstance(item, Requirement) for item in self.requirements):
            raise ValueError("planned placement requirements are invalid")
        if not self.environment.root.startswith("/"):
            # The harness resolves nothing on this artifact's behalf: a relative root would be
            # read against whatever working directory the run that repaired it happened to have.
            raise ValueError("a planned placement root must be one absolute path")
        base = self.environment.root if self.payload is None else self.payload
        prefix = base.rstrip("/") + "/"
        placed: tuple[ArtifactDelivery | ArtifactMerge, ...] = (*self.deliveries, *self.merges)
        for item in placed:
            if item.source != base and not item.source.startswith(prefix):
                # A delivery is made from the artifact that owns it, so a repair copies from what
                # this installation placed rather than from somewhere nobody chose.
                raise ValueError(
                    f"a delivery to {item.harness} comes from outside {self.environment.artifact}"
                )
        for items, label in (
            (self.deliveries, "delivery"),
            (self.merges, "merge"),
            (self.settings, "settings entry"),
        ):
            harnesses = [item.harness for item in items]
            if len(set(harnesses)) != len(harnesses):
                raise ValueError(f"one harness reads one {label} of an artifact")
        object.__setattr__(
            self, "deliveries", tuple(sorted(self.deliveries, key=lambda item: item.harness))
        )
        object.__setattr__(
            self, "merges", tuple(sorted(self.merges, key=lambda item: item.harness))
        )
        object.__setattr__(
            self, "settings", tuple(sorted(self.settings, key=lambda item: item.harness))
        )

    @property
    def coordinate(self) -> ArtifactCoordinate:
        return self.artifact.version.coordinate


#: One artifact's plan, whichever shape of installation it is. The two are separate types because
#: they converge on different components -- one has a launcher and the other has deliveries -- and
#: everything that treats them alike does so through what they share: a coordinate, requirements
#: and a lifecycle intent.
PlannedArtifact: TypeAlias = PlannedInstallation | PlannedPlacement


def intended_placement_receipt(planned: PlannedPlacement) -> PlacedArtifactReceipt:
    """The receipt this placement means to leave behind.

    Written before the delivery for the same reason `intended_receipt` is: the state to converge on
    and the state a later repair reads back are built by one function from one description.
    """

    if not isinstance(planned, PlannedPlacement):
        raise ValueError("an intended placement receipt needs a planned placement")
    return PlacedArtifactReceipt(
        planned.environment.artifact,
        planned.environment.root,
        planned.payload_digest,
        planned.deliveries,
        merges=planned.merges,
        settings=planned.settings,
        # Which package this is, not just what it delivered. The Selection already resolved it to
        # one approved version, so recording the object is writing down what the plan knew rather
        # than deriving anything; without it the receipt cannot get back to the manifest, and a
        # declared setup is invisible to everything downstream of the install (B-044).
        object_digest=planned.artifact.version.object_digest,
        # Which installation this receipt belongs to, so the store can key by it (§169.3).
        owner=planned.owner,
        payload=planned.payload,
        members=planned.members,
    )


def placement_desired_state(planned: PlannedPlacement) -> DesiredState:
    """The component-level state this placement converges on."""

    return desired_state_from_placement(
        planned.coordinate,
        intended_placement_receipt(planned),
        payload_source=planned.payload_source,
    )


def placement_lifecycle_intent(planned: PlannedPlacement) -> LifecycleIntent:
    """The install intent, carrying who asked for the artifact through to the record."""

    return install_intent(placement_desired_state(planned), ownership=planned.artifact.ownership)


def _unversioned(coordinate: ArtifactCoordinate) -> ArtifactCoordinate:
    """The artifact a coordinate names, without the version it happens to be at.

    An update names the artifact, not the version -- the version being left is what the previous
    state records, and the version being taken is what resolution chose, so a key carrying either
    of them could only agree with one side.
    """

    return replace(coordinate, version=None)


def _supersession_key(
    coordinate: ArtifactCoordinate, owner: InstallationOwner | None
) -> InstallationOwner | ArtifactCoordinate:
    """What a previous state is matched to the planned installation it is the previous state of.

    The owner where there is one, because §169.3 makes the *installation* the thing superseded and
    one artifact has one of those per harness: two of them name one coordinate and are two separate
    transitions, each leaving its own version in its own tree. The unversioned coordinate
    otherwise, which is what the callers below that boundary have and what this was keyed by
    before -- an owner is not invented for them, because a guessed one would match the wrong tree.
    """

    return _unversioned(coordinate) if owner is None else owner


def planned_installer(installations: tuple[PlannedArtifact, ...]) -> PythonInstaller | None:
    """The one backend these plans install dependencies with, or None for none or several.

    The review's dependency change and the effect that runs have to name the same backend; the
    effect already carries the preference, so the change is read off it (D-526).
    """

    named = {
        item.dependencies[2]
        for item in installations
        if isinstance(item, PlannedInstallation) and item.dependencies is not None
    }
    return PythonInstaller(named.pop()) if len(named) == 1 else None


def artifact_receipt_for(planned: PlannedArtifact) -> ArtifactReceipt:
    """What either shape of plan would leave behind, without the caller deciding which it is.

    The two receipts are different types because they record different things -- one a launcher and
    a transport, the other the paths harnesses read -- and this is the single place that branch is
    written down. A caller that made the choice for itself would be a second place for the two to
    fall out of step.
    """

    if isinstance(planned, PlannedPlacement):
        return intended_placement_receipt(planned)
    return intended_receipt(planned)


def artifact_desired_state(planned: PlannedArtifact) -> DesiredState:
    """The component-level state either shape of plan converges on."""

    if isinstance(planned, PlannedPlacement):
        return placement_desired_state(planned)
    return desired_state_for(planned)


@dataclass(frozen=True, slots=True)
class InstallationProposal:
    """One reviewed plan and the lifecycle plans that carry it out.

    The constructor is the guarantee: an effect that would run and is not in the reviewed plan
    makes the proposal invalid, so no execution path can be handed a plan somebody did not confirm.
    """

    plan: InstallPlan
    lifecycle: tuple[LifecyclePlan, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.plan, InstallPlan) or any(
            not isinstance(item, LifecyclePlan) for item in self.lifecycle
        ):
            raise ValueError("an installation proposal is invalid")
        ordered = tuple(
            sorted(
                self.lifecycle,
                key=lambda item: artifact_coordinate_sort_key(item.intent.desired.artifact),
            )
        )
        # Keyed by the installation rather than the artifact: one artifact selected for two
        # harnesses is two installations with two trees, and planning both is the point (§169.3).
        # What would still be a mistake is planning the same *installation* twice, because the two
        # plans would converge on the same files and the second would undo the first.
        if len({(item.intent.desired.artifact, item.intent.desired.owner) for item in ordered}) != (
            len(ordered)
        ):
            raise ValueError("an installation proposal plans the same installation twice")
        reviewed = {item.effect for item in self.plan.mutation.effects}
        running = {step.effect for item in ordered for step in item.repair.steps}
        unreviewed = running - reviewed
        if unreviewed:
            names = ", ".join(sorted(type(effect).__name__ for effect in unreviewed))
            raise ValueError(f"the reviewed plan does not name what would run: {names}")
        object.__setattr__(self, "lifecycle", ordered)

    @property
    def review_digest(self) -> ObjectDigest:
        return self.plan.review_digest

    @property
    def effects(self) -> tuple[Effect, ...]:
        """Every effect that will run, in the order the reconciler chose to run it."""

        return tuple(step.effect for item in self.lifecycle for step in item.repair.steps)

    @property
    def converged(self) -> bool:
        """Whether this proposal would change nothing, because everything is already true."""

        return not self.effects

    def plan_for(self, coordinate: ArtifactCoordinate) -> LifecyclePlan | None:
        for item in self.lifecycle:
            if item.intent.desired.artifact == coordinate:
                return item
        return None


def propose_installation(
    installations: tuple[PlannedArtifact, ...],
    selection: ResolvedSelection,
    facts: EnvironmentFacts,
    policy: EffectivePolicy,
    *,
    observed: tuple[tuple[ArtifactCoordinate, CurrentState], ...] = (),
    previous: tuple[tuple[ArtifactCoordinate, DesiredState], ...] = (),
    selected_remediations: tuple[Remediation, ...] = (),
    held: tuple[tuple[InstallationOwner, tuple[OwnershipReason, ...]], ...] = (),
) -> Result[InstallationProposal]:
    """Lower a resolved Selection into the plan a person reviews and the plans that run it.

    `observed` is required for every artifact rather than defaulted, because "nobody looked" and
    "it is not there" call for different installs and a default would quietly pick one. Passing a
    state observed on a machine where nothing is installed is how a first install says so.

    `previous` names, for an artifact that already has one, the state the installed version
    converged on. It makes that artifact's plan a transition rather than a first install, which is
    what lets a review state what is being left as well as what is being taken. It is passed
    rather than inferred from `observed`, because an observation is what is on the disk and a
    transition is between two things somebody intended -- a drifted installation is still an update
    from the version it records, not from the damage. Which transition it is follows from the two
    versions (`supersession_intent`), including the refusal to call a move backwards an update.
    Each entry is matched to the *installation* it is the previous state of, not to the artifact:
    §169.3 gives one artifact an installation per harness, and updating two of them is two
    transitions that happen to name one coordinate.

    `held` is who already owns each recorded installation. An install adds its own reasons to
    them rather than replacing them: a Collection installed over an artifact somebody installed
    directly owns it too, and uninstalling the Collection later must leave it (INV-215).
    """

    if any(not isinstance(item, (PlannedInstallation, PlannedPlacement)) for item in installations):
        return _error("proposing an installation needs planned installations")
    if not isinstance(selection, ResolvedSelection) or not isinstance(policy, EffectivePolicy):
        return _error("proposing an installation needs a resolved selection and a policy")
    # Paired by position rather than keyed, because one artifact is legitimately installed several
    # times over: one installation per harness (§169.3), each with a tree and a current state of
    # its own. What has to hold is that the observations are *these* installations' -- the same
    # coordinates, in the same order -- which is a stronger claim than a key being unique.
    if tuple(coordinate for coordinate, _ in observed) != tuple(
        item.coordinate for item in installations
    ):
        return _error("what was observed is not what is planned, member for member")
    if any(coordinate.version is not None for coordinate, _ in previous):
        return _error(
            "a superseded artifact is named without a version; the version being left is the one "
            "its previous state records"
        )
    # Keyed by installation, not by artifact. One artifact is legitimately installed several times
    # over -- one installation per harness (§169.3) -- so updating two of them names two previous
    # states that carry the same coordinate. Keyed by the coordinate alone they collapsed into one,
    # and the whole update was refused as an artifact superseded twice.
    superseded = {
        _supersession_key(coordinate, state.owner): state for coordinate, state in previous
    }
    if len(superseded) != len(previous):
        return _error("an installation was superseded twice")
    planned_keys = {_supersession_key(item.coordinate, item.owner) for item in installations}
    unplanned = tuple(str(key) for key in superseded if key not in planned_keys)
    if unplanned:
        return _error(
            "a previous version was named for "
            + ", ".join(sorted(unplanned))
            + ", which is not being installed"
        )
    owners = dict(held)
    lifecycle: list[LifecyclePlan] = []
    intents: list[ArtifactInstallIntent] = []
    for planned, (_, state) in zip(installations, observed, strict=True):
        # A placement names no runtime and no transport. Leaving both absent is the fact rather
        # than a default: nothing starts, so there is no interpreter it runs under and no channel
        # a harness would speak to it over.
        if isinstance(planned, PlannedPlacement):
            runtime, transport = None, None
        else:
            runtime, transport = planned.runtime, planned.transport
        replaced = superseded.get(_supersession_key(planned.coordinate, planned.owner))
        try:
            if replaced is not None:
                intent = supersession_intent(
                    replaced,
                    artifact_desired_state(planned),
                    ownership=planned.artifact.ownership,
                )
            elif isinstance(planned, PlannedPlacement):
                intent = placement_lifecycle_intent(planned)
            else:
                intent = install_lifecycle_intent(planned)
            kept = () if planned.owner is None else owners.get(planned.owner, ())
            if kept:
                intent = replace(intent, ownership=(*intent.ownership, *kept))
        except ValueError as error:
            return _error(f"{planned.coordinate} cannot be installed: {error}")
        reconciled = plan_lifecycle_intent(intent, state, policy=policy)
        if isinstance(reconciled, Err):
            return reconciled
        lifecycle.append(reconciled.value)
        try:
            intents.append(
                ArtifactInstallIntent(
                    planned.artifact,
                    planned.requirements,
                    tuple(step.effect for step in reconciled.value.repair.steps),
                    runtime=runtime,
                    transport=transport,
                )
            )
        except ValueError as error:
            return _error(f"{planned.coordinate} cannot be reviewed: {error}")

    prepared = prepare_install_plan(
        selection,
        tuple(intents),
        facts,
        policy,
        selected_remediations=selected_remediations,
        preferred_installer=planned_installer(installations),
    )
    if isinstance(prepared, Err):
        return prepared
    try:
        return Ok(InstallationProposal(prepared.value, tuple(lifecycle)))
    except ValueError as error:
        return _error(f"installation proposal is invalid: {error}")
