# AART Refactor Decision Log

> **Current installation/naming authority (2026-09-19):** Product Specification §169 and
> D-332–D-334. Earlier entries are chronological evidence and remain accepted only where they
> agree with the current specification. Runtime sharing, cross-installation input reuse and old
> names/paths are superseded; see `CONTRACT_ALIGNMENT.md` for the affected decisions.

This log records implementation decisions needed to execute the Product Specification. It cannot
override or weaken the Product Specification. If a decision would change product semantics, update
the Product Specification first instead of hiding the change here.

## D-001 — Refactor target
- **Decision:** only `M1F1/aart-cli` is the target repository.
- **Status:** accepted.
- **Consequence:** older AART/Agent Artifacts repositories are read-only reference sources.

## D-002 — Product Specification precedence
- **Decision:** `docs/product-specification/PRODUCT_SPECIFICATION.md` is the sole product source of truth.
- **Status:** accepted.
- **Consequence:** historical plans/specs/design docs cannot override it.

## D-003 — Unattended execution
- **Decision:** agents are expected to run unattended for long periods. Resolve non-product
  ambiguities with the smallest safe invariant-preserving choice, record it and continue.
- **Status:** accepted.

## D-004 — Discovery scope discipline
- **Decision:** useful work discovered outside the mandatory critical path goes to BACKLOG unless
  evidence shows it blocks a mandatory invariant/acceptance gate.
- **Status:** accepted.

## D-005 — Harden the existing migration seam before moving modules
- **Decision:** retain the existing `aart_cli/domain`, application-service and explicit port
  seams as the initial strangler boundary; enforce their dependency direction with tests before
  adding the five canonical algebras. Do not perform a broad package move in CP-02.
- **Status:** accepted.
- **Reason:** current boundary and vertical-path tests prove useful behavior, while the Product
  Specification makes semantic ownership—not a prescribed directory tree—the invariant.
- **Consequence:** legacy subsystem-local models may remain temporarily, but new canonical domain
  code cannot depend on them or on concrete infrastructure/interfaces.

## D-006 — Canonical algebras are additive until a flow migrates
- **Decision:** introduce the five canonical algebras as new frozen domain modules without
  re-exporting or deleting subsystem-local values in CP-03.
- **Status:** accepted.
- **Reason:** source compatibility is not the product contract, but removing legacy flow authority
  before a complete adapted vertical path would violate the strangler migration rule.
- **Consequence:** later slices must adapt real application flows and then remove duplicated legacy
  authority only after acceptance evidence.

## D-007 — Native authoring uses a finite, dependency-free YAML grammar
- **Decision:** accept strict JSON and the authoring manifest's required YAML block
  mapping/sequence/scalar subset in the public runtime; reject YAML tags, anchors, aliases, merge
  keys, flow collections, block scalars and ambiguous indentation.
- **Status:** accepted.
- **Reason:** Product Specification sections 55–70 require ergonomic `aart.yaml` and
  `aart.json`, while the zero-runtime-dependency invariant forbids adding a YAML library. The
  finite manifest schema does not need YAML's executable or graph features.
- **Consequence:** the accepted subset is deterministic and duplicate-key safe. Syntax outside it
  receives an `author-manifest-invalid` diagnostic rather than being guessed or silently lowered.

## D-008 — Authoring lowers through the existing canonical package validator
- **Decision:** the CP-04 compiler emits the existing canonical `artifact.json + payload/ +
  provenance.json` protocol package and the new canonical `domain.ArtifactPackage` envelope from
  the same selected inputs. Omitted compatibility dimensions remain empty/unconstrained rather
  than receiving invented profile or platform names.
- **Status:** accepted.
- **Reason:** this preserves the verified native package/install seam while separating semantic
  kind, concrete format and runtime protocol as required by INV-010. It also makes every compiled
  artifact pass the same package validator used by registry and installation flows.
- **Consequence:** CP-05 can create Candidate state from `CompiledAuthorArtifact` without a second
  compiler. Legacy native source loading remains public-flow authority until Source Sync migrates.
  Declarative launch is `AART Native`; an explicit external-script escape hatch is `AART
  Compatible` and remains visible for later policy evaluation.

## D-009 — Candidate identity binds selected author input, not repository revision churn
- **Decision:** derive Candidate ID from source alias, manifest path, target registry and the
  ArtifactInputDigest. Preserve the exact prior Candidate record when that identity is unchanged;
  source revision alone cannot reopen a rejected Candidate.
- **Status:** accepted.
- **Reason:** INV-015 and edge case 165.25 require unrelated monorepo changes to remain invisible
  and digest-aware rejection to survive repeated Source Scan.
- **Consequence:** a selected manifest/payload change creates a new Candidate linked to and
  superseding the prior record. Source Scan remains a read-only observation and cannot mutate the
  approved registry.

## D-010 — Approved payload identity and full workspace preconditions are separate digests
- **Decision:** a registry version's `registry_snapshot` hashes approved immutable artifact or
  reference content only. A promotion/lifecycle plan separately binds the full registry workspace
  before and after, including version, index, snapshot and audit records.
- **Status:** accepted.
- **Reason:** promotion audit must record the approved content snapshot after promotion, while
  lifecycle metadata must be able to change without changing immutable payload identity. Including
  an audit record's own after-digest in that digest would also create a self-reference.
- **Consequence:** vendored package integrity and lifecycle metadata integrity are both validated,
  but deprecation, revocation and canonical-branch publication do not rewrite payload identity.
  The public `registry promote` flow applies locally only; commit, push, merge and publication
  remain separate authorities.

## D-011 — Unqualified registry collisions require an explicit provenance choice
- **Decision:** if an unqualified artifact Selection can resolve from more than one configured
  registry, resolution fails with every valid qualified coordinate, including when the candidate
  payload digests are identical.
- **Status:** accepted.
- **Reason:** the Product Specification permits identical digests to be deduplicated visually but
  still requires installation provenance to record the selected registry/snapshot. Without an
  explicit registry choice, choosing that provenance would introduce hidden priority.
- **Consequence:** a presentation layer may collapse identical rows, but it must retain explicit
  registry choices for resolution. Different-content collisions receive the same fail-closed
  treatment and can never be shadowed.

## D-012 — Dependencies prefer their declaring registry
- **Decision:** an unqualified dependency first resolves within the selected parent artifact's
  registry. It may fall back to another registry only when no satisfying local version exists and
  effective policy explicitly permits cross-registry resolution.
- **Status:** accepted.
- **Reason:** this preserves registry review boundaries and existing same-registry semantics while
  implementing the Product Specification's explicit, policy-governed cross-registry capability.
- **Consequence:** explicit foreign-registry dependencies and fallback both fail closed by default.
  Allowed crossings retain the exact registry alias, snapshot and dependency ownership edge in the
  resolved result.

## D-013 — Absent observations are explicit Unknown facts, never silent satisfaction
- **Decision:** `EnvironmentFacts` carries at most one `EnvironmentFact` per `RequirementId`, and
  `inspect_requirements` fills every requested requirement the inspector did not observe with
  `FactState.UNKNOWN`. An inspector returning a fact outside the requested boundary is an error.
- **Status:** accepted.
- **Reason:** INV-004/INV-005 require deterministic planning over a closed fact set, and section 11
  makes `Satisfied | Unsatisfied | Unknown` the requirement state algebra. Treating a missing
  observation as satisfied would let a partial inspector silently widen what installs.
- **Consequence:** unsupported observations (credential, network, harness, Python package) remain
  Unknown until CP-08/09/10 add their specialized inspectors, and Unknown blocks planning exactly
  like Unsatisfied unless an allowed remediation is selected.

## D-014 — Remediation availability derives from declared capabilities, not from probing
- **Decision:** `_possible_remediations` derives options from typed `RemediationCapability` values
  supplied with the facts, then intersects them with the effective policy's allow-lists, forbidden
  effects and risk ceiling. `interactive_remediation=False` yields zero options and planning fails
  closed with `no-allowed-remediation`.
- **Status:** accepted.
- **Reason:** INV-035 defines availability as `Possible ∩ PlatformCapabilities ∩ EffectivePolicy`,
  INV-036 requires deterministic non-interactive failure, and INV-004 forbids planning from
  touching the host to discover what it could install.
- **Consequence:** capability discovery belongs to inspection adapters, so a platform that cannot
  install a runtime simply contributes no capability rather than offering a remediation that would
  fail at execution. `EffectivePolicy` gained `allowed_network_hosts` and `interactive_remediation`,
  both composing restrictively (intersection and logical AND).

## D-015 — Review identity covers the whole plan except the digest itself
- **Decision:** `InstallPlan.review_digest` is SHA-256 over the canonical JSON of the plan with the
  digest field omitted: resolved selection with ownership/provenance, platform, owned assessments,
  chosen remediations with owners and risk, deduplicated effects with all owners, risk summary and
  the effective-policy digest.
- **Status:** accepted.
- **Reason:** INV-005 requires one identity for the same artifact/target/policy/facts, INV-127
  requires deduplication to retain why an artifact is present, and INV-152 requires Fast and Verbose
  to project the same immutable plan. Including the digest in its own preimage is self-referential.
- **Consequence:** intent, requirement, owner and effect ordering cannot change review identity, so
  a review approval binds exactly one semantic plan. Environment facts enter the digest through the
  assessments they produced rather than as a second raw copy.

## D-016 — A secret value exists only in `io`, in a carrier that resists every way of keeping it
- **Decision:** `TransientSecret` lives in `aart_cli/io/credentials.py`. It renders as
  `[redacted]` from `__repr__`, `__str__` and `__format__`, raises on `pickle`, `copy` and
  `deepcopy`, and yields its value exactly once through `consume()`. No domain or application type
  can hold one: `SecretInput` has no value or default field, and the only source a `SecretInput`
  may bind to is a `SecretProviderReference`. `CredentialObservation` carries provider state,
  credential state and a length, never content.
- **Status:** accepted.
- **Reason:** INV-048/INV-051/INV-053 separate `CredentialReference` from a credential value, and
  the standing constraint is that secret values never appear in registry content, plans, receipts,
  provenance, logs, exceptions, JSON output, snapshots, tests or TUI history. Making the carrier
  unserializable and single-use turns that from a review rule into a type-level one: the paths that
  would leak a value are the paths that raise.
- **Consequence:** planning is total over references and never blocks on a provider. A caller that
  wants to log a plan, snapshot it or diff it cannot accidentally include a value, because no value
  reached the plan. passing `store()` no carrier at all — its default — delegates acquisition to the
  provider's own prompt, so the common path never materialises a `TransientSecret`.

## D-017 — Keychain replacement removes and re-adds, because in-place update blocks on a dialog
- **Decision:** `MacOsKeychainProvider.store(..., replace=True)` runs `delete-generic-password`
  followed by `add-generic-password`. It does not use `add-generic-password -U`.
- **Status:** accepted.
- **Reason:** measured, not assumed. Against `security` on macOS 15, `add-generic-password -U` on an
  existing item raises an authorization dialog and never returns without a human — a six-second
  probe and a twenty-second test both timed out, and the killed process left the item unreadable
  afterwards. `delete-generic-password` then `add-generic-password` completes with status 0 and no
  dialog, with default item access control and no `-A`. An operation that cannot complete
  unattended cannot be part of desired-state reconciliation.
- **Consequence:** replacement is not atomic. There is a window in which the credential is absent,
  so a write that fails after the removal says exactly that ("the previous value was already
  removed, so the credential is now absent and has to be stored again") and CP-11/12 repair it as
  an ordinary absent-credential drift. `-U`'s absence is asserted by test, not left to habit.

## D-018 — The domain parses host allow-lists itself rather than importing `urllib`
- **Decision:** `aart_cli/domain/inputs.py` validates a URL with `_url_host`, a strict
  reader that refuses anything it cannot read plainly: non-`http(s)` schemes, userinfo, backslashes,
  quotes, angle brackets, control characters and DEL, address literals, non-numeric ports, and
  empty, leading or trailing host labels. It returns the lowercase host or None.
- **Status:** accepted.
- **Reason:** two reasons, and either alone would be enough. `tests/domain_kernel_test.py` forbids
  the `urllib` root in `domain` because `urllib.request` reaches the network, and the ban is coarse
  on purpose — widening it to `urllib.parse` would weaken a gate to make a test pass. Separately,
  `urlsplit` is lenient exactly where a host allow-list is attacked: it accepts userinfo,
  backslashes and control characters, so the checker and whatever opens the URL later can disagree
  about which host was named. Refusing the unusual case is the conservative reading.
- **Consequence:** `ObtainFrom` uses the same reader, so guidance links are held to the same
  standard as validated configuration. The bypass cases are permanent test cases rather than
  comments, and IPv6 literals are refused until an allow-list can name one (backlog).

## D-019 — An installer is chosen by intersection; a preference selects inside it, never widens it
- **Decision:** `select_python_installer` computes `compatible(spec) ∩ available(platform) ∩
  permitted(policy)` and picks from that set. A `preferred` argument is honoured only when it is
  already in the set; otherwise the lowest name is taken, so the same three sets always give the
  same answer. An empty intersection is `no-compatible-python-installer` carrying all three sets by
  name. A lock narrows compatibility to the resolver that wrote it (`installers_for_lock`), and the
  same rule serves both `PythonDependencySpec` and `PythonPackageRequirement`.
- **Status:** accepted.
- **Reason:** INV-042 separates the specification from the backend and INV-043 lets an artifact
  declare one contract, so compatibility is a property of the artifact while availability is a
  property of the machine and permission is a property of policy. §111 makes a preferred installer
  a profile setting and says the final choice is filtered through capabilities and policy — which
  makes preference a selector inside the permitted set, not a fourth input that could widen it.
- **Consequence:** `EffectivePolicy` gained `allowed_python_installers`, composing by intersection,
  and preference deliberately stayed out of the policy algebra: a non-restrictive field in a
  restrictive algebra is how an overlay eventually widens something. A uv-locked project on a
  machine with only pip fails at planning time with the reason, instead of at execution time.

## D-020 — The interpreter enforces artifact ownership, not just the planner
- **Decision:** `LocalPythonRuntime` is constructed for one `ArtifactEnvironment` and refuses, before
  starting any process, an effect naming another artifact, a destination or descriptor outside that
  root, or a base interpreter inside the environment being built. `ArtifactEnvironment` derives
  `payload`, `environment` and `interpreter` from the root as `init=False` fields, so no caller can
  supply an interpreter path at all.
- **Status:** accepted.
- **Reason:** INV-044 gives one artifact one environment and INV-045 forbids implicit global
  mutation. Planning already refuses bad paths, but "the plan was correct" is the wrong thing for
  the component that runs `venv` and `pip` to assume — a plan can be replayed, edited, or built by
  a future code path that has not been written yet. Two checks in different layers cost almost
  nothing; one check in the wrong layer costs the invariant.
- **Consequence:** the refusal tests assert no process ran at all, so a regression shows up as an
  executed command rather than as a wrong outcome. `PYTHONNOUSERSITE=1` and a reduced environment
  are set for the same reason: an inherited `VIRTUAL_ENV` is how an install silently lands
  elsewhere.

## D-021 — A declared lock is honoured or refused, never quietly ignored
- **Decision:** `InstallPythonDependencies` carries `descriptor_kind` (`requirements`, `pyproject`,
  `locked-project`). The interpreter implements the first two for both pip and uv, and returns
  `python-runtime-unsupported` for a locked project rather than installing the loose versions.
- **Status:** accepted.
- **Reason:** INV-047 makes author intent and approved resolution distinct concepts, so a lock
  exists precisely to stop something else being installed. Installing unlocked versions from a
  locked contract would satisfy the type and violate the reason it exists — and it would do so
  silently, which is worse than not supporting it. The domain and the planner model locks fully;
  only the execution of one is deferred (B-018).
- **Consequence:** `PythonPackageRequirement` gained `lock_format`, so planning offers only backends
  that can read the artifact's contract. `descriptor_kind` also tells the interpreter whether to
  pass `-r <file>` or a project directory, which it could otherwise only guess from a filename.

## D-022 — A launcher carries the command that reads a secret, never the secret
- **Decision:** `generate_launcher` writes a shell command substitution that asks the credential
  provider for each secret when the artifact starts. The provider supplies that argv through a
  `CredentialResolutionPort`; `MacOsKeychainProvider.resolution_argv` builds it without running it.
- **Status:** accepted.
- **Reason:** §97 and §98 make the launcher an installation projection that may hold non-secret
  configured values and references to secret providers, and never secret values. A resolved value
  written into a file outlives every review that approved it, survives backups, and is readable by
  anything that can read the file — while resolving at launch gives the value the lifetime of the
  process that needs it.
- **Consequence:** a provider that no interpreter can resolve fails generation
  (`launcher-provider-unresolvable`) rather than producing a launcher with a hole in it, and a
  provider that will not answer at run time exits 77 with the reference named and no value shown.

## D-023 — The transport owns stdin, so a stdin-bound input is refused
- **Decision:** an input bound to stdin under the stdio transport fails generation with
  `launcher-transport-conflict`.
- **Status:** accepted.
- **Reason:** CP-08 deliberately separated `ProcessBinding` from `InputValueSource` so a secret
  could be delivered on stdin — the lowest-exposure binding there is. Under stdio, stdin is the
  protocol channel. Writing a value into it would corrupt the first JSON-RPC message and produce a
  failure that looks like a broken server rather than a mis-bound input.
- **Consequence:** `BindingExposure.PRIVATE` remains reachable for transports that do not claim
  stdin. The refusal names the transport, so the fix is visible.

## D-024 — A generated launcher does not write a secret to disk
- **Decision:** a `FileBinding` fails generation with `launcher-binding-unsupported`.
- **Status:** accepted.
- **Reason:** a file-bound secret needs a lifetime: a mode, a directory nothing else can read, and
  removal on every exit path including a killed process. Emitting a `trap` and hoping is not that
  design. Environment and argument bindings cover the real MCP servers in front of us, and both
  already declare their exposure honestly.
- **Consequence:** B-019 tracks the design. Until then the refusal is loud, which is the CP-09
  precedent (D-021): an unsupported contract is refused, never approximated.

## D-025 — A harness target is measured, not derived
- **Decision:** `MCP_TARGETS` holds observed settings paths and map keys; `mcp_target` raises
  `KeyError` for any harness nobody has measured, and `McpTarget` refuses a path that leaves its
  scope root.
- **Status:** accepted.
- **Reason:** the legacy `profiles/builtin.py` already carries this hard-won knowledge, including
  the note that a Tabnine build surfaced its MCP entry from `settings.json` while published docs
  name a different file. A registration written to a guessed path is worse than none: it reports
  success and the server never starts.
- **Consequence:** OpenCode and Vibe are not carried forward yet — their MCP keys are marked
  unverified in the legacy profile, so importing them would launder a guess into a canonical value.
  B-020 tracks measuring them.

## D-026 — A harness settings file is merged, never replaced
- **Decision:** `LocalHarnessRegistry` preserves every unrelated key and server, keeps the file's
  existing permissions, reports unparseable JSON (`harness-settings-unreadable`) and refuses a
  server map that is not a map (`harness-settings-unusable`) instead of overwriting either.
- **Status:** accepted.
- **Reason:** the file belongs to the harness and the person using it. An installer that has to
  destroy a configuration to record itself has not installed anything; it has traded one working
  setup for another.
- **Consequence:** registering is idempotent — an unchanged entry rewrites nothing and reports
  `changed=False`, which CP-11 can read directly as "no drift here".

## D-027 — A receipt fingerprints config values rather than copying them
- **Decision:** `InstallationReceipt.config` holds `ConfigFingerprint(input, sha256(id||value))`.
- **Status:** accepted.
- **Reason:** config values are not secret — the launcher holds them in the open — but
  `EffectivePolicy.forbidden_persisted_config` exists because some of them must not be persisted
  anyway. A digest detects drift exactly as well as a copy and leaves that policy nothing to
  violate. The input id is folded in so the same value under two names cannot share one digest.
- **Consequence:** repairing a drifted config value needs the desired value from the plan, not from
  the receipt. That is the correct direction: a receipt records what happened, not what should.

## D-028 — Verification with nothing measured is drift, not a pass
- **Decision:** `verify_installation` reports `launcher-changed` when the observed digest is
  `None`, and `observe_installation` converts every measurement failure into a fact rather than
  raising.
- **Status:** accepted.
- **Reason:** the failure mode being defended against is a verifier that returns "no findings"
  because it could not look. An unreadable launcher and a matching launcher must never produce the
  same answer.
- **Consequence:** findings are a closed enum in a fixed order, so CP-11 maps each to a remediation
  rather than parsing prose.

## D-029 — Desired and current are different types, and a component nobody looked at is drift
- **Decision:** `DesiredState` and `CurrentState` are separate frozen types over the same
  `ComponentId` vocabulary. A desired component with no observation is `DriftKind.UNOBSERVED`, not
  a match.
- **Status:** accepted.
- **Reason:** §158 makes the comparison the centre of the whole engine, and the two failure modes
  worth engineering against are comparing a state to itself and converging by declining to look.
  Separate types make the first impossible to write; a distinct unobserved kind makes the second
  visible instead of silent. It is the same rule as D-028, one level up.
- **Consequence:** an inspector that covers less produces more drift, not less, which is the
  correct direction for a safety property. The CP-10 end-to-end test asserts exactly this for a
  credential nobody inspected.

## D-030 — A desired component says how it is established and how it is corrected
- **Decision:** `DesiredComponent` carries `effects` and an optional `correction`, and
  `effects_for(kind)` returns `correction` for `DIVERGENT` and `UNVERIFIABLE` drift, `effects`
  otherwise. `correction` defaults to `effects`.
- **Status:** accepted.
- **Reason:** credentials proved one effect list insufficient. CP-08 refuses `StoreCredential` when
  a credential is already present and `ReplaceCredential` when it is absent, both deliberately. A
  component that could only name one of them would issue the wrong one half the time, and the
  refusal would surface as a repair failure rather than as the modelling gap it is. Every other
  component in front of us is an idempotent write where establishing and correcting are the same
  act, which is why `correction` defaults rather than being required.
- **Consequence:** `independently_repairable` considers both lists, so a component cannot look
  repairable through its establishing path and escalate through its correcting one.

## D-031 — Repair steps run in dependency order, not the canonical review order
- **Decision:** `RepairPlan.steps` are ordered by `Component` declaration order — payload, runtime
  environment, dependencies, configuration, credentials, launcher, harness — rather than by the
  canonical effect sort `MutationPlan` uses.
- **Status:** accepted.
- **Reason:** `MutationPlan` sorts effects canonically so a review digest is stable, which is right
  for a document and wrong for a script. An environment has to exist before dependencies go into
  it, and a launcher has to exist before a harness is told to run it. The component enum is already
  the dependency order the Product Specification draws in §158.1, so ordering by it needs no second
  source of truth.
- **Consequence:** `RepairPlan` keeps its own ordered steps and computes its own review digest over
  them, so determinism comes from the ordering being total rather than from re-sorting.

## D-032 — A repair the policy forbids fails the plan instead of being dropped
- **Decision:** `plan_repair` returns `reconcile-policy-violation` when any effect needed by a
  drifted component exceeds the risk ceiling or is forbidden.
- **Status:** accepted.
- **Reason:** the alternative — omitting the effect and planning the rest — produces a plan that
  looks complete, runs cleanly, and leaves the machine exactly as broken as it was. Failing names
  the component and the effect, so the answer is to change the policy or accept the drift, both of
  which are decisions somebody makes rather than an outcome nobody sees.
- **Consequence:** `plan_repair` takes `policy` as a required keyword, matching
  `plan_credential_mutation` (D-016's line of reasoning).

## D-033 — A current state is paired with the desired state it answers
- **Decision:** `current_state_from_observation` takes the `DesiredState` rather than a coordinate,
  and reports only components that state describes.
- **Status:** accepted.
- **Reason:** found by a failing test. A desired state built without a base interpreter omits the
  runtime environment, and an observation that reported the perfectly healthy environment anyway
  produced `UNEXPECTED` drift — the engine calling a working component stray because the caller had
  described less. "Unexpected" is only an honest claim against a complete description.
- **Consequence:** detecting genuinely stray registrations needs an inspector that reads a harness
  file whole rather than one that checks the entries a receipt names. B-023 tracks it.

## D-034 — Absence is a desired component target, not a separate uninstall engine
- **Decision:** `DesiredComponent.target` is either `MATCHED` or `ABSENT`. Uninstall builds absent
  payload/runtime/launcher/harness components and plans them through `plan_repair`; absent effects
  execute in reverse dependency order.
- **Status:** accepted.
- **Reason:** an empty desired state can identify unexpected components but cannot say how an owned
  component is safely removed. A second imperative uninstall would violate INV-173. An explicit
  absent target preserves the same comparison, policy, review, effect and re-inspection path while
  giving removal a typed, reviewable effect.
- **Consequence:** `RemoveOwnedPath` is still confined by `ArtifactEnvironment.owns`, and
  `UnconfigureHarness` names exactly one measured registration. Harness removal precedes launcher,
  runtime and root removal; installation keeps the forward dependency order from D-031.

## D-035 — Effect completion never substitutes for re-inspection
- **Decision:** `execute_repair` re-inspects after an empty plan, success, adapter refusal/exception,
  interruption and partial failure. Outcomes distinguish `CONVERGED`, `UNCONVERGED`, `FAILED`,
  `INTERRUPTED` and `UNVERIFIED` and retain residual component drift.
- **Status:** accepted.
- **Reason:** §158.8 makes observed convergence the success condition. An interpreter can report
  success without changing the machine, and an interrupted process leaves a real state that is
  more important than the instruction number it reached.
- **Consequence:** a future resume always starts by inspecting and planning again; it never blindly
  continues from the first unattempted step. The outcome projection is the secret-free lifecycle
  receipt payload for Activity/receipt UI work.

## D-036 — Review preconditions are compared inside a per-scope mutation lease
- **Decision:** `execute_lifecycle` acquires a lease derived from the relevant scope identity,
  re-inspects under the lease, reconstructs the plan and requires its review digest to match before
  any effect executes. Read-only inspection remains unlocked.
- **Status:** accepted.
- **Reason:** acquiring a lock only around writes leaves a gap in which another process can change
  the state after Review. A global lock would serialize unrelated projects. Hashing the scope key
  into the managed path makes the boundary explicit without trusting a project path as a filename.
- **Consequence:** same-scope contention returns an operation-lock diagnostic and mutates nothing;
  different scopes proceed independently. Release runs on success, failure, stale review and
  interruption.

## D-037 — Update restoration is reconciliation and only follows reversible applied effects
- **Decision:** after a failed update, restoration is planned against a fresh observation paired
  with the previous desired state. It runs only when at least one effect was applied and every
  applied effect declares `reversible=True`.
- **Status:** accepted.
- **Reason:** replaying a receipt is not proof that the earlier state can be restored, and claiming
  transaction atomicity over environment creation or package installation would violate INV-225.
  The previous desired state plus a new observation is the same honest input used for every other
  lifecycle intent.
- **Consequence:** verified restoration reports `RESTORED`; failed restoration is distinct;
  non-reversible work reports `PARTIALLY_APPLIED` with residual drift and never calls itself rolled
  back.

## D-038 — Ownership and credential cleanup are decisions before uninstall planning
- **Decision:** uninstall subtracts the released Collection/direct/dependency ownership reasons
  first. Any remaining reason retains the artifact with a no-mutation plan. Credential components
  are excluded from the removal desired state unless deletion is explicitly requested.
- **Status:** accepted.
- **Reason:** a component planner cannot infer whether another Collection or direct selection still
  owns the artifact, and a final known dependant disappearing is not authority to erase a reusable
  credential. Both choices must be visible before effects exist.
- **Consequence:** Collection removal explains retained ownership and removes only final-owner
  artifacts. The real uninstall E2E proves the runtime/root and harness entry disappear while the
  provider-held credential remains.

## D-039 — Activity groups by the day a record names, and today is supplied
- **Decision:** `ActivityRecord` carries its own ISO-8601 timestamp with an explicit UTC offset,
  and `project_activity` takes `today` as a required keyword rather than reading a clock.
- **Status:** accepted.
- **Reason:** the application layer has no clock by construction, and a receipt that dated itself
  when somebody opened the timeline would be a record of the reading rather than of the action. A
  naive timestamp also cannot be ordered against one written on another machine.
- **Consequence:** "Today"/"Yesterday" mean the reader's today; every other day is named by its
  date. A record without a time or an offset is refused at construction, not silently coerced.

## D-040 — A receipt records what happened; it does not promise an undo
- **Decision:** `UndoAvailability` offers undo only when at least one effect was applied, every
  applied effect declares `reversible=True`, and no applied effect is a credential mutation.
- **Status:** accepted.
- **Reason:** §161.9 states a receipt does not imply guaranteed undo, and INV-161 forbids retaining
  an old secret value. Manufacturing credential undo would require keeping exactly the value the
  architecture refuses to hold, so the honest answer is the refusal and its reason.
- **Consequence:** the receipt screen says plainly why undo is unavailable — nothing took effect,
  nothing retained can reverse it, or no previous value exists — instead of offering an action that
  cannot complete.

## D-041 — Key meaning is decided in the reducer, not in the terminal
- **Decision:** `key_event` translates a key *name* to an event inside the application layer, with
  the current mode in hand; `tui_consumer.key_name` maps one `getch` code to a name and the curses
  adapter does nothing else.
- **Status:** accepted.
- **Reason:** what a key means depends on mode: while the search filter is open every printable key
  is a letter of the query, and at the quit prompt only the answer keys act. A shell that decided
  that for itself would eventually let `q` quit instead of typing a q — the exact bug the legacy
  wizard warns about in its own comment.
- **Consequence:** the whole keyboard is headlessly testable against canonical view models, and no
  ncurses constant reaches `aart_cli/application/`.

## D-042 — Esc goes back in the persistent consumer application
- **Decision:** in the canonical consumer application `Esc` is Back and `q` quits; the legacy
  wizard's Esc-also-quits stays where it is.
- **Status:** accepted.
- **Reason:** §161.1 lists Esc among the global keys of a persistent application with left
  navigation, where Back is what Esc means. Esc-as-quit is a wizard behaviour: a wizard has no
  position to return to.
- **Consequence:** Esc at the Dashboard does nothing rather than exiting. Quitting with a selection
  still asks first.

## D-043 — A detail screen is about a focused row, not about the cursor
- **Decision:** navigation records the row it was opened from as `ConsumerUiState.focus`, keeping
  the previous focus when the current screen has no rows of its own; Back clears it.
- **Status:** accepted.
- **Reason:** loading a detail screen replaces the row set with that screen's own — usually empty —
  so the cursor cannot say what the screen is about. Discovered by the headless shell test, which
  drew "Nothing is installed here" for an artifact that was plainly installed.
- **Consequence:** 25 → 26 → 27 stays about one action, and 12 → 13 about one artifact. Back
  returns to the list with the cursor still on the row that was opened.

## D-044 — A record stores identity structurally, not as its printed form
- **Decision:** persisted receipts carry credential references and artifact coordinates as objects
  with named parts; `str(reference)` is kept alongside them as a label, never as the storage.
- **Status:** accepted.
- **Reason:** `CredentialReference` prints as `input@provider:service/account` and a coordinate as
  `source/kind/name@version`, but nothing forbids `@`, `:` or `/` inside a service, an account or a
  name. A parser over the printed form would be right until the first punctuated provider, and then
  silently wrong about which credential an installation holds.
- **Consequence:** `installation_receipt_to_data` emits a mapping per credential; the label stays
  under `"reference"` so existing readers and the MCP stdio E2E assertion keep working.

## D-045 — A receipt that cannot be read is reported, never skipped
- **Decision:** `LocalReceiptStore` returns `Err` for an unreadable record rather than omitting it
  from `installations()` or `actions()`; a limit bounds what is opened, not what is reported.
- **Status:** accepted.
- **Reason:** a skipped receipt presents itself to every later reader as an installation that never
  happened. Reconciliation would then plan a fresh install over an existing one, which is the exact
  failure a receipt exists to prevent. Absence and corruption are different answers and get
  different codes (`receipt-absent`, `receipt-unreadable`).
- **Consequence:** one corrupt file makes the whole listing an error until a person resolves it.
  That is deliberate: a partial truth about what is installed is worse than a refusal.

## D-046 — An action that took effect is recorded even when it did not finish
- **Decision:** `record_lifecycle_outcome` records the installation whenever any step applied or the
  run converged; it leaves the store untouched when nothing applied, forgets the record only when an
  uninstall converged, and leaves the existing record standing when an update was rolled back.
- **Status:** accepted.
- **Reason:** the leftovers of a half-finished install are on the machine whether or not a record
  names them. A record makes them drift a repair can find; no record makes them files nothing owns.
  The converse holds for a rollback: after a restored update the previous installation is the one
  that is still true, so writing the new receipt would describe a machine that does not exist.
- **Consequence:** Installed can show an artifact that is not healthy, which is the point — health
  is inspected, not inferred from the fact that a record exists. The timeline always gets the
  action, including failures, and gets it before the installation record, so a store that then
  refuses still leaves the attempt visible.

## D-047 — A Collection opens ticked, and customizing it stays about the Collection
- **Decision:** entering screen 04 seeds the selection with every member (a new `SET_SELECTION`
  event the screen source supplies on the way in), and the 04 → 04a step keeps `focus` instead of
  taking the row under the cursor (`keeps_focus`).
- **Status:** accepted.
- **Reason:** opening a Collection is asking for the Collection, so the exact membership is the
  honest starting point and Space then removes from it. And a Collection preview lists *members*,
  so D-043's "a detail is about the row under the cursor" would make Customize about one member
  rather than about the Collection it is customizing.
- **Consequence:** `project_collection` stays the only place a selection identity is decided, and an
  exact re-selection collapses back to the exact Collection because the ticks are ordered by
  membership before projection. Quitting with a Collection open now asks first, because a ticked
  Collection is a selection.

## D-048 — A credential's word is decided by the renderer, its state by the projection
- **Decision:** `CredentialRecordView.health` stays the canonical `CredentialState` value, and
  `tui_consumer` maps it to the accepted words: `present` with dependants reads `Ready`, `present`
  with none reads `Unused`, and `absent`/`invalid` read `Attention`.
- **Status:** accepted.
- **Reason:** the accepted screen (161.8) is written in outcomes, not provider states, and the two
  do not map one to one — material nothing uses is not "Ready" in any useful sense, and material a
  provider cannot honour is not merely "absent". Deciding this in the projection would put a
  presentation word where a machine consumer reads state, and deciding it in the domain would put
  it where no consumer is in view at all.
- **Consequence:** `--json` keeps the provider vocabulary while the screen keeps the accepted one,
  and a new provider state gets a word here without changing anything a machine reads.

## D-049 — Screen 09 compresses the review; it does not go quieter
- **Decision:** screen 09 draws `render_ready` (outcomes, remediations, risks, review identity) in
  Fast and the unchanged `_verbose_plan` under `Show details`. `render_install_plan` stays the whole
  plan in one piece: it is what a non-interactive `install` prints, not a screen.
- **Status:** accepted.
- **Reason:** 161.5 asks screen 09 for a concise outcome summary and defines `Show details` as "the
  same InstallPlan in Verbose mode", so the interactive flow spreads one plan across screens 05–09
  while a command that cannot ask has to print it at once. Both are disclosures of one reviewed
  plan, never two reviews.
- **Consequence:** the Fast/Verbose invariant is now asserted on the screen a person actually
  confirms from — a property test drives generated plans through `render_ready` and requires every
  risk the plan carries and every remediation it decided to be named there.

## D-050 — Why an artifact is installed is recorded beside what it left behind
- **Decision:** `InstalledRecord` is a value of coordinate, receipt and `ownership`, persisted
  together by `LocalReceiptStore`. Ownership stays outside `InstallationReceipt`. Only intents that
  speak to ownership set it (`establishes_ownership`: install, update, downgrade, uninstall); every
  other action records `ownership=None`, which the store reads as "carry forward what is there".
  An empty tuple is an opinion — nobody owns this — and replaces what was recorded.
- **Status:** accepted.
- **Reason:** ownership-aware uninstall is an accepted invariant (161.6), and the process that
  removes an artifact is rarely the one that installed it. Without persistence a later uninstall
  either deletes an artifact another Collection still needs or retains everything forever. It does
  not belong *inside* the receipt because the two answer different questions: a receipt records the
  effects that ran, while ownership comes from the Selection that asked and changes when another
  Collection starts or stops needing the artifact, with no effect running at all.
- **Consequence:** a repair cannot silently release a Collection's claim by carrying the nothing it
  happens to know. An uninstall that retained the artifact now narrows the record's ownership
  instead of forgetting it — a defect the test found: the recorder forgot the installation on any
  converged uninstall, including one that deliberately removed nothing.

## D-051 — The machine is assembled once, never inside a draw
- **Decision:** `application/consumer_session.py` turns what was read of a machine into one
  `ConsumerMachine`; `tui_consumer.screens_from` turns that plus the current offers and flow into
  `ConsumerScreens`. Inspection is an argument — each installed record arrives paired with the
  desired state it describes and the current state something else measured.
- **Status:** accepted.
- **Reason:** drawing the same screen twice must not be able to give two answers, and a screen that
  re-derived health while somebody scrolled would do exactly that. Splitting it in two also keeps
  the boundary honest: the decisions no projection can make (which Collection an artifact belongs
  to, which installations depend on a credential, what the Dashboard counts) stay in `application/`,
  while the offers — which wrap `tui_marketplace` rows — stay in the interface layer where they are
  already defined.
- **Consequence:** Collection membership comes from recorded ownership rather than from a
  Collection's current manifest, so a Collection that has since published a new member has not
  thereby installed it. Credential dependants are matched by reference, not by provider account:
  two artifacts sharing an account but binding different inputs are not dependants of each other's
  credential. CP-14 can assemble the maintainer catalog the same way.

## D-052 — One lowering stands behind the plan somebody reviews and the effects that run
- **Decision:** `application/installation_proposal.py` introduces `PlannedInstallation` — one
  artifact's whole intended installation — and lowers it two ways. `intended_receipt` writes the
  receipt the install means to leave; `desired_state_for` feeds that receipt to the existing
  `desired_state_from_receipt`, so the state an install converges to and the state a later repair
  keeps are built by one function. `propose_installation` then reconciles that desired state
  against a real inspection and hands the effects the reconciler chose to `prepare_install_plan`,
  so the review names exactly what will run. `InstallationProposal.__post_init__` refuses to
  construct when an effect that would run is not in the reviewed plan.
- **Status:** accepted.
- **Reason:** an install is described twice — as the review a person confirms (161.5 screens 05–09)
  and as the desired state CP-11 drives. Written separately the two are free to disagree, and
  somebody then confirms one thing while another runs. Deriving the review from the reconciliation
  rather than from an assumed fresh install is what makes this exact rather than approximate: a
  credential that is already present and wrong is *replaced*, not stored, and the review says so.
- **Consequence:** "what you confirmed is what runs" is a property of the type, not a discipline.
  `observed` is required for every planned artifact rather than defaulted, because "nobody looked"
  and "it is not there" call for different installs and a default would quietly pick one. An
  already-converged proposal is representable: an empty mutation plan and no steps.

## D-053 — The payload component rests on the payload, not on the root beside it
- **Decision:** `InstallationObservation.root_present` becomes `payload_present`, measured as the
  payload directory rather than the artifact root; `desired_state_from_receipt` gains an optional
  `payload_source` that adds the `payload` component as a `CopyTree`.
- **Status:** accepted.
- **Reason:** a fresh install has to establish the payload, and the root also holds the runtime
  environment — so a payload somebody deleted left the root standing and read back as present. The
  source of a payload is plan knowledge like the base interpreter and the dependency descriptor: a
  receipt does not hold it, and a reconciler that guessed would overwrite the payload from
  somewhere nobody chose.
- **Consequence:** repair keeps its existing behaviour until a caller supplies `payload_source`;
  when one does, a missing payload becomes drift the reconciler can put right instead of a
  component that quietly disappears from the comparison.

## D-054 — The manifest declares what an installation needs; the domain keeps the rules
- **Decision:** `protocol/authoring.py` parses the §91 `inputs` array and the §107/§108
  `python.dependencies` descriptor into `RuntimeInput` and `PythonDependencySpec`, and
  `AuthorManifest` carries both. Every one of these values is constructed through `_built`, which
  turns the domain constructor's `ValueError` into a manifest diagnostic. The parser decides only
  which fields a kind may carry; what makes a value acceptable stays where it already was.
- **Status:** accepted.
- **Reason:** the rules are already written once, in `domain/inputs.py` — a secret carries no value,
  guidance carries no plausible example credential (INV-168), an environment variable is a name and
  not an assignment. Restating them in the parser would give a manifest two sets of rules free to
  disagree, and the parser's copy is the one nobody would think to update.
- **Consequence:** a secret input's field set omits `default` and `value` entirely rather than
  validating them as empty, so there is no field a real credential could be written into and then
  be carried in the input digest. The declarations reach that digest exactly as the author wrote
  them: what an artifact asks for is part of what the artifact is, and re-serialising domain values
  would let a parser change round-trip into a different artifact identity. Declaration order is
  preserved for the same reason it exists — it is the order somebody is asked for the values.

## D-055 — A descriptor an artifact points at has to travel with it
- **Decision:** `_compile_one` refuses a manifest whose entrypoint, dependency descriptor or lock
  file is not among the selected payload files, with `AUTHOR_PAYLOAD_INVALID` naming the file.
  `_DEPENDENCY_KINDS` admits `requirements`, `pyproject` and `uv`; anything else is refused by name.
- **Status:** accepted.
- **Reason:** §108 requires the descriptor and its lock to ship inside the canonical payload. An
  artifact whose dependency list lives only in the author's repository installs today and fails to
  install tomorrow, and the failure arrives at the consumer rather than at the author. The same
  argument covers the entrypoint: a launcher naming a file the payload does not carry starts
  nothing. Refusing at compile time puts the error where it can still be fixed.
- **Consequence:** a resolver with no installer backend behind it — poetry today — is refused rather
  than approximated by installing the loose project the lock exists to prevent (B-027). The check
  runs after the input digest is computed and before canonical lowering, so a refused manifest never
  produces a package.

## D-056 — One value stands between what an artifact declares and what a machine offers
- **Decision:** `domain/install_description.py` holds `InstallDescription` — the launch contract,
  the runtime and its constraint, the declared runtime inputs and the dependency descriptor, and
  nothing about any machine. `protocol/authoring.py` produces one from a parsed manifest
  (`describe_installation`) and reads one back out of a compiled package's `aart.authoring`
  extension (`read_install_description`), using the same sub-parsers in both directions.
  `application/artifact_installation.py` joins that description to a root, an interpreter, input
  value sources, harness targets and a policy, and produces the `PlannedInstallation` that D-052
  lowers.
- **Status:** accepted.
- **Reason:** the package half knows nothing about any machine and the machine half knows nothing
  about any artifact; neither can produce an installation alone, and until now nothing joined them
  outside tests. Reading the description back through the writer's own parsers is what makes the
  round trip safe: a second grammar for reading what the first one wrote works right up until an
  author uses a field the reader forgot.
- **Consequence:** the machine installing an artifact reads what it needs from `artifact.json` on
  disk, never from the author's repository, which it has not seen. A description with no launch
  contract is refused by name rather than installed as something that starts nothing. Keys the
  reader does not need are ignored rather than refused, so a later manifest field is not a breaking
  change for installations that predate it. Which backend installs the dependencies stays
  `select_python_installer`'s intersection and what a launcher can deliver stays
  `generate_launcher`'s refusal — both are asked, never restated.

## D-057 — Dependencies are reported through the environment that holds them
- **Decision:** `current_state_from_observation` reports the `runtime-dependencies` component as
  matched when the artifact's interpreter is present and absent when it is not, with a detail
  saying the packages themselves were not re-resolved.
- **Status:** accepted, with the limitation recorded as B-029.
- **Reason:** the first install driven from a real dependency declaration ended
  `COMPLETED_WITH_ATTENTION` forever: the desired state named a dependency component and nothing
  ever observed one, so every healthy artifact with dependencies reported unobserved drift. A
  component nothing measures is worse than a partial measurement here, because "needs attention"
  on a working installation is the alarm people learn to ignore.
- **Consequence:** losing the environment is detected and repaired, since the repair rebuilds the
  environment and reinstalls into it. Drift *inside* the environment — a package removed or
  upgraded by hand — is not detected, and the detail says so rather than letting a partial check
  read as a full one. Verifying installed distributions against the descriptor is B-029.

## D-058 — A package that does not say how it is installed is refused, not read as saying nothing
- **Decision:** `read_package_description` reads a whole canonical tree — finds `artifact.json`,
  parses it, and requires the `aart.authoring` extension. A package without that extension is
  refused by name. `PACKAGE_PAYLOAD_DIRECTORY`, `PACKAGE_MANIFEST_FILENAME` and
  `package_payload_root` give the compiler and the reader one spelling of the layout.
- **Status:** accepted.
- **Reason:** "this artifact declares no runtime and no inputs" and "whatever wrote this package
  never recorded what it needs" are different facts, and only the first is safe to install. Reading
  the second as the first would produce an artifact that starts nothing and asks for nothing, with
  no error anywhere — the failure would arrive when somebody tried to use it.
- **Consequence:** the install path now begins at the content-addressed object store: a package is
  published, read back with its digest verified, described, planned and installed, and the payload
  an install copies from is the store's verified copy rather than any other tree with the same
  files.

## D-059 — A flow is held beside the machine, and an outcome is only reported under its own review
- **Decision:** `ConsumerFlow` holds an `InstallationProposal` together with the `ConsumerPlanView`
  projected from it, and refuses to exist when the review it would draw names a different plan than
  the proposal it carries. `begin_installation` builds one; `record_installation` attaches a
  `LifecycleOutcomeView` and refuses an outcome whose plan is not one this flow proposed.
  `PlannedInstallation` gained `declared`, the inputs the artifact asked for, so the review can show
  what somebody will be asked for rather than only what has already been answered.
- **Status:** accepted.
- **Reason:** screens 05–11 are projections of an action, not of a machine, and nothing built one:
  every piece existed and a running application still drew "Nothing has been planned yet". Building
  the plan view inside a draw was the alternative and is the one D-051 already rejects — a review
  re-derived while somebody scrolled is not the review they confirmed.
- **Consequence:** the guarantee `InstallationProposal` makes is now visible: what a person reads on
  05–09 is projected from the proposal whose effects run, and screens 10–11 can only report an
  outcome belonging to that proposal's own lifecycle plan. An input two artifacts both declare is
  asked for once; they agree because a selection's values are bound from one set of sources, so the
  first declaration is the declaration rather than a choice between rivals.

## D-060 — A later process reads environment provenance; it does not guess it
- **Decision:** `InstallationReceipt` records the optional absolute `base_interpreter` used to
  create the artifact environment. `intended_receipt` fills it from the reviewed
  `PlannedInstallation`; old receipt documents without the field still parse with `None`.
- **Status:** accepted.
- **Reason:** the durable consumer reader must construct the desired runtime state before it can
  compare an installed artifact with the machine. The environment interpreter is an effect, while
  the interpreter it was built from is the provenance needed to reproduce that effect. Guessing
  the current process's interpreter would make a later repair silently change what was reviewed;
  omitting the component would make a missing environment invisible to Installed health.
- **Consequence:** a receipt predating this evidence can still be displayed and its launcher and
  harness inspected, but the reader does not claim to know or repair its runtime origin. New
  canonical installs detect a missing environment after a process restart without consulting the
  plan that happened to be in memory when they were installed.

## D-061 — The full-screen entry opens one durable machine snapshot
- **Decision:** the supported-curses branch of `tui.py::run` composes
  `CanonicalScreenSource(screens_from(read_consumer_machine(...)))` and calls `run_consumer` before
  initializing any legacy source/wizard state. `read_consumer_machine` reads every installation and
  action once, inspects each installation once, and assembles one immutable `ConsumerMachine`.
  A credential reference for which no matching provider was supplied is observed as `UNKNOWN`, not
  absent; that unverifiable component gives the installation `Attention`, never a false `Ready`.
- **Status:** superseded by D-062 after public-entry characterization.
- **Reason:** D-051's "assemble once" rule is only useful if the public composition root uses it.
  Reading or inspecting inside a draw could change the answer while somebody scrolls. Treating an
  unavailable provider as absence would invent a missing credential, while treating it as matched
  would certify material nobody inspected. The canonical component algebra already has `UNKNOWN`
  for exactly this evidence boundary.
- **Consequence:** bare full-screen use reaches the CP-13 application and its accepted screens.
  A curses capability failure before interaction still falls back to the characterized
  line-oriented legacy path; an unreadable durable record fails closed instead of reopening a
  wizard over a machine that appears empty. B-025 is closed, while public flag commands remain the
  next migration boundary.

## D-062 — Rendering every screen is not authority to replace a working entry point
- **Decision:** keep `run_consumer` and `_canonical_consumer_source` available at the composition
  boundary, but do not route bare `aart` to them until the consumer reducer can start and apply the
  accepted lifecycle actions and its source includes the configured Marketplace as well as durable
  installed state. The characterized legacy curses/text wizard remains the public entry meanwhile.
- **Status:** accepted; reverses only D-061's routing consequence, not its durable-reader design.
- **Reason:** public-entry characterization after D-061 found two facts the renderer tests did not
  cover. `ConsumerUiCommandKind` contains only load, quit confirmation and exit, so Enter can reach
  Ready but cannot install, update, repair or uninstall. The composed source also supplied no
  Marketplace offers, and public installs still write the existing project manifest rather than
  `LocalReceiptStore`; a real user would therefore open an empty, read-only application and their
  valid existing installations would disappear from view. That violates the strangler rule and
  INV-149 even though all 29 screen renderers exist.
- **Consequence:** B-025 is reopened with concrete promotion evidence: live action commands, a
  configured Marketplace in the source, and a migration/adapter for existing project/user install
  records. The canonical durable reader, receipt provenance and all headless screen evidence remain
  useful and verified; only the premature public dispatch is removed.

## D-063 — The reducer requests actions; one injected handler replaces the immutable snapshot
- **Decision:** consumer interaction names four typed intents (`install`, `update`,
  `verify-repair`, `uninstall`) and emits only `PREPARE_ACTION` or `EXECUTE_ACTION`. Preparation
  carries Selection/focus and returns the semantic, Selection and review identities that were
  actually prepared. Execution carries that exact review identity. The persistent shell crosses
  one injected handler boundary, draws the running screen before synchronous execution, and accepts
  only a matching prepared/recorded response with a replacement immutable screen source. With no
  handler it fails closed.
- **Status:** accepted.
- **Reason:** navigation is not lifecycle authority. Putting planning or effects in `key_event`, the
  reducer or a renderer would duplicate the application services and let Fast/Verbose or a redraw
  change semantics. Letting a handler mutate a source in place would break D-051's one-snapshot
  rule; accepting an untyped callback response could display one action's outcome under another
  action's review.
- **Consequence:** Marketplace `i`, contextual update/repair/uninstall shortcuts and Ready/review
  confirmation are headlessly testable through the real shell without any filesystem or terminal
  dependency in the reducer. The production handler is still deliberately absent: multi-artifact
  execution must first gain one aggregate transaction outcome/receipt (B-030), because calling the
  singular CP-12 recorder once per artifact would violate INV-130 and INV-138.

## D-064 — The transaction is the unit recorded, because it is the unit reviewed
- **Decision:** `execute_installation` runs a whole `InstallationProposal` under one lease, and
  `project_installation_receipt`/`record_installation_transaction` turn it into **one** Activity
  receipt naming the Selection with every member accounted for beneath it, plus one installed
  record per member that actually applied. `ReceiptDetailView` gained `selection` and `artifacts`;
  both are omitted from the stored document when absent, so a receipt written before transactions
  existed still reads.
- **Status:** accepted.
- **Reason:** looping `execute_lifecycle`/`record_lifecycle_outcome` per artifact would produce N
  actions for one confirmation, violating INV-130/INV-138 and leaving no record of the thing that
  was actually reviewed. It would also make a Selection that half-applied indistinguishable from
  two unrelated installs on the timeline.
- **Consequence:** a member that applied is recorded even when a later member failed — its
  leftovers are on the machine either way, and a record is what makes them drift a repair can find
  rather than files nothing knows about. A member that applied and whose receipt was not supplied
  is refused rather than silently forgotten. Undo for a transaction is the weakest of its members,
  never the average: if any member did not run, or mutated a credential, or applied something
  irreversible, the transaction cannot be undone and the reason given is that member's own.

## D-065 — Screens 10 and 11 draw the transaction; 17 and 19 stay on one lifecycle action
- **Decision:** `ConsumerScreens` gained `transaction: ReceiptDetailView | None`, and
  `render_transaction_progress`/`render_transaction_success` draw a whole Selection: the summary,
  every member with its status, detail, diagnostics and steps, residual drift, and an `[ Undo ]`
  offered only when the transaction can actually be reversed. `INSTALLING` and `SUCCESS` prefer the
  transaction when one is present and fall back to the singular outcome; `UPDATING` and
  `UNINSTALLING` keep the lifecycle renderers, because an update or an uninstall is one artifact's
  action.
- **Status:** accepted.
- **Reason:** an install is confirmed once and may establish several artifacts (D-064), so drawing
  it through `render_success` would have to pick one member to name and drop the rest — including a
  member that never ran, which is exactly the member somebody needs to see. Offering an undo the
  transaction cannot perform would be worse than offering none.
- **Consequence:** a `not-attempted` member is drawn like every other status rather than filtered
  out for having no steps, and the undo refusal on screen 11 carries the member's own reason. The
  authored-manifest E2E now installs through `execute_installation` and draws 10/11 from the
  receipt that real run produced, so the transaction path has end-to-end evidence rather than
  view-level evidence only.

## D-066 — B-030's reload needed evidence, not code
- **Decision:** the durable half of B-030 is closed by acceptance evidence rather than by new
  production code. `tests/artifact_installation_e2e_test.py` now records a real install as a
  transaction into `LocalReceiptStore` and re-reads the machine with `read_consumer_machine` from
  the state root and harness root that install actually wrote — a reader that has never seen the
  proposal — asserting the artifact appears in Installed, the Collection that asked for it is still
  the reason it is there, and the transaction is one Activity entry whose receipt names the
  Selection and its members.
- **Status:** accepted.
- **Reason:** the transaction receipt gained `selection` and `artifacts` (D-064), and those fields
  cross the stored document, `activity_from_receipts` and the installed-record reader. A round-trip
  unit test proves the document; only a reload from disk proves that the next machine a person
  opens shows what the last one recorded.
- **Consequence:** an unavailable credential provider stays unavailable across the reload: the file
  provider that resolves this artifact's token at launch is not an inspector, so the reread machine
  reports the reference as `unknown` with the installation named as its dependant rather than
  inventing an answer, and no drawn screen or serialized machine carries the token. What remains
  before the default TTY route is Marketplace composition and legacy installed-state visibility,
  not durability.

## D-067 — The developer loop narrows tests; the release gate still runs all of them
- **Decision:** `scripts/affected.py` maps a change to the test modules that could have been
  affected, and `scripts/quality.py --changed` (`make check`) runs every cheap gate in full plus
  only those tests. `make quality` is unchanged in meaning: every gate, every test. Separately,
  `quality.py` now skips a gate whose tests are *provably* a subset of another selected gate's --
  `integration` discovers `*e2e_test.py`, which `unit`'s `*_test.py` already matches -- after
  checking the containment at run time rather than assuming it, and it prints the skip and its
  reason rather than dropping the gate silently.
- **Status:** accepted.
- **Reason:** the full suite took ~485s, and ~275s of that was the same tests running two and three
  times: `integration` re-ran 107 tests `unit` had just run, and `coverage` re-ran all 2,506 again.
  Every non-test gate together takes 5.7 seconds, so gate-level selection was never the lever --
  test execution was.
- **Consequence:** `make quality` is ~372s (the redundant `integration` run removed, no assertion
  lost) and `make check` is ~112s for a typical source change. The narrowing refuses far more
  readily than it narrows: any changed path that is not a `.py` file under `aart_cli/` or
  `tests/` -- a build file, a script, a fixture, a doc -- makes it decline and run everything, and
  so does a module it cannot parse, find, or place in the graph. A test that crosses a subprocess
  boundary is outside the import graph, so it runs whenever any source module changes; the
  narrower rule that would have released 30 such modules was rejected because it would have
  released `registry_cli_integration_test` and others that do drive the package, and a wrongly
  skipped test reports green without running. `coverage` is never narrowed: a percentage measured
  over part of a suite is not this repository's percentage.

## D-068 — The canonical shell composes real offers; Collections do not cross the seam yet
- **Decision:** `read_consumer_offers` reads the configured Marketplace once at composition and
  `_canonical_consumer_source` hands the result to `screens_from`, so screens 02–04a draw what the
  configured sources actually published. The catalog is still assembled by the characterized
  `load_read_only_marketplace`; that is the strangler seam, and where the offers come from can move
  to `aggregate_approved_marketplace` without the shell noticing. The compatibility target is built
  from the measured `MCP_TARGETS`, never from a list written beside them.
- **Status:** accepted.
- **Reason:** the composed application read the machine and passed `screens_from` no offers at all,
  so a person opening the canonical shell saw an empty Marketplace with their configured sources on
  disk beside it. Reading offers is an effect, so it belongs at composition rather than inside a
  draw (D-051).
- **Consequence:** Collections are declined rather than offered. A protocol-v1 Collection is
  identified by source and name alone; a canonical `Collection` is versioned and bound to the
  registry snapshot it was read from, so producing one here would mean inventing the version that
  tells two of them apart. Each is declined by name in `ConsumerOffers.declined`, because an offer
  missing from the Marketplace with no explanation reads as a source that published nothing. An
  unreadable configuration refuses startup rather than drawing an empty Marketplace: an empty one
  and an unreadable one are different facts.

## D-069 — A legacy installation is unknown, never absent
- **Decision:** `read_consumer_machine` reads the project and user `manifest.json` beside the
  canonical receipt store, and every record it finds that no canonical receipt already answers for
  becomes an `UnadoptedInstallation`. Those are assembled into the same `machine.installed` list as
  measured installations, projected by `project_unadopted_installation` with the new
  `InstalledHealth.UNKNOWN`, a single `unobserved` drift that is not repairable, and no actions at
  all. The legacy roots are required keyword arguments rather than optional ones.
- **Status:** accepted.
- **Reason:** canonical receipts are MCP-specific, while Skills, guidelines, hooks and memory are
  still installed through the setup path into `install_state`. A reader that consulted only the
  receipt store therefore reported a machine with a Skill installed as a machine with nothing
  installed, and that emptiness is not inert: it is what a later install writes over and what a
  repair finds nothing to repair. This is D-029 applied across the strangler seam -- a component
  nobody observed is drift rather than a match -- and the same rule that keeps an uninspectable
  credential `UNKNOWN` rather than absent.
- **Consequence:** one list, not two. Splitting unadopted installations into their own band would
  leave `machine.installed` still able to answer "not installed" about something installed, which
  is the exact failure being closed. `UNKNOWN` is not a fifth degree of badness and nothing derives
  it from drift; the Dashboard counts such a row as installed but neither ready, updatable nor
  needing attention, and the Doctor neither reports it as an issue nor offers to repair it. No
  action is offered because `repair` would promise reconciliation against a desired state nobody
  holds and `uninstall` a removal the canonical effects cannot describe; the legacy path remains
  the one that operates these until a kind-neutral canonical receipt replaces them. Deduplication
  compares coordinates with the version stripped: a manifest record cannot carry a version and a
  receipt can, so comparing printed forms would list one installation twice, once measured and once
  unknown. The roots are required because a caller that omitted them would silently get the lying
  machine, and no signature should make that easy to ask for by accident. A missing manifest is no
  installations in that scope; a manifest that exists and cannot be parsed is a refusal.

## D-070 — One Selection becomes one offer, and accepting it is a separate call
- **Decision:** `offer_installation` composes the four functions an install already had --
  `plan_artifact_installation`, `aggregate_requirements`, `inspect_requirements` and
  `installation_remediations` -- into one `InstallationOffer` carrying the planned installations,
  the measured facts, the remediations that could be agreed to, and one observation per artifact.
  It selects nothing and mutates nothing; `begin_installation` remains the second call, and
  `InstallationOffer.selected()` is the convenience for a caller with nobody to ask.
- **Status:** accepted.
- **Reason:** every part of a canonical install was verified and none of it was reachable. The only
  caller of `plan_artifact_installation` was a test that wired the four together by hand, so the
  shell's action handler and the public commands would each have had to repeat that wiring -- and
  two copies of it disagree the first time one changes. This is the composition both need.
- **Consequence:** the whole Selection plans or the offer refuses, because offering the half that
  planned would let somebody confirm an install of two artifacts and receive one, which is the
  failure `execute_installation` prevents one layer down (D-064). `facts` in and `facts` out are
  deliberately different values: going in they are this machine's remediation capabilities, which
  decide which installer a plan may choose, and coming out they are what the inspection port
  measured. Observation is a required port rather than a default, because `begin_installation`
  refuses an unobserved artifact on purpose (D-029): an observer that cannot look refuses, since
  reporting an empty state would say "nothing is installed" about a machine nobody managed to look
  at, and a first install would then write over whatever is there. Remediation selection stays out:
  a non-interactive command accepts the whole offer or none of it, while screens 07 and 08 pass the
  subset somebody ticked, and the offer must not decide for either.

## D-071 — An installed artifact's own tree lives beside the manifest that records it

> Superseded by D-332 (2026-09-19): runtime trees belong to individual harness targets; the
> central aart-cli home holds canonical content and installation metadata. Text below is history.
- **Decision:** `artifact_root(coordinate, scope, project_root=…, data_root=…)` places the tree an
  artifact owns -- payload, environment, interpreter -- at `<project>/.agent-artifacts/runtimes/
  <source>/<kind>/<name>` for project scope and `<data_root>/runtimes/<source>/<kind>/<name>` for
  user scope. Pure path policy in `domain/`: no filesystem, no working directory, no environment.
- **Status:** accepted.
- **Reason:** nothing decided this. The only answer in the repository was a path typed into an
  end-to-end test (`.tabnine/agent/aart/mcp/github`), which is fine for a test and useless to a
  command, and it is also wrong as a rule: it puts the tree inside one harness's directory when one
  artifact may register with several, so uninstalling that harness's registration would look like it
  should take the runtime with it.
- **Consequence:** the two roots are exactly the two `install_state_paths` already uses, so the
  manifest and the runtime it records are siblings rather than two places to look. The source is
  part of the path because two sources may publish the same name and they are not the same artifact.
  The version is deliberately absent: an update reconciles the one installation that is there rather
  than installing a second beside it and leaving somebody to work out which is live -- which is also
  what makes the root stable across the desired-state reconciliation CP-11 and CP-12 are built on.
  No harness name appears anywhere in it.

## D-072 — Supporting an effect means being allowed to carry it out
- **Decision:** `EffectInterpreter.supports` answers whether this interpreter may perform this
  effect, not whether it recognizes the effect's type. `FileEffectInterpreter` and
  `RuntimeEffectInterpreter` additionally require that they own the path the effect names,
  `HarnessEffectInterpreter` that it holds a matching registration *and* that the effect names the
  artifact it was built for, and `CredentialEffectInterpreter` that it was given the reference.
- **Status:** accepted.
- **Reason:** `_dispatch` takes the first interpreter that says yes, and one Selection is one
  transaction (D-064), so a Collection of two MCP artifacts hands the executor one interpreter tuple
  with a file interpreter per artifact. Under the type-only answer the first one claimed every
  `WriteFile` in the transaction -- including the second artifact's -- and then refused it for being
  outside the environment it owns. A bulk install of two artifacts therefore could not execute at
  all, which INV-130 and INV-138 require.
- **Consequence:** an effect nobody may carry out now fails as "no interpreter" rather than as the
  wrong interpreter's ownership refusal, so the message names the real fault. This narrows dispatch
  and never widens it: the ownership, registration and reference checks that produced those
  refusals still run inside `apply`, so an interpreter reached directly refuses exactly as before.

  The harness half is the one that was not failing closed. `ConfigureHarness` names the harness and
  the artifact but never the server, so two artifacts registering with the same harness were
  indistinguishable to an interpreter matching on the harness alone: the first would answer for the
  second artifact's step and register *its own* server under it. That is a wrong write rather than a
  refused one, and no later inspection of the second artifact would notice, because the entry it
  looked for would be present and correct. `HarnessEffectInterpreter` therefore takes the artifact
  it may register as a required argument -- the same doctrine as the content it may write and the
  reference it may act on, which are also supplied at construction rather than read off the effect.

## D-073 — One confirmed Selection gets one capability-bound interpreter set

> **CP-26 supersession (2026-09-19):** Per-provider interpreter composition remains valid; any deduplication of credential references across installation owners is superseded by D-333. Each target needs its own provider item.
- **Decision:** `interpreters_for` assembles the execution adapters for all planned installations
  before execution: one file, Python-runtime and artifact-bound harness interpreter per artifact,
  and one credential interpreter per provider holding the deduplicated references that name it.
  A referenced credential provider with no supplied adapter refuses the assembly before the
  mutation lock is taken. No credential value crosses this composition boundary.
- **Status:** accepted.
- **Reason:** the public commands and the shell action handler need the same adapter set. Leaving
  that wiring in each caller would duplicate security-sensitive ownership rules and had already
  hidden a multi-artifact ambiguity: two artifacts may register with the same harness, while a
  `ConfigureHarness` effect names the artifact rather than the server. A harness-only interpreter
  match could therefore carry out the second artifact's effect with the first artifact's
  registration.
- **Consequence:** `HarnessEffectInterpreter` is explicitly bound to the artifact whose
  registrations it holds, and both dispatch and direct application reject another artifact. Two
  artifacts sharing a provider share its one adapter, while missing providers are named as a
  composition failure instead of surfacing after files have been written. The authored-package E2E
  now installs through this assembler, proving the verified object-store package, generated
  launcher, owned environment, harness registration and provider reference all execute through the
  production composition rather than a test's hand-wired tuple.

## D-074 — Preparation and completion are the two halves of one installation action
- **Decision:** `prepare_installation_action` composes an `InstallationOffer` and
  `begin_installation` into one immutable `PreparedInstallationAction`; the caller supplies the
  remediation subset somebody selected, while `None` is the explicit non-interactive convention
  for accepting the whole offer. `complete_installation_action` accepts only that preparation's
  structural `ObjectDigest`, executes its whole proposal once, records one transaction plus each
  installed member, and returns a flow whose outcome is the exact durable transaction receipt.
- **Status:** accepted.
- **Reason:** the shell and four public command seams otherwise have to repeat the most sensitive
  order in the workflow: offer, accept, compare review, execute, project, record action, record
  installed members. Preserving the digest only inside either adapter would allow the other to
  execute a recomputed plan, while recording per member would reopen D-064's fragmented receipt.
- **Consequence:** a mismatched review is refused before the mutation lease, inspection or store is
  touched. Resolution, placement, input collection, effect adapters, inspection, the lease,
  persistence and the clock remain explicit caller-owned boundaries; this operation invents none
  of them. The authored-package E2E now uses this action and the D-073 assembler, proving one
  verified object-store package is offered, reviewed, executed, durably recorded and started by its
  harness without test-only orchestration between those stages.

## D-075 — A version's package digest and its store object digest are two values
- **Decision:** `RegistryArtifactVersion` carries `canonical_digest` and `object_digest`.
  `canonical_digest` stays the CP-05 tree digest of the promoted package with `provenance.json`
  excluded; `object_digest` is the store envelope digest over every entry, provenance included.
  Promotion computes the second where it writes the package and records it in the version record,
  the reference record and the catalogue, and `validate_promoted_registry` checks it against the
  vendored files exactly as it already checks the first.
- **Status:** accepted.
- **Reason:** CP-13 had treated them as one value, and they are not equal by construction. The
  consequence was silent and total: `placement_for` asked the object store for the package digest,
  the store addresses objects by their envelope digest, and the read returned nothing -- an install
  that resolves a version correctly and then reports that this machine does not hold what it just
  resolved. Nothing in the resolver or the store was wrong; the two were being asked to agree on a
  value neither of them computes.
- **Consequence:** the seam between an approved version and the bytes on this machine now names
  which digest it means, so neither can be substituted for the other by inference. A legacy row is
  still not evidence of approval and cannot manufacture either digest. The cost is one more
  immutable field on a published version, which is deliberate: both digests are part of what
  `_immutable_version_fields` refuses to let a republication change.

## D-076 — One adapter composes a configured install, and it derives its own roots
- **Decision:** `prepare_configured_installation` and `complete_configured_installation` are the
  single production composition over the D-074 action. They take an `InstallationHost` -- data root,
  project root, user home, scope, profiles -- and derive the state root, the harness root and the
  lock scope from it rather than accepting them. Preparation returns the screen-07 form when an
  input is unanswered and a reviewable action when none is; completion executes only the confirmed
  review digest and then re-reads the machine from disk.
- **Status:** accepted.
- **Reason:** every port the action needs was explicit and correct, and nothing supplied them. The
  shell's action handler and each of `install`/`update`/`uninstall` would have composed resolution,
  placement, capabilities, inspection, observation, interpreters, the lease, the receipt store and
  the clock independently. Two copies of that disagree the first time one changes, and the
  disagreement is silent, because both copies install something.
- **Consequence:** the roots are derived because preparation and completion have to act on the same
  machine, and a pair of roots passed twice can be passed differently -- an install prepared against
  project scope and completed against user scope would take the wrong lease and record into the
  wrong store, which no later inspection would report as anything but a missing installation.
  Unanswered inputs come back as the form rather than as a refusal, because screen 07 exists for the
  answer "not yet"; `action is None` holds exactly while the draft is not ready, and the type
  refuses to exist in any other combination. Remediation capabilities are measured or supplied, one
  per dependency backend this interpreter can actually run, one per credential adapter handed in and
  one per targeted profile: nothing is assumed to exist because it usually does. The returned
  machine is read after the run rather than assembled from the run, so an install that half-worked
  is visible as what it left behind instead of what it intended.

## D-077 — Delivering an artifact into a harness is a configuration mutation

- **Decision:** an artifact a harness reads rather than starts is installed by `DeliverArtifact`
  and removed by `WithdrawArtifact`, two effects at `CONFIGURATION_MUTATION` beside
  `ConfigureHarness`/`UnconfigureHarness` -- not by `CopyTree`/`RemoveOwnedPath`. A placed
  installation is recorded by `PlacedArtifactReceipt` and converges to a payload plus one
  `DELIVERY` component per harness, with no launcher, environment or dependency component at all.
- **Status:** accepted.
- **Reason:** INV-010 keeps artifact kind, package format and runtime protocol separate, and the
  canonical pipeline had not: it required a launcher, an interpreter and a transport of every
  installation, so four of the five kinds could not be planned, executed or recorded through it
  (B-033). Reusing `CopyTree` would have carried `LOCAL_MUTATION`, and a policy ceiling set there
  would then refuse to register an MCP server while permitting a Skill to be written straight into
  the directory that same harness reads. That is the same act at a lower stated risk, which is
  exactly what Fast review is forbidden to hide.
- **Consequence:** the delivery destination is the harness's, so withdrawal removes only what this
  installation delivered rather than a path AART claims to own; a withdrawal is reversible in the
  way an entry in a settings file is, because the payload it was made from still stands. The
  receipt records each delivery's source and the receipt refuses one outside the artifact root, so
  a repair copies from the artifact that owns it and never from somewhere nobody chose. One harness
  reads one delivery, because the reconciler names a delivery component by its harness and two
  would collide into one -- a hook's settings entry stays a `ConfigureHarness`, which is what it is.
  No `LAUNCHER` component is emitted for a placed artifact rather than an empty one: a reconciler
  comparing components would read a missing launcher as drift and repair it into a process nobody
  installed.

## D-078 — Permission hardening must remain reversibly owned

- **Decision:** immediately before recursively removing an AART-owned payload or an exact
  capability-bound harness delivery, restore owner read/write/search bits on directories inside
  that tree. Do not follow or chmod directory symlinks, and never change the parent directory or a
  sibling. File contents and permissions outside the named tree remain untouched.
- **Status:** accepted.
- **Reason:** promoted object trees and their delivered copies may deliberately retain read-only
  owner modes. On macOS, recursive removal then fails at the first child because deleting a
  directory entry requires write permission on its parent. The effect had already passed its
  ownership/capability check, but AART's own hardening made a reviewed uninstall impossible and
  left a half-removed installation.
- **Consequence:** permission restoration is a removal implementation detail, not a new effect or a
  widened authority. A delivery interpreter can alter only the destinations it was constructed
  with, and a file interpreter only paths its `ArtifactEnvironment` owns. Tests freeze nested trees
  read-only, preserve neighboring harness artifacts and prove symlink targets survive both removal
  paths.

## D-079 — Public install strangles by configured source kind

- **Decision:** `marketplace install` routes a Selection through the configured canonical action
  when every member is a direct artifact and its explicit source, or the configured default for an
  unqualified selector, is an enabled `RegistryGit` source. Direct/local sources and Collections
  remain on the characterized legacy route. The public envelope stays stable while `review` is the
  `consumer_plan_to_data` projection and `receipt` is `receipt_detail_to_data`; human text renders
  those same canonical values.
- **Status:** accepted.
- **Reason:** a promoted registry snapshot has approved version and object identities that the
  legacy root-manifest reader neither understands nor may infer. Routing by coordinate kind alone
  would send an unapproved local Skill through the approved resolver, while routing every install
  at once would strand Collections that protocol v1 cannot version (B-031). Source kind is the
  narrow authority boundary already present in configuration.
- **Consequence:** a stale `--expect` digest refuses before target mutation, and completion writes
  canonical installation and activity receipts rather than the legacy manifest. Canonical `status`
  is now the next seam because the legacy status reader cannot report that receipt. Explicit
  symlink mode is refused rather than silently copied until B-035 exists; this does not alter the
  local/direct legacy behavior still under characterization.

## D-080 — Public canonical status measures the requested durable view

- **Decision:** `marketplace status` reads `read_consumer_machine` when its explicit Selection, or
  its configured default when no coordinate is supplied, belongs to an enabled `RegistryGit`
  source. The machine reader may be narrowed by scope and harness profile: canonical receipts are
  selected by their measured registrations or delivery destinations, and legacy manifest records
  by their recorded scope/profile. The stable command item keeps `status: current` to mean that a
  durable installation record is present, while the additive `health` field carries the measured
  `ready`/`update`/`attention`/`broken`/`unknown` state. Human text renders the same
  `InstalledArtifactView`.
- **Status:** accepted.
- **Reason:** the new public install writes a canonical installation receipt and no legacy
  manifest, so the legacy status path necessarily reported it as absent (and could fail earlier
  while trying to parse a registry root as a legacy source). Reading a receipt alone would still
  be insufficient: status must detect drift on disk, and a project-scoped request must not expose a
  user-scoped installation merely because canonical receipts share a durable store.
- **Consequence:** a later invocation reports an approved-registry Skill installed by the public
  command, an edited delivery reports `health: attention`, and the opposite scope/profile remains
  absent. Empty canonical state remains a successful empty result. Direct/local sources retain
  their characterized legacy source-availability semantics until their own route moves; `update`
  is the next public lifecycle seam.

## D-081 — Supersession is decided by the plan, not by the command

- **Decision:** `propose_installation` accepts a `previous` mapping of unversioned coordinate to the
  `DesiredState` each artifact is replacing, and `supersession_intent` turns the pair into
  `UPDATE`, `REPAIR` or a refusal. Public `marketplace update` therefore rebuilds its Selection from
  the canonical records rather than from typed coordinates, pins no version unless somebody pinned
  one, and never decides for itself whether the approved version is newer.
- **Status:** accepted.
- **Reason:** the command does not know the resolved version until after resolution, so deciding
  update-vs-install there would need a second, throwaway preparation. Keying `previous` by
  unversioned coordinate is what lets one side carry the installed version and the other the
  resolved one; a versioned key could only ever agree with one of them.
- **Consequence:** `update` on an artifact already at the approved version reports `current` and
  writes nothing; an older approved version is refused by name as a downgrade rather than applied;
  and `artifact_root` staying version-independent means an update converges in place.

## D-082 — A payload is judged by its content, not by its presence

- **Decision:** `PlacementObservation` carries a measured `payload_digest` beside
  `payload_present`, produced by the extracted `tree_digest_at`. `ComponentState` for the payload is
  `MATCHED` only when that digest equals the receipt's, `DIVERGENT` when it differs, and `UNKNOWN`
  when nobody could measure it.
- **Status:** accepted.
- **Reason:** `artifact_root` is version-independent, so an update writes the new version into the
  directory the old one occupies. Presence-only judgement therefore reported an already-converged
  payload, the `CopyTree` was skipped, and the harness kept reading the previous version's content
  under the new version's name -- reported as a successful update.
- **Consequence:** an edited payload is drift a repair can find, an unmeasurable one says so rather
  than passing, and `FileEffectInterpreter._copy` had to become convergent: it removes an existing
  destination tree (clearing the object store's read-only modes first) before copying.

## D-083 — Uninstall runs through the install executor, from receipts alone

- **Decision:** `RemovalProposal` is planned from `InstalledRecord`s -- never from resolution -- and
  `execute_installation` is widened to `ReviewedTransaction = InstallationProposal | RemovalProposal`
  so a removal runs under the same scope lease, the same confirmed review digest and the same
  per-member accounting. `prepare_configured_uninstall` measures each member against the state the
  removal converges to, which is the vocabulary the executor re-measures in at preflight.
- **Status:** accepted.
- **Reason:** the load-bearing properties of a transaction -- one lease, one review, every member
  accounted for -- are direction-independent, and a second executor would be the half that drifts.
  Planning from receipts is what keeps `_PROJECT_LOCAL`'s existing guarantee: an installed artifact
  outlives the configured source that delivered it, so removing the subscription must not strand it.
- **Consequence:** a converged release forgets its record, so a later `status` reports nothing
  installed rather than an installation nothing can find; withdrawal interpreters stay bound to the
  deliveries the receipt names, so a neighbouring Skill in the same harness directory survives; and
  credentials are retained by default, with no credential adapter required unless the reviewed
  removal actually deletes one.

## D-084 — A memory artifact owns a region of a file, not the file

- **Decision:** memory is installed by `MergeManagedBlock`/`UnmergeManagedBlock` rather than
  `DeliverArtifact`. `MEMORY_TARGETS` is its own measured table, deliberately not a
  `DeliveryTarget`: a delivery destination must name the artifact, and a memory destination must
  not, because every memory artifact for a harness shares one file with the user. The receipt
  records an `ArtifactMerge` whose digest covers the block body as stored, never the file, and the
  reconciliation component is `MERGE`, named by the harness that reads it.
- **Status:** accepted.
- **Reason:** every measured memory location -- `CLAUDE.md`, `.claude/CLAUDE.md`, `TABNINE.md` -- is
  a file a person writes in. Delivery replaces its destination, so installing memory as a delivery
  would destroy the user's own notes, and digesting the file would report every note they added
  afterwards as drift in an artifact that had not changed.
- **Consequence:** a memory artifact installs, reports health, detects an edited block as drift,
  ignores writing beside it, and uninstalls leaving the file. The `ManagedBlockInterpreter` refuses
  three things rather than guessing: a symlinked destination (never followed, per D-078), a
  destination that is not UTF-8 text, and a file whose markers are damaged. It also preserves the
  mode of a file it did not create, which `write_atomic` alone would have reduced to 0600. Tabnine
  has no user-scope memory target on purpose: that build documents no always-loaded global
  instruction file. Hooks stay open (B-034), because a hook needs a list merge with an identity
  tuple rather than a delimited block.

## D-085 — A hook is delivered and merged, and its descriptor must say when it runs

- **Decision:** a hook is installed by both halves at once. Its script is an ordinary
  `DeliverArtifact` into a directory named for the artifact, and what makes the harness run it is a
  `MergeSettingsEntry` owning one element of one list inside a settings file the harness and its
  user share. `HOOK_TARGETS` keeps the script directory, the settings file, the event map and the
  entry shape as one measured fact per harness/scope, and `delivery_target` routes
  `ArtifactKind.HOOK` through it rather than through a second `DELIVERY_TARGETS` row. Identity is
  `(matcher, command)`, the entry is modelled as a typed `HookEntry` rather than rendered from a
  `${...}` template, and `payload/hook.json` now requires `event` and `matcher` beside the existing
  `name` and `command`.
- **Status:** accepted.
- **Reason:** the two halves are one artifact and cannot be recorded separately: a hook whose script
  is placed and whose entry is not installs cleanly and never runs. Keeping the three hook facts in
  one table stops a build's script directory and its settings file from drifting apart, and keeping
  the entry typed keeps an untyped renderer out from between what somebody reviewed and what is
  written into their configuration. The descriptor rule was strengthened rather than worked around:
  without an event there is no slot to write the entry into and without a matcher there is nothing
  for the harness to match, so a package missing either compiles into something nothing can place
  -- and the author is the only person who can still fix it.
- **Consequence:** a hook installs, reports health, detects an edited entry as drift, ignores
  another hook added beside it, and uninstalls taking its entry and its script while leaving the
  settings file, the user's own configuration and every other hook intact. The list itself is never
  removed on uninstall: it is the harness's key, not this artifact's.
  `SettingsEntryInterpreter` refuses rather than guesses -- a symlinked destination (D-078), a file
  that is not JSON, a document that is not an object, and a list holding something other than
  entries -- and preserves the mode of a file it did not create. `package_hook` refuses a command
  that does not begin `${SCRIPT_DIR}/` or names a file the package does not carry, and refuses a
  script that is not executable, because a hook that installs and then does nothing is worse than
  one that refuses to build. Tabnine has no user-scope hook target on purpose: that build documents
  no user-global hook discovery location. B-034 is now closed.

## D-086 — A repair may only put back what the receipt describes

- **Decision:** `prepare_configured_repair` takes an already-measured `InstalledInspection` rather
  than measuring again, resolves nothing, and `interpreters_for_receipt` builds the adapter set from
  the receipt alone. An `InstallationReceipt` records `launcher_digest` and never launcher content,
  so no launcher bytes are offered; a repair step that would rewrite the launcher fails closed at
  that one step rather than writing something nobody planned.
- **Status:** accepted.
- **Reason:** a repair is the lifecycle that has to work when nothing else does -- the source
  unsubscribed, the registry unreachable, the object store pruned. Re-measuring would answer a
  different question from the one on the screen, and re-resolving would make repair depend on the
  very thing that is usually broken. The receipt is the only thing guaranteed to still be there.
- **Consequence:** everything a receipt can describe is repairable -- deliveries, merges, settings
  entries, harness registrations, environments, dependencies -- and the tests prove a deleted
  delivery is restored after the source has been disabled. What a receipt cannot describe is refused
  by name ("nothing here holds the content ... names") instead of approximated. A wrong confirmed
  digest is refused before any write, and a machine that moved between the review and the
  confirmation is refused under the lease.

## D-087 — A refusal is drawn where it was asked, never raised

- **Decision:** the production `ConsumerActionHandler` never raises on a refused action. It returns
  `ACTION_PREPARED` with an empty `review_digest`, or `ACTION_RECORDED` with empty `text`, which the
  reducer already reads as "nothing was established", and carries the diagnostics as a
  `ConsumerScreens.notice`. The notice is rendered only on the screens an action lands on
  (`_ANSWERABLE`); everywhere else it would be an answer to a question nobody asked there.
- **Status:** accepted.
- **Reason:** a persistent terminal application that threw on an artifact that failed to resolve
  would take the session down with it, losing the selection and everything else in flight. The
  reducer already had a representation for "nothing was established"; inventing an error path beside
  it would have given the same fact two spellings.
- **Consequence:** an action on something that is not installed, an offer the registry has since
  withdrawn, a confirmation naming a different plan, and a selection with unanswered inputs are all
  drawn under the screen they were asked from, with the session left exactly where it was. This is
  also how Fast keeps from hiding material risk: the reason is on the screen, not swallowed.

## D-088 — The Marketplace projects configured registries, and trust is the promotion record

- **Decision:** `read_consumer_offers` now reads `io/configured_offers.read_configured_marketplace`
  instead of the characterized protocol-v1 loader. An offer is an approved *published, vendored,
  non-deprecated* version of a configured `RegistryGit` source, read from `registry/versions/*` --
  the same approval identity `resolve_configured_selection` resolves against. Each offered version's
  published package is re-rooted and recompiled with `compile_native_package`, so the row's
  compatibility, digests and setup capabilities come from the package the registry published rather
  than from a second copy of the rules. An enabled source that is not a registry still contributes
  its health and offers nothing. Trust comes from the promotion that approved the version:
  `load_registry_promotions` reads `registry/promotions/<candidate_id>.json` back with the writer's
  own canonical form, and its `effective_policy_result` becomes the offer's `ReviewRecord` policy.
- **Status:** accepted.
- **Reason:** INV-026 -- "a marketplace is a human-facing projection over configured registries; it
  does not silently redefine registry trust decisions." The two layouts had drifted apart: the shell
  offered artifacts from native sources that `prepare_configured_installation` could not resolve,
  and refused outright on a canonical published registry, so the composed application could not
  install what it offered. Deriving trust from anything other than the promotion record would be
  restating an approval the registry alone can make -- and leaving `review=None` understated it to
  `unverified`, which is redefining the registry's decision downward.
- **Consequence:** what is browsed in the canonical shell is installable from it. One version is
  offered per identity -- the highest approved SemVer, which is what an unconstrained request would
  resolve to -- and an older approved version is superseded rather than declined, since it is still
  reachable under the same row. Everything approved but not offerable is declined by name:
  Collections (B-031), referenced versions with no verified content in the snapshot, revoked
  versions, and deprecated ones, whose warning the row has nowhere to render yet (B-036). A version
  whose promotion record is missing is refused rather than offered with a review nothing evidences.

## D-089 — A promotion rebinds every approved version record to the snapshot it produces

- **Decision:** `plan_bulk_promotion` rewrites `registry/versions/<kind>/<name>/<version>.json` for
  the versions it retains as well as the ones it promotes, replacing each retained record's
  `registry_snapshot` with the digest of the registry content this transaction produces. Retained
  records are written as mutable changes; newly promoted ones stay immutable. The plan's `versions`
  field still carries only the transaction's own versions, because `PromotionPlan.__post_init__`
  requires one audit per version and `load_registry_versions` already returns the full validated set.
- **Status:** accepted.
- **Reason:** `registry_snapshot` is the digest of the whole registry's approved content, and
  `validate_promoted_registry` requires every version record to bind one exact digest. Promoting
  anything changes that content. Rewriting only the new records left the second and every later
  promotion of a registry unreadable to every consumer -- reachable from `aart-cli registry promote`, so
  a live defect rather than a fixture problem (B-037). The alternative, narrowing `registry_snapshot`
  to the version's own package, would drop the property that an approved version names the exact
  registry state it was approved against, which is what makes an approval auditable after the fact.
- **Consequence:** rebinding is metadata only -- the package at a published coordinate is never
  rewritten, guarded by `test_a_second_promotion_leaves_the_first_package_byte_identical`. It stays
  inside one reviewed transaction, so a promotion is still all-or-nothing and no record is ever
  bound to a snapshot that was not itself reviewed. Registries can now hold many approved versions
  across many transactions, which is what an identity with more than one released version requires.

## D-090 — Screen 28 is a durable preference, and the reducer asks for it to be kept

- **Decision:** the four controls of accepted screen 28 are row identities (`SETTING_ROWS`), the
  screen has rows and a cursor like every other list, and Enter or Space on the focused row emits
  `TOGGLE_SETTING`. `v` and screen 28's Detail level are one preference, so `TOGGLE_PROFILE` now
  goes through the same `_apply_setting` path. Both emit a `PERSIST_SETTINGS` command; the reducer
  stays pure and the shell's injected `settings_writer` is what makes the preference outlive the
  session. `io/consumer_settings.py` keeps it at `<data_root>/state/consumer-settings.json`, mode
  `0600`, written atomically. `opening_state` seeds the session's profile and stored settings
  together, and screen 28 draws `state.settings` rather than the composed source's copy.
- **Status:** accepted.
- **Reason:** Product Specification 161.10 accepts Settings with four controls and makes Maintainer
  Mode the boundary that hides Sources, Candidates, Promotion, Registry Diff, Validation and
  Publish. A preference that dies with the terminal is not a setting, and an opt-in that has to be
  re-chosen every session is not an opt-in -- which also makes this a prerequisite for CP-14, whose
  whole surface is behind that toggle. Only `v` could change anything before, and nothing was ever
  written down.
- **Consequence:** a stored value AART cannot mean is refused rather than repaired, because
  falling back to Fast after somebody chose Verbose, or to Maintainer Mode off after they turned it
  on, is the frontend deciding for them; `_canonical_consumer_actions` therefore refuses instead of
  opening on a view that contradicts what screen 28 was last told. A shell composed with no
  `settings_writer` raises when a preference changes rather than silently forgetting it, so a
  frontend without durable storage is a test double by construction. The file holds preferences
  only -- no coordinate, registry, credential or path -- so it says nothing about what is installed.

## D-091 — The last of CP-13's legacy authority is a CP-14 dependency, not a product question

- **Decision:** CP-13's remaining legacy retirement -- `commands/marketplace.py` routing Collections
  and direct/local sources through `consumer/application.py` and the `setup_engine`/`installation`/
  `lifecycle` stack -- is sequenced behind CP-14 rather than treated as blocked on two open product
  questions. B-031 and B-038 are reclassified accordingly. CP-13 is otherwise complete: every
  accepted screen 01-29 now draws from canonical views over a real machine, and the coverage table
  records what closed each row.
- **Status:** accepted.
- **Reason:** both questions are already answered by the Product Specification, and both answers
  land in CP-14. Section 145.1 states a Collection is *versioned* and its example declares
  `version: 2.1.0`; the gap is that `CollectionManifest` carries no version and
  `discover_author_manifests` never looks at a collection root, so nothing has ever compiled,
  promoted or published a Collection as a registry artifact. EXECUTION_PLAN CP-14 owns "collection
  candidates". Section 1737 lists Source as the origins a *registry* pulls from, and INV-019-INV-026
  describe consumer installation entirely over approved registry content -- INV-021: installing an
  approved vendored registry artifact uses the registry snapshot, not the author repository. CP-14
  owns Sources screens 31-34. So the canonical consumer seam offering nothing from a native source
  is the specified behavior; it is the legacy route's direct native install that has no basis.
- **Consequence:** no legacy module is removed in CP-13, and none is removed on a guess: the two
  routes that still reach legacy authority are exactly the two CP-14 gives a canonical home. Nothing
  installable is lost in the meantime, because the legacy route still operates both. CP-13's own
  acceptance does not wait on that removal, and the removal criteria in the slice file stand as
  written -- public machine-output tests first, deletion after.

## D-092 — Maintainer screens are a separate catalog inside the one application state machine

- **Decision:** screens 30–53 are `MaintainerScreen`, separate from the consumer-only
  `ConsumerScreen` enum, and `ApplicationScreen` is the union carried by the existing
  `ConsumerSession`, UI events, commands, reducer, keymap and shell. `navigation_targets` takes the
  durable Maintainer Mode value: while off it exposes no Maintainer target and even a direct forged
  navigation event is refused; while on it adds only screen 30 to the Dashboard roots, with the
  complete Maintainer graph reachable beneath it. A state cannot be seeded on a Maintainer screen
  while the setting is off. Dashboard rows and Enter targets derive from this same graph.
- **Status:** accepted.
- **Reason:** Product Specification 161.10, 162 and INV-193 make the whole Maintainer surface an
  opt-in advanced area, while 164 requires screens 30–53 to share the persistent application. One
  widened enum would make CP-13's invariant that every consumer screen is implemented falsely
  include unfinished Maintainer bodies; a second reducer would split navigation and key semantics.
  Separate catalogs inside one typed state preserve both truths. Deriving the drawn Dashboard menu
  from the guarded graph also fixes a discovered reachability defect: the canonical Dashboard had
  no rows or Enter target, so a default terminal could not reach Settings to enable the mode.
- **Consequence:** disabling the preference hides Sources, Candidates, Validation, Promotion,
  Registry Diff and Publish by construction, not by renderer convention. The grouped accepted
  screens have stable internal identities for incremental implementation without being counted as
  implemented merely because their names exist. Every future Maintainer renderer/action joins the
  existing session and keymap, and a test that bypasses the terminal cannot cross the mode boundary.

## D-093 — Maintainer Source views bind configuration, health and one exact Source Scan

- **Decision:** screens 30–32 project from a `MaintainerSourceView` that binds one non-registry
  `ConfiguredSource`, its `SourceHealth`, and an optional `SourceScan`. When a scan is present its
  alias and pinned revision must equal the current durable Source observation; mismatched or
  source-less scans are refused. Candidate/manifest counts and target registries come only from the
  scan's active `CandidateBundle`s. `MaintainerDashboardView` aggregates those already-projected
  values and supplied activity; it performs no read, discovery, validation or clock access.
- **Status:** accepted.
- **Reason:** Product Specification 164.1–164.2 requires the Maintainer Dashboard and Sources views
  to distinguish authoring Sources from registries and to report real Candidate state. Configuration
  alone cannot say what was discovered, Source health alone cannot say what compiled, and a scan
  from another revision would combine observations that never coexisted. Counts inferred from file
  names in a renderer would also duplicate CP-04/CP-05 discovery authority.
- **Consequence:** Fast shows source/candidate outcomes and an abbreviated revision; Verbose reveals
  the full pinned revision, target registries, state counts and already-redacted diagnostics. The
  shared screen source can draw and navigate screen 30, Source list and Source detail from injected
  immutable views. Production composition must now provide the matching durable scan; it may not
  silently reconstruct a previously reviewed Candidate state as New on every application start.

## D-094 — Candidate history is an atomic index over retained immutable compiled objects

- **Decision:** one configured authoring Source keeps its current `SourceScan` beneath its managed
  Source instance at `candidates/current.json`. The strict canonical index records complete
  Candidate lifecycle metadata and references compiled artifact envelopes by their SHA-256 object
  digest; those immutable envelopes live below `candidates/objects/sha256/`. A writer publishes and
  verifies every object before atomically replacing the private-mode index. Objects no longer named
  by the current index are retained as audit evidence. The reader loads only exact digests named by
  the bounded canonical index and refuses missing, corrupt, mismatched or symlinked state.
- **Status:** accepted.
- **Reason:** INV-229 and INV-239 make superseded and digest-aware rejected Candidates durable
  product history. Recompiling an author repository on application startup would reconstruct every
  Candidate as New, while embedding compiled payloads in an ever-growing mutable index would erase
  the already-established content-addressed object boundary. Publishing objects before the one
  pointer-like index also gives interruption an honest outcome: at worst an unreferenced retained
  object, never a current scan that references bytes which were not established.
- **Consequence:** screen composition can recover reviewed, rejected, promoted, removed and
  superseded state without scanning a repository or guessing. Missing history remains distinct from
  corrupt history; a corrupt store is not presented as zero Candidates. Serialization additionally
  refuses an active Candidate that is not the exact history record, another Source alias, another
  pinned revision or non-canonical ordering. Source Sync must perform the write while holding the
  existing per-instance mutation lease; this adapter supplies atomic publication, not a second lock
  or lifecycle authority.

## D-095 — Maintainer Source screens are one composed observation, not live draw-time reads

- **Decision:** `io/maintainer_views.read_maintainer_views` walks configured non-registry Sources
  once, reads each current Source observation and its Candidate-history index once, and projects the
  already-bound D-093 views. Registry Sources are excluded because screens 31–34 are authoring
  Sources, not approved registries. The resulting immutable `MaintainerViews` travels in
  `ConsumerActionContext` and through every `screens_from` refresh; `_canonical_consumer_actions`
  composes it beside the consumer machine, offers and settings before the shell starts.
- **Status:** accepted.
- **Reason:** Product Specification 164.1–164.2 requires Source health and Candidate counts to
  describe the same pinned observation, while D-051 keeps filesystem and clock effects outside a
  draw. Re-reading either side in a renderer could combine a new Source pointer with old Candidate
  state. Silently dropping a corrupt or previous-revision history would instead present an observed
  failure as zero Candidates.
- **Consequence:** absent history means a configured Source has not produced a durable scan yet;
  corrupt, missing-object or mismatched-revision history refuses the composition. A real production
  application journey now enters Dashboard → Maintainer Dashboard → Sources → Source Details and
  renders the persisted Candidate count with no hand-injected view. Screens 33–34 must refresh this
  same context only after a successful Source Sync and durable reconcile write.

## D-096 — Pinned Source revisions retain their origin kind

- **Decision:** the canonical immutable revision of a Git Source remains its 40-lowercase-hex
  commit, while a local authoring Source uses `local:<snapshot-sha256>`. The shared domain accepts
  exactly those two forms. Native authoring provenance records `origin.kind: local`, the normalized
  absolute configured location and that tagged revision for a local Source; the existing v1 JSON
  field remains named `resolved_commit` for wire compatibility even though its value is the tagged
  Source revision. `SourceScan`, artifact provenance and Candidate history carry the same value
  end to end.
- **Status:** accepted.
- **Reason:** `read_local_snapshot` already establishes immutability by hashing the exact safe tree,
  and the Source pointer already requires `local:<that digest>`. Narrowing screens 33–34 to Git would
  violate the accepted local Source kind; truncating or disguising a SHA-256 as a Git commit would
  destroy the origin distinction and weaken audit evidence.
- **Consequence:** local Source Sync can compile, persist and strictly reread Candidate history
  without invented Git identity. Git-only registry index/provenance projections remain intentionally
  narrow for now; the CP-14 promotion increment must make the local-origin handling explicit before
  it claims that a local Candidate can be promoted, rather than silently rewriting its provenance.

## D-097 — Source Sync is one reviewed transaction under the Source lease

- **Decision:** `SOURCE_SYNC` joins the shared typed action reducer. Preparation reads the focused
  enabled authoring Source, its exact current pointer and Candidate-history index, and the configured
  default registry's exact approved snapshot, then binds those observations plus acquisition limits,
  runtime capabilities and offline/fallback semantics into one review digest. Confirmation rereads
  the registry before mutation, acquires the configured Source instance lease, rechecks the
  Source/history baseline, acquires/validates/publishes through `SourceSyncPorts`, discovers and
  compiles exact author manifests, reconciles against retained history and approved versions,
  atomically writes Candidate history, and rereads the exact scan before releasing the lease.
- **Status:** accepted.
- **Reason:** INV-007 requires review before mutation, INV-200 forbids Source Sync from promoting,
  and D-094 requires Candidate history publication to share the Source mutation lease. A nested
  `sync_source()` followed by an unlocked history write would expose a new Source pointer beside old
  Candidates; recomputing the review at confirmation would execute a plan nobody saw.
- **Consequence:** `sync_source_while_locked` is the narrow application seam for a caller that owns
  the correct instance lease. A changed approved registry refuses before the Source lock; a changed
  Source/history baseline refuses under the lock before acquisition. Successful screen 34 state is
  projected from the persisted readback, and both Fast and Verbose say that registry mutations are
  none. Compilation failure after a valid Source publication remains an explicit partial failure:
  no Candidate index is published, and the next production composition refuses the revision mismatch
  rather than presenting zero or stale Candidates.

## D-098 — Candidates are addressed by Candidate ID and narrowed by typed filter state

- **Decision:** screens 35–37 join the shared screen source. Screen 35's row identity is the stable
  Candidate ID rather than the artifact name or coordinate; screens 36 and 37 resolve their subject
  from that ID. What the list is narrowed to is `MaintainerCandidateFilter` — typed application
  state carrying selected Candidate states, Source aliases and a query — rather than string matching
  performed by a renderer; an open search box narrows that filter instead of replacing it. The raw
  canonical file diff on screen 37 is a separate `f` toggle over the same projection, off on entry
  and cleared by any navigation.
- **Status:** accepted.
- **Reason:** 164.5 makes Maintainer review semantic diff first and raw file diff second (INV-202),
  which is a statement about what is offered by default and not only about ordering inside one
  frame. Two authoring Sources may both publish an artifact called `github-mcp`, so a list keyed by
  artifact name would open the wrong Candidate, while `candidate_id_for` already binds identity to
  the package and its target registry. Filter logic living in a renderer would make a filtered
  review irreproducible across presentation profiles and terminals.
- **Consequence:** `filter_maintainer_candidates` is the one predicate and `_candidate_filter` is
  the one place the search box meets it, so screen 35's rows and body cannot disagree. Screen 53
  has a typed value to edit when it lands and needs no second filter model. Drawing 35–37 reads
  nothing from the machine: the shell is handed the composed scans `read_maintainer_views` already
  read once, and the `d`/`f` keys stay inside `key_event` as the only key interpreter (D-041).

## D-099 — Candidate validation is a named pipeline, and policy is what makes a warning block

- **Decision:** `application/candidate_validation.py` runs the ten checks 164.6 names, in that
  order, over the compiled artifact a Candidate already carries. Each check reports its own
  `ValidationOutcome` — `passed`, `warning`, `error` or `not-run` — with actionable details carrying
  path, declared and expected values. `not-run` is deliberately not a pass: a check that produced no
  evidence has not agreed that anything is fine. Live acceptance is always `not-run` here, because a
  real installation on a real machine is CP-17's, and ticking it would claim evidence nothing
  produced. Policy enters through the existing `EffectivePolicy.required_checks`: any required check
  that did not pass makes the Candidate `APPROVAL_REQUIRED` rather than `WARNING` or `READY`.
- **Status:** accepted.
- **Reason:** 164.6 makes three separations load-bearing — warnings distinct from errors, policy
  deciding whether a warning blocks promotion, and policy-required manual approval being its own
  Candidate state rather than a warning treated specially. `required_checks` already existed on
  `EffectivePolicy` and had no reader; using it is the smallest choice that satisfies all three
  without inventing new policy configuration. `assess_candidate` already ranks error above manual
  approval above warning, so the pipeline feeds it rather than re-deciding.
- **Consequence:** the same Candidate is `READY` under an undemanding policy and
  `APPROVAL_REQUIRED` under one that requires live acceptance, and neither answer is a defect.
  Several checks are re-verifications — `compile_author_snapshot` refuses most malformed manifests
  long before a Candidate exists — so their value is catching a Candidate history corrupted or
  tampered with after the fact; they are tested against deliberately doctored canonical trees.
  Two checks are reachable on artifacts that compile cleanly and are the pipeline's real teeth: a
  secret bound to a command-line argument is an **error**, because argv is readable from the process
  table, and an executable payload file is a warning the Security check names by path.
  Wiring organization configuration into `EffectivePolicy` is not done here: the canonical path
  still composes a default `EffectivePolicy()`, exactly as `io/consumer_actions.py` already does.

## D-100 — A validation row is a Candidate and a check together, and the policy judgement travels with the run

- **Decision:** screen 38's rows are `MaintainerValidationRowId` values rendered as
  `"<candidate-id>:<check>"`, parsed back by `parse_validation_row`, which returns nothing rather
  than raising for anything that is not one. Screen 40 accepts either shape — a bare Candidate ID or
  one of its check rows — and resolves both to the same Candidate. The policy judgement is composed
  into `MaintainerValidationView.review` by `project_maintainer_validation`, not derived again when
  screen 40 draws. `read_maintainer_views` takes the `EffectivePolicy` as a parameter and composes
  every active Candidate's run once.
- **Status:** accepted.
- **Reason:** the subject of screen 39 is neither a Candidate nor a check but both at once: a check
  name alone is ambiguous across Candidates, and a Candidate ID alone cannot open one check. Making
  that pair a parsed typed value rather than a string a renderer splits is what lets screens 39 and
  40 be entered directly and still know what they are about — which the shell does in practice, as
  the E2E walk enters screen 40 from a check row rather than from a Candidate ID. Returning `None`
  from the parser rather than raising follows D-087: the focus is whatever the previous screen put
  there, and a screen that cannot recognise it refuses inside the frame instead of crashing the
  session.
- **Consequence:** screen 38 and screen 40 cannot disagree about the same Candidate, because they
  read one run rather than two. Validation now happens once per active Candidate at composition
  time, which is the same place the Candidate projections are already built; drawing opens no file,
  and a test asserts it across all three screens. `EffectivePolicy` still arrives as the default at
  the canonical call sites, so wiring organization policy into configuration remains open work
  rather than something this slice guessed at. An allowlist that is `None` renders as
  "unconstrained" and an empty one as "none permitted": a policy that does not constrain runtimes
  permits every runtime, one that constrains them to nothing permits none, and a Maintainer has to
  be able to tell those apart. `RiskClass` is an `IntEnum` whose lowest member is `0`, so the review
  carries its name rather than its falsy value.

## D-101 — A promotion carries the run that approved it, and the run decides whether it may proceed

- **Decision:** `application/maintainer_promotion.py` binds one Candidate, the validation run that
  judged it, the policy behind that run and the approved registry baseline into one
  `PreparedCandidatePromotion` with a review digest. The `PromotionEvidence` it produces digests the
  validation report and the effective policy, and carries the warnings a Maintainer was shown, each
  prefixed by the check that raised it. The run's state decides promotability — `INVALID` and
  `APPROVAL_REQUIRED` are refused with the reason — rather than the state the scan recorded
  earlier. Screen 41 projects the refusal instead of raising it, and never shows a review digest
  for a review that cannot be confirmed.
- **Status:** accepted.
- **Reason:** promotion is the first Maintainer action that writes approved registry state, so what
  it records has to be the review that actually happened. Digesting the report and the policy is
  what lets an audit record answer "who approved this, against which rules" rather than only "this
  was promoted"; two policies that a digest could not tell apart could not prove which one approved.
  The run governs rather than the stored state because policy may have changed since the scan, and
  the run is what screens 38–40 actually showed. A refusal is a legitimate answer to "can this be
  promoted", and D-087 already settles that a refusal is drawn under the screen it was asked from.
- **Consequence:** `read_maintainer_views` now reads the approved state of each registry its active
  Candidates target and composes a promotion review per Candidate; a registry with no synchronized
  snapshot becomes a stated refusal rather than an error that hides the rest of the composition.
  The review digest covers the mode and the registry baseline as well as the Candidate, so
  confirming a review cannot apply a transaction other than the one reviewed. An unconfirmable
  review renders its reasons *in place of* the digest, because a digest on screen is an invitation
  to confirm. D-103 now defines how that digest and every observed baseline are rechecked at
  execution.

## D-102 — Both promotion modes are composed, and the chosen one is typed state

- **Decision:** `read_maintainer_views` composes a promotion review for every active Candidate in
  *both* `PromotionMode` values, and `MaintainerViews.promotion(candidate_id, mode)` selects one.
  The chosen mode is `ConsumerUiState.promotion_mode`, toggled by `m` on screen 42 only, and
  screens 41 and 42 draw the review of the mode currently chosen.
- **Status:** accepted.
- **Reason:** the mode is inside the review digest (D-101), so changing it has to produce a
  different review to confirm rather than a relabelled one. That leaves two ways to satisfy screen
  42: recompose a review when the mode changes, or compose both up front. Recomposing would put
  projection work behind a keypress and, worse, inside drawing — the boundary CP-14 has kept
  everywhere else. There are exactly two modes, so composing both is bounded and cheap, and it
  keeps the shell selecting a projection rather than making one.
- **Consequence:** `MaintainerViews.promotions` is keyed by Candidate *and* mode, and its
  uniqueness check is over the pair. The E2E walk asserts that toggling the mode changes the review
  digest on screen, so the two projections cannot silently be the same transaction under two names.
  If a third mode is ever added the composition cost stays linear in modes, which is acceptable;
  a mode that required its own registry read would change that calculus and should be reconsidered
  then.

## D-103 — Promotion writes one exact project-root checkout, validates twice and commits without push

- **Decision:** the configured installation's normalized absolute project root is the explicit
  writable checkout for screens 43–46. Preparing screen 44 requires that checkout's exact tree
  digest to equal the synchronized approved-registry baseline. Confirming screen 45 re-reads the
  exact durable Candidate and approved baseline, revalidates under the reviewed policy, rereads and
  replans the checkout, and requires the new plan digest to equal screen 43's. It then drives the
  existing `project_promotion`/`validate_promoted_registry`/`finalize_promotion` path, validates the
  persisted readback, stages only the reviewed paths into an initially empty Git index and creates
  one deterministic local commit. The commit port has no push operation. A commit failure after the
  validated atomic write is reported as partial completion and says the reviewed changes remain in
  the checkout.
- **Status:** accepted.
- **Reason:** source-store state is a synchronized immutable observation, not a writable registry
  checkout, and the accepted configuration schema contains a registry source URL but no separate
  checkout path. The existing project root is already an explicit local root supplied to the shell;
  requiring its entire tree to match the synchronized baseline binds it safely without guessing a
  location or widening configuration during this slice. Screen 43 is composed earlier from machine
  state, so checking only its digest at confirmation would miss a moved Candidate, policy result,
  approved baseline or checkout. Pre-write projection validation keeps planning inert; locked
  compare-and-apply plus readback validation closes the final filesystem race. Refusing a nonempty
  Git index prevents AART from accidentally committing user work.
- **Consequence:** screen 44 is a projection of evidence already assembled outside drawing and
  writes nothing. Screen 45 is the first Maintainer screen that writes approved registry state, and
  its success reports both the resulting registry snapshot and local 40-hex Git revision. The local
  commit does not update synchronized source-store state and is not publication; canonical-branch
  integration remains external as INV-242 requires. A real temporary checkout proves the complete
  shell path with no configured remote. Launching AART outside the exact registry checkout produces
  a refusal rather than writing elsewhere. B-041 remains: local-origin Candidate provenance still
  needs an audit representation and is not disguised as a Git revision.

## D-104 — Registry recency is the audit snapshot chain, and the checkout is a separate observation

- **Decision:** screen 46 orders promotions newest-first by walking the registry snapshot chain
  backwards from the approved snapshot: every `PromotionAudit` names the snapshot its transaction
  started from and produced, audits sharing an after-snapshot are one transaction, and the walk is
  bounded at 50 transactions and stops on any cycle or gap. Registry validity is the named check
  that every approved version carries a promotion approval record. Working-tree state is a separate
  observation of the D-103 project-root checkout, compared against the approved snapshot through
  `source_snapshot_digest` — the whole synchronized tree, which is exactly the digest D-103
  requires a checkout to match before it may be promoted from. The audit chain head is read
  separately, through the now-public `registry_state_digest` (published `artifacts/` and
  `references/` content only), because that is the digest space promotion audits name; comparing a
  working tree in that space made a correct checkout read as diverged, which the composition E2E
  caught. That checkout is observed only when exactly one registry is configured; otherwise it is
  reported as unobserved rather than attributed to a registry it may not belong to. A promotion
  moves the checkout, so the configured action handler recomposes the Maintainer views after a
  successful commit exactly as it does after a Source Sync.
- **Status:** accepted.
- **Reason:** no promotion record carries a clock, and stamping one at read time would make the
  order a property of when a Maintainer looked rather than of what happened; the chain is already
  durable, reproducible evidence. A published version nobody approved is precisely the failure
  registry validity exists to catch, and the audit records are the only supported way to read
  approval back. Synchronized source-store content is an immutable record of what the registry
  published, so answering "does my working tree still match" from it would answer a different
  question. Digesting published content rather than the whole tree lets a Maintainer be told the
  checkout still holds the approved artifacts while metadata is being rewritten.
- **Consequence:** screen 46 composes once outside drawing from evidence already read, and drawing
  it opens no file. After a D-103 local commit the checkout is legitimately ahead of the
  synchronized approved snapshot, and the working-tree line says so rather than calling it an
  error. Screen 45 keeps its receipt on screen, so Enter there means "confirm" only while an action
  is pending and "go on to the registry" once the write happened. Attributing a checkout per
  registry in a multi-registry installation is B-042.

## D-105 — Screen 47 projects what is selectable; the transaction is planned at action time

- **Decision:** screen 47 is a projection of the selectable set per registry, composed once outside
  drawing: promotability is read off the validation run screens 38–40 showed rather than re-derived,
  Candidates scanned for another registry are not offered at all, and a Candidate the run refused is
  listed by name with its reason rather than omitted. Selection uses the reducer's existing typed
  `selection`, with `Space` as the accepted Maintainer shortcut. The bulk transaction itself is
  prepared at action time from that selection, not while drawing.
- **Status:** accepted.
- **Reason:** a bulk plan depends on which subset is selected, so precomposing one is impossible
  without enumerating subsets and composing one while drawing would break the boundary every other
  CP-14 screen holds. A transaction has exactly one target registry, so offering Candidates of
  another registry would create a selection that can only ever be refused. "Not in the list" and
  "does not exist" look identical on screen, which is why an excluded Candidate is named.
- **Consequence:** screen 47 draws without opening a file and without judging anything itself, and
  `MaintainerViews.bulk_promotions` carries one selectable set per configured registry. `Enter` on
  screen 47 requests `BULK_PROMOTION`, which is refused outright while the selection is empty. Its
  one forward route is screen 44, not screen 43: a bulk selection has no single-Candidate diff to
  open, so the transaction goes straight to the validation screen a single promotion is also
  reviewed on, and screen 45 commits it. The configured handler re-checks at action time that the
  confirmed selection is still a subset of what screen 47 composed, and declines with "the
  selection changed after screen 47 was composed" rather than promoting something nobody ticked.

## D-106 — One reviewed transaction carries a set of promotions, not one

- **Decision:** `PreparedCandidatePromotionTransaction` carries `promotions: tuple[...]` rather than
  a single promotion, `plan_promotion_transaction` plans the whole set through the existing
  `plan_bulk_promotion`, and `prepare_promotion_transaction` prepares it; the single-Candidate
  functions are the one-element case of the same path rather than a separate one. Confirmation
  reads the approved baseline once and then rechecks every Candidate the transaction carries.
  Screens 44 and 45 carry a tuple of Candidates, each with the validation-report and
  effective-policy digests that approved it.
- **Status:** accepted.
- **Reason:** bulk promotion is one transaction, which is exactly what a loop over single
  promotions is not: each iteration would take its own registry snapshot, write its own commit and
  be able to half-succeed, leaving the registry in a state no review ever described. Two prepared
  transaction types would have meant two review paths and two chances for them to diverge. The
  approved baseline is read once because every member must be prepared against the same one;
  reading it per Candidate would let one transaction assemble members against two registries.
  Evidence stays per Candidate because each is approved by its own run and policy result, and one
  summarized pair of digests could not be traced back through the transaction.
- **Consequence:** the single-promotion flow is unchanged in behaviour and its execution now reads
  `approved` before `candidate`, which its port-order tests state explicitly. A transaction whose
  plan carries a Candidate the review never saw is rejected by construction. Screen 45's commit
  subject names the artifact for one Candidate and the count for several. The composition E2E
  proves the whole route end to end over a real Git checkout: two ticked Candidates reach the
  registry as one commit, one registry snapshot and one working tree with nothing left uncommitted.

## D-107 — Promotion audit provenance discriminates Git revisions from local snapshot digests

- **Decision:** `PromotionAudit.source_provenance` is a frozen discriminated value. A
  `git-revision` carries only a 40-hex `git_revision`; a `local-snapshot` carries only a canonical
  SHA-256 `snapshot_digest`. New canonical audit JSON writes a `source_provenance` object with
  exactly the fields for its kind. The reader also accepts the canonical legacy `source_revision`
  shape when and only when its value is a Git revision; a `local:<sha256>` value in that legacy
  field is rejected. Single and bulk planning construct this value from the Candidate's already
  validated immutable Source pin before entering the existing one-transaction planner.
- **Status:** accepted; closes B-041 and completes CP-14 step 5.
- **Reason:** a Git revision and a filesystem snapshot digest identify different things. Allowing
  both through one text field would make local provenance look like a commit and would leave future
  readers guessing which validation rules apply. Keeping separate fields behind an explicit kind
  makes the impossible combinations unrepresentable. Existing Git audit history is durable under
  INV-229, so changing the writer cannot make the old canonical record shape unreadable.
- **Consequence:** the by-name local promotion refusal is removed from both the single wrapper and
  the transaction planner; neither path loops, and mixed Git/local members still produce one bulk
  plan and one registry snapshot. A filesystem-backed Source fixture now uses a filesystem source
  location, and direct tests prove screen 43 is plannable and the audit holds a typed local digest.
  A live temporary installation proves local Source sync, validation, promotion, persisted registry
  validation and one clean local Git commit. Rebinding retained versions remains unchanged, so the
  pre-existing approved version and the local promotion remain readable together (D-089/B-037).

## D-108 — Candidate lifecycle joins durable history to exact registry evidence

- **Decision:** screen 48 walks the active Candidate's exact predecessor chain from durable
  Candidate history and treats promotion as proven only when one registry version and one promotion
  audit both match the Candidate ID, target coordinate, input/payload/canonical digests, typed Source
  provenance and promotion mode. Candidate state alone never proves promotion. For the one-registry
  configuration D-103 supports, the locally committed checkout is the evidence source so a promotion
  is visible before external publication; otherwise the synchronized registry observation is used.
- **Status:** accepted.
- **Reason:** Candidate review state and approved registry state are deliberately different values
  (INV-199). A stored `PROMOTED` state with no matching registry record is an assertion, while D-089
  legitimately rebinds old version records to the newest registry snapshot and therefore prevents
  historical audit matching from depending on the version record's current snapshot field.
- **Consequence:** the lifecycle reports unavailable, unverified and not-promoted separately; it
  retains an earlier exact promotion when a later Source revision creates a Changed Candidate. The
  projection has no IO or clock, and screen drawing opens no file.

## D-109 — Provenance is projected from compiler output and cross-checked at the domain boundary

- **Decision:** screen 49 reads the canonical package provenance produced by the author compiler,
  cross-checks its Source URL, Source kind, immutable pin, manifest path, input digest and importer
  identity/version against the Candidate's domain provenance, and refuses disagreement. Git and
  local provenance retain the distinct D-107 fields. Payload paths are every canonical regular file
  below `payload/`; warnings remain ordered compiler output.
- **Status:** accepted.
- **Reason:** showing only the Candidate's summary metadata would omit the importer and exact shipped
  paths, while trusting two independently carried provenance records without comparing them could
  present a hybrid record that never existed. The canonical compiler result already contains every
  accepted field for this screen.
- **Consequence:** screen 49 is a pure projection composed once with the rest of Maintainer state.
  It never labels a local snapshot digest as a Git revision and never reads a Source while drawing.

## D-110 — Version conflict is a refusal view, never an in-place repair path

- **Decision:** screen 50 exists only for an immutable coordinate/version collision. When the exact
  approved registry version is available it shows the published and Candidate input, payload and
  canonical digests side by side; when it is unavailable, the durable
  `registry-version-immutable` Candidate finding keeps the refusal visible but explicitly says the
  exact published evidence is unavailable. Both outcomes prescribe a new version and expose no
  mutation action for the published coordinate.
- **Status:** accepted.
- **Reason:** INV-203 and INV-239 forbid different content under a published coordinate/version.
  Hiding the conflict when the current registry read is unavailable would erase a durable finding;
  inventing the published digests would be worse. A matching exact Candidate is not a content
  conflict and receives no screen-50 view.
- **Consequence:** production composition compares against `ApprovedRegistryState.versions`, while
  rendering is read-only. A contradictory durable conflict finding plus an exact matching approved
  version is rejected as inconsistent state instead of choosing whichever record is convenient.

## D-111 — Screen 53 edits the one typed filter, and its rows are addresses rather than text

- **Decision:** the Product Specification names four Candidate filter facets — status, kind, Source
  and target registry — and `MaintainerCandidateFilter` gains the two it lacked: `kinds` is typed
  `ArtifactKind` and `registries` is a tuple of aliases. Closed sets stay typed (`states`, `kinds`)
  and open sets stay strings (`sources`, `registries`), matching what each facet actually is. Screen
  53's rows are `"<facet>:<value>"` pairs read back by `parse_candidate_filter_row`, and the reducer
  toggles the parsed facet through one `toggled(facet, value)` entry point rather than four. The
  offered values come from every composed Candidate, not from the already narrowed list. Each option
  states what choosing it would leave, measured by applying that one value to the rest of the
  current filter. `f` opens screen 53 from screen 35; `Space` and `Enter` toggle a row there and
  put nothing in `selection`.
- **Status:** accepted; completes the filter half of CP-14 step 6.
- **Reason:** a second filter model was explicitly ruled out by D-098, so the two missing facets
  belong on the value screen 35 already obeys. Rows parse back for the same reason screen 38's do
  (D-100): a row is an address the reducer resolves, never a string a renderer takes apart. Offering
  values from the narrowed list would make a row vanish the moment it was ticked, so it could never
  be unticked. Counting what an option would leave — rather than how many carry it — is what makes a
  narrowing that selects nothing legible before it is applied instead of discovered as a blank
  screen 35. Ticking a filter row must not reach `selection`, because `selection` is what every
  action reads and a filter is not a chosen artifact.
- **Consequence:** `f` now means two things across two screens: the raw file diff on screen 37 and
  the filters on screen 35, each meaning what its own screen is about; the characterization test
  that pinned `f` as inert on screen 35 was corrected to state the new behaviour rather than
  relaxed. Drawing screen 53 opens no file and composes nothing beyond the Candidates already read
  once. A facet value the composed Candidates cannot address is skipped rather than drawn as a row
  that would do nothing.

## D-112 — Collections are reached from the Candidate surface, not from a place of their own

- **Decision:** `c` on screen 35 opens screen 51. Screens 51 and 52 already had projections, a
  renderer, validation and durable composition, but no route: every test entered by constructing a
  session already on screen 51. The navigation graph already accepted screen 35 → screen 51, so the
  missing piece was the key, and `c` on the Candidate list is it.
- **Status:** accepted; with the screen-51/52 walk this completes CP-14 step 6.
- **Reason:** the Product Specification says "Collections are candidates too", which puts them on
  the Candidate surface rather than in a separate branch of the dashboard — and the accepted screen
  30 panel lists Overview, Sources, Candidates and Registry with no Collections entry, so adding one
  there would have invented a surface the specification does not describe. The accepted contextual
  shortcut table names no Collections key, but it also names none for screens 46, 47 or 50, which
  are reached by navigation; it constrains what the keys it lists mean, not what may exist. `c` was
  unclaimed on every screen.
- **Consequence:** a Collection authored in a Source now reaches screen 52's resolution through the
  production shell — one compile, one durable scan, one route. The E2E goes through
  `compile_author_source` rather than `compile_author_snapshot`, which is the boundary that carries
  Collections and the one production Source Sync already uses; a fixture built on the artifacts-only
  boundary would have proven nothing about Collections.

## D-113 — The legacy curses wizard entry point is removed; the text route is not

- **Decision:** `_run_curses` (754 lines) is deleted from `aart_cli/tui.py`, together with
  the two setup shims it was the sole caller of (`_legacy_setup_stage_failure`,
  `_run_post_install_setup`) and the five tests that existed only to drive it
  (`tests/tui_fallback_boundary_test.py` ×3, `tests/tui_curation_test.py` ×2, plus the two flow
  tests in `tests/tui_wizard_curses_test.py`). `run()` and `_run_text` are untouched, and the
  wizard's curses *primitives* (`_curses_onboarding`, `_curses_singleselect`, `_curses_multiselect`,
  `_curses_install_mode`, `_curses_review`, …) stay: they are still composed by the surviving
  wizard stages and still covered by the 36 remaining tests in `tests/tui_wizard_curses_test.py`.
- **Status:** accepted; the first removal of CP-14 step 7, and closes B-039's `_run_curses` half.
- **Reason:** B-039's rule is that nothing is removed before a public-flow test proves the canonical
  path already carries it. Both halves were already true and neither needed a new test.
  `run()` composes `_canonical_consumer_actions` and calls `run_consumer` before any wizard
  composition (B-025/D-087), so no terminal reached `_run_curses`. ERR05 — the one condition under
  which a text fallback is legitimate — is pinned on the canonical `run()` by
  `test_run_starts_the_text_wizard_once_when_curses_is_unavailable`,
  `test_run_never_restarts_the_application_after_an_internal_defect` and
  `test_unexpected_terminal_probe_error_is_not_silently_downgraded_to_text`. Three duplicates of
  those were written against the entry test and then reverted rather than left as second coverage of
  one behaviour.
- **Consequence:** the wizard can no longer be entered as a whole; only its widgets remain, as
  widgets. `tests/tui_fallback_boundary_test.py` now holds ERR05 against the canonical application
  alone, which is what its class docstring says. The text route stays: no-TTY is a supported
  environment, not a broken one. `_dispatch_result` survives this removal — it lost its last
  production caller here, but `tests/tui_consumer_text_test.py` still patches it to prove the
  canonical text route does *not* dispatch legacy commands, so it is retired with the command
  dispatch path rather than with the wizard shell (B-039's remaining half).

## D-114 — Screen 21 lists the configured sources, and a native Source says why it offers nothing

- **Decision:** `read_consumer_offers` now projects the catalog it already read through
  `project_registries` and carries the result on `ConsumerOffers.registries`; `screens_from` takes
  them and `LocalConsumerActions.source()` passes them, so screen 21 draws the configured sources of
  the machine the shell was composed over. `RegistryView` gains a typed `is_registry`, set in the
  projection from `SourceKind.REGISTRY_GIT`. A row that is not a registry says "An authoring Source,
  not a registry." and "Its content is offered here once a maintainer promotes it into a registry.",
  and its `actions` are `("details",)` rather than `("details", "sync")`. The dashboard's
  `registry_count` counts the registries among the configured sources rather than all of them.
- **Status:** accepted; closes B-038's screen-21 half, which was its remaining CP-14 dependency.
- **Reason:** screen 21 was reachable and empty in the composed application for the same reason
  screens 02–04a once were: nothing on the composition path projected the configured sources, so
  `machine.registries` stayed the empty default `assemble_consumer_machine` assembles it with. A
  machine with two configured registries drew an empty screen 21 and a dashboard reading
  "0 registries". Which sources are configured is *configuration* rather than durable machine
  evidence, which is why it arrives through the offers seam — already read once at composition —
  instead of being read a second time by the machine.
  The B-038 half is INV-026: a Marketplace projects configured registries, so an enabled
  `SOURCE_GIT` or `SOURCE_LOCAL` contributes health and offers nothing. Drawing that as a bare
  "0 artifacts" describes a correct state as a fault, and advertising a sync that "refreshes
  Marketplace availability" names an effect that source cannot have. `is_registry` is decided in the
  projection rather than by a renderer splitting `kind`, for the reason D-100 and D-111 give: a
  screen resolves typed values, it does not take strings apart.
- **Consequence:** the count on screen 01 and the list on screen 21 now agree with the configuration
  on disk, over the production composition rather than a `screens_from` call a test made. The
  characterization test that pinned `("details", "sync")` on *every* row was corrected to state what
  each kind of row now offers rather than relaxed. `machine.registries` remains the fallback when no
  registries are passed, so nothing that composed screens without them changes. B-038's other half —
  removing the legacy route's ability to install directly from a native Source — is unchanged and
  still sequenced behind its own public-flow evidence.

## D-115 — The text fallback is the canonical application, not a second product

- **Decision:** `run()` now composes `_canonical_consumer_actions` **once** for whichever terminal
  answers, and a terminal that cannot host curses runs `run_consumer_text` — the same screen source,
  reducer, action handler and settings writer the curses route runs, over a `_TextTerminal` that
  draws with `write` and reads with `read`. The entire legacy tail of `run()` is gone: no
  `_runtime_source_stage_context`, no `ConsumerServiceFactory`, no `_run_text` call. A line editor
  has no arrow keys and no bare Escape, so `_TextTerminal` names those (`up`, `down`, `enter`,
  `esc`/`escape`, `back`/`backspace`, `space`), treats a single-character line as that character and
  a blank line as Return, and gives an unknown word no meaning at all. On `EOFError` it answers `q`
  once and `y` thereafter.
- **Status:** accepted; the enabling step for the rest of CP-14 step 7.
- **Reason:** step 7's remaining removals — `consumer/application.py`, `lifecycle/*`,
  `setup_engine/*`, and B-038's legacy direct-install-from-a-native-Source — are all reachable
  only through `_run_text`, which is built on `ConsumerApplicationService` and through it on that
  whole stack. So none of them could be removed while `_run_text` was the only thing the text route
  had; the blocker was not evidence but a missing replacement. ERR05 permits a text fallback for
  exactly one condition, the terminal cannot host curses. It says nothing about the *product*
  changing, and a no-TTY environment — CI, a pipe, a dumb terminal, SSH without a pty — was getting
  a different application from the one a terminal gets. The shell already takes its terminal as a
  port of two methods, so the replacement is an adapter rather than a second frontend.
  An unknown word means nothing rather than its first character, because taking the "d" out of
  "delete" would act on a key nobody pressed. EOF answers the discard prompt because a pipe that
  ends mid-selection would otherwise redraw that prompt forever.
- **Consequence:** `_run_text` and everything below it now have no production caller — the same
  position `_run_curses` was in before D-113, and the removal follows with the same evidence
  discipline. The ERR05 tests in `tests/tui_fallback_boundary_test.py` were retargeted at
  `run_consumer_text`: "degrades exactly once", "a defect never restarts the application as text",
  "an unexpected probe error is not silently downgraded" all now hold against the canonical route,
  and the assertions that had become vacuous (patching a `_run_text` nothing calls) were restated
  rather than left standing. `run()` composing once is now pinned: composing again on the
  degradation path would open the same local state twice.

## D-116 — The legacy text wizard shell and everything only it reached are removed

- **Decision:** `_run_text` (325 lines) is deleted, together with `_runtime_source_stage_context`,
  `_dispatch_result` and the 26 further private definitions in `aart_cli/tui.py` that became
  unreferenced once it was gone — `_run_canonical_maintainer_text`, `_run_maintainer_text`, the
  `_prompt_*` family, the `_curses_source_*` maintenance screens, the stage-failure helpers, and the
  rest: 1,546 lines out of `tui.py`. With them go the tests that existed only to drive it —
  `tests/tui_curation_e2e_test.py` and `tests/tui_vendoring_test.py` whole,
  `SourceLifecycleTextTests`, two curation tests and six wizard-flow tests in
  `tests/tui_consumer_text_test.py` — about 2,200 lines in all. The module docstring, which still
  described "two front-ends, one body", was rewritten to say what the module is now.
- **Status:** accepted; the removal D-115 unblocked.
- **Reason:** D-115 put the canonical application on the text route, which left `_run_text` in
  exactly the position `_run_curses` was in before D-113: defined, exercised by tests, reachable
  from nothing. Every capability the removed tests pinned is carried by a public flow with its own
  evidence, which is what D-091 requires and what was checked before each removal rather than
  assumed:
  - **scaffolding** (`tests/tui_curation_e2e_test.py`) → `aart-cli registry scaffold`, proven by
    `tests/registry_init_scaffold_test.py` and `tests/registry_cli_integration_test.py`;
  - **source add / remove / sync / resubscribe** (`SourceLifecycleTextTests`) → the `aart-cli source`
    command surface, proven by `tests/source_cli_command_test.py`'s 23 tests, which pin the same
    review-then-finalize semantics the wizard tests did;
  - **vendoring** (`tests/tui_vendoring_test.py`) → the flags half of the parity it was testing;
    with one front end left, parity has nothing to compare, and the assessment rendering it checked
    is pinned by `tests/registry_vendor_assessment_test.py`;
  - **the ERR04 legacy install state** → `install-state-legacy` is asserted in four other test
    modules;
  - **ERR06 refusals and the setup queue** → the canonical shell carries a refusal as a drawn
    notice, proven by `tests/consumer_application_e2e_test.py`.
  The removal was driven by a reference sweep repeated to a fixpoint rather than by hand, because
  removing one orphan orphans its callees, and a hand-picked list would have left a tail.
- **Consequence:** `tui.py` falls from 5,705 lines to 4,262. `lifecycle/*` and `setup_engine/*` are
  now reachable only through `consumer/*`, and `curation/*` only through `cli.py` and
  `commands/registry.py` — the public flag-mode commands, which is where they belong.
  `ConsumerApplicationService` survives because the curses wizard *stages* still compose it and 36
  tests still cover them; those stages, and then `consumer/application.py` with `lifecycle/*` and
  `setup_engine/*` behind it, are the next removal. Two entry tests that asserted "not the legacy
  wizard" were restated as "the canonical application and nothing else", because a comparison to
  something that no longer exists pins nothing.

## D-117 — The wizard front-end is removed, and the stack behind it is not legacy

- **Decision:** the last of the legacy wizard front-end is deleted: `_run_user_curses_wizard`,
  `_run_user_text_wizard`, `_prompt_curation_request`, the `_curses_source_*` maintenance screens
  with `_selected_source_row`, `_offer_usage_report`, `_run_canonical_setup_queue`,
  `_is_canonical_maintainer_workspace`, `_type_rank`, and the 22 further private definitions that
  became unreferenced once they were gone — 1,515 lines out of `aart_cli/tui.py`, which
  falls from 4,262 to 2,747. `tests/tui_curation_test.py` and `tests/reporting_tui_test.py` are
  deleted, `SourceLifecycleCursesTests` and `CursesWizardFlowTests` with them.
  **`consumer/application.py`, `lifecycle/*` and `setup_engine/*` are not removed, and are not
  removable:** `NEXT.md` recorded that nothing but the wizard reached them, and that is wrong.
- **Status:** accepted; corrects the removal plan recorded under D-116.
- **Reason:** `aart_cli/commands/marketplace.py` — the public `aart-cli marketplace
  install|update|uninstall|setup` command — composes `ConsumerApplicationService` directly, and
  runs the setup queue through it (`_run_setup_queue`, `service.setup_queue`,
  `service.finalize_setup_queue`). `tui_marketplace.py`, which the canonical shell imports, takes
  `LifecycleItem` from `lifecycle/model.py` and `InstallMode` from `installation/model.py`. So the
  stack under the wizard is load-bearing for a public flow, exactly as `installation/*` already
  was: it goes by symbol, if at all, and not by package.
  Each removed test's capability was checked against a public flow before the removal, as D-091
  requires:
  - **`registry init`'s default compatibility window** (LAF-90, `tests/registry_cli_test.py`) was
    the one assertion the wizard held alone — `RS-02`'s loop covers every registry action *except*
    `init`, because `init` is the action that owns the two flags. It is restated against the CLI
    parser's own defaults and verified red against a dead literal window;
  - **the usage-report offer** (`tests/reporting_tui_test.py`) → `_render_cli_reporting` in
    `commands/marketplace.py`, which had **no** test at all. Consent defaulting to no, the exact
    payload being readable before anything opens, and a reporting failure leaving the marketplace
    outcome unchanged are privacy boundaries, so they were carried to the reachable surface as
    `tests/reporting_cli_offer_test.py` and verified red against a consent default of yes;
  - **workspace classification** (`tests/tui_curation_test.py`) → the canonical planner requires
    the exact `aart-registry.json` marker and refuses a snapshot without it, proven by
    `tests/registry_maintenance_edges_test.py`. A retired `registry.json` is not translated into it,
    which is the same statement the removed test made;
  - **the maintainer action menu's no-commit-no-push label** → stale rather than carried: the
    canonical Maintainer flow *does* commit locally and never pushes, proven by
    `tests/maintainer_composition_e2e_test.py::test_validated_promotion_is_committed_locally_and_never_pushed`;
  - **source maintenance** (`SourceLifecycleCursesTests`) → the `aart-cli source` surface, 23 tests;
  - **ERR06 refusal-as-a-record and quit-confirms-a-basket** (`CursesWizardFlowTests`, the
    `_run_user_text_wizard` tests) → the canonical shell draws a refusal where it was asked, keeps
    the application up and clears the review digest
    (`tests/consumer_application_e2e_test.py::ConsumerApplicationRefusalTest`), and asks before
    discarding a selection on quit (`tui_consumer.py`, `tests/consumer_text_terminal_test.py`).
- **Consequence:** the wizard's *widgets* survive only as far as their tests hold them; 571 lines of
  `tui.py` are still production-orphaned and are the next sweep. `_canonical_setup_run` and
  `_complete_canonical_consumer_action` are **deliberately retained** — see D-118.

## D-118 — The canonical consumer shell runs no setup queue and offers no usage report

- **Decision:** record this as a gap rather than ratify it by deleting the code. The setup and
  reporting completion the wizard performed — `_canonical_setup_run` and
  `_complete_canonical_consumer_action` — is kept in `aart_cli/tui.py`, production-orphaned
  and pinned by tests, as the material the canonical route will be wired to. It is promoted to the
  critical path as **B-044**.
- **Status:** accepted; the work itself is not done here.
- **Reason:** `io/consumer_actions.py` contains no reporting and no setup: `_execute_installation`
  calls `complete_configured_installation`, which reaches neither. So since D-115 put the canonical
  application on both terminal routes, an artifact installed from the TUI that declares setup
  requirements lands unconfigured, and no usage report is offered. The Product Specification names
  interactive setup as work AART performs, and screen 09/11 summarize outcomes as "configured MCP
  servers, isolated environments ... securely stored credentials" — so this is a mandatory
  invariant a shipped path no longer satisfies, which is what makes it critical rather than backlog.
  ~~The public `aart-cli marketplace install` carries both and is unaffected.~~ Corrected by
  **D-120**: that holds only for a direct or local Selection. An approved registry coordinate
  reaches the same configured seam and skips setup identically.
  Deleting the two helpers as orphans would have been the mechanical reading of D-091 and the wrong
  one: they are not legacy authority to strangle, they are the only implementation of a capability
  the replacement lacks.
- **Consequence:** `ConsumerApplicationService` stays reachable from `tui.py` as well as from
  `commands/marketplace.py`. Closing B-044 means giving the canonical action handler its own setup
  and reporting completion, at which point these two helpers are replaced rather than deleted.

## D-119 — The internal-failure record names the boundary `run` actually reached

- **Decision:** `InternalFailureContext.stage` accepts a `CanonicalBoundary` —
  `"compose" | "curses" | "text"` — and defaults to `"compose"`; `run()` sets `"curses"` or
  `"text"` before starting each terminal. The dead `capture(session, ...)` is removed. An
  unexpected exception from `_canonical_consumer_actions` is now caught and rendered through
  `internal_failure_lines` rather than propagating.
- **Status:** accepted.
- **Reason:** the field was typed `WizardStage` and set only by the wizard, so after D-117 the live
  route could report exactly one value — `stage: onboarding` — naming a screen that no longer
  exists and sending anybody who reported it looking in the wrong place. What `run` knows is
  whether it was still composing or had handed the application to a terminal, and which terminal,
  and those are reproduced differently. The composition reads local state, so an untyped defect
  there carries paths and file contents in its message; `internal_failure_lines` exists to withhold
  exactly that, and letting the exception past `run` bypassed it.
- **Consequence:** `tests/tui_fallback_boundary_test.py` asserts the three boundaries produce three
  different records, and the assertion that read `stage: onboarding` now reads `stage: curses`.

## D-120 — A setup declaration is added at package time, and the seam that skips it is shared

- **Decision:** the B-044 fixture puts a setup-declaring artifact into a published registry by
  adding the declaration to the *compiled* package rather than to the authored manifest, and
  recompiling: `AuthoredSetup` and `_with_setup` in
  `tests/configured_installation_draft_e2e_test.py` write `artifact.json`'s `setup` reference,
  `setup/installer.json` and `SETUP.md` into the canonical entries and call
  `compile_native_package` over the result, which then goes through the whole real promotion
  transaction. The characterization built on it,
  `tests/configured_setup_gap_test.py`, asserts the gap on **both** front ends rather than on the
  shell alone.
- **Status:** accepted.
- **Reason:** two things were established by trying to build the fixture. First, the authoring
  format has no setup section at all, so a setup declaration genuinely does enter at packaging;
  modelling it that way is where it actually happens, not a shortcut around the compiler, and the
  recompile is what proves the declaration valid rather than merely well-formed. Second, and this
  corrects D-118: `aart-cli marketplace install` skips setup too. Both front ends reach installation
  through `complete_configured_installation` — the command via `_configured_lifecycle`, the shell
  via `_execute_installation` — and setup runs only on the legacy path, which
  `_configured_registry_selection` selects by returning `None`, and it returns `None` only for a
  direct or local source. The observed CLI install of a setup-declaring registry Skill reports
  `session_status: succeeded` with no `setup` key and no diagnostic, and the configuration file the
  recipe declares is not written.
- **Consequence:** B-044 is one fix at one seam, not two wirings, and the reporting half is subject
  to the same reading. There is also no operator recovery today: `aart-cli marketplace setup` run
  afterwards refuses with `registry company has invalid root manifests`, because it resolves through
  the legacy catalogue, which reads root manifests a promoted registry snapshot does not carry.
  Two constraints bound any future fixture: a setup declaration's platforms must be a subset of the
  artifact's, and `setup.py:562` requires the recipe's own `platforms` to be exactly `['darwin']`,
  so an artifact declaring no `compatibility.platforms` cannot declare setup.

## D-121 — The working setup route is proven where it works, on the platform it works on

- **Decision:** `tests/marketplace_lifecycle_e2e_test.py::DeclaredSetupE2ETest` proves declared
  setup end to end from the CLI over a real machine, on the legacy native-local-source route, and
  is `skipUnless(darwin)`. The fixture is the shared native source copied writable and taught to
  declare setup — `setup` on `artifact.json`, `setup/installer.json` beside the payload, a
  package-root `SETUP.md` — so it is compiled, validated and synchronized as it stands.
- **Status:** accepted.
- **Reason:** B-044 characterizes an absence, and an absence is only legible against the presence.
  Nothing proved the presence: the only setup coverage over a real machine was the empty case, and
  the rest was unit-level against a hand-built install state, which is how a draft that hardcoded
  `TrustClass.COMPANY_REVIEWED` into the policy check passed 3,216 tests. Applying that same
  mutation now fails two of these four. The platform skip is honest rather than a gap: `setup.py:562`
  requires a recipe's `platforms` to be exactly `['darwin']`, so on any other platform the run is
  refused for the platform before it reaches a single one of these boundaries, and
  `canonical_setup_application_test.py` already pins that refusal at unit level.
- **Consequence:** the four gates on the route are now asserted rather than assumed — `install`
  names the setup it did not run, an unreviewed source refuses without explicit authorization, an
  authorized plan applies nothing until its effects are separately approved, and only both answers
  together write the managed block. The first of those is the sharpest statement of B-044: the same
  install through the configured seam emits no `setup` key at all.

## D-122 — The canonical receipt names the immutable object the installation came from

- **Decision:** `PlacedArtifactReceipt` and `InstallationReceipt` carry an optional
  `object_digest`, populated by `intended_placement_receipt` / `intended_receipt` from the
  `RegistryArtifactVersion` the Selection resolved. A record written before the field existed reads
  back with `object_digest is None` rather than being refused or defaulted.
- **Status:** accepted.
- **Reason:** the receipt recorded what the effects left behind — the delivered tree, its digest,
  the harness that reads it, the root the payload was copied out of — but not which package in the
  object store those bytes came from. That gap is the first thing B-044 hits: setup is declared on
  the package manifest, and `setup_engine/application.py::_prepare_setup_object` finds it by
  loading the object by digest, which is why the legacy route can run setup off `ArtifactEvidence`
  and the canonical route cannot. It is not only setup — reconciling a repair against the payload
  digest alone cannot tell one package from another that happens to deliver identical bytes.
  Nothing had to be derived: the digest is already in hand where the receipt is written.
- **Consequence:** the durable store gains a field, so back-compatibility is a correctness
  requirement, pinned by a test on each shape that an older document still reads and reads as
  unknown. Optional is the honest shape for the same reason: an installation whose object nobody
  wrote down is unknown, and inventing a default would put a dangling identity on a real
  installation. `tests/installed_object_identity_test.py` asserts the recorded digest resolves to a
  real object in the store whose manifest is the installed package's — a digest nothing answers to
  would read as an identity and behave as a dangling pointer. This is step (2) of B-044's recorded
  ordering; it does not yet run setup, and B-045 (the canonical seam registers no CAS reference at
  all) remains separately open.

## D-123 — The configured seam names the setup it does not run, before it can run it

- **Decision:** `complete_configured_installation` reads the objects it just recorded, and carries
  what they declare as `CompletedConfiguredInstallation.pending_setup`. `aart-cli marketplace install`
  emits it as an additive `pending_setup` key and renders it; the persistent shell carries it on
  `ConsumerScreens` and draws it under screen 11's success. `aart_cli/application/
  installed_setup.py` holds the pure value and `aart_cli/io/installed_setup.py` the reading.
- **Status:** accepted.
- **Reason:** the legacy route's install already names the setup it did not perform — D-121's first
  gate — and the configured route said nothing at all. Silence is the worse of the two failures:
  an operator who is told an artifact is installed and unconfigured has one step left, while one
  who is told the install finished believes a Skill is configured when it is not. It is also the
  first thing the receipt's object identity is spent on, and not scaffolding: setup is declared on
  the package manifest rather than on anything the plan carries, so "does this artifact declare
  setup" is answered by going back to the object the receipt names (D-122) — which is exactly the
  first half of `_prepare_setup_object` for the canonical route.
- **Consequence:** the key is absent rather than empty when nothing declares setup, because an
  install that always carried it would read as "checked and found to need nothing", which is a
  stronger claim than this seam makes. The reading is done after completion from the durable
  record rather than from the plan, so it is a statement about the machine and not the action
  repeating its own intention. A receipt that names no object is passed over in silence; an object
  a receipt names and the store cannot produce is an error, because reporting "nothing to
  configure" there would turn a broken store into a clean bill of health. Half of
  `tests/configured_setup_gap_test.py` inverts: what it still characterizes is that the work is not
  done, and `tests/configured_setup_report_test.py` owns the assertions that moved.

## D-124 — Which store says an artifact is installed is separated from what the object contains

- **Decision:** `setup_engine/application.py::_prepare_setup_object` no longer reads the
  install-state manifest or resolves the legacy catalogue. Those became
  `_install_state_subject`, which returns a typed `_InstalledSubject` (the install-state paths, the
  `InstallationRecord` and its `MarketplaceItem`); `_prepare_setup_object` takes that subject and
  validates the object it names. `prepare_setup_attempt` composes the two. No behaviour changed;
  the existing 27 engine tests and the darwin end-to-end route are the characterization.
- **Status:** accepted.
- **Reason:** the two answer different questions and are answered by different stores. *That this
  artifact is installed here* is a durable record, and which store holds it is a property of the
  route that installed it — the legacy install-state manifest today, the canonical receipt store
  for whatever the configured seam installs. *What the installed object contains* is the same
  question either way, asked of the same content-addressed store. Until this split they were one
  function, which is why B-044 reads as "the engine cannot be reached" rather than "the engine
  needs a second subject": every canonical fact was blocked behind a legacy read.
- **Consequence:** the canonical route now has exactly one seam to fill rather than a function to
  fork. What remains for it is recorded as B-044 step (3b), and three things are known to be
  needed: the engine's marketplace evidence has no canonical equivalent (`resolve_artifact` cannot
  read a promoted registry snapshot, which is the same reason `aart-cli marketplace setup` refuses with
  `registry company has invalid root manifests`); `_preconditions_current` re-resolves through that
  same catalogue at finalize time; and `persist_setup` records that setup ran by replacing
  `setup_state_ref` inside the install-state record under its lock, which
  `setup_receipt.locate_setup_record` reads for `aart-cli marketplace receipt show|verify|undo`.
  A canonical `InstallationRecord` is constructible from the receipt — `ArtifactEvidence` from the
  coordinate and the recorded `object_digest`, `SourceEvidence` from the configured registry source
  and its synchronized revision, and the required non-empty `effects` from the receipt's deliveries,
  which carry destination, kind and digest per harness. What is *not* constructible is a faithful
  `manifest_digest` cross-check: computing it from the same object the engine just loaded compares a
  value to itself. The canonical equivalent is an independent one — the object the approved registry
  publishes for this coordinate must be the object the receipt recorded — which `object_digest`
  binds the whole package by, manifest and recipe included.

## D-125 — The setup engine takes a subject port, not a marketplace catalogue

- **Decision:** `prepare_setup`, `prepare_setup_attempt`, `finalize_setup` and
  `execute_setup_queue` take a `SetupSubjectPort` — `(SetupRequest) -> Result[_InstalledSubject]` —
  in place of the `MarketplaceCatalog`. `install_state_subject(catalog, effective, location, ports)`
  builds the legacy one, and `consumer/application.py` passes it. `_preconditions_current` re-asks
  the port instead of re-resolving the catalogue and separately re-reading install state, so
  `_selected_state_matches` is gone. The subject carries the trust decision and the indexed setup
  declaration rather than a `MarketplaceItem`, which is all the plan ever read from it.
- **Status:** accepted.
- **Reason:** the engine had a hard dependency on the store that recorded the installation and on
  the catalogue that indexed it, and neither can answer for a canonical install: `resolve_artifact`
  cannot read a promoted registry snapshot, which is why `aart-cli marketplace setup` refuses with
  `registry company has invalid root manifests`. A port is the honest shape because the answer
  genuinely comes from different places for different routes, and because the question is asked
  twice — once to plan, once at finalize to prove nothing moved — so it has to be re-askable.
  Folding the finalize-time record re-read into the same re-ask makes it one check where it was
  two, which is also why it cannot drift: the record the plan was bound to and the trust it was
  bound to are now proven current by the same call that established them.
- **Consequence:** no behaviour changed and the engine's tests are the characterization —
  the trust-downgrade, source-removed, capability-mismatch and missing-record cases all still fail
  where they failed before, now by passing a changed subject rather than a changed catalogue. The
  canonical route's remaining work is a second implementation of this one port plus a durable setup
  record it can own; nothing else in the engine needs to know which route installed the artifact.

## D-126 — The setup plan names the record that says an artifact is installed, not the store that holds it

- **Decision:** `CanonicalSetupPlan.install_state_path` / `install_state_lock_path` are renamed to
  `installation_record_path` / `installation_record_lock_path`. The digest input that derives
  `setup_state_ref` deliberately keeps its old JSON key, `install_state_path`, and carries a comment
  saying why.
- **Status:** accepted.
- **Reason:** those two fields are the last place in the engine that assumes which route installed
  the artifact. What `persist_setup` actually needs of them is narrower than their old names claim:
  the durable file that says this artifact is installed here, and the lock that guards it while
  setup is recorded. For a legacy install that is the install-state manifest; for one the configured
  seam made it will be the canonical receipt. Renaming them is the prerequisite for D-125's second
  port implementation, because `persist_setup` was hard-bound to install state by these names alone.
- **Consequence:** no behaviour changed — `setup_review_value` does not serialize either field, and
  the identity JSON keeps its key, so every `setup_state_ref` and every stored review digest is
  byte-identical to what it was. The key is *not* renamed with the field on purpose: it is a digest
  input, and the value it produces is the durable ref an already-configured installation's record is
  filed under, so renaming it would rename every existing setup record and make each one invisible
  to the run that looks for it.

## D-127 — Two shapes of setup-declaration evidence, not one optional field

- **Decision:** `InstalledSubject` (formerly private) carries
  `declaration: IndexedSetupDeclaration | ApprovedObjectIdentity` in place of
  `indexed_setup: IndexSetup | None`, and it names the durable record as `record_path` /
  `record_lock_path` rather than holding an `InstallStatePaths`. `_prepare_setup_plan` cross-checks
  the compiled recipe against the index's declaration for the first shape, and checks the loaded
  object's digest against the digest the approved registry publishes for the second.
  `InstalledSubject`, `SetupSubjectPort` and both evidence shapes are exported.
- **Status:** accepted.
- **Reason:** the plan required an index declaration to cross-check, which no canonical route can
  give honestly. A promoted registry snapshot *is* the package, so reading a declaration out of it
  and comparing it to the recipe compiled out of it compares a value to itself — which is exactly
  the shape of check that produced the hardcoded trust constant in the preserved draft. The
  independent question a snapshot can answer is which object the registry publishes for the
  coordinate, and that digest is compared against the one the durable installation record names, so
  the two values come from different documents. Making it a union rather than a second optional
  field means neither route can silently fall through the other's arm.
- **Consequence:** legacy behaviour is unchanged, including the `None` case — an index that declares
  no setup is still refused with the same message, which is now explicitly a declaration
  (`IndexedSetupDeclaration(None)`) rather than an absence. Three tests cover the new arm: the
  registry's object plans, another object is refused with "registry publishes", and the legacy arm
  keeps its own meaning. The subject no longer references `InstallStatePaths`, so nothing left in
  the engine names the store that recorded the installation.

## D-128 — Configured setup is a receipt-backed engine composition, followed by terminal-owned consent

- **Decision:** `io/configured_setup.py` is the configured implementation of the public
  `SetupSubjectPort` and setup persistence boundary. It reconstructs an `InstallationRecord` in
  memory from the canonical receipt, the synchronized configured source and the approved registry
  version; project destinations are relativized before becoming `EffectProof`s; trust is exactly
  `RegistryTrust.REGISTRY_REVIEWED -> TrustClass.REGISTRY_REVIEWED`; and declaration evidence is
  `ApprovedObjectIdentity` for the registry-published object. It never writes the retiring
  install-state manifest. `LocalConfiguredSetupAdapter.persist_setup` takes the receipt-side lock,
  writes the setup record, replaces the receipt's optional `setup_state_ref`, and moves the setup
  CAS reference as one compensated unit. Both receipt shapes keep older documents readable by
  treating absence of that pointer as unknown/not-yet-recorded.
- **Status:** accepted.
- **Reason:** the engine already owns recipe parsing, trust, policy, capability, object-identity,
  precondition and per-effect consent decisions. The configured route needed ports supplying real
  evidence, not a third planner. Re-asking the subject under the receipt lock gives finalize the
  same stale-review protection as the legacy record. A forced reference-write failure proves the
  receipt pointer and setup-state file return to their prior bytes.
- **Consequence:** configured `marketplace install|update` now prepare setup after the payload is
  durably recorded, and their parsers expose the same three independent setup authorizations as the
  legacy route. Omitting effect approval applies nothing and leaves `pending_setup`; explicit
  approval configures it. `marketplace setup` resolves canonical receipts before the legacy
  catalogue, so a declined configured install is recoverable. The persistent shell receives a
  typed completion from its action update; the IO handler accepts an injected completion factory
  and never imports the terminal module. The terminal adapter uses `draw(lines)` / `key()` and
  sends every key through `key_event`, with bracketed decisions completing on one key. It then
  reuses `_canonical_setup_run` and `_complete_canonical_consumer_action`, including exact redacted
  usage-report preview and default-no consent. Reporting failure remains advisory and cannot change
  the installation result. The bridge into those retained contracts is a real `ConsumerReview`:
  its documented sentinel is supplied only to the constructor, which immediately replaces it with
  the digest of the exact projected items; setup plans retain their own engine review digests.
  The three acceptance tests that assert setup *ran* are `skipUnless(darwin)`, for the reason
  D-121's `DeclaredSetupE2ETest` already carries: the seam takes its platform from `sys.platform`
  and a recipe may declare only `darwin`, so elsewhere the run is `unsupported` and the artifact is
  reported as still-pending setup with a retry command rather than as a failed install. That was
  measured by forcing the platform, not assumed.

## D-129 — The wizard surface in `tui.py` is removed by reachability, with every unheld assertion carried first

- **Context:** `NEXT.md` named an evidence-led orphan sweep of `aart_cli/tui.py` as the next
  executable work once B-044 closed. An earlier handoff estimated ~571 orphaned lines from a
  single-pass scan. That estimate was wrong in a way worth recording: the retired wizard's dead
  definitions call each other, so a one-pass "is this name referenced anywhere?" check keeps whole
  clusters alive by their own internal references. Computing reachability to a fixpoint from the
  module's live entry points instead found 1,680 lines, and the sweep terminates with the detector
  reporting `0 dead definitions` over the remaining 1,087.
- **Decision:** remove the unreachable definitions, and apply D-091 to the tests that held them
  before deleting any test file: for each assertion, either find the public flow that already
  covers it, or carry it to the reachable surface and prove it red against a real mutation.
  `tui.py` goes from 2,767 to 1,087 lines; four test files are deleted; six are retargeted.
- **Status:** accepted.
- **Reason:** the surface is genuinely gone (D-113, D-116, B-039), so keeping tests that drive it
  reports coverage of screens no one can open. Deleting them without the D-091 step is what loses
  behaviour, which is why the carries below exist rather than a bare removal.
- **Consequence:** what was carried, and where it landed:
  - `tests/setup_receipt_cli_test.py` is new. `tui_receipt_test.py` was the only place any front
    end was driven through `show`, `verify` and `undo` on real records: the renderers and the
    rollback are characterized in `setup_receipt_show_test.py`, `setup_verify_test.py` and
    `setup_undo_test.py`, but nothing proved an operator could reach them. The same fixture now
    drives `aart-cli marketplace receipt`, including verify reporting a hand-edited managed block as
    `false=1` with a nonzero exit, and undo reviewing before `--yes`.
  - `tests/consumer_shell_test.py` gains three: the `?` help advertises the filter key exactly
    once; a filter matching nothing empties the screen without leaving it; and the artifact *type*
    is searchable, because the row a screen carries names its kind. Each was proven red by
    mutating production code, the last by matching only the final coordinate segment.
  - `tests/tui_consumer_entry_test.py` moves three tests from the removed
    `_canonical_consumer_source` wrapper to `_canonical_consumer_actions(...).source()`, which is
    what the shell actually draws. ERR03's surviving claim -- a refusal comes back as the object
    the boundary raised, not a rewrapping -- is now `assertIs` there rather than in the deleted
    wizard-loader test.
  - `tests/tui_source_lifecycle_test.py` retargets the refusal test from
    `tui._source_flow_diagnostics` to `io/consumer_actions.py::_refusal`.
  - `tests/memory_cli_test.py` retargets `tui._TYPE_ORDER` to `tui_marketplace._KINDS`.
  What was deliberately *not* carried, with the reason:
  - The wizard's "no screen string uses the dot as a separator" guard. The Product Specification's
    own screen mockups use ` · `, and the Specification wins; the equivalent guard survives where
    it is still true (`tui_marketplace_test.py`), and the divergence is B-049.
  - The wizard's key-hint chrome guard. Its regex is wizard vocabulary (`enter=finalize`,
    `b=back`) and matches no literal in any shipped shell module, so carrying it would add a test
    that cannot fail. The claim behind it -- keys are advertised in one place -- is what the new
    help-screen test asserts.
  - The match-count notice (B-047) and refusal wrapping (B-048), which the canonical shell does
    not do. Neither is asserted as though it held.

## D-130 — Two stores can say an artifact is installed, so there are two setup-record locators

> **CP-26 supersession (2026-09-19):** The dual stores and coordinate-only receipt addressing describe old implementation. D-332/D-333 require one central receipt per complete installation identity, including scope, root and harness/profile.

- **Context:** B-046. D-128 gave configured installs a real setup run whose durable pointer is the
  receipt's `setup_state_ref`, but `setup_receipt.locate_setup_record` reads that pointer only out
  of the retiring install-state manifest. A configured install therefore performed a setup run that
  `aart-cli marketplace receipt show|verify|undo` answered for with "this scope has no installation
  state" -- a run the operator had to take on faith and could not roll back.
- **Decision:** add `locate_receipt_setup_record`, which takes the pointer off the receipt, beside
  the manifest-backed locator that keeps reading it out of install state. `receipt_service.
  load_receipt` asks the canonical store first -- the same order `marketplace setup` already uses
  (D-128) -- and falls back to the manifest when the canonical store does not know the selector.
  Nothing writes legacy install state.
- **Status:** accepted.
- **Reason:** the pointer is the only thing that differs. The file it names, the three absences it
  can report and the record it yields are identical, so a second locator is a few lines while a
  second reader would be a second set of refusals to keep in agreement. Canonical-first, because
  that is the store the manifest is being retired in favour of; falling through rather than
  choosing means a machine holding only legacy installations answers exactly as it did before, and
  one holding both answers for each from the store that recorded it.
- **Consequence:** three things the canonical store's shape forced, each measured rather than
  assumed:
  - **Scope is checked, not rebound.** The receipt store keeps one file per coordinate and
    partitions nothing by scope, so until the record is read the scope is only the one the operator
    asked about. A record belonging to the other scope is refused, naming the scope it is in --
    answering `--scope project` with a user-scope installation reads exactly like a correct answer
    to a question nobody asked.
  - **The profile comes from the record.** A receipt can serve several harnesses while setup ran
    for exactly one, and only the record knows which. `receipt_service._bound` replaces the
    provisional profile after parsing; the test proves it by giving the receipt a second harness
    that sorts *before* the one setup ran for.
  - **"This scope has no installation state" is now conditional.** On a machine whose
    installations are all configured, that sentence is false and points the operator at a file that
    will never exist. It is kept only when the canonical store is also empty; otherwise an unknown
    selector gets the refusal that names the selector.
  A fourth was a corrected expectation rather than a design choice: an install that declines setup
  still writes a record, with status `cancelled`, no steps, and the exact retry command. The test
  written to assert a refusal there was wrong and now asserts what the machine does, because the
  record is the more useful answer -- it names the thing to do next.
  `domain/receipts.py` gains `receipt_profiles`, moved out of `io/configured_setup.py` where it was
  private, because the read path needs the same derivation and duplicating it is how two readers
  start disagreeing about which harnesses an installation serves.

## D-131 — B-038's routing question is sequenced behind two canonical capabilities, and pinned meanwhile

- **Context:** `NEXT.md` named B-038's remaining half as the next executable work: make
  `commands/marketplace.py::_configured_registry_selection` stop returning `None` for direct and
  local sources, on the reading that INV-021/INV-026 imply installing from a Source is refused
  rather than routed. The item asked for a characterization of `aart-cli marketplace install
  <direct-source-artifact>` first.
- **Decision:** do not change the route. Record that the characterization already exists, that the
  route is load-bearing for more than the question it is being asked about, and pin the decision
  and each of its reasons in `tests/marketplace_install_routing_test.py`.
- **Status:** accepted.
- **Reason:** measured, not assumed. `tests/marketplace_lifecycle_e2e_test.py` configures one real
  `SOURCE_LOCAL` source, synchronizes it for real, and drives 27 end-to-end tests of this exact
  command through it -- so the characterization the item waits on is already there, and all 27 go
  down this `None`. More importantly, only one of the seam's three declining reasons is the policy
  question: it also declines every Collection, because the canonical seam expands none, and
  `_configured_lifecycle` refuses anything but `--mode copy`. Removing the route now would delete
  direct/local installs, Collection installs and symlink installs together, and two of those three
  are the canonical route being unfinished rather than anything INV-021 or INV-026 argues about.
  A capability is not retired by deciding a different question next to it.
- **Consequence:** B-038 stays open with the sequencing written down: the Collection and symlink
  capabilities are the work, and the routing decision is cheap once they exist. Nothing about the
  route is now implicit -- the new test names the approved-registry case, the default-registry
  case, both direct source kinds, the Collection case, the disabled-registry case, and the fact
  that one direct selector declines a whole batch because a Selection executes as one transaction.
  Closing either capability turns exactly one of those red.

## D-132 — `could-not-check` is the last-known-good state, not a missing source

- **Context:** CP-15's first increment drove `aart-cli source sync` over a real source whose upstream
  had published an invalid revision. INV-218 held where it was already tested -- the store kept the
  last-known-good snapshot and the Marketplace kept serving it -- and then failed everywhere else.
  After a refused sync the source's health is `could-not-check`, and three places read that as
  "this source is gone": `lifecycle/application.py::_recorded_subscription_current`, which made
  `aart-cli marketplace status` report every installation from that source as `source-unavailable`;
  `prepare_update`, which takes the same branch, so `aart-cli marketplace update` returned a terminal
  refusal for an installation that was current against the snapshot on disk; and
  `installation/model.py::InstallPlan.__post_init__`, which carried the same set as a *construction*
  invariant, so no plan could be built at all and `aart-cli marketplace install` answered `canonical
  install plan is not exactly review-bound` -- an internal sentence, with no remediation -- on a
  machine whose store was intact.
- **Decision:** `could-not-check` joins `healthy`, `stale` and `degraded` in both sets. `missing`
  and `not-synchronized` stay excluded.
- **Status:** accepted.
- **Reason:** Product Specification 165.11 settles it: a registry that cannot be reached is shown as
  Offline and *"Marketplace may continue using the last known valid local snapshot."*
  `could-not-check` is not a report that the snapshot is absent -- it is what
  `SyncDisposition.RETAINED`, the explicit last-known-good fallback, produces, and every branch that
  returns it returns a published snapshot with it. Whether a snapshot exists is already tested one
  line above, by requiring a resolved revision and a snapshot digest; health was being asked the
  same question a second time and answering it wrong. Both plans pin the snapshot and the object
  they install by digest, so they depend on nothing the failed check would have told them, which is
  why `--offline` already installed the identical bytes successfully while the plain command died.
  `missing` and `not-synchronized` stay excluded because they mean there is no snapshot, so there is
  nothing to install from.
- **Consequence:** the plan still records which reading it was built under, so the review states it
  and the finalize recheck has something exact to compare against; the separate rule that a source
  which *degraded* between review and finalize invalidates the plan is unchanged. Two questions that
  were being answered by one field are now separate: `check_installations` stays fetch-free and
  says whether an installation is current against the snapshot the store serves, while the source's
  own health says, next to it, that the origin could not be checked. Evidence is
  `tests/source_sync_command_e2e_test.py` over the public verbs plus the two seam tests; reverting
  the `RS-08` refusal in `sources/validation.py` turns all eight end-to-end tests red, so they
  measure the gate rather than the fixture.

## D-133 — A rolled-back setup step is kept as evidence, not dropped

- **Context:** Product Specification 165.12 requires the receipt of a run whose verification failed
  to record *"applied effects, verification result and final health"*. CP-15 step 4a drove that
  through the public verbs for the first time: a recipe that writes one managed block and then runs
  one command that exits non-zero. The report half held -- `aart-cli marketplace setup` exits non-zero,
  the item is `verification-failed` and not `apply-failed-rolled-back`, the counts say
  `configured=0, incomplete=1`, and 165.13's compensatable-restore branch removed the block. The
  evidence half did not: `_apply_effects` passed `receipts=() if rolled_back else receipts`, so the
  persisted record's `steps` list was empty and `aart-cli marketplace receipt show` said a verification
  had failed while saying nothing about what had already been done to the machine before it did.
- **Decision:** a run that rolled back keeps its step receipts, each marked
  `setup_disposition: "compensated"`. `_record` decides `rollback_command` from the steps that are
  still standing, so a fully compensated record offers no undo.
- **Status:** accepted.
- **Reason:** the effects were applied -- they are what the rollback undid -- so a receipt that
  omits them fails 165.12 on its own terms. The alternative reading, that an empty list is how the
  record says "nothing is standing", conflates two different states: a run that applied nothing and
  a run that applied and reversed. An operator investigating a failed setup needs to know which.
  Nothing new was invented for it: `setup_disposition: "compensated"` is the word
  `setup_engine/application.py` already writes on the persistence-failure path, and all three
  readers already honour it -- `_rollback_receipt` treats a compensated step as terminal,
  `plan_verification` asks nothing about its former target, and `plan_undo` keeps rather than
  reverses it. The change makes one path use the vocabulary the other already had.
- **Consequence:** `rollback_command` moves from "any receipt" to "any *standing* receipt", which is
  what the persistence-failure path was already doing by hand with an explicit
  `rollback_command=""`; both paths now get it from one place. A retained compensated step makes no
  live-world claim, so `receipt verify` still reports zero false claims after the rollback and
  `receipt undo` offers nothing to reverse -- which matters, because offering to undo an already
  undone change would delete whatever a person put back in its place. The consent-declined path in
  `_apply_effects` gets the same retention for the same reason; it has no public-flow test because
  `--approve-setup-effects` is all-or-nothing at the CLI, so a cancel can only land before the first
  effect applies (B-052). Evidence is `tests/verification_failure_e2e_test.py`; the two evidence
  tests were red against the shipped code and reverting `standing` to `receipts` in `_record` turns
  the undo claim red on its own.

## D-134 — Mutation adequacy is a scoped, advisory tool, not a gate

- **Context:** every slice from CP-13 on has proved its tests by hand: make one deliberate,
  semantically real change to the code a test names, and watch that test turn red. That practice
  answers "is this claim load-bearing" and cannot answer "what claims did nobody think to make",
  which is the question coverage also cannot answer — a line that ran is not a line whose behaviour
  anything asserts. `mutmut` answers it mechanically, and this repository was not using it.
- **Decision:** `mutmut` joins Poetry's dev group and is run through
  `make mutants ONLY=<path.py> TESTS="<test files>"` (`scripts/mutants.py`). It is advisory, never a
  release gate, and always scoped to the module a slice just changed. Hypothesis, already in the dev
  group and used by eleven test files, is named alongside it in `AGENTS.md` as the tool for
  universal claims. Neither replaces the targeted per-claim mutation the slice documents record.
- **Status:** accepted.
- **Reason:** scope and advisory status are both forced by measurement rather than preference. The
  first run managed ~3 mutants a second; `aart_cli` is 40k statements, so a whole-repository
  run is days of compute and could never sit in `make quality`. And the survivor *count* is not
  meaningful on its own: a scoped run's figure depends entirely on which tests were selected, so
  728 survivors in `setup_render.py` against two end-to-end files says nothing about the module's
  real coverage. What is meaningful is a specific survivor read against a specific claim. Making it
  a gate would therefore create pressure to move a number that does not mean what it looks like —
  the exact failure the "do not weaken quality gates" rule exists to prevent, arriving from the
  other direction.
- **Consequence:** `scripts/mutants.py` writes the scope into `setup.cfg` and restores it in a
  `finally`, because mutmut 3.x reads its configuration from that file and accepts no scope on the
  command line. That means `make mutants` must not run while a quality gate is running:
  `scripts/quality.py` fails a run whose tracked files moved under it, and that is the guard
  working. `mutants/`, `mutmut-stats.json` and `.mutmut-cache` are ignored. Read survivors as
  findings: one inside the current slice's claims is a test that does not hold what its name says,
  one outside them is a backlog note (B-054 records that no module has a trustworthy baseline yet).
  Never weaken a test to change the figure.

## D-135 — A remediation reworded does not bump the ruleset revision label

- **Context:** CP-15 step 5 changed the `embedded-credential` rule's remediation text so it carries
  165.10's Git-history statement. `_RULESET_REVISION` is commented "bumped when the rules or their
  reach change", and it currently reads `baseline-v1.1`.
- **Decision:** keep the label at `baseline-v1.1`.
- **Why:** the remediation string is already inside `BASELINE_RULES_DIGEST`, so every assessment
  recorded under the old wording is reported stale by the mechanism that exists for exactly that —
  the staleness guarantee needs no label change to work. What the label is *for* is telling a reader
  which detection ruleset produced a finding, and it is quoted as such in `compatibility-v14/15/18`
  and the v2.5.0 release notes. Nothing about what the scanner detects changed here. Bumping it
  would announce a detection change to those published documents that did not happen, and would
  require editing them to stay true.
- **Consequence:** the label moves when the rules or their reach move; the digest moves whenever any
  rule's text does, which is the finer-grained guarantee and the one staleness is computed from.

## D-136 — Policy compliance is reported beside the status, not folded into it

- **Context:** Product Specification 165.21 makes effective-policy compliance part of an installed
  artifact's health. `LifecycleStatus` already has fifteen members and `marketplace status` reports
  exactly one of them per installation.
- **Decision:** carry compliance as its own dimension — `PolicyStanding(status, detail, trust)` on
  `LifecycleItem`, flattened to `policy_status`, `policy_detail` and `trust` on
  `ConsumerTerminalItem` and in the JSON payload — rather than adding a `policy-drift` status value.
- **Why:** the two answer different questions and an installation can need both. An artifact that is
  out of date *and* no longer compliant has one status slot and two things to say, and whichever
  won would make the other invisible. A new status value would also have had to be added to three
  separate allowed-value sets and would change the answer every existing reader gets for an
  artifact that is otherwise `current`. `setup_status` is the precedent in the same record: an
  orthogonal dimension carried beside the status, defaulting to a value that means "nothing to say".
- **Consequence:** the compliance rule is not duplicated. `installation/application.py`'s user-scope
  trust check is now the public `trust_shortfall` and `lifecycle` asks that same function, so the
  gate and the health report cannot drift apart — health computed by a near-miss rule would tell an
  operator something false in the most expensive way. `not-evaluated` is a third value and not a
  pass: where the record resolves to no current item there is no trust to judge, and every such path
  reports it by leaving `PolicyStanding()` alone rather than by answering.

## D-137 — Publication is measured as two directories, not as one directory before and after

**Context.** CP-15 step 7 had to show that a local promotion is not publication (INV-242) without a
Git host to publish to. The available shortcut was to promote into the consumer's own source and
watch the consumer not see it.

**Decision.** Model the maintainer's registry checkout and the published registry a consumer is
subscribed to as two separate directories, and assert that promotion moves neither the published
tree's bytes nor the consumer's view — after a real re-synchronization, not merely before one.

**Why.** The shortcut gets the right answer for the wrong reason. `registry promote` writes a
versioned layout that a native source tree does not accept (B-057), so the consumer stops seeing the
artifact because its source became invalid, not because the promotion was unpublished — and a test
whose green depends on an unrelated defect turns red the day that defect is fixed. Two directories
are also what production actually is: two states of one repository separated by a push and a merge.

The cost is that "published" is simulated by a directory rather than performed by a merge, so the
mutation that must turn these claims red is a simulated push — the tree copied across — rather than
a code change. That mutation kills exactly the three consumer claims and nothing else, which is the
evidence that the assertions are not vacuous. The hop itself stays with CP-17, where a real remote
exists; `git_location_parts` admits no `file://` remote, so it cannot be driven here.

**Consequence.** A test that measures a boundary must be red for the boundary's own reason. Where
the only available failure mode is an unrelated one, arrange the fixture until the intended failure
is the one that fires, and record the mutation that proves it.

## D-138 — An asserted absence is evidence only where the fixture could have produced the thing

**Context.** CP-15 step 8 had to hold INV-232: a removal does not delete a credential another
installed artifact still references. The obvious test drives `aart-cli marketplace uninstall` and asserts
no credential deletion appears in the reviewed plan.

**Decision.** Assert an absence only against a fixture in which the thing asserted absent is
reachable, and prove that reachability in the same test. Where the public verb's fixture cannot
produce it, measure the claim one level down at the function the verb calls, passing exactly the
arguments the verb passes, and say in the docstring why.

**Why.** The obvious test passed, and defaulting `delete_credentials` to true — the whole behaviour
it claimed to guard — killed nothing. The fixture registry's Skill declares no inputs, and the native
source protocol has no `inputs` field at all (`protocol/native_schema.py` never mentions one), so a
native-source artifact reaches a credential only through its setup recipe. The test was asserting
that nothing was deleted in a scenario with nothing to delete, which is a sentence that stays true
however the code changes.

The replacement makes two calls on one record that does carry a credential reference: the call
`commands/marketplace.py` makes, which passes no `delete_credentials` at all, and the same call when
asked. The second is what makes the first mean something. Driving it at the seam is not a
convenience either — `commands/marketplace.py` wires a real `MacOsKeychainProvider` on darwin, so a
command-line test that stored a credential would write into the developer's own Keychain, which is
why every existing credential test uses a file-backed provider.

**Consequence.** Two habits, both of which caught a defect in the same increment. Before asserting
that something is absent, make the fixture produce it once and watch the assertion fail. And assert
that any collection an absence is checked against is non-empty first — a fourth draft test here read
a receipt step's `effect` as a dict when it is a string, filtered every step away, and passed over an
empty set. See [[D-091]]: a test is not evidence until a real mutation turns it red.

## D-139 — Doctor is one read projected twice, and repair starts as a plan

**Context.** CP-16 needs a public, environment-wide `aart-cli doctor`. The accepted screen-29
projection already answers health, while the reconciliation engine already answers the smallest
policy-permitted repair. Reimplementing either answer in the command would let the visible finding
and the executable plan disagree. Resolving Marketplace content would also make inspection of an
installed artifact depend on its source still being available.

**Decision.** Read all canonical project and user installations once with
`read_installed_inspections`. Project each same immutable observation through `project_doctor` for
human health and through `prepare_configured_repair` for a canonical repair plan. Emit plans only
where observed drift is non-empty. The first public command is read-only: it reports those plans but
does not apply them, and an attention finding exits non-zero. It loads configuration without
requiring source content.

**Why.** "Environment-wide" is a scope statement, not a synonym for the current project, and the
real two-scope E2E turns red if the read is narrowed. "Doctor uses reconciliation" means the plan
must come from the same planner lifecycle repair executes, not that Doctor may choose a convenient
installation action. A non-empty healthy fixture turns red if healthy artifacts receive plans, so
the empty repair collection is evidence rather than an empty-machine accident. Source-independent
inspection is what lets Doctor explain an installation whose registry has disappeared.

**Consequence.** JSON carries every measured artifact, its component drift, and the complete domain
repair plans; the existing screen-29 renderer now lists the same artifacts and reasons before its
counts. A later repair entry point must review, re-inspect and re-plan before applying one of these
plans. It may not treat this report as authorization and may not replace the plans with
reinstall-all.

## D-140 — Offline readiness reports durable evidence, never a guessed boolean

**Context.** Product Specification 165.11 requires three independently readable capabilities:
metadata cached, canonical payload cached and runtime dependencies cached. AART durably records a
configured Source snapshot and a registry's approved object digest, but has no durable package-
manager cache index. Merely finding an artifact package cannot establish that pip or uv can resolve
its declared dependencies without a network.

**Decision.** `aart-cli doctor` observes every enabled configured Source once and reports four evidence
states: `cached`, `missing`, `not-required` and `unverified`. Source metadata is cached only when a
current Source snapshot exists. An approved registry artifact's canonical payload is cached only
when its vendored package can be extracted from that same snapshot and re-digested to the approved
object identity. Runtime dependencies are `not-required` only when that verified package declares
none; a declared dependency is `unverified` until AART owns durable package-cache evidence. A
referenced publication therefore has cached metadata and a missing canonical payload, and never
inherits readiness from some other local copy. The report is informational and does not change an
installed machine's healthy/attention exit status.

**Why.** Collapsing the observations to one offline boolean recreates the exact defect INV-223
forbids: synchronizing a registry does not download package-manager dependencies, and possessing a
payload says nothing about wheel or index availability. Calling declared dependencies `missing`
would be equally unsupported because the installer may have a usable cache that AART cannot yet
inventory. `unverified` says exactly what the current evidence permits. Reusing the configured
installation's package extraction and digest verification keeps install and Doctor from defining
"canonical payload" differently, while stopping before object publication keeps Doctor read-only.

**Consequence.** The JSON and human outputs keep all three capability names separate before any
install is attempted. Unsynchronized, referenced, dependency-free and dependency-declaring cases
are independently reachable in real public-command tests; multiple sources and artifacts are all
observed, deprecated versions are not advertised as installable, and Doctor writes no target or
object-store content. B-051 is closed and INV-223 is EVIDENCED. Full offline dependency-cache
inventory and installation remain the distinct deferred B-010 capability.

## D-141

A confirmation digest computed by the command proves only that the command re-planned. The claim
worth holding is that the machine has not moved since the operator saw it, and only the layer that
holds the execution lease can hold that.

`aart-cli doctor --repair` therefore checks `--expect` twice, against two different things. The command
compares the operator's digest to its own freshly recomputed plan, which catches drift between the
review the human read and the confirmation they typed, and returns the recomputed plan rather than
applying the stale one. The configured lifecycle adapter then re-observes the machine under its
lease and refuses with `execution-review-stale` if it moved again. The second check is not redundant
with the first: a test that moves the machine only before the command runs cannot tell them apart,
which is why the evidence includes a scenario that moves it *after* the command's own re-plan.

The consequence for future repair-like verbs is that the command layer owns the operator-facing
staleness message and the adapter owns the effect-facing one, and neither is allowed to stand in for
the other.

Evidence/links: CP-16 step 3; `commands/doctor.py`; `io/configured_repair_action.py`; INV-194;
D-091.

## D-142

A diagnostic that requires the operator to name its subject cannot report the case where the subject
is unknown, and that is usually the case worth reporting.

`orphan_run_directories` filters the run root by one receipt's `plan_hash[:16]`, so finding an
interrupted run's working copy required already knowing which run was interrupted. The global report
sweeps the same root with no plan hash and reports whatever is there, keyed by the prefix each run
directory's own name encodes so the result still ties back to a receipt.

Two boundaries are preserved rather than widened. `LAF-61`: the sweep reports, names and leaves —
Doctor deletes nothing, and the human rendering says so. `LAF-66`: the run root is supplied by the
caller and never derived a second time, because that defect was this exact path composed from the
project root in one place and the data root in another.

The observation distinguishes "no working copy" from "the run root could not be read", and the
projection refuses to represent an unreadable root that also lists runs. The general rule for
diagnostics added to a global report: a surface that can only answer when asked a specific question
is not the same capability as one that can find the thing unprompted, and the second is what a
report is for.

Evidence/links: CP-16 step 4a; `application/orphaned_runs.py`; `io/orphaned_runs.py`;
`setup_verify_probes.py::orphan_run_directories`; CP-15 step 4b; INV-192.

## D-143

A cross-check is only evidence when both sides are records of the same thing.

`aart-cli doctor` now reports the lifecycle audit trail with each action's undo availability. The first
draft asserted that Doctor's undo block matched what `aart-cli marketplace receipt show` returned, and
that was wrong twice over: `receipt show` returns the *setup* receipt for one coordinate, which
carries `retry_command` and `rollback_command` and has no `recorded_at` or `undo` field at all,
while the trail carries lifecycle receipts — install, update, uninstall, repair. The test failed
with `KeyError: 'recorded_at'`, and the useful part was not the fix but what the failure said: the
two are different receipts about different things, and a passing version of that assertion would
have encoded a relationship that does not exist.

INV-192 is held instead by showing that the undo answer varies with what actually took effect, in a
pair one flow produces: an install that placed a payload and a delivery reports an undo naming
exactly those components, and the uninstall that follows reports none, because nothing retained can
reverse a removal. Neither half is a second opinion about reversibility — both are
`receipt_detail_to_data`'s own block — and the pair is what makes the false half evidence (D-138).

The general rule: before asserting that two surfaces agree, establish that they are reporting the
same record. Two names containing the word "receipt" are not that establishment.

Evidence/links: CP-16 step 4b; `commands/doctor.py::_action_data`; `receipt_service.py::show_view`;
`application/consumer_views.py::_undo_availability`; INV-191; INV-192; D-133; D-138.

## D-144

An asserted absence over a whole report holds its claim only until some other part of the report
legitimately uses the word.

CP-16 step 2 established that a cached payload is not an installed artifact, and held it with
`assertNotIn("installed", output.lower())` over the entire human `aart-cli doctor` report. That was
correct when the report had two sections. Step 4c added a credential section whose empty answer is
"no installed artifact references one" — a true statement, in the section whose subject genuinely
is installed artifacts — and the step-2 test failed. Nothing had regressed: the assertion had been
holding "no section of this report says installed" while its claim was "the offline capabilities
are not described as installations", and the two coincided only by accident of how little else the
report said.

The assertion is now scoped to the offline-readiness block, and the narrowing is a strengthening
rather than a weakening: it names the section the claim is about, and a mutation that puts the word
`installed` into the offline renderer still turns it red. The whole-report form would have gone on
passing for the wrong reason, or forced every later section to avoid a word Doctor's own subject
matter requires.

The general rule: scope an absence assertion to the surface whose claim it is. An absence measured
somewhere the thing could never have appeared measures nothing (D-138); an absence measured
everywhere is a claim about vocabulary, not about the thing.

Evidence/links: CP-16 step 2 and step 4c; `tests/doctor_offline_readiness_e2e_test.py::
test_human_output_keeps_the_three_capabilities_visibly_separate`; `commands/doctor.py::
_credential_lines`; D-138; D-140.

## D-145

A single-example fixture cannot see a separator, a loop guard, or a plural. State those claims as
properties, not as one more example.

Three times in CP-16 a scoped mutation run found the same class of gap, and each time the immediate
fix was to add a second item to a fixture. Step 4a: `continue` and `break` were indistinguishable
in the run-root sweep, because with one working copy there is nothing for `break` to skip. Step 4b:
the separator joining an undo's components was invisible until two components existed. Step 4c: the
separator between a credential's dependants, and between locked configuration fields, was invisible
for the same reason, and "only the first one is rendered" would have passed every test in the file.

Adding the second item fixes the instance. It does not fix the kind — the next section rendered as
a list starts with one example again, and nothing in the repository says why that is not enough.

The claims are universal, so `tests/doctor_properties_test.py` states them that way: for any mix of
enabled and disabled sources the reported set is exactly the complement of the enabled ones; for any
number of locked fields, dependants or working copies, none is dropped from the rendering; a
credential is deletable exactly when nothing depends on it; and the count in a summary line agrees
with the list beneath it. Eleven targeted mutations confirm the properties are load-bearing, and
three of them -- `disabled[:1]`, `dependants[:1]`, `runs[:1]` -- are precisely the defect no
single-item fixture can express.

This does not replace example tests. The Product Specification names specific scenarios and those
stay as examples; what moves to a property is the part of the claim that was always "for every",
and was only ever demonstrated for one.

Evidence/links: CP-16 steps 4a, 4b, 4c and 5; `tests/doctor_properties_test.py`; D-091; D-134;
D-138; D-144.

## D-146 — A cross-stage fixture carries the whole prior result, not a reconstruction

**Context.** Before CP-17, the real Git adapter and every consumer stage had separate E2E evidence,
but the consumer fixtures rebuilt a source candidate from fixture bytes and `"a" * 40`. That proves
each stage against a precondition invented by its test, not against the value the preceding stage
emits. Selected-field assertions have the same weakness: the first scoped mutation run showed that
the store could replace a candidate's source instance while commit, digest and entries still passed.

**Decision.** Each CP-17 increment passes the complete value returned by the preceding stage into
the next one and asserts complete equality at the durable readback boundary. Step 1 passes the real
`SourceCandidate` from `acquire_git_snapshot` through validation and publication unchanged, then
compares the fresh reader's candidate to it. Local transport is enabled only on this direct adapter
request; later public-flow steps retain a valid remote identity and substitute the acquisition port,
never configuration validation or the transport verdict.

**Why.** A chain is evidence only when identity, provenance and payload move together. Reconstructing
one stage's output at the next seam can preserve the fields the test remembers while silently losing
the ones it does not. Full value equality killed that exact mutation and also covers immutable-Git
origin, aliases and executable metadata without duplicating their representation in the test.

**Consequence.** CP-17 fixtures grow by extending one continuous result, not by publishing a new
hand-built prerequisite at each step. A port may stand in for unavailable network transport, but its
input and output remain the real production values and every security verdict remains unmodified.

Evidence/links: CP-17 step 1; `tests/git_source_publication_e2e_test.py`; INV-112; INV-115; D-091;
D-134.

## D-147 — Each registry representation is validated by the authority that writes it

**Context.** CP-17 step 2's first public sync of a real promoted registry failed before Marketplace
or installation. Promotion writes the accepted versioned representation -- vendored packages under
`artifacts/<kind>/<name>/<version>` and exact `registry/versions`, `registry/index.json` and
`registry/snapshot.json` metadata. Source validation and the read-only CLI Marketplace instead
interpreted those bytes as the older maintainer workspace, requiring unversioned artifact roots and
`aart.lock.json` / `aart.index.json`. This was B-057's consumer-facing consequence.

**Decision.** A configured RegistryGit snapshot carrying the `registry/` namespace is an approved
promotion representation and is validated by `load_registry_versions` plus
`validate_promoted_registry`, the reader and validator paired with promotion's writer. A snapshot
without that namespace retains the characterized compiled-workspace validation during the
strangler migration. The read-only Marketplace projection calls the same
`project_configured_registry` package compiler as the persistent shell for the approved shape,
rather than growing a second versioned-layout reader.

**Consequence.** A real promoted registry can pass public source sync and Marketplace listing, and
malformed or stale catalogs are still refused -- including an empty approved projection, whose
negative test kills omission of the explicit validator. No transport or configuration allowlist
changed. The old `registry publish` verb still expects the compiled maintainer-workspace shape and
remains B-057; CP-17 follows 165.27/165.28, where Git review and merge publish promotion's local
state.

Evidence/links: CP-17 step 2; `git_backed_consumer_e2e_test.py`;
`source_registry_validation_test.py`; B-057; INV-112; INV-119.

## D-148 — The transport revision is digest-bound installation provenance

**Context.** After public sync and Marketplace listing carried Git's real commit, the configured
install receipt did not. Resolution kept the approved object and registry snapshot but discarded
the `CurrentSource` revision, so a receipt could identify exactly what content was installed without
identifying the Git state through which the consumer obtained that approval.

**Decision.** The configured boundary adds the pinned revision to `ApprovedRegistrySnapshot`,
resolution copies it to each `ResolvedArtifact`, and canonical install-plan serialization includes
it before calculating the review digest. Receipt projection takes the revision from that reviewed
plan, never from a later source-store read, and serializes it on the matching artifact member.
Every added field is optional so hand-built/domain-only selections and existing receipt bytes keep
their old canonical form; reading an older receipt yields unknown provenance rather than a guessed
commit.

**Consequence.** The public install payload and a fresh durable receipt read both name the actual
commit produced by Git. Changing the configured revision to `"a" * 40` turns the end-to-end test red
at the receipt while sync and Marketplace continue to report the real SHA, proving the value is not
being re-read or inferred at presentation time. Because it is part of the plan, a changed revision
also changes what a person reviews and confirms.

Evidence/links: CP-17 step 2; `git_backed_consumer_e2e_test.py`; `domain/plans.py`;
`application/consumer_views.py`; INV-112; INV-119; D-146.

## D-149 — A claim held by accident is not held

**Context.** CP-17 step 2 added a Source revision to resolved artifacts, install plans and receipts,
and D-148 recorded two guarantees about it: the value is a pinned Source revision, and every field
is optional so existing receipt bytes keep their canonical form. Both are claims about inputs the
end-to-end chain cannot produce -- a real run builds exactly one well-formed revision, and it cannot
write a receipt from before the field existed -- so neither could be evidenced by the chain test
that motivated them.

Measured separately, they came apart. Deleting the `is_pinned_source_revision` clause from
`ResolvedArtifact.__post_init__` left all 3,349 repository tests passing: the shape of a revision
was held by nothing. Removing the decoder's tolerance of a missing key does turn
`installation_transaction_receipt_test` red, so that half was held -- but incidentally, by a
round-trip whose name speaks of rebuilding an activity entry, over a fixture that happens to carry
no revision.

**Decision.** Both halves are stated in `tests/git_revision_provenance_test.py`, the shape as a
Hypothesis property over every string that is not a pinned revision (D-145: the guard admits an
unbounded set, and three examples cannot say so), the durability as the D-138 pair -- a receipt
carrying a revision reads it back, and the same receipt with the key removed reads back as unknown
-- plus the distinction between a key omitted and a key written as `null`, which is the same answer
to a reader and different bytes on disk.

**Consequence.** Three mutations, each red only where claimed: deleting the shape guard turns the
two property tests red and no receipt test; refusing an absent key turns the two decode tests red;
writing `null` in place of omitting turns the byte-level test red on its own assertion. The
incidental round-trip coverage is unchanged and still passes -- this states what it was holding
without being asked to, which is what makes it survivable when the encoder is next edited.

**The second instance, found by looking for it.** The same guard is written twice: `ResolvedArtifact`
validates the revision it carries, and `ApprovedRegistrySnapshot` validates the revision an operator
is offered and resolution copies downstream. Deleting the second one also left the whole repository
green -- 3,357 tests -- and for the same structural reason: every revision any test supplies is well
formed, so nothing could reach the branch. Both are now stated as properties in the same file. A gap
of this shape is rarely alone, because what causes it is not carelessness but the fixtures being
realistic.

**The general form.** A test that turns red under a mutation is evidence that *something* holds the
claim, not that the claim is stated. A claim held only by a fixture's accidental shape is one
refactor of that fixture away from being held by nothing, and its name gives the next reader no
reason to preserve it. When a decision record names a guarantee, some test's name should carry it.

Evidence/links: CP-17 step 2 review; `tests/git_revision_provenance_test.py`; D-091; D-138; D-145;
D-148.

---

## D-150 — What a reconciler cannot repair, it must still report

**Context.** CP-17 step 4 measured `aart-cli doctor` against a live Git-backed MCP installation under
four kinds of damage. A rewritten launcher was caught: `broken`, `divergent`, repairable. All three
kinds of payload damage -- one file rewritten, one file deleted, the whole tree deleted -- were
reported as `health: ready, drift: []`, while the server itself exited 1. The report claimed
readiness for a component it had not examined.

**Cause.** Not a missing measurement. `observe_installation` and `observe_placement` both measure
the payload, and `current_state_from_placement` even judges it by tree digest under a docstring
arguing that presence is the wrong question. The measurement was then discarded: both current-state
builders ended with `tuple(item for item in components if item.id in wanted)`, and `wanted` is the
desired components, from which the payload is absent whenever no `payload_source` was supplied.
`io/consumer_machine.py` supplies none, because a doctor has no plan knowledge. So the payload was
measured, dropped, and its absence from the drift list read as health.

**The distinction the omission conflates.** Omitting the payload from the *desired* state is right,
and `desired_state_from_receipt` says why: a reconciler that guessed where a tree came from would
overwrite it from somewhere nobody chose. That is a statement about **repair**. It was being used as
a statement about **reporting**, and INV-228 (state changed outside AART is surfaced) and INV-175
(AART says when it cannot safely repair a component rather than fabricating a minimal-repair
guarantee) are both about reporting. Neither is satisfied by silence, and neither asks for an
invented repair.

**Decision.** Keep the desired state as it is; stop discarding the observation.

1. `_reported` replaces the `item.id in wanted` filter in both builders. An undesired component that
   is `MATCHED` is still dropped -- nothing is wrong with it and nobody asked for it. An undesired
   component that is damaged is kept.
2. `compare_states` names undesired damage by what is wrong -- `MISSING`, `DIVERGENT`,
   `UNVERIFIABLE` -- instead of `UNEXPECTED`. `UNEXPECTED` means "here and nobody wanted it", whose
   remedy is uninstall; telling an operator whose payload is gone that they have one too many
   describes the opposite of their situation. A stray *matched* component is still `UNEXPECTED`,
   which is what that word is for.
3. `repairable` stays `False` on both paths. Nothing planned an effect, so no plan may claim to put
   it right -- which is precisely what INV-175 asks to be said out loud.

`Component.PAYLOAD` was already in `installation_health`'s critical set, so a kept payload drift
turns `READY` into `BROKEN` with no change to the health rule.

**A conflation the change exposed.** `InstallationObservation.payload_present` was `bool = False`,
so every caller assembling a partial observation implicitly claimed the payload was deleted. Once
undesired damage stopped being dropped, one existing test -- the regression that describing less
must not invent drift -- turned red and said so. It is now `bool | None = None`: `False` is "the
tree is gone", `None` is "nobody looked", and the component is omitted so the comparison reports
`UNOBSERVED`. That is D-029's distinction, which a plain bool could not hold.

**Reclassification.** Recorded as critical rather than backlog. CLAUDE.md admits a backlog item to
the critical path when evidence proves a mandatory invariant cannot otherwise be satisfied; a health
verdict of `ready` over a deleted payload violates INV-228 and INV-175 directly, and the evidence is
a measured probe against a real installation rather than an argument.

**What this does not close.** On the placement path the payload is judged by tree digest, so
rewritten and deleted are both caught. On the installation path `InstallationObservation` carries no
tree digest and `InstallationReceipt` records no payload digest to compare one against -- only
`object_digest`, which names the package the tree was materialized *from*, not the tree. So an MCP
payload rewritten in place is still invisible, and only whole-tree deletion is caught. Closing that
is a receipt schema change; B-066 carries it with this evidence.

Evidence/links: CP-17 step 4; INV-175; INV-194; INV-228; D-029; D-091;
`tests/placement_observation_test.py::UnrepairablePayloadIsStillReportedTest`;
`tests/reconciliation_test.py::ComparisonTest`.

---

## D-151 — CP-17 step 5's Collection half is an unbuilt capability, not an acceptance gap

**Context.** CP-17 step 5 is written as "Collection and bulk install with one full-chain acceptance
proof". Its bulk half is done and verified. Its Collection half cannot be done, and the reason is
not that the chain is synthetic somewhere -- it is that nothing in the product can produce an
approved Collection for the chain to carry.

**Evidence, traced end to end.** The maintainer side models Collections properly:
`domain/collection_candidates.py` defines `CollectionCandidate`, `compile_author_source` returns
`.collections` beside `.artifacts`, `reconcile_source_scan` takes `collections=` and
`previous_collections=` and produces `collection_active`, and the maintainer TUI shows them. Then it
stops. `CollectionCandidate` appears in exactly six modules -- the two TUIs, `maintainer_views`,
`candidate_history`, `maintainer`, and its own domain module -- and `promotion.py` is not among
them. `collection_active` reaches candidate *history*, which is an audit record, and nothing else.
No collection candidate is ever promoted, so no registry version of kind `collection` is ever
published, and no test anywhere publishes one.

The consumer side is consistent with that. `io/configured_selection.py::_approved_snapshot` skips
approved versions of kind `collection` and leaves `ApprovedRegistrySnapshot.collections` at its
default; `marketplace list` returns `"collections": []`; installing one answers
`collection-not-found`. Resolution is the one part that is ready -- `resolve_selection` documents
"one/many/direct/Collection intent through one deterministic pipeline" and the expansion exists --
which is why the gap reads at first like a projection bug. It is not. The projection has nothing to
project.

**Decision.** B-067 is **not** reclassified as critical for CP-17, and step 5 is recorded as
complete for what CP-17 can actually prove.

The reclassification rule admits a backlog item to the critical path when evidence shows a
critical-path slice cannot complete without it. That rule is about *unblocking a slice's own
subject*. CP-17's subject is that each stage of the chain is real rather than assembled by a
fixture: a real Git commit, real validation and publication, a real install, a real runtime, real
drift and removal. It is an acceptance slice. Building promotion for collection candidates, a
registry representation for a collection version, the configured projection, and install planning
over members with ownership is a capability spanning four layers -- and CLAUDE.md's migration
discipline is explicit that discovered work does not expand the active slice, and that new
capability arrives as its own vertical slice rather than as a big-bang addition inside another.

Proving an acceptance claim about a capability that does not exist is not a thing a slice can be
blocked on; it is a step whose premise was wrong. The step was written expecting Collections to be
installable, and they never have been -- this is the same Collection capability D-131 already
sequenced B-038 behind, seen from the consumer end.

**What was done instead.** The gap is pinned by a test rather than left as prose.
`CollectionsAreNotReachableTest` asserts that the Marketplace offers no collections and that
installing one is refused by name and installs nothing. That is deliberately a test of a refusal
nobody wants: when the capability is built, it is what should turn red, and it should be replaced by
the install it stands in for rather than deleted to make room. B-067 carries the corrected scope --
four layers, not one -- and the empty `collection-not-found` remediation, which is worth fixing on
its own while the capability is absent.

**Consequence for the plan.** CP-17 step 5 reads "Collection and bulk install"; what it can deliver
is bulk install plus an evidenced refusal. Recorded here so the next agent does not re-derive the
same four-layer trace before reaching the same conclusion, and does not read the step's wording as
licence to build the Collection capability inside an acceptance slice.

Evidence/links: B-067; D-131; B-038; INV-186; INV-213;
`tests/git_backed_bulk_install_e2e_test.py::CollectionsAreNotReachableTest`;
`aart_cli/application/promotion.py`; `aart_cli/io/configured_selection.py`.

## D-152 — A declaration is not a dependency graph, so INV-071 is read off the source

Date: 2026-09-03 · Slice: CP-18 step 1 · Status: accepted

**Context.** INV-071 requires that development verification tooling stay outside the
production/runtime dependency graph. Two checks claimed to cover it. `dev_tools_test` reads
`[project] dependencies` out of `pyproject.toml` and asserts it is `[]`. `scripts/packaging_check.py`
builds the wheel and refuses any non-extra `Requires-Dist` in its metadata. Both are true, both are
worth keeping, and both are statements about what the project *declares*.

**The finding.** A runtime module can import a development tool without declaring anything. Put the
import inside a function body and it adds no `Requires-Dist`, changes no manifest, ships inside the
wheel, and breaks on the first call in an environment installed from that wheel. This was measured
rather than reasoned about: with `import hypothesis` inserted into a function body in
`aart_cli/application/installed_state.py`, `dev_tools_test` and `packaging_test` reported 36
passed and 1 skipped, and `packaging_check` reported `packaging check OK`.

**Decision.** INV-071 is evidenced against the import graph. `tests/runtime_purity_test.py` parses
every module under `aart_cli/` with `ast` and asserts that none of them imports a development
tool, the test suite, or the gate scripts.

Two choices carry the claim and should not be undone:

- **The forbidden set is derived, not hardcoded.** It is read out of Poetry's dev group at test time,
  so a tool added to the group tomorrow is covered without anyone remembering to extend a literal.
  `poetry-core` maps to its import name `poetry`; names normalise `-` to `_`.
- **`ast`, not import-time introspection.** Walking `sys.modules` after importing the package sees
  only what module-level imports pulled in. The function-body case is both the realistic shape of
  such a leak and the *only* shape that defeats both incumbent checks, so the one approach that
  cannot see it is the one approach that must not be used here.

Two of the file's four tests are guards on the test itself, because an absence assertion evaluated
over an empty tree passes for the wrong reason (D-149): the forbidden set must be non-empty, and the
package tree must yield more than a hundred sources. Without them a rename of `aart_cli/`
turns this file into four green tests that assert nothing.

**Consequence.** Neither existing check is replaced; a third has been added at the layer the
invariant is actually about. The general form is worth carrying into the rest of CP-18's
traceability audit: a row is not EVIDENCED because something adjacent is green, and a check that
reads a manifest has not checked the code.

Evidence/links: INV-071; D-149; D-091; `tests/runtime_purity_test.py`; `tests/dev_tools_test.py`;
`scripts/packaging_check.py`; `docs/refactor/slices/CP-18-migration-and-release-gate.md`.

## D-153 — The aggregate gate is proven by running it, and the emitted registry gets one too

Date: 2026-09-03 · Slice: CP-18 step 2 · Status: accepted

**Context.** INV-077 requires branch protection to depend on one stable aggregate gate name rather
than matrix- or environment-specific job names, and requires that aggregate to fail "when no valid
gate arm ran or when any selected arm failed". The audit of the CP-18 CI rows found two different
situations under that one invariant.

**This repository's own `pr-check` was right and untested.** `.github/workflows/pr-check.yml`
already carries the aggregate, correctly: one stable name, `if: always()`, an explicit failure when
both arms are `skipped`, and an allowlist rather than a check for `failure`. Nothing tested it.
`quality_gates_test` covers the matrix default and the delegation to the composite action; the
shell that decides the verdict — the one thing branch protection actually depends on — was covered
by nothing.

**Decision: run it.** The script takes its inputs from the environment and writes its verdict to an
exit code, so `tests/aggregate_gate_test.py` extracts it from the YAML and executes it under `bash`
with each combination of `needs.*.result`. This is INV-076 collecting on its own promise that such
logic stays "runnable/testable outside GitHub Actions when practical" — a workflow cannot be run
here, but this part of one can, and reading YAML for the substrings a correct script would contain
is a much weaker claim than watching it exit 1.

The verdicts asserted: the arm that ran succeeding is a pass in both directions; both arms skipped
fails, naming the variable that would cause it; `failure` and `cancelled` fail in either arm; and
both arms are named in the output whatever the verdict, which is INV-080's visible-evidence half.

**The emitted registry CI had no aggregate at all.** `aart-cli registry init` writes a workflow with
`registry-quality` and `registry-quality-private-image` — two container shapes of which exactly one
ever runs, each a matrix over `compatibility: [minimum, latest]`. So a registry owner protecting
`main` had no name that is the same in every configuration. Naming an arm this deployment skips is
worse than useless: GitHub counts a skipped required check as *satisfied*, so the rule would pass
precisely when nothing was proven. That is INV-077's failure mode in a shipped scaffold, and it was
a real defect rather than a bookkeeping gap.

`_aggregate()` now emits `registry-quality-gate` beside the two arms, with the same verdict logic,
no container and no Python — the job branch protection depends on must not be able to fail for a
reason unrelated to the gates. The registry README gained a "Protecting `main`" section naming it,
because a stable name nobody is told about protects nothing (INV-075); a drift test reads the name
out of the emitted YAML rather than repeating the literal, so the two cannot separate.

**Mutations.** Five, each red only on the test stating the claim it breaks: deleting the
both-skipped branch; widening the allowlist to admit `cancelled`; dropping `if: always()` from the
emitted gate; deleting the README section while leaving the workflow intact; and giving the emitted
gate a container.

**Consequence.** INV-077 moves to EVIDENCED for both the repository's CI and the CI it ships to
others. The general form is the one D-152 already named: a row is not EVIDENCED because something
adjacent is green, and this time the audit found not only an untested claim but an unimplemented one
behind it.

Evidence/links: INV-077; INV-075; INV-076; INV-080; D-152;
`tests/aggregate_gate_test.py`; `.github/workflows/pr-check.yml`;
`aart_cli/registry_commands/templates.py`;
`docs/ci/pr-check-and-release-split-v1.md`.

## D-154 — A path-referenced consumer is authority the import graph cannot see

Date: 2026-09-03 · Slice: CP-18 step 3 · Status: accepted

**Context.** B-070 asks whether four modules listed as reachability exceptions are legacy. Three of
them — `domain/ports.py`, `domain/collections.py`, `domain/outcomes.py` — looked equally dead:
`tests/legacy_authority_reachability_test.py` builds an import graph from the two runtime roots and
reported all three unreachable, and each duplicated a vocabulary the shipped code already had
elsewhere. `domain/outcomes.py` in particular defines a `TerminalStatus` enum whose live
counterpart is `reporting/model.py`'s `SessionOutcome`, which carries a `no-op` state the domain
enum never had. On that evidence all three were removed.

**What the removal ran into.** The unit gate went red in `tests/release_test.py`, ten tests deep
inside `shutil.copy2`, with a bare `FileNotFoundError`. `scripts/release.py:31` declares
`SCHEMA_INPUTS`, a hand-maintained tuple of *paths* that the release contract hashes, and
`aart_cli/domain/outcomes.py` is one of them — pinned by sha256 in fifteen issued
`docs/release/schema-freeze-v*.json` documents including the live v18. Nothing imports the module;
the release contract reads it by path.

**Decision.** `domain/outcomes.py` stays. `ports.py` and `collections.py`, named by no freeze and
no importer, are removed. Reachability from the runtime roots is evidence about *imports*, and an
import graph is silent about every consumer that addresses a file by its path — a schema freeze, a
packaging manifest, a data file loaded at runtime. Unreachability is therefore a reason to *ask*
whether a module is legacy, never on its own an answer.

**Consequence.** Retiring `domain/outcomes.py` is a release-contract change, not a cleanup: it
needs a new `RELEASE_CONTRACT_VERSION` with its own freeze, its own compatibility and checklist
documents, and it must leave v18's frozen evidence untouched, per the immutability rule at
`scripts/release.py:22`. Filed as B-071. Two claims now hold the gap that let this happen:
`TheDeclaredSchemaInputsExistTest` states in the unit gate that every declared input exists — so
the next such deletion names the release contract instead of surfacing an errno — and asserts the
issued freeze covers exactly the declared path list. It checks paths and deliberately not hashes;
hashes are release-time evidence that legitimately drifts mid-cycle (three inputs drift from v18 on
this branch right now), and `make release-check` is where that is answered.

**Also worth keeping.** The first draft of this decision put an explanatory docstring at the top of
`domain/outcomes.py`, where someone about to delete it would read it. That edit changed the file's
sha256 and so broke the very freeze it was describing. A file pinned by content cannot carry the
note explaining that it is pinned by content; the note lives here and in B-071.

## D-155 — `profiles/loader.py` is an unwired invariant, not legacy

Date: 2026-09-04 · Slice: CP-18 step 3 · Status: accepted

**Context.** `profiles/loader.py` was the fourth and last of B-070's unreachable modules. Every
surface signal said legacy: no runtime importer, only three test files reach it, the Product
Specification never says the words "profiles.json", and the only documents describing the overlay
are `docs/design/DESIGN.md` and `docs/plan/PLAN.md` — which CLAUDE.md classes as historical
evidence rather than authority. Its own docstring dates it to WP-8.

**INV-001 reverses that.** "Enterprise-specific artifact definitions, policy values, profiles,
internal endpoints, credential references, and trust decisions live outside the public tool", and
the private-repository layout the specification draws holds a `profiles/` directory of per-tool
profile files. A profile that lives outside the public tool needs some mechanism to get in.
`profiles/loader.py` is the only such mechanism in the tree; `profiles/builtin.py` is the opposite,
a fixed set compiled into the public tool.

**Decision.** Keep it. The absence of the literal string "profiles.json" from the specification is
not evidence the capability is unwanted — the specification describes *what must be possible*, and
this module is the only implementation of one of those things.

**What is actually wrong is worth more than the deletion would have been.** Nothing calls it.
`consumer/runtime.py:947` passes `builtin()` straight into the `ConsumerContext`, so a project's
`.agent-artifacts/profiles.json` is parsed by three test files and ignored by the product. The
public tool currently admits no externally-defined profile at all, which is INV-001 unsatisfied,
not merely untested. Filed as B-072, and the INV-001 traceability row must carry it into CP-18
step 4 rather than being marked covered by the existence of `profiles/loader.py`.

**Consequence, and the general rule this makes explicit.** Three of B-070's four modules were
decided by the same question asked four times — *what shipped thing answers the question this
module claims authority over?* For `ports` and `collections` the answer was "thirty other Protocol
classes" and "nothing, it has no caller". For `outcomes` it was `reporting/model.py`, and the
module still stays for a reason outside the import graph entirely (D-154). For `profiles.loader`
the answer is *nothing does*, and a module that is the sole answer to a question the specification
requires an answer to is never legacy — however few things import it. An unreachable module is
either replaced, unadopted, or unwired, and only the middle case is safe to delete.

## D-156 — Docs reconcile against the parser, not against a reviewer's memory

Date: 2026-09-04 · Slice: CP-18 step 4 · Status: accepted

**Context.** "Reconcile docs with the Product Specification" invites a reading pass, and a reading
pass finds what the reader happens to notice. The three CP-18 steps before it were decided by
mechanical comparison against a shipped artefact — the import graph, the emitted YAML, the release
contract's declared inputs — and the same method applies to prose: a document that names a command
is making a checkable claim about the parser.

**Decision.** Read the command surface off `cli.build_parser()` and compare in both directions,
because the two failures are different failures. A command the README invents wastes a reader's time
at the shell; a command the README omits is capability nobody can find. The second is the one a
reading pass never finds, because nothing on the page is wrong.

It found `aart-cli doctor` — the whole of CP-16, three verified steps, an entire top-level command —
documented nowhere in the README. Both directions are now held in
`tests/adoption_first_contact_test.py`, and the same comparison is applied to the *product's own*
strings: a diagnostic's remediation is documentation read at the worst possible moment, and it
drifts the way a page does with no reader to notice. Every command AART names in its own user-facing
strings does exist; that is now a claim rather than a coincidence.

**The first draft of the test was right for the wrong reason** and said so out loud: requiring a
backticked `` `aart <name> `` spelling made it report five commands the README documents perfectly
well inside fenced shell blocks. A test that reports true findings among false ones teaches the next
reader to skim it.

**What the sweep found beyond the README.** Two unlinked tutorials still used the flat 0.1 verbs
(`aart status`, `aart check`, `aart update`, `aart uninstall`) and pinned a wheel version in a
literal; `docs/installation/canonical-setup-v1.md` claimed "legacy `aart setup` remains available
during the staged 0.1.x migration", which `docs/release/compatibility-v8.md` had already recorded as
replaced. The largest was `docs/state/installation-state-v2.md`, which opens "This document records
the **implemented** STATE01/MIG01 boundary" and then describes a `prepare`/`apply`/`rollback`
migration service, a `LegacyMigrationCandidate`, an `aart migrate state` command surface and two
`state-migration-*` diagnostics — none of which exist. What ships is the opposite: the retired
envelope is detected and *refused* with `install-state-legacy`, whose remediation says the state is
"not converted at runtime". Its schema, path and transaction sections are still accurate, so the
document is bannered rather than deleted.

**Three root files were the sharpest case, because they are what a newcomer opens first.**
`PLAN.md`, `PROGRESS.md` and `TODO.md` are the completed `M1F1/agent-artifacts` 1.0 program, cited 75
times between them, and `TODO.md` opened by stating that its GitHub issues "remain the source of
truth for discussion and status" — pointing at a repository the execution contract names as legacy.
CLAUDE.md classifies them correctly, which does nothing for a reader who never opened CLAUDE.md, so
the documents now say it themselves and a test holds both halves.

**Consequence.** Where a doc and the code disagree, the check belongs in the gate, not in a review
comment. Where a document is a design record rather than shipped behaviour, it says so in its own
first paragraph, since the alternative is that its accuracy depends on the reader already knowing.

**What this method cannot do.** It compares names. A page whose every command exists can still
describe behaviour those commands do not have, and no parser comparison will say so. That is step
5's subject, and the remaining PARTIAL rows are where it gets answered.

## D-157 — An architectural boundary is a reachability claim, not a behavioural one

CP-18 step 5 audited INV-062/064 (the TUI is a projection and does not implement infrastructure) and
INV-149/152/158 (presentation detail does not select a planner, a policy path or an effect). Both
already had behavioural evidence and both were unheld.

The screen tests asserted what a given frame contains. A screen that grew a `subprocess.run` would
still render correctly and every frame assertion would still pass. The presentation tests asserted
that switching Fast to Verbose changes neither the selection, the review digest nor the machine
payload — over generated plans, which is strong — but a policy path that *read* the preference and
branched on it would satisfy every one of them for as long as the two branches happened to agree.

**Decision.** Where an invariant says a layer must not *be* something, or must not *know* something,
state it over the layer as reachability and let the behavioural tests keep doing their own job:

- `tui_boundary_test.py`: no screen module imports infrastructure, reaches `aart_cli.io`
  outside the one declared seam, imports dynamically, or branches on the host platform; and the
  whole layer imports with `curses` absent.
- `presentation_is_not_semantics_test.py`: no module under `domain/`, `security/`,
  `configuration/`, `installation/` or `application/` may name a presentation profile at all, the
  one exception being the module that declares the type.

Both are stated over a directory rather than a list of module names, because a list is a second
place to forget and goes stale in the same direction as the code it guards. Both carry a positive
probe — the detector must find the thing where it legitimately appears — so an absence assertion
cannot pass by matching nothing (D-149).

**The corollary that cost the most to learn.** INV-066 forbids a screen deciding anything from the
platform. The first draft searched the source text for `sys.platform`, and a screen carrying
`__import__("sys").platform` survived it, while `view.platform` — the platform arriving as data from
the core, which is exactly what the invariant wants — had to keep passing. Text search finds a word;
the invariant is about a dependency. The check is now read off the syntax: an attribute access on
`os`, `sys` or `platform`, or on a dynamic import, with dynamic imports separately forbidden so the
static sweep can be complete.

## D-158 — Coverage is not the reason a claim is held, and the two gaps this step found prove it

Both of the sharpest findings in step 5 were in code that every suite executed on every run.

`render_ready(view, VERBOSE)` returns `_verbose_plan(view)` — the same function the non-interactive
review uses — so `aart install` printing a plan and the shell drawing screen 09 produce the same
bytes. That *is* INV-061, "one core, multiple skins", in one line of code. Both paths were exercised
constantly by different tests; nothing compared them, so screen 09 could have drifted from the
reviewed plan and the drift would have shown up as two green suites.

`configured_offers.py` declines a referenced approved version by name, and
`configured_installation.py` refuses to materialise one. Both lines ran in the composition E2E.
Neither refusal was asserted, so the seam that keeps content the registry holds no verified bytes for
out of the Marketplace could have been deleted in silence (INV-025).

**Decision.** When auditing an invariant, look for the assertion, never for the execution. The
question is not "does anything run this?" but "what would notice if this stopped being true?" A line
that ran is not a line whose behaviour anything asserts, and the second question is the only one the
traceability matrix is allowed to answer with EVIDENCED.

## D-159 — A superseded state is better made unconstructible than merely detected

INV-239 requires that an unchanged rejected candidate stays rejected while a material source change
reopens review. The mechanism is that `candidate_id_for` derives the id from the artifact's input
digest, so identical source produces the identical id and `reconcile_source_scan` reuses the prior
record whole.

Two mutations were run against the new test. Skipping the reuse branch turns it red, as intended.
The second — re-deriving the rejected candidate as `CHANGED`, which is the defect an operator would
actually experience as "rescanning gets you a second opinion" — cannot be constructed at all: the
`Candidate` invariant refuses it, because only a rejected candidate may carry a rejection reason.

**Consequence.** Where a lifecycle state carries evidence that only that state may hold, the type
refuses the laundering rather than a test noticing it afterwards. Prefer that shape when adding
lifecycle states: give the state a field only it can carry, and the illegal transition stops being
a bug to catch.

## D-160 — The version is not a value to reconcile; it is a value to have once

INV-085 forbids "multiple independently maintained version values plus tests whose only purpose is
synchronizing them". The obvious reading is that the tests are the problem, and the obvious fix is
to let the release engine write all three values through `extra-files` — one engine, three files,
no human keeping them in step. That reading is wrong. Three generated values still need a test to
notice when the generation misses one, and that test has the same only-purpose the invariant names.

**Decision.** There is one literal: `aart_cli/__init__.py`. `pyproject.toml` and `README.md`
are rewritten by the engine on annotated lines, and `runtime_contract.EXECUTABLE_VERSION` *parses*
`__version__` rather than declaring its own. `scripts/version.py`, its `_MIRRORS` table and the
`validate` gate's `version.py check` are deleted.

**What replaced the synchronization test is a different claim.** Not "the copies agree" but "no
file quotes this release that the release engine does not write" — a scan of `pyproject.toml`,
`aart_cli/` and `scripts/` for a version declaration whose value is the released version,
checked against the `extra-files` list. It fails on a *new* copy appearing, which is the thing that
actually goes wrong; the old test could only fail after someone had already forgotten to edit one.

## D-161 — An issued freeze's release version is the freeze's data, not a mirror of a version

D-154 established that an issued schema freeze is immutable. It records `release_version`, and
`schema_freeze_bytes` used to regenerate that field from `scripts/release.py:EXPECTED_VERSION` —
which meant the pin had to exist for the freeze to be checkable at all, and a version bump made the
freeze stale for a reason that had nothing to do with schemas.

**Decision.** `schema_freeze_bytes` reads `release_version` back out of the freeze it is being
compared against. `release.py freeze --write` takes `--release-version` only when issuing a freeze
that does not yet exist, and refuses rather than inventing one. `schema-freeze-stale` therefore
means exactly one thing again: a normative schema moved.

## D-162 — A release run's subject is the artifact, and the tag is what it is checked against

The tag pipeline used to prove that a version pinned in a script matched a version written into
three source files matched the tag somebody pushed. Every one of those is a property of the source
tree, and the pull request that put the tree on `main` had already proven the tree.

**Decision.** `scripts/release_artifact.py` checks the wheel: its filename, its metadata name and
version, its `Requires-Dist` lines, and — through a real install into a throwaway environment —
what `aart-cli --version` says. The metadata and the program are asked separately on purpose: they come
from different places, so a build that packaged the wrong tree agrees with itself everywhere except
there.

## D-163 — The engine's event silence is a design constraint, and the answer outlived the button

GitHub raises no workflow event for anything done with the repository `GITHUB_TOKEN`. The retired
release button hit this and answered it by *calling* the release action rather than waiting for an
event. Release Please creates its tag and release with the same token and is silent in the same way.

**Decision.** `release.yml` is `workflow_call`-able, and `release-please.yml` calls it when the
release-please step reports `release_created`. The event triggers stay for a tag a person pushes.
The alternative — a personal access token so the events fire — buys the same behaviour for the cost
of a secret every fork has to provision.

## D-164 — The title gate reads its accepted types from the release configuration

`scripts/conventional_title.py` could have carried its own list of Conventional Commit types. Then
the interesting failure would not be "a title nobody can classify" but "the gate and the engine
disagree about what `security:` means", which is a bug with no symptom until a release comes out
wrong.

**Decision.** The accepted types are read out of `release-please-config.json`'s
`changelog-sections`. One file says which types exist and what each is called; the gate is a reader
of that policy rather than a second copy of it. A test asserts the two sets are equal, which is
cheap precisely because it can only fail if someone reintroduces the second list.

## D-165 — Mutation testing gets an explicit workflow and deliberately no schedule

INV-103 asks that expensive verification not lengthen mandatory pull-request feedback. The ten
gates, including the property suites and the whole end-to-end lifecycle, run in about four minutes
and fit that budget, so they stay on the pull request. Mutation does not fit it: mutating this
repository whole is days of compute (D-134).

**Decision.** `.github/workflows/deep-quality.yml` runs `scripts/mutants.py` on
`workflow_dispatch`, over a module the dispatcher names. There is no schedule. A weekly run would
have to pick a module, the pick would be arbitrary, and an arbitrary survivor count produced every
Monday is a number nobody reads. Mutation answers a question about a specific module's tests, and
it is worth running when somebody has that question.

## D-166 — Mutation scope owns its source roots, and unattended tooling must be locked

Date: 2026-09-04 · Slice: CP-18 steps 5–6 · Status: accepted

The first scoped run against `scripts/release_artifact.py` did not mutate that module. The runner
still wrote `source_paths = aart_cli`, so mutmut copied the runtime package, generated zero
useful mutants for the requested script and then failed collection because the script was absent.
`ONLY` looked authoritative while a second hard-coded scope silently overruled it.

**Decision.** `scripts/mutants.py` derives the top-level source roots from every repository-relative
path in `ONLY`; multiple requested trees become multiple `source_paths`, and absolute or parent-
traversing paths are refused. Script tests import `scripts.*` by its real package name so the module
identity is the same in the repository and mutmut's copied tree. The focused release-artifact run
then generated 373 mutants rather than zero.

The same increment changed B-068's classification. Mutation remains advisory and manually scoped,
but `.github/workflows/deep-quality.yml` now promises to run it unattended. A dev dependency absent
from `poetry.lock` would therefore make the published workflow fail before it could answer its own
question, which is critical to CP-18's closing gate rather than a local-tooling nicety.

**Consequence.** The lock is regenerated and carries mutmut 3.7 plus Textual. The dependency has a
dev-only `python >=3.10,<4.0` marker: Textual's supported range must not make Poetry reject AART's
deliberately open-ended runtime range, and no mutation dependency enters the runtime graph.

## D-167 — Release verification includes the clean public matrix, not only the maintainer host

Date: 2026-09-04 · Slice: CP-18 step 6 · Status: accepted

The first pull-request run after CP-18 closed failed on Linux/Python 3.10, 3.11 and 3.14 even though
all local gates were green. The failures were independent: `scripts/dev_tools.py` installed the
backend but not the Poetry executable the wheel gate invokes; Python 3.10 lacked stdlib `tomllib`
and rejected RFC 3339's `Z` suffix; scripted Keychain tests still asked the real host whether macOS
Keychain existed; configured setup supplied a Darwin request to the Linux runtime; and isolated
Marketplace request-mapping tests accidentally consulted the maintainer's real configured source.

**Decision.** A release gate is verified only after its supported public OS/interpreter matrix has
run in clean environments. Poetry itself is a locked dev dependency, with dev-only `tomli` making
the build script support Python 3.10. Timestamp parsing normalizes only a terminal `Z` to `+00:00`.
`MacOsKeychainProvider` retains the real platform and executable check as its default but accepts an
injected host-availability probe for scripted adapter tests. Fixtures must inject their intended
runtime/configuration rather than inherit the machine running them.

**Evidence.** Before the implementation, the new tool-presence test failed and the Keychain probe
test could not construct the adapter. Afterward the focused 88-test set and a real wheel build pass
in clean Linux containers on Python 3.10, 3.11 and 3.14; the complete nine-gate quality runner also
passes all three arms over 3,322 tests. No runtime dependency, Keychain availability verdict, or
quality threshold changed.

## D-168 — Global navigation is permanent chrome; contextual keys remain in help

Date: 2026-09-04 · Increment: B-077 manual acceptance · Status: accepted

The canonical shell carried a complete `_HELP_LINES` table behind `?`, but drew no indication that
help existed. This made the key reference circular: a first-time user had to know the undocumented
help key in order to discover the keys. Product Specification 161.1 names the global interaction
vocabulary and INV-187 protects its navigation semantics; discoverability cannot depend on prior
knowledge of that vocabulary.

**Decision.** Every frame ends with one concise footer naming arrows, Enter, Space, Esc, `?` and
`q`. Space belongs there because it is the shared selection/toggle control across lists, settings
and forms. Contextual operations such as install, sync, repair and search stay in the expanded `?`
help instead of making the permanent line change unpredictably between screens. The curses adapter
pins the frame's final line below the body, reserving it before clipping long content. The text
adapter renders the same frame and may additionally explain how a line-oriented terminal spells
arrow and escape keys.

**Evidence.** The first-frame test failed with the dashboard's `none yet` line in the footer
position; the terminal-placement test failed with a clipped body row there. Both were observed red
before implementation. The focused consumer shell, canonical entry, text-terminal and layout suites
pass 67 tests without changing key interpretation or application state.
All nine quality gates then pass over 3,324 tests at 85.35% branch coverage, followed by the
separate 343-test integration run.

## D-169 — Esc latency is terminal protocol configuration, not application work

Date: 2026-09-04 · Increment: B-078 manual acceptance · Status: accepted

The reducer turns `escape` into Back immediately, but curses cannot emit that name until it decides
whether the byte begins a longer terminal key sequence. Inheriting ncurses' long default made every
Back look like an expensive machine reload even though the application had not received the event.

**Decision.** Configure the curses escape-prefix delay once, at its entry boundary, to 50 ms before
starting the shared shell. `key_event` remains the only interpreter and text fallback is unchanged.
The value is short enough for an immediate local Back while leaving a small window for a terminal's
multi-byte arrow/function-key sequence.

**Evidence.** The focused entry test patched the real curses setting and was red because it was
never called; it now requires a value no greater than 100 ms. The five related suites pass 53 tests.

## D-170 — First-run guidance names only a setup route that actually exists

Date: 2026-09-04 · Increment: B-079/B-080 manual acceptance · Status: accepted

Dashboard destinations used Product Specification vocabulary without explaining it, and a machine
with no sources displayed only zero counts. Automatically navigating to empty Registries would not
solve that: accepted screen 21 supports visibility and synchronization, while the canonical TUI has
no URL-entry surface (B-075). Advertising an Add button would promise an action the product cannot
perform there.

**Decision.** The Dashboard projects one short static purpose statement for the row under its
cursor. When both the configured-source projection and registry count are empty, its normal metrics
are replaced by a compact first-run panel explaining AART. Manual acceptance subsequently moved
that panel above navigation and made the missing-source action a `SETUP REQUIRED` callout pointing
to Registries → Add Registry (D-171). Empty Registries repeats that same honest route. These are
presentation choices over the
already-composed screen snapshot; drawing reads no configuration and derives no policy or health.

**Evidence.** Three headless shell tests were red against the previously unexplained/blank surfaces:
the description changes when the cursor moves, the first frame explains AART and the missing source,
and Registries names the real command. The five related suites pass 53 tests.

## D-171 — Registry onboarding reuses source-add authority; local paths remain Sources

Date: 2026-09-04 · Increment: B-082 manual acceptance · Status: accepted

Product Specification 161.7 presents connected and not-connected registries as the consumer's
Marketplace availability surface. Sending a first-time user from that screen to a multi-flag CLI
command made the persistent application incomplete. At the same time, 164.2 is explicit that a
Source is an authoring/discovery location rather than an approved registry, and the configuration
schema intentionally refuses local paths for `registry-git`.

**Decision.** Screen 21 owns Add Registry for approved remote Git registries. Its pure reducer holds
only alias, credential-free URL, branch/tag and default choice, then binds those exact values to a
review digest. Confirmation crosses one injected action boundary. Both CLI and TUI call
`commands.source.add_configured_source`, which retains source-schema validation, policy planning,
fresh immutable snapshot validation, stale-review detection and the checked configuration write.
The TUI re-reads effective configuration, Marketplace offers and Maintainer projections after the
write; draw functions still perform no IO. `source-local` and `source-git` remain Maintainer
authoring choices and neither security boundary is widened.

**Evidence.** `consumer_registry_addition_test` was first red because no form type or route existed.
It now holds navigation, exact command values, whole-line text fallback, the shared transaction
call, refresh after confirmation and refusal of a local path before any connector runs. The CLI's
source-add suite remains green after extracting its typed surface-independent result.

## D-172 — Whole-product manual acceptance has one procedure and one finding queue

Date: 2026-09-08 · Increment: post-refactor manual acceptance · Status: accepted

The automated acceptance suites prove individual public flows, but an operator now needs to
exercise one continuous chain across real Git repositories: authoring, source synchronization,
promotion, reviewed Git publication, consumer installation, update, drift, repair and removal.
Keeping that procedure in chat would make it neither repeatable nor available to the next agent.
The root `TODO.md` already exists, but its body is a historical tracker for the old
`M1F1/agent-artifacts` program and cannot become product authority for this repository.

**Decision.** `docs/testing/END_TO_END_ACCEPTANCE.md` is the repeatable operator procedure for the
whole-product pass. It isolates maintainer and consumer state, names checkpoints for each stage and
keeps publication behind Git review and merge. The first section of root `TODO.md` is the single
current queue for findings from that procedure. Historical content remains below it unchanged as
evidence. Neither document supersedes the Product Specification or the critical-path tracker in
`docs/refactor/NEXT.md`.

**Evidence.** The documentation check accepts both documents and every finding already raised in
the first manual pass is represented once as QA-001 through QA-008, awaiting operator retest.

## D-173 — TUI-first acceptance names its CLI fallbacks instead of hiding missing screens

Date: 2026-09-08 · Increment: post-refactor manual acceptance · Status: accepted

The operator wants the real external-Git acceptance chain to exercise the TUI, with author
manifests written as `aart.yaml`. Surveying the key and action graph found two preconditions the TUI
cannot currently produce: adding an authoring Source, and refreshing a consumer Registry after a
new publication. Substituting an unmentioned CLI call would let the later screen appear while
falsely claiming the interactive chain was complete.

**Decision.** The machine-specific local walkthrough uses TUI for every implemented product action
and YAML for both manifests. Each unavailable action is a separately named, minimal CLI bootstrap,
marked at the exact point it occurs and tracked as B-083/QA-009 or B-084/QA-010. Add Registry is not
widened to authoring Sources: registry trust and Source discovery remain different concepts.

**Evidence.** `key_event` routes `a` only from Registries, while `SOURCE_SYNC` is reachable only from
Maintainer Sources and Source Details. No consumer Registry screen produces a sync command. The
local walkthrough is excluded through `.git/info/exclude`; durable findings remain in repository
documentation.

## D-174 — A named harness is not supported until its native contract is measured end to end

Date: 2026-09-08 · Increment: post-refactor OpenCode acceptance · Status: accepted

The old built-in profile names plausible OpenCode paths, while the canonical target tables omit
OpenCode entirely. Treating the old record as ready to copy would appear to close the gap, but the
current OpenCode MCP schema already proves it is not a faithful adapter: local servers require a
typed object and command array that the generic canonical registration cannot express. The TUI
also derives its fixed target set from the MCP table and offers no harness selector.

**Decision.** OpenCode remains an honest, named refusal until a dedicated vertical slice measures
its current Skill, rule/memory, MCP and plugin contracts against a real installed OpenCode. That
slice must introduce the native registration shape and TUI harness selection together; dormant
profile data is evidence for reconnaissance only. The manual acceptance guide declares OpenCode in
both YAML manifests, proves the present refusal writes nothing and continues Claude/Tabnine testing
without calling it OpenCode coverage.

**Evidence.** On the acceptance Mac, OpenCode 1.18.29 reports its real config/data paths. Direct
lookups for project/user MCP, Skill, guideline, memory and hook targets all raise the corresponding
`no measured ... target` refusal. Official OpenCode source documentation confirms the Skill and
AGENTS.md locations and the native `mcp` object shape. B-085/QA-011 carry the implementation gap.

## D-175 — Codex support is a native harness slice, not a Claude alias

Date: 2026-09-08 · Increment: post-refactor Codex acceptance · Status: accepted

Codex appears in authoring and test data as a compatibility label, but no canonical target table or
built-in profile gives that label installation meaning. Reusing Claude paths would make an install
look successful while writing Skills, instructions or MCP configuration to contracts Codex does not
own.

**Decision.** Codex is tracked separately from OpenCode as B-086/QA-012. Its implementation must be
measured against the installed Codex CLI and use Codex-native `.agents/skills`, layered `AGENTS.md`
and `mcp_servers` TOML contracts. Common effect machinery may be reused, but neither another
harness's paths nor a generic registration shape is accepted as evidence. TUI harness selection,
reconciliation, uninstall and a real Codex invocation belong to the same vertical slice.

**Evidence.** The acceptance Mac runs Codex CLI 0.152.0. `codex` is absent from all four canonical
target tables and from `profiles/builtin.py`, while the TUI derives its two choices from the MCP
table. Official Codex documentation independently names the Skill, instruction and MCP contracts
the slice must measure.

## D-176 — Authoring-Source admission is manifest discovery, not native-package validation

Date: 2026-09-08 · Increment: post-refactor manual acceptance, B-094/QA-020 · Status: accepted

`source add --kind source-git` validated every acquired tree through `load_native_source`, which
is the loader for a *consumer* native package tree: a root `aart-source.json`, then
`<root>/<kind>/<name>/artifact.json` and `payload/`. A real authoring repository declares none of
that. It declares an `aart.yaml` beside the files that manifest names, which is exactly what
Product Specification 72.1 says an author opts in with. The public entrance therefore refused the
accepted Source → Candidate → Promotion flow before manifest discovery could run at all, and
adding `aart-source.json` to the author's repository only moved the refusal to the package loader.

**Decision.** Authoring Sources (`source-git`, `source-local`) are admitted by
`validate_authoring_source_candidate`, which reads the tree as whichever of the two formats it
declares itself to be. A tree carrying a root `aart-source.json` is still judged by
`load_native_source`, unchanged — claiming the marker is not a way to skip its loader. Any other
tree is admitted when `discover_author_manifests` finds at least one explicit `aart.yaml` or
`aart.json`, and refused with a remediation naming both formats when it finds none.

Admission is deliberately discovery, not compilation. Specification 164.2 shows an admitted Source
whose list entry reads `3 manifests · 1 invalid`, so an invalid manifest is a Candidate state that
Source Sync reports, not a subscription this refuses (INV-199). Requiring every manifest to compile
would move a Candidate verdict into the subscription gate.

No safety boundary moved. Symlinks and special entries cannot reach validation at all:
`source_snapshot_digest` refuses them and `SourceCandidate` will not construct without that digest.
Transport, size limits and revision pinning stay the acquisition adapter's, already applied before
this runs; the E2E fails itself if the production path ever asks for weakened transport. Discovery
still refuses a manifest that is not a regular file and a boundary declaring both spellings at once.

**Identity.** An authoring repository declares no identity of its own, so its `declared_source_id`
is its configured alias. Nothing in such a repository has the job of saying "this Source is X", and
deriving one from the URL or the content would make an ordinary upstream commit look like the
Source becoming a different Source. The alias is already the identity the Candidate model uses:
`compile_author_source` stamps candidates with `source_alias` and the Maintainer screens key their
history by it. Naming the same thing here keeps identity single-valued and leaves the
identity-transition check inert for a Source that has no declared identity to move.

**Marketplace.** An authoring Source now projects an *empty* contribution to the consumer
Marketplace rather than refusing. The consumer projection loop returns on the first `Err`, so the
old refusal meant one subscribed author repository emptied the whole Marketplace of the consumer
who subscribed to it. A Candidate is not approved content (INV-199); it contributes nothing, and
"nothing" has to mean an empty projection. A tree that claims `aart-source.json` and is broken
still fails closed, and `consumer_runtime_test` holds both halves side by side.

**Evidence.** `tests/authoring_source_admission_e2e_test.py` drives a real temporary Git repository
whose only declaration is `skills/verification-before-completion/aart.yaml` through the real public
command, then through the same configured composition the Maintainer Source Sync screens call:
add → sync → one Candidate → durable history → a later upstream commit reported as movement →
selected promotion written into the local approved registry. `tests/source_validation_test.py`
states the admission rule as a Hypothesis property over generated trees. Five targeted mutations
(admit-anything, marker-inverted, projection-always-empty, identity-constant,
discovery-ignores-yaml) were each killed by the test that names the claim.

## D-177 — Add Source is its own Maintainer form, not a widening of Add Registry

QA-009/B-083. Maintainer → Sources could synchronize and inspect a configured authoring Source but
could not create one, so the TUI could not build the precondition its own Candidate and Promotion
screens consume. The obvious economy — teach screen 21a's Add Registry form to also accept
`source-git` — is refused. A Source is an authoring/discovery location and a Registry is approved
canonical content (Specification 164.2, INV-199); one form producing either would put the two on the
same trust footing at the exact place the operator chooses between them.

Add Source is therefore a separate pair of Maintainer screens, `31a-add-source` and
`31b-review-source`, numbered the way screen 21's own addition pair is, reached with `a` from
screen 31 and unreachable from consumer Registries. They carry a separate `SourceDraft`
(alias/kind/location/ref), a separate `ConsumerActionKind.SOURCE_ADD`, and a separate
`SourceConnectionPort`. Space cycles the kind between exactly the two members of
`AUTHORING_SOURCE_KINDS`; `_prepare_source_addition` refuses any other kind by name, so a
`registry-git` value reaching this action is a refusal rather than a second way to add a Registry.
`ref` is passed only for `source-git` and rendered `not applicable` for `source-local`.

Execution goes through `add_configured_source`, the same transaction the CLI's `source add` uses.
Nothing about connection, transport or validation is re-implemented for the TUI: the form's only
job is to build the request and show the exact review before the operator confirms it, which is
what keeps the widened admission of D-176 single-authority.

**Evidence.** `tests/maintainer_source_addition_test.py` holds the interaction (Space cycles only
the two kinds, Enter reviews before running, a refusal does not run) and the composition (the real
`tui.py` closure reaches `add_configured_source` with the form's own alias, kind, location and ref,
and never sets `source_make_default`). The composition test runs both kinds, because with only
`source-git` a hardcoded `source_kind` constant is invisible — that survivor is what the fifth
targeted mutation found. Five targeted mutations (a-key-ignored, registry-git-allowed,
default-registry-set, kind-hardcoded, space-does-not-cycle) are each killed by the test that names
the claim.

## D-178 — A first run is a machine with nothing, and reporting is resolved when an install completes

Two regressions the uncommitted manual-acceptance work had left in the tree, found by running the
suites the changed modules belong to rather than only the suites the new slices added.

**First-run guidance.** B-080 gated the welcome panel on `not screens.registries and
registry_count == 0`, and the panel *replaces* the Dashboard body rather than joining it. A machine
with no configured source but an installed artifact — a direct install, or a source since removed —
therefore lost its own counts to a welcome message. Getting this condition wrong does not merely add
a panel; it takes away the one thing the Dashboard exists to state. The condition now also requires
`installed_count == 0`, and `consumer_shell_test` holds the negative case beside the positive one.

**Deferred reporting.** The registry-connection work moved `load_local_reporting_service` out of
`_canonical_consumer_actions`' body and into `completion_factory`, so that an install authorized by
a registry connected mid-session is reported under the configuration that authorized it rather than
the snapshot taken before onboarding. That is the correct production behaviour and it is kept. What
it broke was a test seam: `configured_setup_report_test` substituted the loader only around
composition, so after the move the shell ran against the real service and previewed nothing. The
substitution now spans the run. No assertion changed, and mutating the resolved service back to
`None` still turns that test red.

## D-179 — Refreshing a connected Registry is its own action, and it is not an artifact update

`QA-010`/`B-084`. Screen 21 projected `("details", "sync")` for every connected registry row and
routed neither: `s` was interpreted only on the Maintainer authoring-Source screens, so the one
CLI fallback (`aart-cli source sync`) was the only way to receive a newly published registry commit.

**A separate action, for the same reason D-177 kept Add Source and Add Registry apart.** Screen 21
now has `ConsumerScreen.REGISTRY_SYNC = "21c-sync-registry"` and
`ConsumerActionKind.REGISTRY_SYNC`, distinct from the Maintainer `SOURCE_SYNC`. INV-199 is what
makes them distinct rather than one parameterised action, and the boundary is testable rather than
asserted: `_prepare_registry_refresh` declines an alias that is not a connected row *and* declines
a row whose `is_registry` is false, so an authoring Source reaching screen 21's action is a
refusal.

**The review says what sync is not.** PS §161.7 is explicit that registry sync is not artifact
update — a sync may discover `github-mcp 1.6` while an installed `1.5` stays exactly as it is — so
screen 21c states that in the review the operator confirms, along with which ref will be fetched
and that a failed fetch keeps the snapshot already held. Naming the ref required threading
`ConfiguredSource.ref` through `MarketplaceSourceView` and `RegistryView`: `RegistryView.revision`
is the resolved commit, which answers a different question than "what will be fetched".

**One transaction.** `sync_configured_sources` in `commands/source.py` is now the single
transaction behind both `aart-cli source sync` and screen 21c, so the TUI re-implements no part of
fetch, verification or last-known-good retention. On `Err` the action reports the failure and
leaves the context untouched, which is the last-known-good boundary held at the port rather than
restated in the renderer.

**Evidence.** `tests/consumer_registry_refresh_test.py` holds the interaction, the review text, the
composition against the real `tui.py` closure and the navigation. Targeted mutations that had
survived — no test held the authoring-Source refusal, and the alias was free to be a constant — are
killed by the refusal test and the two-alias composition loop.

## D-180 — Usage-reporting scaffolding is generated only when a destination is named

`QA-013`/`B-087`. `registry init` always wrote `.github/ISSUE_TEMPLATE/usage-report.yml` and
`.github/workflows/aart-usage-dashboard.yml`, and the generated README described a reporting
workflow that the registry had not opted into. The files said they were inert, which is worse than
absent: a maintainer reading a fresh registry cannot tell a deliberate feature from a default.

`REPORTING_TEMPLATES` is now conditional on `options.usage_reporting_repository is not None`, and
`render_registry_readme` takes `usage_reporting` so the README describes the registry that was
actually created. Naming a destination is the opt-in; there is no separate flag to keep in sync
with it.

`test_init_never_overwrites_an_existing_reporting_template` still holds — it opts in, because
without an opt-in there is nothing to overwrite — and is joined by
`test_a_declined_init_leaves_an_unrelated_issue_form_alone`, so the no-clobber claim is held on
both sides of the choice rather than weakened to fit it.

## D-181 — An empty registry's audit reports what does not apply, and init stops warning about what it no longer writes

`QA-015`/`B-089`. `aart-cli registry audit` on a freshly initialized registry passed and then printed
two warnings: that provenance coverage was partial, and that no per-object installation-risk
evidence had been supplied. Both are true of a registry with nothing in it, and neither is a defect
of one — the first thing an operator sees after creating a registry should not read as two problems
they cannot fix.

`REGISTRY_AUDIT_NOTE` already existed for exactly this distinction: a report of what the audit did
rather than what it found, carrying no remediation because there is nothing to remedy. It is what
`_upstream_check_note` already used to say there were no vendored artifacts to check. Both findings
now use it when the registry holds neither an external reference nor an owned package, and stay
warnings the moment either exists — with one package present there really is an object whose risk
nobody assessed.

Deciding this required knowing whether the registry owns any packages before the first finding is
emitted, so the artifact-root scan moved above it into one `owned` tuple that the per-package loop
then consumes. That made the root filter load-bearing for the empty/occupied distinction, and
`test_a_manifest_outside_the_declared_roots_is_not_a_package_of_this_registry` holds it: a valid
`artifact.json` outside the roots `aart-source.json` declares belongs to something else and must not
make an empty registry look occupied. The neighbouring symlink test records the stronger boundary it
sits behind — a workspace containing any symlink is refused whole, before any per-file check runs.

`registry init` also stopped warning that the usage-reporting templates were inert. After D-180 it
does not write them unless a destination is named, so the warning described files that no longer
exist; warning that an unchosen optional feature was not chosen is the same non-finding this entry
removes from the audit, and the init review is read in the TUI, where a flag name is not an action.
`docs/reporting/usage-reporting-v1.md` and `LA-R-01` are corrected to the behaviour.

**Evidence.** `tests/registry_empty_audit_test.py` (7 tests) and the amended
`tests/curation_runtime_test.py`. Six targeted mutations — ignoring `owned`, never reporting
not-applicable, keeping either finding a warning, dropping the root filter, and giving `_note` a
warning severity — are each killed. Verified through the public CLI: `registry init` writes six
paths and no reporting templates, and `registry audit` prints `passed` with two `info` lines.

## D-182 — A confirmed Maintainer action states its result once

`QA-014`/`B-088`. A confirmed `registry init` printed about twenty lines, most of them said twice.
The review and the outcome are two renderings of one run, and they overlapped: every warning the
plan carried was carried again by the result, `observed: 6 review paths` restated the headline that
had just counted the same six, and the first follow-up command re-listed all six paths a third
time. The operator's question after a mutation is whether it worked and what to do next, and that
answer was the hardest thing in the output to find.

**Three removals, no hiding.** `render_curation_outcome` takes the `CurationReview` it finalizes and
states only the warnings that review did not already state — a warning the finalization itself found
is always news and always printed. The `observed:` line is suppressed when it equals
`changed_paths` and kept when it differs, because a read-only action that changes nothing and
observes drift is exactly what that line exists to report. `_follow_up` no longer leads with
`git -C … diff -- <every reviewed path>`: `render_curation_review` already closes a mutating action
with "AART will not commit or push; review the working-tree diff afterward", which is the same
instruction without the repetition — and without a shell command, which is also what keeps screen 46
free of one when `QA-017` gets there.

The `--json` envelope is untouched and still carries the review and the outcome in full, so nothing
left the record; what left is the second printing of it.

**Evidence.** `tests/curation_outcome_brevity_test.py` holds the renderer's claims on both sides —
a stated warning is not restated, an unstated one is, an equal `observed` is dropped and a differing
one kept, and the follow-up tuple is the AART pipeline for both branches.
`tests/registry_cli_integration_test.py` holds the composition through the public CLI: a confirmed
human init prints no duplicate warning line, no `observed:` line and no `git -C`. Seven targeted
mutations, including the one that found the composition claim unheld (finalization dropping the
review it passes to the renderer), are each killed.

## D-183 — A refused Git entry names its kind and what to do about it

`QA-019`/`B-093`. The Superpowers fork had a root `AGENTS.md` committed as a symbolic link, and
`source add` said `Git tree contains an unsafe entry: 'AGENTS.md'`. That is true, correctly
fail-closed, and unusable: a symlink, a submodule, an unreadable Git mode, an unsafe path and a
too-deep path all produced the same sentence, so the operator could not tell which correction their
repository needed.

**The rule did not move.** `_unsafe_entry` refuses exactly what `_tree_listing` refused before —
anything that is not a `blob` at mode `100644` or `100755`, under a safe relative path, within the
configured depth. What changed is that each case says which one it is and carries remediation:
replace the link with a committed regular file, commit the submodule's files or subscribe to that
repository separately, use a plain relative path, re-commit as an ordinary file, or move the entry
nearer the root.

**The link target is still never printed.** It has not passed the repository's path-safety rules,
and reading or echoing an unreviewed path is the thing this boundary exists to prevent. The
remediation says what to do without naming where the link points.

One real mislabel was fixed on the way: `ls-tree -l` reports `-` rather than a size for a gitlink,
and the old code parsed the size before deciding the entry kind, so every submodule was reported as
a malformed listing. The kind is now decided first.

**Evidence.** `tests/git_unsafe_entry_diagnostic_test.py` holds each kind, the "never name the
target" rule and the two modes that stay accepted; `tests/authoring_source_admission_e2e_test.py`
holds it through the public `source add` against a real repository with a real committed symlink.
Nine targeted mutations are killed — including one that found the E2E asserting less than it said,
because "symbolic link" appeared in the remediation and the assertion read the whole envelope; it
now reads the message.

## D-184 — A declined preparation returns to where the action was asked

`QA-018`/`B-092`. Add Registry navigates to Review and *then* asks the adapter to prepare the exact
transaction, because consent is given on that screen. When preparation refused — a duplicate alias,
an origin already connected — `_declined` cleared the pending action and reported a decline with no
review digest, and `_action_prepared` correctly refused to record that as a plan. It then left the
session on Review, which went on saying "press Enter to connect". Enter reached the execution
boundary with nothing pending and answered "nothing was prepared for this action".

`_declined_preparation` now pops the session back to the screen the review was opened from and
clears `state.action`, so a later Enter cannot reach a confirmation at all — the reducer has nothing
to confirm, and the guard in `_confirm_action` is no longer the only thing standing between a
refusal and an execute command. For a form this lands on the form, with everything the operator
typed still in `registry_draft`, which is B-092's "correctable form input" repair; Esc from there
still returns to Registries.

**The refusal had to become visible where it now lands.** `_ANSWERABLE` listed only the screens
`_request_action` and `_confirm_action` move *to*, so after this change the notice would have been
drawn on a screen nobody was on any more. It now also includes `ACTION_REQUEST_SCREENS`, derived
from `_ACTION_REVIEW`'s own keys rather than hand-listed a second time: a second copy of the same
set is a set that drifts, and the symptom of that drift is a refusal nobody can see.

**Two E2Es changed, and their names were already on the new side.**
`test_an_offer_that_is_no_longer_there_is_refused_where_it_was_asked` asserted the session stayed on
Review Selection — where it was *reviewed*, not where it was asked; it now asserts Artifact Details.
`test_an_action_on_something_that_is_not_installed_is_drawn_not_raised` asserted Uninstall Review,
which would have gone on offering to uninstall something that is not there; it now asserts Installed
Artifact Details. Every other assertion in both — the refusal is drawn, nothing is written, no
review digest survives — is unchanged, and each gained `self.assertIsNone(finished.action)`.

**Evidence.** `tests/consumer_declined_preparation_test.py` holds both sides of the branch (a
decline returns and clears; a real digest still records a plan and stays), the negative B-092 asks
for (Enter after a decline emits no execute command), and the no-history case. Five targeted
mutations, including the one that proved `ACTION_REQUEST_SCREENS` load-bearing, are each killed.

## D-185 — A refusal drawn inside the application is written for somebody who is already in it

`QA-017`/`B-091`. Connecting an already-connected Registry produced diagnostics whose remediation is
literally `aart-cli source sync …`, `aart-cli source resubscribe …` and `aart-cli source remove …`, and the
interactive adapter copied them into the notice verbatim. The line was long enough to be clipped
after `aart-cli source remove`, so the TUI answered a refusal by sending the operator to a terminal and
then cut the instruction in half.

**Typed projection, not renderer parsing.** `Diagnostic` gained `interactive: tuple[str, ...]` — the
same next step, in the words of somebody already inside the application. `remediation` is unchanged
and stays the CLI's and JSON's contract; `diagnostic_to_data` is untouched, so no envelope moved.
The producers `QA-017` actually hit now carry prose: the duplicate alias, the duplicate origin and
ref, the changed declared identity, and the two unsynchronized-source refusals in the Marketplace
catalog. Each names what is true of *this* machine — which alias already holds it, that the snapshot
already held is kept — and points at a screen rather than a command.

**The net under it.** `_refusal` renders `interactive` when a diagnostic has it, and otherwise the
remediation steps that name no command, so a producer nobody has converted degrades to saying less
rather than to printing shell syntax. When every step was withheld it says that the next step is not
available on this screen yet, because a refusal that names no next step is the dead end `D-183` had
just removed one boundary over. This is a guarantee, not the mechanism: the mechanism is
`interactive`, and each new refusal that matters gets prose rather than relying on the net.

**Evidence.** `tests/tui_has_no_cli_commands_test.py` holds the projection, the fallback on both
sides, `QA-017`'s own two duplicate-connection scenarios, the CLI contract that still carries the
exact commands, and `B-091`'s audit as a sweep: every `ConsumerScreen` and `MaintainerScreen` drawn
through `frame` with a command-carrying refusal on it contains no `aart <verb>` — with a
sensitivity test, because a sweep that stopped reaching the notice would pass by drawing nothing.
The universal half is a Hypothesis property over generated remediation rather than four chosen
examples. Seven targeted mutations, all killed; two of them found claims that were not yet held.

## D-186 — Creating a registry is one reviewed run of five ordered stages, and it never publishes

`QA-016`/`B-090`. Maintainer Mode could promote into a registry, diff one and audit one, but had no
way to bring one into existence. The operator opened screen 46, found nothing, left for a terminal,
ran `aart-cli registry init`, `lock`, `build`, `validate` and `audit` in that order by hand, and came
back. The order is not a convenience: a lock over an uninitialized workspace has nothing to pin, and
an index built before the lock describes a registry that was never pinned.

**One decision, not five.** Screens `46a`/`46b` are a form and its review, lettered the way `21a`/
`21b` and `31a`/`31b` already are, and they extend screen 46 rather than adding a twenty-fifth
Maintainer destination. The review names all five stages because the maintainer is agreeing to a
registry existing in this project, not to `init` in isolation; confirming it runs all five,
fail-fast, and the result says stage by stage what each one did. `n` opens it rather than `a`:
`a` is the word both subscription forms use, and creating the registry this project publishes is not
connecting to somebody else's (INV-199).

**The run is local, and that is a product boundary rather than an omission.** `commit` is the one
effect the operator opts into, and it is part of the review digest — a digest that ignored it would
let a review of "write the files, make no commit" be confirmed into a run that writes to the
repository's history. Nothing pushes and nothing merges. Publishing a registry is a decision made
through the repository's own review process (161.7), so it is stated on the form, stated again in
the review, and held by a test that records every `git` invocation the run makes and asserts none of
them is `push` or `merge`.

**No second implementation of what a registry is.** `aart_cli/io/registry_bootstrap.py` is
the ordering and nothing else: the three writing stages go through the same `LocalCurationService`
prepare/finalize pair the CLI drives, and the two gates are the same `validate_registry_workspace`
and `audit_registry_workspace` planning functions. What it adds is sequencing, a per-stage record,
and the commit boundary. `registry_identity_refusal` validates through the very `RegistryInitOptions`
that `init` builds, so a form cannot accept an identity the canonical action would later refuse.

**A refused stage is a report, not an exception.** `Err` from the port means nothing was attempted;
`Ok` with a report that has not passed means some of it was, and the report is a prefix of the five
stages rather than always all five — the screen can only honestly say which stage stopped the run if
the ones after it really did not run. Nothing is re-read from a partial run, because the screens
would then describe a registry the operator was simultaneously being told did not finish. Per
`QA-014` a passing gate contributes no lines of its own, and per `QA-017` the stage detail comes from
diagnostic messages rather than from the CLI's follow-up commands.

**Evidence.** `tests/maintainer_registry_init_test.py` holds the route and the navigation map, the
form and its one toggle, the exact draft reaching one review, the digest distinguishing the two
commit choices, the five stages run in order against a real checkout, mid-run fail-fast at a writing
stage and at a gate, the commit's subject and its locality, and one end-to-end confirmation that
leaves four real files in the project. Eleven targeted mutations, all killed; three of them found
claims that were not yet held.

## D-187 — Adopting from a repository is a scan, a selection and one atomic registry transaction

`QA-021`/`B-095` asks for a second onboarding model beside the monitored Source: look at a
credential-free Git URL once, see exactly what its authors declared, choose some of it, and let the
registry own immutable copies of only those files. `aart_cli/io/registry_adoption.py` is that
path's application half. Four choices carry it and each is a boundary rather than a convenience.

**Nothing is subscribed, so nothing is written to configuration.** `scan_repository` acquires,
compiles and reconciles entirely in memory; a test compares `git status --porcelain` before and
after and asserts `aart.config.json` does not appear. INV-199 and INV-200 are the reason: a Source is
an authoring location AART watches, and looking at a repository once is not that.

**The scan's alias is a mechanism, never an identity.** Compiling a Candidate needs a Source name and
this repository has none, so `_scan_alias` invents `scan-<slug>` for the life of the call. What the
registry publishes carries the registry's own alias, read from the checkout's `aart-source.json`, so
the throwaway name cannot leak into registry identity — held by a test that reads every file the
adoption wrote and refuses to find `scan-superpowers` in any of them. What *is* recorded about the
repository is its URL, resolved commit, manifest path and input digest, as ordinary native
provenance (`origin.url`, `origin.resolved_commit`, `origin.path`, `origin.input_digest`). That is
what a later explicit upstream check has to compare against, and it is the reason the flow can stay
one-off without pretending the origin is forgotten.

**Only the declared payload is copied, because nothing here re-derives the payload.** Adoption routes
through `compile_author_snapshot` → `plan_bulk_promotion(mode=VENDORED)` → `finalize_promotion`,
exactly as the monitored path does. `CompiledAuthorArtifact.canonical_entries` is already built from
each manifest's own `payload.include`, so a file that merely sits beside a manifest is not adopted by
proximity, and INV-201's explicit discovery is inherited rather than reimplemented. A repository that
declares no manifest is refused by name (`declares no aart.yaml or aart.json artifact at <ref>`), not
by silently returning an empty scan.

**Validation happens at scan time, not at adoption time.** A Candidate straight out of reconciliation
is `new`; only assessment makes it `ready`. Validating while building the scan means the state the
maintainer reads on the scan screen is the state adoption enforces, rather than two answers that can
disagree — offering an unassessed artifact as adoptable would promise something the plan would then
refuse. Terminal Candidates (promoted, superseded, source-removed) are carried as found, because the
registry's own answer is the record and reassessing it is a contradiction the domain already refuses.
One selection is one transaction: an artifact whose own plan refuses takes the whole preparation down
by name, and `apply_adoption` re-checks the review digest so a confirmation can only apply the plan
it was shown.

**Evidence.** `tests/registry_repository_scan_test.py` (14 tests) builds a real Git repository with
two declared skills and undeclared files beside them, and a real registry checkout created through
`bootstrap_registry_workspace`. It holds: the scan finds exactly the declared coordinates and pins
the commit; it names only declared files; it writes nothing and saves no Source; a repository
declaring nothing is refused by name; only the selected artifact becomes registry content; only
declared payload files are copied; the adopted copy's provenance records URL, commit, manifest path
and input digest; the scan alias never reaches registry identity; an artifact that did not validate
is refused by name; preparing alone writes nothing; an unknown coordinate is refused; a confirmation
naming another plan is refused and writes nothing; adopting the same version twice is refused as
immutable. Five targeted mutations, all killed; two of them found claims that were not yet held (the
scan alias reaching registry identity, and an unvalidated Candidate being adoptable).

**Built next.** D-188 records the TUI projection over this application service. The explicit
per-artifact `Check upstream` action that `B-095` describes, and a machine-complete CLI equivalent,
remain open.

## D-188 — A repository scan is a completed read; adoption is the separately confirmed mutation

The one-off adoption flow has two different operations and the TUI must not make them look like one
large mutation. `REPOSITORY_SCAN` acquires a credential-free URL/ref and produces a pinned immutable
observation. It changes neither configuration nor the registry, so its `PREPARE_ACTION` is the
completed read: screen 46d receives the result and the reducer clears the action immediately. There
is no fake Enter confirmation for a read that has already happened and no pending mutation an
accidental Enter could execute.

`REPOSITORY_ADOPT` starts separately from the selected rows of that observation. It prepares one
`PreparedAdoption`, screen 46e names every selected coordinate, the resolved commit and every path
that will change, and Enter applies only the review digest on that exact value. The shell holds the
scan object rather than reacquiring the repository between selection and review, so the maintainer
cannot select from one commit and adopt another.

The screen catalog extends 46 rather than inventing a 54th destination: 46c is the URL/ref form,
46d is the scan result, and 46e is the adoption review. `s` is contextual: on Sources it synchronizes
a subscribed Source; on Registry it scans a repository once. The form and result say explicitly
that the repository is not saved or monitored. Invalid artifacts remain visible with their state
and declared payload but do not become selectable rows, so the UI cannot promise an adoption the
application service will refuse.

The terminal layer receives immutable application views, not the acquired Git snapshot. Two ports
are composed in `tui.py`: the scan callable and an adoption boundary with prepare/apply halves, both
bound to the current project registry. A production-composition test substitutes only transport,
then drives real Git acquisition and real registry writes. It proves the chosen canonical package
is written, an undeclared adjacent file is not, and no Source configuration is created.

**Evidence.** `tests/maintainer_repository_adoption_test.py` (8 tests), the existing
`tests/registry_repository_scan_test.py` (14 application tests), and the screen-catalog/no-command
sweeps. Three targeted mutations were killed: moving the `s` route, admitting an invalid artifact
to the selectable rows, and replacing the selected coordinates at the adoption port with an empty
tuple. A machine-complete CLI equivalent and explicit per-artifact `Check upstream` remain B-095.

## D-189 — A pinned commit proves what was adopted; a recorded ref says what to check next

The first implementation pass over B-095's explicit `Check upstream` found that the adopted native
provenance was necessary but insufficient. `origin.resolved_commit` is immutable. Reacquiring that
value will always look unchanged, even after the branch or tag the maintainer selected moves. The
requested ref therefore has to survive adoption too.

New adoptions add one namespaced native-provenance extension:
`aart.repository-adoption: {"ref": <branch-or-tag>}`. This is deliberately not the legacy
`aart.vendor` record: that format describes a conventionally taken subtree and authored overlay,
whereas repository adoption recompiles an explicit author manifest and copies only its declared
payload. It is also not Source configuration. The repository remains unsubscribed and nothing is
watched automatically.

`compile_author_snapshot` accepts optional namespaced provenance metadata so the record is present
before candidate validation and promotion; its default is empty, preserving every monitored Source
caller. Provenance is part of the immutable stored object and registry snapshot, while the author's
manifest and selected payload still determine `origin.input_digest`. Thus the ref cannot silently
alter an existing published package, but adding acquisition metadata does not invent a content
change. The RED read the real adopted `provenance.json` and failed because the key was absent;
`tests/registry_repository_scan_test.py` now holds the ref as `main` over a real Git repository.

## D-190 — An upstream check compares declared input, and only a new version can become a proposal

`check_adopted_upstream` is an explicit read, not a miniature Source sync. It validates the current
Registry version/object binding, reads the adoption record, acquires that URL/ref once, and saves no
snapshot or Candidate history. The comparison is `origin.input_digest` against a freshly compiled
manifest input digest. A branch may move because README or other undeclared files changed; treating
commit inequality as artifact drift would be a false positive, and a targeted mutation replacing
the input comparison with commit comparison is killed by the real-Git unrelated-change test.

The answer is a typed five-way disposition: unchanged, changed, missing, unreachable or
invalid-manifest. In particular an acquisition failure cannot be presented as missing or current,
and a removed declaration cannot be presented as a network failure. Diagnostics from unreachable
and invalid observations are retained as data on the read-only result.

Immutable publication decides proposal shape. Changed bytes at the already published coordinate
set `new_version_required` and carry no plan. If the manifest declares a different version and the
ordinary validation pipeline clears it, the result carries the existing `PreparedAdoption` for
that one version. It is still only a prepared transaction: applying it requires the same exact
review digest as initial adoption. No path rewrites the published version. Evidence is eight
scenarios in `tests/registry_repository_scan_test.py`, including real Git ref movement, unrelated
commit churn, versioned and unversioned payload movement, deletion, invalid YAML and an unreachable
origin. TUI and CLI projections remain B-095.

## D-191 — Checking upstream is a completed TUI read; adopting its proposal is a new action

The TUI follows the same separation D-188 established for initial scanning. Registry key `u` opens
46f, a list composed only from immutable packages that carry `aart.repository-adoption`. Enter on a
row requests `REPOSITORY_UPSTREAM_CHECK`; screen 46g receives the typed D-190 result, and the reducer
immediately clears the action because the check is complete and has written nothing. Missing,
unreachable and invalid are rendered as different operator situations, not flattened into one
failure notice.

A changed result may contain a prepared plan, but that does not make the read a mutation. Only then
does `a` request the separate `REPOSITORY_ADOPT_UPDATE` action, enter the existing 46e adoption
review and bind the exact `PreparedAdoption.review_digest`. Enter applies through the same adoption
port as an initial copy. Pressing `a` on any result without a proposal is refused and returns to the
result; no same-version overwrite path exists.

Machine state is composed outside renderers. `LocalConsumerActions` holds the adoption records and
last check, projects immutable views, and refreshes the records after a confirmed adoption. The
production E2E uses real Git and real Registry writes: adopt 2.1.0, move `main` to a declared 2.2.0,
check, review, apply, then assert both immutable package directories exist and no Source was saved.
Focused evidence is 51 tests across adoption, navigation and the no-command-in-TUI property. Three
targeted mutations were killed: moving the Registry key, dropping the focused coordinate at the
check port, and binding the proposal to the wrong action so confirmation cannot execute. The
machine-complete CLI remains B-095.

## D-192 — The adoption CLI is one command per question, and `--yes` is the only thing that writes

`B-095` requires the one-off adoption path to be machine-complete on the public CLI, not only in the
TUI. `aart-cli registry adopt` and `aart-cli registry check-upstream` are that projection, and they are a
skin over `io/registry_adoption.py`: no planning, no discovery and no provenance logic lives in
`commands/registry.py`, so the CLI and the TUI cannot drift into two different answers about what
adopting means.

**Selection is what turns looking into a transaction.** `registry adopt --url URL --ref REF` with no
`--artifact` is a complete answer on its own: it reports every coordinate the repository declares and
writes nothing, because an operator has to be able to see what is there before naming any of it.
Repeating `--artifact KIND/NAME@VERSION` prepares exactly that selection and reports the review
digest and the paths that would change, still writing nothing. `--yes` is the only thing that
applies, and it applies the transaction the same invocation just prepared. Three phases —
`scan`, `review`, `adopted-local` — are named in the payload rather than inferred from which keys are
present, and `applied` is stated explicitly in all three.

**`--expect` binds a finalization to the review that produced it.** It is optional, because a single
`--yes` invocation reviews and applies the same plan; it is verified whenever given, because the
repository can move between two invocations, and the digest is the only thing that can notice. On
`check-upstream` the review and the finalization are necessarily two acquisitions, so a stale
`--expect` there refuses rather than adopting whatever upstream happens to declare now.

**Checking upstream never rewrites a published version.** The command reports the D-190 disposition
as it is — unchanged, changed, missing, unreachable, invalid-manifest are five different operator
situations, not one failure — and carries the proposal only when upstream released a new version.
`--yes` applies that proposal as an ordinary adoption, so the old package's bytes are untouched and
the new version appears beside it. When upstream changed without versioning, the command says so and
proposes nothing, because INV-203 makes the published coordinate immutable and there is nothing
honest to offer.

**The machine-readable listing is sorted.** The compiler's order is an implementation detail of how a
snapshot was walked; a listing that reorders itself between runs is not machine-readable. The command
sorts by coordinate, and a test reverses what the scan hands over to prove the sort belongs to the
command rather than to this repository's layout.

**Evidence.** `tests/registry_adoption_cli_test.py` (8 tests) drives the real public CLI over a real
Git repository and a real Registry checkout, substituting only transport: the scan lists every
manifest and leaves `git status` unchanged; a selection is reviewed before any write; `--yes` copies
only the declared payload and saves no Source; an unchanged check writes nothing and offers no
proposal; a released upstream version is reviewed and then added without touching the old package's
bytes; and a stale `--expect` refuses on both commands. `tests/registry_cli_test.py`'s action-set
contract now names `adopt` and `check-upstream`. Five targeted mutations, all killed; three of them
found claims that were not yet held — both `--expect` checks and the listing order.

With this, `B-095` is complete: application (D-187), TUI adoption (D-188/D-189), upstream check
(D-190/D-191) and the CLI projection.

## D-193 — Codex is measured against the installed Codex, and what was not measured stays absent

`QA-012`/`B-086` asks for a native Codex adapter rather than an alias for Claude. `domain/harness.py`
exists precisely to make that distinction enforceable — its opening line is that a target is
measured, not derived — so the work was measurement first and table rows second.

**How it was measured.** `codex debug prompt-input` renders the model-visible prompt as JSON,
including the skill roots Codex is about to read and the instruction files it has already loaded.
It reads configuration and contacts no network, which makes it a repeatable observation rather than
a documentation claim. Against Codex CLI 0.152.0 it named four skill roots in order:
`<project>/.codex/skills`, `$CODEX_HOME/skills`, `$CODEX_HOME/skills/.system` and
`<project>/.agents/skills`. Writing a marker into candidate instruction files and looking for it in
the same output established that `AGENTS.md` at the repository root and `$CODEX_HOME/AGENTS.md` are
both read, and that `$CODEX_HOME/instructions.md` — the location older Codex documentation names —
is not.

**Why `.codex/skills` and not `.agents/skills`.** Both are real roots that build reads. `.agents` is
the cross-vendor interop directory, and the same binary carries an external-agent migration that
detects and adopts other agents' installations from it; an artifact placed there is claimed by
whichever harness looked at it last. An installation the operator asked for by harness name should
land in that harness's own first root, which is `.codex/skills` at both scopes — user scope resolves
against the home directory, and `~/.codex` is exactly what `$CODEX_HOME` defaults to.

**What is deliberately absent.** No guideline row: that build reads Skills and `AGENTS.md` and
documents no separate guidelines directory, so a delivered guideline would be a file nothing opens.
No hook row: Codex has a hook system with `hooks.json` and twelve event names, but none of it was
measured here and a guessed slot is worse than none. No MCP row: Codex keeps servers as TOML tables,
which `LocalHarnessRegistry` cannot edit without risking the keys around them, and INV-071 leaves no
room for a TOML dependency — `B-096` carries the full finding, including that a project-scope
registration is inert until the operator trusts the project, and that `codex mcp add` is the
harness's own editor for that file. Until then `mcp_target("codex", …)` raises the ordinary
unmeasured-harness `KeyError` and an MCP artifact is refused by name.

**Harness selection stopped being an MCP question.** `_canonical_marketplace_target` derived the
machine's harness set from `MCP_TARGETS` alone, so a harness AART can install Skills and instructions
into was invisible until it also started a server. Codex is measured exactly that way. The set is now
the union of every measured table — MCP, delivery, memory and hooks — which is what "harnesses this
machine has measured" always meant. Nothing is widened past measurement: an artifact this machine
cannot actually place for a harness is still refused by name at installation, which is where that
refusal belongs.

**Evidence.** `tests/codex_harness_test.py` (10 tests). Four are ordinary table assertions, one is
the measured absence of a guideline location, one is the named MCP refusal, one is the TUI harness
set, and two are the observation itself: they build a temporary project and a temporary
`CODEX_HOME`, write a Skill and an instruction file into the destinations the table names, run the
installed `codex debug prompt-input`, and assert Codex found them. Those two skip when no Codex is
installed, which keeps the suite portable without weakening the claim where it can be checked. Five
targeted mutations, all killed — aliasing the Skill destination to Claude's, aliasing project
instructions to `CLAUDE.md`, moving user instructions to the home root, moving the user Skill root to
`.agents/skills`, and reverting harness selection to MCP-only. The live observation killed three of
them on its own.

`QA-012` is therefore partially closed: Skills and instructions install natively at both scopes and
Codex is selectable, while MCP (`B-096`) and hooks remain unmeasured and refuse by name. `QA-011`
(OpenCode) is untouched and still open.

## D-194 — OpenCode's MCP entry has its own shape, so the shape became part of the target

`QA-011`/`B-085` asks for a native OpenCode adapter. The dormant `profiles/builtin.py` already names
OpenCode, and `B-085` recorded why that is not an implementation to reconnect: its own labels say
best-effort, and its MCP projection writes a `command` string beside `args`, which is not what this
build reads. Measurement first, table rows second, as with Codex (`D-193`).

**How it was measured.** OpenCode 1.18.29 ships three read-only debug subcommands that answer
exactly the questions the tables ask. `opencode debug skill` lists every skill it found and the file
each came from; `opencode debug config` prints the merged configuration; `opencode debug paths`
prints the roots. Runs used a temporary `HOME` with the XDG variables cleared, so user scope was a
directory this repository created rather than the operator's own.

**The rows.** Skills at `.opencode/skills/<name>` for the project and `.config/opencode/skills/<name>`
for the user; `AGENTS.md` at the repository root and `.config/opencode/AGENTS.md` for the user; MCP
under the `mcp` key of `opencode.json` at the project and `.config/opencode/opencode.json` for the
user. That build also auto-loads `~/.claude/skills` and `~/.agents/skills`, and both were observed
working — they are another harness's directory and the cross-vendor interop root, and an installation
asked for by harness name goes in that harness's own directory, which is the same reasoning `D-193`
applied to `.agents/skills` for Codex.

**A measured contradiction, kept rather than smoothed.** That build also reads
`~/.opencode/opencode.json`, which its own shipped `customize-opencode` skill says it does not
("NOT `~/.opencode/`"). Two paths work, so the user-scope row is a choice and not a discovery: it is
the config root `opencode debug paths` reports and the one the build documents, which is the one
that will still be read when the undocumented path stops being. The comment in `MCP_TARGETS` and a
test record both halves, because a later reader finding two working paths deserves the reason for
the one chosen rather than a guess that the other was never noticed.

**`McpEntryShape`.** A local server in `opencode.json` is `{"type": "local", "command": ["/path",
"--flag"]}` — one vector, no `args`. Claude and Tabnine take `{"command": "/path", "args":
["--flag"]}`. Both are correct for their harness, so the difference belongs to the target and not to
the caller: `McpTarget` gained an `entry_shape`, defaulting to the shape already written, and
`registration_entry` switches on it. Nothing else in the pipeline learned that harnesses differ.

**What is deliberately absent.** No guideline row: that build reads skills, agents, commands and
`AGENTS.md`, and documents no guidelines directory, so a delivered guideline would be a file nothing
opens. No hook row: OpenCode has a plugin/event model, none of it was measured here, and a harness
being present in one table is not permission to guess it into another —
`tests/delivery_targets_test.py` now holds that as its own claim.

**A stand-in that stopped standing in.** Three tests used `"opencode"` as the name of a harness
nobody measured. Measuring it made them pass for the wrong reason, and they now name `cursor`, which
this repository genuinely has never measured.

**Evidence.** `tests/opencode_harness_test.py` (9 tests): table rows, the entry shape at both ends
(including that Claude keeps the shape Claude reads), the documented-config-root choice, and two
live observations that write a Skill, an `AGENTS.md` and a server into the destinations the table
names and assert the installed OpenCode reports them back. The live tests skip when no OpenCode is
installed. Six targeted mutations, all killed: OpenCode MCP written in Claude's shape, the vector
dropping its arguments, user config at `.opencode`, the user Skill root inside Claude's directory,
user memory at the home root, and the typed shape leaking into Claude.

`QA-011` is therefore closed for Skills, instructions and MCP at both scopes, with OpenCode
selectable in the TUI through the union harness set `D-193` introduced. Guidelines and hooks stay
refused by name until someone measures them.

## D-195 — Codex hooks stay absent because they were measured, not because they were not

`D-193` left `HOOK_TARGETS` without a Codex row and said so honestly: nothing had been measured, and
a guessed slot is worse than none. Measuring it now does not add the row, and the reason is worth
recording, because "we did not look" and "we looked and a written file cannot work" are different
claims and only the second is durable.

`codex features list` reports `hooks` as `stable` and enabled and `plugin_hooks` as `removed`, so
hooks in Codex CLI 0.152.0 are a first-class configured capability rather than a plugin extension.
The build names twelve events and four handler kinds. What stops the row is not absence but three
measured properties: the configuration is reached through a `hooks` path key in `config.toml`, which
is `B-096`'s TOML problem unchanged; project-local hooks stay disabled until the operator trusts the
project, which is the same trust decision `B-096` measured for MCP and is not AART's to make; and
every new or changed hook is held for interactive review before it runs, which the build's own
`--dangerously-bypass-hook-trust` flag exists to skip.

The consequence is a receipt question, not a plumbing question. AART could write a file and report a
hook installed, and the hook would not run until a person opened Codex and trusted it. A receipt for
something that did not happen is worse than a refusal by name, so the refusal stands. `B-097` carries
the finding, including the two things deliberately left unmeasured — whether the hooks file has a
default location and whether it is JSON or TOML, since the binary carries error strings for both.

Whether AART should install a hook and tell the operator plainly that Codex will ask them to review
it is a defensible product answer and a reasonable future slice. It is a product decision about what
a receipt means, and it does not belong in a target table.

## D-196 — A harness whose file AART cannot write safely gets written by the harness

`B-096` blocked Codex MCP on a constraint that was real and correctly stated: Codex keeps servers as
`[mcp_servers.<name>]` TOML tables, `tomllib` reads only and only from 3.11 while `requires-python`
is `>=3.10`, nothing in the standard library writes TOML at any version, and INV-071 forbids a
dependency. What that entry got right, and what matters here, is that the objection was never the
syntax. `LocalHarnessRegistry` exists to promise that a registration leaves the operator's file
otherwise untouched — unrelated keys, ordering, permissions, a map it cannot parse reported rather
than replaced. A hand-rolled TOML writer cannot promise that, and a registration that destroys
somebody's configuration to succeed is not a successful registration.

**What unblocked it is a measurement.** Codex ships `codex mcp add`, `remove`, `get` and
`list --json`, and against an isolated `CODEX_HOME` it keeps exactly the promise this repository
could not: a config file holding an operator's comment, an unrelated `model` key, another server's
table and a following `[tui]` table came back byte-identical after a server was added and removed.
So the answer is not to write the file better; it is not to write the file.

**`McpEditor` on the target.** A target now says who writes it: `SETTINGS_FILE`, which is AART's
JSON interpreter and every other measured harness, or `HARNESS_COMMAND`, which is the harness's own
editor. `LocalHarnessRegistry` routes on that, so nothing above it learns that harnesses differ —
the same reason `McpEntryShape` lives on the target rather than in a caller (`D-194`). Delegation is
the exception it was measured to be, and a test pins that Codex is the only harness holding it.

**The trade, stated rather than hidden.** A delegated registration needs the Codex executable on
this machine, and says `harness-editor-missing` by name when it is absent instead of reporting a
registration that did not happen. That is honest: installing into a harness that is not installed
was never meaningful. There is no silent fallback to writing the file directly — a fallback would
defeat the entire reason for delegating, and a test holds that the file stays untouched when the
editor is missing.

**Reading came with it.** Observation used to parse the settings file as JSON, which for Codex is a
file that cannot parse. `observed_command` moved onto the registry port, so whoever writes a
harness's servers is also who reads them back. That closed a defect this work found in the harness
that was already shipping: see `D-197`.

**User scope only.** `codex mcp add` reports "Added global MCP server" and offers no project flag,
and a project-scope registration would be inert until the operator trusts the project. So there is a
user row and no project row, and `mcp_target("codex", Scope.PROJECT)` keeps raising the ordinary
unmeasured-target `KeyError`.

**One measured correction.** The first implementation removed a server before re-adding it, on the
assumption that `add` refuses a name it already knows. A surviving mutant said no test held that,
and measuring it found `add` overwrites in place. The removal was deleted: it was dead, and it would
have widened a window in which the operator's Codex had no server at all.

**Evidence.** `tests/codex_mcp_registration_test.py` (17 tests): the target row, the routing, the
named refusal when the editor is missing with the file left untouched, and eight that run the
installed Codex — register, list back, re-register unchanged, replace, unregister twice, the
operator's file surviving byte-identical, another server surviving, and an unregistered name reading
back as nothing. `tests/codex_installation_e2e_test.py` (4 tests) is the whole path: an author's
manifest compiled, published, planned against the measured target and installed, after which Codex
lists the server and the launcher Codex was handed starts the author's server and answers with the
declared arguments, the supplied config value and the secret read at launch. Nine targeted
mutations, all killed; two survived first and both were findings — a test that skipped where it
should have failed, and the unmeasured removal above.

`QA-012`'s MCP half is therefore closed at user scope. Hooks remain refused for the reasons in
`D-195`/`B-097`, which delegation does not change: the blocker there is a trust and review gate, not
a file format.

## D-197 — Whoever writes a harness's registration is who reads it back

Installing an MCP server into OpenCode wrote a correct `opencode.json`, started a working server,
and then reported the harness component absent. The install ended partially-applied, status showed
drift that was not there, and repair would have rewritten an already-correct file forever.

Writing had learned about shapes and reading had not. `registration_entry` grew `McpEntryShape` when
OpenCode's typed command vector arrived (`D-194`); the observation still did `entry["command"] if
isinstance(command, str)`, which is Claude's spelling, so every vector-shaped entry read as nothing.
The failure is quiet in the worst way — the file is right, the server starts, and the installation
simply never converges — and nothing in the harness tables could catch it, because both halves were
individually correct.

Two changes, both of them the same idea. `registered_command` is now the inverse of
`registration_entry` and lives beside it, because a reader that knows one spelling reports every
other harness's correct registration as missing. And `observed_command` moved onto the registry
port, so the observation asks whoever owns the file rather than parsing it — which is what let Codex
join at all (`D-196`), since its file is TOML that this build cannot parse.

The round trip is held as a property rather than by examples, because the claim is universal over
harnesses, launchers and arguments: for every measured MCP target, what `registration_entry` writes
is what `registered_command` reads back. That property would have failed the day the second shape
existed. The example-based half covers what the two shapes disagree about, an entry hand-edited into
another harness's spelling, an empty vector and a non-object.

The general lesson, recorded because the next harness will be someone else's: a harness is not
integrated when its tables are measured. It is integrated when something installs through them and
the thing that was installed is read back, started, and asked a question. Both harness slices now
have that, and it is what found this.

**Evidence.** `tests/harness_registration_roundtrip_test.py` (5 tests, two of them properties);
`tests/opencode_installation_e2e_test.py` (8 tests, including the launcher started from the vector
that landed in `opencode.json`, the public `marketplace install --profile opencode` landing a Skill
in `.opencode/skills/<name>` and in neither `.claude` nor `.agents`, and two that run the installed
OpenCode). Six targeted mutations for this defect, all killed.

## D-198 — A harness this machine has is not a harness somebody asked for

Measuring Codex (`D-193`) put it in `_canonical_marketplace_target`'s harness set, which is the
union of every measured table. That set is what the persistent shell installs into. Codex registers
MCP servers only at user scope (`D-196`), so `mcp_target("codex", PROJECT)` raises, and
`placement_for` refused the whole placement by name — which meant the shell could no longer install
*any* MCP artifact on a machine where Codex is measured. Claude's and Tabnine's servers included.
Nobody had asked for Codex; the machine simply had it.

The refusal it hit is the right one for the caller it was written for. `aart-cli marketplace install`
refuses without `--profile`, so every profile that reaches it was typed by somebody, and dropping
one silently is an install that reports success and leaves the harness they named with nothing to
read and no way to start a server.

So the two callers now say which they are. `placement_for` takes `profiles_requested`, defaulting to
the honest value for a command — these were asked for, and one that cannot host this artifact is a
refusal naming it. `_canonical_installation_host` passes `False`, because the shell's profiles are
what this build measured rather than what anybody typed, and a measured harness that cannot host
*this* kind at *this* scope is not a mistake in a request that was never made.

The skip stays narrow on both sides. A harness no table names is refused however the profiles
arrived — the machine's own set can never contain one, so that only ever fires on a typed name — and
a Selection every profile left out is refused too, because an install with no effect anywhere is not
a successful one. `measured_harnesses()` is the one place that answers "has this build looked at
that harness", and `_canonical_marketplace_target` now derives its set from it rather than unioning
the four tables inline.

## D-199 — Screen 28's installation scope is where installations go

Settings has offered `Default scope: Project/User` since the canonical shell replaced the wizard.
It was written, persisted and drawn, and nothing read it: composition fixed the host at
`Scope.PROJECT`, so choosing User installed into the project anyway. A preference an application
displays and then ignores is worse than one it never offered, because the operator reads it as a
statement about where their files went.

The scope is now derived at the point of use rather than frozen at composition, so toggling it takes
effect in the same session that toggled it — `save_settings` already replaces the context's
settings, and `_host()` reads through them. Only the scope moves: `harness_root` follows from it,
and the machine is otherwise the same machine. The maintainer registry root moved off `harness_root`
onto `project_root` for exactly that reason — the registry a maintainer curates is the checkout this
session opened in, and it must not follow an installation preference into the home directory.

What is executed stays what was reviewed. Each `_prepare_*` records the host it prepared against and
each confirmation acts on that one, so a scope toggled between a review and its confirmation cannot
record a project plan as a user installation. The completion factory is handed that host too, for
the same reason: setup and usage reporting describe the installation that happened, at the scope it
happened at.

## D-200 — The registry run the TUI never owned, minus the stage that happens once

`B-090` gave screen 46 the run that brings a registry into existence: init, lock, build, validate,
audit, in the one order that means anything. Everything afterwards was still typed. A maintainer who
promoted a Candidate, adopted an artifact or edited the checkout had to leave for a terminal and run
four commands — with flags no screen had ever named — in an order held in their head. That is the
same product defect `B-090` described, one step further along the maintainer's day.

Screen 46h re-runs those four stages and 46i reviews them, through the same authority `init` uses:
`_run_stages` is shared, so there is one implementation of what a stage is and one place the order
lives. `init` is deliberately not offered. A registry is created once; re-creating one is not
maintenance, and a picker that offered it would let a rebuild rename the registry it was rebuilding.

Three narrower choices are worth stating.

**The whole sequence and one stage are both offered**, because they are different jobs. After a
promotion the maintainer wants all four; while fixing one refusal they want `validate` and nothing
else, and a rebuild that silently rewrote the index while they were reading a validation failure
would be answering a question they did not ask. The stages always run in canonical order however the
choice arrives, because the order is the knowledge the module exists to hold.

**There is no commit toggle**, unlike `init`'s. Initialization creates a tree that did not exist, and
a commit is how that tree becomes reviewable at all. A rebuild writes generated files into a checkout
the maintainer is already curating, and those changes belong to whatever caused them — the promotion,
the adoption — rather than to a separate "rebuild" commit that would split one change across two.
Publication stays where 161.7 puts it: the repository's own review.

**The stage vocabulary lives in `application/maintainer_views.py`**, not at the effect boundary that
runs it. Screen 46h offers the stages, 46i reviews them and the run executes them; those are one
piece of product knowledge, and two copies of it drift in the direction where the screen describes a
run the code no longer performs.

## D-201 — A review that draws no plan, and a request that inherits the wrong row

Two defects surfaced while walking screen 46h's keys in a headless shell, and neither was visible
from the adapter tests that covered the same flow.

`Enter` did nothing on screens 31b and 46b. Both reviews said "press Enter", and the key translated
to no event at all, so the Add Source and Initialize Registry flows could be typed, reviewed and
never confirmed. The confirmation list in `key_event` is hand-written; those two were simply never
added. They are now, together with 46i.

Worse, neither review drew what it was asking about. `_ANSWERABLE` — the screens a notice may be
drawn on — derived the *request* screens from `_ACTION_REVIEW`'s keys and then hand-listed five of
its values, so every review screen not on that hand-list showed its prompt with nothing under it,
and every result screen not on it reported that a run had happened without saying what it did. The
set is now derived from both tables: a screen an action moves to, or lands on, can draw that
action's answer. The hand-list is gone, which is the point — it was a second copy of the same
knowledge, and the symptom of its drift was an answer nobody could see.

The third finding is why `_ROW_IS_THE_REQUEST` exists. `_request_action` reads `state.focus or
state.current_row`, and `focus` is the row that opened the current screen — on 46h that is the
registry alias focused back on screen 46, which is not a stage. The first confirmed run therefore
asked to rebuild `company`. For screen 46h the rows *are* the choice, so the action reads the cursor
first. Stated as a set of actions rather than a special case in the key handler, because the question
"is this screen's row the subject, or the thing that opened it" is a property of the action.

These are recorded together because they share a cause: every piece was tested where it was written,
and nothing had pressed the keys in order. The shell walk-through in
`tests/maintainer_registry_rebuild_test.py` is the test that would have caught all three.

## D-202 — A key and the words that advertise it are one binding

Date: 2026-09-09 · Increment: QA-026 manual acceptance · Status: accepted

The accepted TUI catalog says contextual shortcuts appear only where relevant. A fixed navigation
legend violated both halves: it hid the actions Maintainer screens had accumulated and advertised
Space/Enter on screens where the reducer could do nothing with them. Moving each missing shortcut
into another renderer table would repeat the drift behind D-201.

A contextual letter binding therefore contains the key, its application event and its short label.
`key_event` translates that value and the footer displays the same value. Structural keys do not
receive a parallel table: selection, search, forms and confirmation derive from the same screen sets
and action-review map the reducer already enforces. Each frame lists those local actions first and
the universal movement/back/help/quit routes second. Modal search and quit prompts replace the
footer with only the keys their mode accepts.

This also settles where action instructions belong. Screen 46's `Actions:` body block was a second
copy of its keyboard contract and is removed; the body describes Registry state, while the chrome
describes how to act on that state. A headless test presses advertised `b Rebuild` and reaches 46h,
so the claim is not held by matching label text alone.

## D-203 — Post-refactor manual acceptance is a new slice, not a reopened refactor

Date: 2026-09-09 · Increment: CP-19 planning · Status: accepted

CP-13, CP-14 and CP-18 are verified statements about the accepted implementation and its release
gate. Real operator use after closure is now finding usability and recovery work that matters, but
retroactively reopening those slices would make their recorded evidence ambiguous: it would no
longer be clear whether the original contract failed or a later acceptance improvement is pending.

The work therefore continues as CP-19, with one plan step per bounded QA claim and a dedicated slice
document. Root `TODO.md` remains the operator-facing reproduction/retest queue; BACKLOG carries the
implementation context; `plan.json` now answers how much post-refactor work remains. A discovery
pass records findings but does not start their implementation. The only step already done at slice
creation is QA-026, because it was committed before the operator asked to pause.

The Registry baseline refusal found at the next checkpoint is scoped as QA-031/B-100, not weakened
to keep the walkthrough moving. The measured state is an intentional local promotion not yet on the
synchronized remote branch. Publication and synchronization complete that state transition; the
future implementation owes the operator an exact diagnosis and recovery, while the equality guard
continues to protect the reviewed transaction.

## D-204 — Generated Registry CI validates the representation promotion actually publishes

Date: 2026-09-09 · Increment: CP-19 manual publication, QA-032 · Status: accepted

The first real Registry pull request proved B-057 had reached a mandatory boundary. Canonical TUI
promotion writes the versioned approved representation under `registry/versions` and, for vendored
content, `artifacts/<kind>/<name>/<version>`. Public `registry-git` acquisition validates that shape
with `load_registry_versions` and `validate_promoted_registry`. The workflow generated by `registry
init` instead runs six commands belonging to the older authored-workspace compiler, which expects
unversioned packages plus `aart.lock.json` and `aart.index.json`. Both matrix arms reject a Registry
the public consumer accepts.

The publication gate must use the authority paired with the canonical writer. CP-19 will add or
expose a public read-only validation entry point for an already checked-out promoted Registry and
make the generated workflow call it. Compatibility and audit claims must remain explicit; removing
red jobs without replacing their claims would make CI green by checking less.

Promotion will not write a second legacy representation. That would give one Registry two indexes
and two layout authorities, recreating the disagreement instead of resolving it. Nor will promoted
validation be weakened. During the disposable manual run, PR #1 may be merged despite its known
false-negative check because the exact remote head was independently accepted through the public
consumer path; that is a continuation technique, not the eventual CI contract.

## D-205 — A TUI route is not complete when its real canonical input reaches the wrong authority

Date: 2026-09-09 · Increment: CP-19 manual QA-025 retest · Status: accepted

QA-025 was called fixed after screens 46h/46i exposed the maintenance stages, preserved their
order and ran the same implementation as Registry initialization. The real walkthrough disproved
that conclusion: after a canonical TUI promotion, `lock` refuses immediately because that shared
implementation is the legacy authored-workspace compiler and requires an unversioned
`artifact.json`. The route is present, but it cannot maintain the output of the route before it.

QA-025 and B-099 therefore reopen. This is the local half of QA-032/B-057, not a reason to invent a
second Registry layout. CP-19 step 9 owns one representation-aligned boundary used by both TUI
maintenance and generated CI, while retaining each explicit deterministic, validation,
compatibility and audit claim. During continued discovery, Rebuild is skipped rather than reported
as passed or repeatedly retried.

## D-206 — Publication must be evidenced at the Git boundary, not manufactured by its fixture

Date: 2026-09-09 · Increment: CP-19 manual consumer acceptance, QA-034 · Status: accepted

The first real merged promotion leaves Marketplace empty. This separates two facts the existing
tests collapsed: the promotion record correctly says `promoted-local` before Git review, while the
consumer correctly admits only `published` versions. Git merge changes repository reachability but
does not rewrite the record, and no public boundary turns one state into the other.

CP-17's live Git fixture did not evidence this transition: it called `publish_registry_version`
inside fixture construction, then created the repository from bytes that were already Published.
That proves consumers can read a Published Git snapshot, not that AART's accepted publication
workflow can produce one.

CP-19 step 8 owns the missing vertical slice. Its RED begins with genuine promoted-local output and
crosses a real Git branch/merge/sync boundary before Marketplace is read. The implementation must
preserve INV-242 — a local promotion is not publication — and must not relabel local bytes early to
make the test pass. The configured approved Git boundary is where publication evidence must enter
the read model or an explicit reviewed transition; the slice decides the smallest compliant form
from the Product Specification and measured public behavior.

## D-207 — Publication is where a record was read from, not a field somebody writes

Date: 2026-09-09 · Increment: CP-19 step 8, QA-034/B-102 · Status: accepted

INV-242 defines published as *present on the canonical consumer-visible registry branch or
snapshot*. That is a property of the reading, not of the bytes. The maintainer writes
`promoted-local` before any review has happened, and the merge that publishes it moves a commit
without editing a byte inside it — AART does not perform that merge and INV-241 says it must not
try to own it. A consumer that waited for a stored `published` flag was therefore waiting for a
write no accepted workflow performs, which is exactly why the first real merged promotion left
Marketplace empty.

Two alternatives were rejected. Making promotion write `published` would have the local machine
assert something only the Git host can know, breaking INV-242 outright. Adding a post-merge
`publish` command that rewrites and re-commits the record would put a second, later, human-run
mutation between review and availability, would change bytes that reviewers already approved, and
would still be unverifiable — nothing stops it from being run before the merge.

So the transition is applied once, in `load_published_registry_versions`, at the consumer seam that
reads a configured registry's synchronized snapshot: `configured_offers`, `configured_selection`,
`configured_installation` and `offline_readiness`. Every other reader — the maintainer's own
workspace projection, source validation, promotion planning, candidate reconciliation — keeps the
durable record as written, because from there the promotion genuinely is still local. Selection and
the installation re-read must use the same loader or an install would refuse the exact version
Marketplace just offered, the two records differing only in a field neither is authoritative about.

Consequence: the publication test disappears from `configured_offers`, `configured_selection` and
`offline_readiness`, because nothing reachable at those seams can fail it and an unreachable
condition is a claim no test can hold. A branch cannot express "merged but deliberately held back"
either; if a registry ever needs to stage a version publicly without offering it, that is a
lifecycle statement (`RegistryLifecycle`), which those seams still check.

## D-208 — Registry maintenance dispatches on the representation, and the approved one derives only its catalogs

Date: 2026-09-09 · Increment: CP-19 step 9, QA-025/QA-032/B-057/B-099 · Status: accepted

Two registry representations exist (`B-057`). The authoring workspace keeps `entries/*.json` and one
unversioned `artifacts/<kind>/<name>/artifact.json`, compiled into `aart.lock.json` and
`aart.index.json`. Promotion writes the approved representation the Product Specification names and
a public consumer acquires: one version record per `registry/versions/<kind>/<name>/<version>.json`,
a promotion receipt, one package per version at `artifacts/<kind>/<name>/<version>/`, and the two
derived catalogs `registry/index.json` and `registry/snapshot.json`. `registry init` generates a
workflow that gates every pull request with `format`, `validate`, `lock`, `build`, `audit` and
`test`, and screen 46's Rebuild runs four of the same verbs through the same authority. Both ran the
authoring workspace's reader, so the first real promoted artifact was refused by a message naming a
path nothing writes any more.

The verbs are not wrong; the reader they reached was. So each dispatches on the representation it is
handed, following the precedent already set for source validation (`D-147`): `is_promoted_registry`
answers it from the presence of `registry/versions/`.

- `validate` drops the compiled-lock-and-index requirement for the approved shape. Nothing is lost:
  `validate_promoted_registry` is the stricter check, verifying canonical version records, the exact
  expected set of version paths, vendored package canonical and object digests, referenced records,
  and byte-exact catalogs. It subsumes what the lock and index meant.
- `build` derives exactly the two catalogs. That is well defined and non-circular because
  `registry_state_digest` covers only `artifacts/` and `references/`, so the catalogs are a pure
  function of the version records and package bytes. It reads those records with a parse-only
  `read_registry_version_records`, because `load_registry_versions` would refuse the very stale
  catalog a rebuild exists to repair.
- `lock` becomes a read-only prepared curation reporting that approved versions are pinned by their
  own records. It cannot be an empty plan: `RegistryWorkspacePlan` requires at least one change.
- `publish` chains the same build, validate and audit, and simply has no lock half.

Three alternatives were rejected. Renaming or removing the verbs would break every registry already
scaffolded with the generated workflow, which is exactly the population this defect is in. Teaching
promotion to write a second, legacy representation alongside the approved one would leave two
sources of truth for the same versions and re-open `B-057` as a synchronization problem. Weakening
`validate_promoted_registry` to accept a workspace missing its catalogs would remove the check that
makes the approved representation trustworthy to a consumer.

Consequence: an approved registry is maintained by the authority that already understands it, and
the older workspace path is untouched. `tests/promoted_registry_maintenance_e2e_test.py` builds its
workspace through the public `registry init` → `registry scan` → `registry promote --yes` chain, not
a fixture's idea of a registry, and holds that maintenance never writes `aart.lock.json` or
`aart.index.json`, that a damaged catalog is rebuilt, and that a damaged version record is still
refused.

## D-209 — A run that stopped is a result, not a review still waiting

Date: 2026-09-09 · Increment: CP-19 step 10, QA-033/B-101 · Status: accepted

Every confirmed action that could not run reached one place, `_failed`, which discarded the pending
plan and then emitted `ACTION_RECORDED` with empty text. `_action_recorded` reads empty text as
nothing having been recorded and returns the state unchanged — deliberately, because there is no
result screen for a run that produced nothing and moving away would take the refusal with it. The
consequence was that two different facts arrived as the same event: a confirmation that never
happened, and an attempt that is over. The screen could only assume the first. It kept `action`
set, kept its `press Enter to start it` prompt, kept `Enter Confirm` in the footer, and answered
that key with `nothing was prepared for this action; review it again` — true, and useless, because
the plan is gone precisely because the run happened.

So the two facts become two events. `ACTION_FAILED` clears `action` and sets `failed_action`, a
separate field for the run this screen is now the end of; state validation refuses both being set
at once, because a plan cannot be simultaneously awaiting confirmation and finished with. The screen
does not move — the refusal answers a question asked here — but nothing on it offers a confirmation
any more: the footer says `Enter Back to list`, `key_event` turns Enter into navigation to the
screen that owns the run (`_ACTION_RESULT`, the same table a recorded run uses, so a refused run and
a successful one leave for the same place), and the review's prompt is replaced by what happened.
The heading gains `- did not run`, because the screen's name still says "review". Navigating away
clears `failed_action`: the terminal state belongs to one attempt, not to the screen.

Two alternatives were rejected. Moving to the owning screen automatically on failure would discard
the only place the refusal is drawn, which is the defect `_ANSWERABLE` exists to prevent. Making the
existing empty `ACTION_RECORDED` mean "failed" would leave one event carrying two meanings, and
`_action_recorded`'s empty-text guard is also what protects a genuinely empty result from
navigating; splitting the event is what lets each rule say one thing.

Consequence: this is the general mechanism `QA-027` needs as well — Enter on a terminal result
returning to the list that owns it — so step 3 extends `_owning_screen` rather than adding a second
route. The claims are held across four confirmed action kinds in
`tests/failed_action_terminal_state_test.py`, including the `QA-024` claim that a review nobody has
confirmed still asks for its confirmation.

## D-210 — A result screen's Enter is a declared route to the list its journey started from

Date: 2026-09-09 · Increment: CP-19 step 3, QA-027 · Status: accepted

Screen 34 is where a Source Sync ends, and it had no forward key at all: Enter meant nothing, so
the only way anywhere was Esc through every screen of the journey just completed. Screen 45 already
had the right rule — once its commit had happened, Enter meant "go on to the registry" rather than
"confirm" — applied to one screen.

The rule is stated as a screen binding rather than as a new rule in `key_event`, because
`_SCREEN_BINDINGS` is already consulted before the generic Enter fallbacks and already suppresses
the generic Enter when a screen binds it. So `Enter → Sources` on screen 34 is one entry in the
table every other key goes through, and the footer names where it goes because the footer is drawn
from the same entry. The matching edge is added to the navigation map: `_navigate` refuses a target
the map does not declare, so a binding without the edge would be a key that silently does nothing —
the defect being fixed.

Which list owns a journey is answered by where it started, which is the operator's own phrasing: at
the end of a sequence, Enter returns to the first screen of that section so the next one can begin.
For the Source journey that is Sources. Screen 34 keeps its declared route to Candidates as well;
the sync genuinely produces them.

The Candidate promotion half is answered differently, and deliberately. Screen 45's Enter still
goes on to Registry: a promotion's product outcome is a change to the registry, and `QA-027` cites
that behaviour as the correct pattern. What was missing is that Registry Maintainer had no route
back to Candidates, so the next promotion began with an Esc for every screen of the last one. It
now binds `c Candidates`.

Consequence: this shares `QA-033`'s mechanism from the successful side — a finished thing leaves
for the list that owns it — without merging the two, because a run that stopped and a run that
completed say different things on the way out.

## D-211 — A form is emptied on the way in, never on the way out

Date: 2026-09-09 · Increment: CP-19 step 4, QA-028 · Status: accepted

Adding a second Source opened screen 31a still holding the first Source's alias, URL and branch, and
nothing on the screen said whether confirming would edit that subscription or create another. The
draft lives in `ConsumerUiState` and was never reset — which is also the mechanism `QA-018`/`D-184`
depends on, because a refused preparation returns to the form with everything still typed in it
rather than making somebody retype a whole form to fix one field.

The two requirements look identical from the screen and are opposites, so the distinction is drawn
where the two paths genuinely differ: direction. `_navigate` is forward navigation and empties the
draft the entered form owns; `_declined_preparation` and `_back` walk the session history and touch
no draft at all. Nothing needs to remember which case it is in, because the case is which function
ran.

Only the entered form's draft is emptied. Each form owns exactly one, and opening Add Source is not
a reason to discard a half-typed Add Registry. `_FORM_DRAFTS` maps a form screen to the one function
that empties its own draft, so a form added without an entry here keeps the old defect visibly
rather than silently clearing something else.

Repository Scan is included even though `QA-028` names only the three add/init forms: it carries a
draft through the same reducer and would have shown the same defect on its second use.

The finding's second half — not knowing whether confirming replaces or adds — is answered in words
as well as by the empty form: both add forms now say they add another one and change nothing already
connected. Initialize Registry does not, because it does not have that ambiguity; there is one
registry in a project.

## D-212 — The prompt is placed by the layout kernel, not by each screen

Date: 2026-09-09 · Increment: CP-19 step 5, QA-029 · Status: accepted

`Press Enter to synchronize.` was the ninth line of an undifferentiated block on screen 33, so the
one sentence addressed to the operator had to be found by reading everything above it. The operator
asked for the general rule rather than one more line on one screen: "powinno być więcej pustych
linii pomiędzy wierszami tekstu".

The rule is: the facts, one blank line, then the single line saying what a key press will do, and
nothing after it. It is stated once in `aart_cli/tui_layout.py`, the pure layout kernel that
already owns what is decidable without a terminal, and applied at the two seams every screen passes
through rather than screen by screen. `separate` joins blocks with exactly one blank line and drops
a block that turned out to be empty — the thing an ad-hoc `("", *notice)` gets wrong, which is how a
form with no rows on it grew a double blank. `action_prompt` composes the facts with the prompt.

A prompt is recognised from the line itself — a sentence naming a key — rather than from a list of
sentences somebody has to remember to extend, so `is_action_prompt` holds a screen written later to
the same rule. That recogniser is what lets `CanonicalScreenSource.lines` lift whatever prompt a
screen wrote and re-place it last: a review's notice is the plan the reader is being asked about, so
it belongs above the ask, where the old `(*body, "", *notice)` put it below.

Four review prompts were reworded because they said "below" about a plan that is now above them.
"Review the run below, then press Enter to start it." became "Press Enter to start this run.", which
is also shorter — the review is the screen, and it does not need to announce itself.

`B-048` (refusal lines are not wrapped) stays separate. Wrapping is a width decision and this is an
ordering decision; nothing here needed the wrap to hold, and doing both at once would have made
neither testable on its own.

## D-213 — A list with a header puts the header on the same grid as its rows

Date: 2026-09-09 · Increment: CP-19 step 6, QA-030 · Status: accepted

Screen 35 drew a hand-spaced header string and then formatted each row with fixed `:<18`/`:<24`
widths. A name wider than its literal pushed every later column right, so the header stayed aligned
while the rows underneath it did not: the table's columns could no longer be read down.

The header is now a row of the same grid, and `tui_layout.columns` lays all of them out together.
That makes the alignment a property of the layout rather than of two numbers agreeing with a string
literal, and it is why the header could drift in the first place. The cursor mark is its own column
for the same reason: it was previously two characters spent inside the status column's padding.

Truncation is the trade the operator asked for — "powinno najwyżej ucinać nazwy, ale jak się
najedzie kursorem, to pod spodem jest całość" — and it is only honest with the second half. The row
under the cursor is repeated in full in a `field_block` below the list, so nothing the grid cut is
actually hidden. The verbose per-row detail line was folded into that block: a detail line under
every row was itself part of the density being reported, and the focused row is the one anybody is
reading.

Screen 47's selectable rows are the same table without a header and were ragged for the same
reason, so they were moved onto the grid too. The other Maintainer lists are label/indent blocks
rather than tables and were left alone — putting them on a grid would be a redesign, not this fix.

`B-107` recorded that the kernel's width arithmetic was unheld by its own tests. This slice states
the claims it depends on — a bounded row, a cut cell, and a column whose position is the same on
every row including the header — as a property over generated names rather than assuming them.

## D-214 — Git diagnoses an exact Registry snapshot refusal; it does not replace it

Date: 2026-09-09 · Increment: CP-19 step 7, QA-031/B-100 · Status: accepted

The promotion guard remains equality between the local Registry snapshot and the synchronized
approved snapshot. Git evidence cannot make unequal bytes acceptable: ignored files, filters and
repository configuration make Git cleanliness a different statement from AART's registry model.

Git instead answers the operator's next question after equality has refused. The configured IO seam
observes the repository top level, normalized configured origin, worktree status, HEAD and merge
base and passes one typed cause into the pure application seam. A clean descendant is unpublished
Registry work, a clean ancestor is a stale checkout, changes at the approved HEAD are uncommitted
drift and a different origin/top level is the wrong workspace. Missing or divergent Git evidence
falls back to an honest unknown mismatch; observation failure never weakens or replaces the refusal.

The unpublished recovery follows Product Specification 165.27/165.28 in product order: complete Git
review and merge, update the local checkout to the published branch, then synchronize the Registry
connection before reviewing another promotion. It does not print a command and does not tell the
operator to restore intentional work. The other states omit steps that do not apply.

Four tests create those states in real temporary repositories and drive the configured promotion
seam. Removing the context passed at that seam turns all four red, proving the diagnosis is on the
shipped path rather than a helper tested beside it.

## D-215 — Workflow progress and Back share declared navigation routes

Date: 2026-09-09 · Increment: CP-19 step 11, QA-036/QA-037/B-103 · Status: accepted

A renderer-local breadcrumb would be another navigation description capable of drifting from the
reducer. Instead the application declares the multi-screen routes and checks every adjacent pair
against `navigation_targets` whenever it projects progress. The current `ConsumerSession.history`
says which steps were actually visited; the current screen and the remaining route supply `current`
and `upcoming`. The renderer contributes only compact labels, status glyphs and bounded line layout.

Optional branches are omitted from the canonical trail rather than marked complete when they were
skipped. The route still names the stable stages common to each job. Owning lists show no progress:
the workflow begins only after navigation has left its first screen.

The same route membership decides Back context. Focus survives only when the current and previous
screens are stages of one workflow, so every Candidate-promotion reverse edge remains about the
same Candidate. A normal Activity detail returning to its list still clears focus as before. This
fixes the lost-subject defect without turning `focus` into global sticky state.

## D-216 — TUI hierarchy is a small shared vocabulary, not per-screen punctuation

Date: 2026-09-09 · Increment: CP-19 step 12, QA-035/QA-038/QA-040/QA-041/QA-042/B-104 · Status: accepted

The layout kernel now names a single restrained horizontal rule, a section bounded by that rule and
cards separated by exactly one blank line. These are deliberately small: they state grouping and
do not introduce a second widget system or terminal-dependent drawing policy.

Dashboard puts the selected destination's explanation between the shared rules and separates recent
activity from its counters. Registries renders Add Registry and each configured item as a card;
only the card head receives the cursor, from the same stable row identity actions use. Help lists
one key or related pair per line. The footer begins at the same rule and packs contextual then global
bindings into adjacent `[Key] Action` lines bounded to the content measure, without the repeated
`Keys here` and `Keys always` labels that made one footer look like two unrelated regions.

The renderer still receives typed views and key bindings; none of these primitives interprets a key,
loads state or invents an action. Five independent mutations prove each visible grouping/focus claim
is held rather than merely appearing in one snapshot.

## D-217 — Promotion mode consequences belong to the domain and every review shows both choices

Date: 2026-09-09 · Increment: CP-19 step 13, QA-039/B-105 · Status: accepted

`PromotionMode` changes more than a label. Vendored makes the Registry own the canonical manifest
and declared payload, keeps installation independent of upstream disappearance and treats upstream
as provenance for later checks. Referenced stores a pinned source revision rather than payload,
makes installation depend on upstream availability and is the weaker mode policy may reject.
Those are Product Specification 75/80/164.7 semantics, so `promotion_mode_consequences` owns them
beside the enum rather than a renderer duplicating policy prose.

Promotion Review projects every enum member as a typed choice with its selected state. The renderer
therefore shows both consequences before confirmation, marks Vendored as the enterprise default and
keeps the active value explicit while `m` toggles it. The key label is `Toggle mode`, which names
the event instead of presenting the current mode as though it were an action.

## D-218 — Screen 21 contains Registry connections, and Registry actions own the visible row

Date: 2026-09-09 · Increment: CP-19 step 14, QA-043/B-106 · Status: accepted

Product Specification 161.7 assigns Marketplace availability to Registry connections. Authoring
Sources have their own Maintainer surface and are not alternate Registry rows. Screen 21 therefore
projects only `registry-git` configuration entries; it does not invent a Source detail route or
advertise a Registry-only action on a different domain. Filtering uses `continue`, not `break`, so
a Source ordered before a Registry cannot hide the Registry that follows it.

Registry Sync is also a row-owned request. Both its enabled state and its command subject derive
from `current_row`, never a stale `focus` retained from the screen that opened Registries. This
keeps the visible cursor, advertised action and eventual sync target on one stable identity while
leaving Source synchronization and its domain untouched.

## D-219 — The second operator batch is CP-20 and every progress surface tracks it

Date: 2026-09-09 · Increment: CP-20 planning, QA-044–QA-052 · Status: accepted

The findings are one coherent acceptance slice: clearer state subjects and navigation are needed
to interpret the test, Registry disconnection and credential input close missing TUI lifecycle
actions, and a disposable lab plus a separately bounded application reset make each observation
reproducible. They therefore become CP-20 rather than being appended to the already committed
CP-19 implementation.

Root `TODO.md` owns the operator observations, the CP-20 slice owns execution/evidence,
`docs/refactor/NEXT.md` owns the next action, `MIGRATION_STATUS.md` owns the durable checkpoint and
`docs/refactor/plan.json` owns machine-readable progress. CP-19 is closed because its implementation
is complete and committed and its full quality gate passed. B-108 is retained as a named
test-isolation finding under CP-20's final integration step rather than being mistaken for missing
CP-19 product behavior or silently erased.

## D-220 — Fast mode stops only for a decision, and every visible subject stays product-owned

Date: 2026-09-09 · Increment: CP-20 step 2, QA-044–QA-048 · Status: accepted

Automatic inspection remains part of the canonical immutable installation plan, but Fast mode no
longer opens its projection as a mandatory page when the operator can neither answer nor choose
anything there. The next stop is Required Inputs, Remediation or Ready. Success is terminal for the
wizard rather than a new navigation trap: Enter on Done returns directly to Marketplace while the
installed and receipt routes remain explicit.

The same product-language rule applies to state identity. Registry Maintainer labels synchronized
connected content separately from the current project's local Registry workspace and offers
Initialize Registry without an internal screen number. Doctor repair derives its subject from the
visible repairable row, never the route that opened Doctor. Shared section composition owns one
blank line inside each rule, and Settings owns blank lines between semantic groups.

## D-221 — Disconnect removes one reviewed Registry connection, not what it delivered

Date: 2026-09-09 · Increment: CP-20 step 3, QA-050 · Status: accepted

Registry disconnect is a row-owned TUI action over an exact configured source identity. Its review
names alias, origin and ref, and confirmation supplies that reviewed source as an expected value to
the same configuration/source-store transaction used by the CLI. If the alias was repointed after
review, confirmation refuses rather than removing the replacement.

The transaction removes only the connection and its AART-managed synchronized snapshot, clearing
the default alias when necessary. Installed artifacts and receipts remain because 161.7 makes a
Registry connection Marketplace authority, not ownership of already installed state.

## D-222 — Manual acceptance owns a fresh local Git ecosystem per run

Date: 2026-09-09 · Increment: CP-20 steps 4–5, QA-049/QA-051 · Status: accepted

The default manual-test command builds an isolated lab under one explicit root: separate maintainer
and consumer HOME/XDG trees, a clean consumer project, three new working repositories, three local
bare remotes and one unique `manual/<run-id>` branch shared by that run. A marker binds the exact
absolute root and run identity; reset refuses an unmarked or mismatched directory and deletes only
that lab. Setup resets an earlier marked lab before creating a new identity. It exports nothing to
the calling shell and never resets or force-pushes a shared branch. GitHub-specific tests use fresh
clones and the same unique branch namespace; remote cleanup remains a separate reviewed operation.

The Registry already publishes a Skill and an MCP declaring required secret input `dummy-token`.
Installation plans only an isolated provider reference; the provider owns value entry, and the MCP
reports only whether its environment variable exists. No reusable credential value enters a repo,
plan, receipt, frame or log.

## D-223 — Factory reset is an exact AART-owned deletion plan with two textual confirmations

Date: 2026-09-09 · Increment: CP-20 step 6, QA-052 · Status: accepted

`aart-cli reset` is deliberately CLI-only. A pure planner derives the exact user configuration file,
its lock, and AART data/cache roots from resolved platform paths, deduplicates nested Darwin paths,
requires every target to remain inside the supplied home with an AART-specific suffix, and binds the
review to a SHA-256 digest. The command prints those targets and requires the literal phrases
`RESET AART` and `DELETE AART STATE` before any deletion.

Execution validates the whole target set first, refuses target symlinks and symlink ancestors, and
then removes only those exact files/directories. Projects, harness placements, unrelated files and
credentials owned by provider tools are outside the plan. EOF or interruption cancels without
mutation; no session-global environment variable is created or reused.

## D-224 — The launch directory is frame chrome, resolved at composition and carried on the state

Date: 2026-09-10 · Increment: QA-053 · Status: accepted

An operator cannot tell from a screen which directory the session is rooted in, and that directory
is what a project-scope install and a local Registry edit act on. The directory is therefore
context for everything a screen offers, not a fact one screen reports, so it is drawn as header
chrome on every frame rather than added to the screens that happen to mention paths.

It is resolved once in `tui.launch_workspace`, beside the composition whose `project_root` it must
agree with, and travels on `ConsumerUiState.workspace` as a string already written for a reader.
A frame that called `os.getcwd()` itself would be a draw touching the filesystem (D-051), and a
second resolution could name a different directory than the one the actions work in.

`tui_layout.abbreviate_path` writes home as `~` and, when the path will not fit, drops leading
segments behind `…/` instead of ellipsizing the end: a directory is identified by its tail, so
truncating the end would spend the line on the part every checkout shares and drop the only part
that answers the question the line exists for. An empty workspace prints no line, which keeps every
existing frame and its tests unchanged.

## D-225 — The manual lab has two shapes, and the maintainer-first one starts with an empty Registry

Date: 2026-09-10 · Increment: QA-054 · Status: accepted

`make manual-test-setup` publishes both fixtures so consumer testing is not blocked on publication
(QA-051). That is the right default for the consumer half and the wrong one for the Maintainer half:
Initialize Registry, Add Source, Sync, Candidates, validation, promotion and commit have all already
been performed by the setup script, so an operator walking those screens is reading a result rather
than producing one, and a screen that failed to produce it would look identical.

`make manual-test-setup-empty` therefore builds the same ecosystem with the Registry repository
holding one commit and nothing AART owns. Screen 46 then reports that the current project is not a
Registry and offers Initialize, which is where a maintainer walkthrough has to begin. The author
repositories are still published, because an author publishes independently of any registry and the
run needs something to discover.

The walkthrough is a second document rather than a rewrite of `END_TO_END_ACCEPTANCE.md`: that
procedure tests commands and GitHub integration and remains valid for what it covers. The new one
tests the screens. It names the single `git push` explicitly rather than hiding it, because the TUI
never pushes or merges by design (161.7), and a walkthrough that implied otherwise would report that
invariant as a missing feature.

## D-226 — Manual acceptance is two parallel routes, one per surface

Date: 2026-09-10 · Increment: QA-054/QA-056/QA-057 · Status: accepted

`END_TO_END_ACCEPTANCE.md` mixed both surfaces: CLI-and-GitHub setup for three stages, TUI
walkthroughs in two more, and a stage 5 that told the operator to leave the CLI because deriving
promotion evidence by hand would replace it with arbitrary digests. A procedure that switches
surface mid-journey tests neither one completely.

It is now two documents over one lab. `TUI_MANUAL_WALKTHROUGH.md` walks the screens;
`END_TO_END_ACCEPTANCE.md` keeps its path — every existing reference stays valid — and is rewritten
as the command-line route. Each covers the whole journey on its own surface, in two acts, and names
the boundaries it cannot cross rather than stepping over them.

The CLI route reaches the Registry through `registry vendor` rather than `registry promote`, because
promote requires validation and policy digests no command emits (QA-056). Vendoring needs no
external evidence: the Registry takes ownership of the bytes, which is a different and
self-contained claim. The gap is recorded rather than papered over, and the walkthrough tells the
operator not to fabricate a digest to get past it.

`make manual-test-shell-<role>` exists because the CLI route otherwise required exporting four
variables per command (QA-057), and a mistyped HOME is the one failure the lab exists to prevent.

## D-227 — A published Candidate record and the Candidate under review are two live records

Date: 2026-09-10 · Increment: QA-062 · Status: accepted

`reconcile_source_scan` kept one live record per manifest and superseded it whenever the source
moved. Once a version is published, the Sync after it records that manifest's Candidate as
`promoted`, and `supersede_candidate` refuses to move a promoted Candidate — deliberately, because
the registry, not the candidate history, is the authority on what was published. So the ordinary
next event, an author editing the payload without bumping the version, met a domain refusal raised
as a `ValueError` that no boundary catches.

Making the scan skip the supersession was not enough on its own: the promoted record then stayed
current alongside the new one and the following Sync refused with "candidate history contains
multiple current records for one manifest". The two records are not rivals for one slot; they answer
different questions. The promoted one says what the registry contains. The other says what is under
review against it.

So the history now indexes them separately. A promoted record is never superseded and never counted
as the Candidate under review; the record under review is the only one a scan moves. A new Candidate
names whichever of the two it descends from, so a conflict still points at the record it collides
with. Nothing else changes: the answer to an edit at a published version remains the
`registry-version-immutable` finding that already existed, now reachable instead of pre-empted by a
crash. The Collection path enforced the same rule with a bare `replace`, which did not raise and so
quietly rewrote a published record; it carries the same guard.

## D-228 — AART pushes a reviewed registry commit, and never to the default branch

Date: 2026-09-10 · Increment: QA-082 · Status: reinstated and extended for TUI by D-312

164.7 used to end "AART may create the local registry commit but does not push it", and `QA-082`
was recorded as needing a Product Specification decision before anything could be built. The
product owner made that decision on 2026-09-10 and the section now says so: AART pushes.

The reason the old rule existed was that publication must not become approval. Refusing to push at
all was one way to guarantee that, and it was the wrong one — it bought the guarantee by making the
operator leave the surface to run `git push` by hand, immediately after AART had reviewed, validated
and committed exactly those bytes. Nothing about that detour is a decision; it is the same bytes
moved by a different tool.

The guarantee is now carried by the branch instead. A maintainer configures which remote branch a
registry publishes to and may choose any branch but the registry's default one. A push to the
default branch, a merge into it and a fast-forward of it are outside what AART does: refused here,
by name, rather than left to the forge's branch protection to catch — protection is somebody else's
configuration and is exactly the kind of thing that is absent on the day it matters. A consumer
subscribing to a registry reads its default branch, so what a consumer can install is still what a
person merged, never what a maintainer published.

`QA-055`'s open question and `QA-082`'s blocked note are both settled by this.

## D-229 — The terminal is lent to a credential prompt, not taken from it

Date: 2026-09-10 · Increment: QA-081 · Status: accepted

`MacOsKeychainProvider.store` runs `security add-generic-password -w` with no value on argv, so the
provider prompts and this process never learns the secret. That is the invariant (161.8/161.9,
INV-206/INV-207) and it is not what broke. What broke is that the prompt is a conversation on a
terminal curses was still drawing on: the operator read `[q] Quitpassword data for new item:` and
had nowhere to answer it.

Two shapes were available. Bring entry into the TUI — draw a masked field, read the keystrokes, hand
the value to the provider — which would work and would make AART hold the secret, discarding the
invariant to fix a drawing fault. Or lend the terminal for the length of the prompt. The second
keeps the invariant and is smaller.

So `CredentialEffectInterpreter` takes an optional `terminal_handover` and wraps `provider.store` in
it — only that call. Reading and removing a credential are AART's own work and say nothing to
anybody, so they never disturb the screen. `_CursesHandover` is the adapter: `def_prog_mode` and
`endwin` on the way in, `reset_prog_mode` and a full repaint on the way out, in a `finally` so a
provider that raises still gives the terminal back. It is composed unbound, and the curses runner is
what binds a screen to it, so the text terminal and the CLI — which have no drawn screen — keep
prompting exactly as they did and need no loan to do it.

The loan travels beside `interactive_credentials`, which already marks the one route where a person
is present, so no new route was opened.

## D-230 — A manifest that will not compile is reported beside the scan, not stored as a Candidate

Date: 2026-09-10 · Increment: QA-063 · Status: accepted

Measured first: with `good/aart.json` at `1.0.0` and `bad/aart.json` at `not-a-version`,
`compile_author_snapshot` returned `Err` and the healthy artifact was discarded with it. The abort
was real, and the diagnostic already carried `location.path='bad/aart.json'` — the path was being
dropped on the way to the screen, not missing from the evidence.

So the compile step now answers with both halves. `compile_author_manifests` judges each manifest on
its own merits and returns `(artifacts, refusals)`, a `ManifestRefusal` holding the manifest's path
beside its diagnostics. A fault in the tree itself — an uncanonical or duplicated path — still
refuses whole, because no single manifest owns it. `compile_author_snapshot` became a strict wrapper
that turns any refusal back into `Err`, so adoption and publication keep refusing whole; only
`compile_author_source`, the watching boundary, tolerates.

The finding asked for the malformed manifest to appear as an `invalid` Candidate. It does not, and
that is deliberate. A Candidate is a record the Sync persists and later reconciles: `SourceScan`
carries a `manifest_count` invariant, and `serialize_source_scan`/`parse_source_scan` round-trip
under an assertion the Sync makes on every run. Giving a refusal a Candidate row means a schema bump
to Candidate history for a record that can never be promoted, validated or published — it has no
compiled artifact behind it. A refusal is therefore what it is: an observation about this scan,
carried on `SourceSyncExecutionResult`, projected onto `MaintainerSourceSyncResultView` as
`(path, reason)` pairs, and rendered under `Could not read N manifests:` with the path on the line.
Nothing persists it, and the next Sync re-derives it from the tree.

What the operator asked for is met either way: the neighbours scan, and the message names the file.
The count still adds up, because `manifest_count` counts refusals alongside candidate states — a
manifest that was seen and not compiled is still a manifest that was seen.

## D-231 — An empty `compatibility.harnesses` means unconstrained, not "nowhere"

Date: 2026-09-10 · Increment: QA-078 · Status: accepted; **implemented 2026-09-11, see `D-241`**

`QA-078` is a truthfulness defect and it was measured to the line. `evaluate_compatibility`
(`aart_cli/compiler/graph.py:791`) answers Artifact Details from the manifest's declared
`compatibility.profiles`; `_deliveries` in `aart_cli/io/artifact_placement.py` answers the
install plan from the request alone and has never read the manifest. So a Skill that declares
`claude` reports three harnesses unsupported on one screen and is installed to all four on the next.
Both screens are internally consistent; they are consistent with different sources.

The rule that closes it needs one prior decision, because the schema cannot distinguish two cases.
`compatibility.harnesses` is optional and parsed with `allow_empty=True` (`native_schema.py`), so an
absent block and an explicit `[]` both arrive as `()`. They must therefore mean the same thing, and
the only safe meaning is **unconstrained**: an author who wrote nothing did not say "nowhere". The
opposite reading was tried and refused every artifact in the fixture registry, including
`company/mcp/notes@1.0.0`, which carries no `compatibility` block at all. Narrowing applies only
against a non-empty declaration; an undeclared harness a person typed stays a refusal by name and one
the build merely measured stays skippable, which is the existing `_skippable(profile, requested=...)`
asymmetry and is not disturbed.

The narrowing itself is **not landed**, deliberately. Applied inside `placement_for` it works — the
targeted tests pass and the shell reaches `SUCCESS` and delivers — but the installation receipt then
records the narrowed harness set while the host it is reconciled against still carries every measured
one, and `configured_consumer_completion` refuses with `configured-setup-invalid: setup requires one
exact configured installation receipt`. The marker is never written. That is the right refusal: the
narrowing belongs where the offer is made, not inside the placement that serves it, and the offer is
the consumer setup and remediation path that step 3 is rebuilding. Landing it under step 3 also
settles `QA-080`, since a plan for one harness cannot list "configure harness" three times.

Two facts to carry forward: several fixtures encode the defect rather than merely tolerate it —
`measured_host_profiles_test.py` asserts a `["claude"]`-declaring Skill is delivered to three
harnesses — and `git_backed_runtime_e2e_test.py` requests `claude` from an artifact that never
declares it, so both need correcting with the fix and neither is a regression when they change.

## D-232 — Validation Details is an optional view inside one Candidate review journey

Date: 2026-09-10 · Increment: QA-073/QA-074 · Status: accepted

Validation Details is not a required progress stage: a maintainer may continue from Validation
straight to Policy with `p`, so adding screen 39 to the progress route would make an optional
inspection look mandatory. Candidate Lifecycle, Provenance and Version Conflict are likewise views
of the Candidate rather than promotion stages. They are nevertheless part of the same Candidate
review journey. The navigation boundary therefore keeps all four out of progress chrome while a
separate finite table declares their direct and nested reverse edges as subject-preserving.

The subject changes representation inside that journey. Candidate Diff consumes a bare Candidate
ID; selecting a Validation row changes focus to the composite `candidate:check` identity that
Validation Details needs. Back cannot preserve that string literally when it returns to Diff. The
reducer now canonicalizes a parsed validation row to its Candidate ID only when the target screen
consumes a bare Candidate, and continues to clear focus when Back leaves the workflow. This is a
navigation-state rule, not a renderer repair, so an unavailable projection still remains honest
when the Candidate truly cannot be resolved.

Enter on Validation Details continues to Policy Review. It reuses the composed validation evidence
already on the screen and causes no validation, policy, promotion or IO effect. Validation retains
`p` as the optional direct shortcut, labelled `Policy` rather than the false `Promote`; the actual
promotion remains behind its later explicit review and confirmation screens.

## D-232 — A rule is a separator between regions, never a border around one

Date: 2026-09-10 · Increment: QA-065/QA-067 · Status: accepted

The operator's word for the screens was *"wolna amerykanka"*: every screen composed its own
spacing, sections and footer position, so the same kind of thing sat at a different height
depending on which screen had been written when. Two findings came out of that one cause. `QA-067`
asked for a skeleton; `QA-065` reported its most visible symptom, a rule followed immediately by
another rule — an empty section drawn as though it had content.

Both are settled by deciding what a rule *is*. `section()` treated it as a border: it wrapped a
region in a rule above and a rule below, so two adjacent regions produced two adjacent rules and an
empty one still produced its pair. `screen_frame` treats it as a separator drawn between two
regions that both have something to say. Empty regions are dropped before any rule is placed, so a
section with nothing in it takes its boundary with it and the doubled rule cannot be constructed.
The blank line either side of every rule comes from the same place, which is why text no longer
touches a boundary anywhere rather than on the screens somebody remembered.

The footer is passed separately rather than as the last region. Every other region may turn out
empty; the keys may not, because a screen with no documented way out is the first-run trap the
legend exists to remove (`B-077`).

## D-233 — The cursor description is what `[v]` toggles

Date: 2026-09-10 · Increment: QA-070/QA-064 · Status: accepted

`QA-070` asked for the per-row explanations to be switchable rather than permanent. `QA-064`
reported that `[v] Fast / Verbose` did nothing. They are the same key and the same fix: `v` already
moved `PresentationProfile` between Fast and Verbose, but nothing on the screens the operator
walked read that profile, so the key was honest in the state and invisible on the screen.

Binding the skeleton's second section to the profile makes one key mean one thing everywhere: Fast
is the screen without descriptions, Verbose is the screen with them. Nothing new was added to the
key legend, and the label it already carried became true.

Fast is the default, so the descriptions are off until asked for. That is the direction the finding
wanted — the complaint was that they were always present — and it also removes a permanent section
from every screen that has describable rows.

## D-234 — The terminal places the footer; the frame does not know how tall the terminal is

Date: 2026-09-10 · Increment: QA-068 · Status: accepted

The legend used to float directly under the body with the rest of the terminal blank beneath it, so
on a short screen the keys landed at whatever height the body ended (`QA-068`). The curses adapter
did pin one row to the bottom, which was enough while the legend was one line and stopped being
enough the moment it became a block.

Anchoring could have been done by giving `frame` the terminal height, and was not. A frame that
knows how tall the terminal is has to be re-composed on every resize and can no longer be asserted
against as a value. Instead `screen_frame` composes a frame of whatever length it needs,
`footer_start` reads back where the footer begins — the last rule, which is the footer's own
boundary by construction — and `anchor` inserts blank rows above it for a terminal of a given
height. The adapter calls `anchor` with its real height and paints. It only ever adds rows; a frame
taller than the terminal is clipped in the body and keeps the legend whole, because clipping is a
decision about what to drop and that belongs to the thing that ran out of room.

`footer_start` answers with the last line rather than "no footer" for a frame with no rule at all.
The alternative reading would let a body long enough to fill the terminal clip the only documented
exit off the screen, which is `B-077` re-opened.

## D-235 — The launch directory is the last fact before the keys, not the second line of the title

Date: 2026-09-10 · Increment: QA-066/QA-069 · Status: accepted, revises `D-224`

`D-224` put the launch directory directly under the heading with no blank between them, reasoning
that the directory is part of naming where the reader is rather than something the body reports.
The operator lived with it and revised themselves twice in one run: first that the two lines ran
together and needed separating (`QA-066`), then that the directory should leave the header entirely
and sit in the footer above the keys (`QA-069`).

Taken together they are one decision, and `QA-069` is the later and more specific half, so it wins:
the top line carries only the trail, and `working at <path>` is a region of its own immediately
before the key legend. `QA-066`'s complaint is answered by the move rather than by the blank line it
asked for -- there is no longer a second header line to run together with the first.

`D-224`'s reasoning survives the reversal. The directory is still frame chrome that every screen
carries rather than a line a screen remembers to print; only its place changed. Putting it beside
the keys also groups the two things that are true of the session rather than of the view, which is
why the skeleton's own rule is enough to separate it and nothing new had to be invented.

## D-236 — A nested title is the trail the reader walked, with each place named once

Date: 2026-09-10 · Increment: QA-071/QA-083 · Status: accepted

`QA-071` asks a nested view to name its parent; `QA-083` asks it to stop repeating "Maintainer".
They produce one scheme or an inconsistent pair, so they were settled together.

The trail is built from the session's own history rather than from the declared navigation graph.
`ConsumerSession.advance` pushes the screen being left and `back` pops it, so the stack *is* the
ancestor chain, and it names where the reader actually came from. The graph could not do that
without guessing: several screens declare more than one parent -- Review Selection is reachable from
Marketplace, Artifact Details, Collection Preview and Collection Customize -- and a breadcrumb that
picked one would be wrong for three of the four journeys.

Two places are named differently, in opposite directions for the same reason. The home Dashboard
contributes no step, because `AART` already names it and `AART / Dashboard / Marketplace` says home
twice. A dashboard passed *through* drops the word, because a dashboard inside a trail is the place
it is the dashboard of. That is what turns `AART / Maintainer Dashboard / Sources` into
`AART / Maintainer / Sources`, and it is why "Maintainer" is said once however deep the view goes.
A dashboard the reader is standing on keeps its full name, because there it is the view rather than
a step towards one.

The `QA-033` suffix stays last: "did not run" qualifies the whole trail, not its final segment.

## D-237 — Returning to a place already stood in is a return, not a step deeper

Date: 2026-09-10 · Increment: QA-072 · Status: accepted

`QA-027` gave every finished journey a forward exit: one key that lands on the list the next piece
of work starts from, instead of an Esc for each screen just walked. It left the stack alone, so the
list arrived on it a second time and Esc walked straight back into the wizard that had already run.
The operator hit it twice, from Initialize Registry and from an install, and reported it as one
fault (`QA-072`).

`ConsumerSession.navigate` now rewinds when the target is already in history, rather than pushing.
Rewinding drops exactly the screens walked since that place and nothing else, so the stack stays a
record of where the reader still *is* rather than of everywhere they have been. It needs no list of
which journeys are "finished": a sequence that ends by returning somewhere is finished by the act of
returning, and a sequence that ends somewhere new is not, so the rule reads the same in both cases.

The second half of the finding — Esc from a list reaches the dashboard that owns it — is a separate
rule because it is true even where nothing was completed. A list is a place the reader goes *to*
from a dashboard, so leaving it means "done looking at this", however they arrived; Candidates is
reachable sideways from the Registry screen and still answers to the Maintainer Dashboard. The
owner is read from the declared navigation, so a dashboard that gains a list gets this without a
second table to keep in step.

That redirect is guarded by "and the owner is on the stack". Leaving is a return, and a dashboard
nobody has been to is not somewhere to return to — without the guard, Esc from a stranded list would
invent a forward step into a screen the reader never opened.

One consequence worth naming: the heading reads the same stack (`D-236`), so this also removes the
trail that named a place twice. The two findings had one cause.

## D-238 — Remediation is a set of remedies, so an ordered sequence of steps is one remedy

Date: 2026-09-10 · Increment: QA-060 · Status: accepted

`QA-060`: Source Sync refused with `configure an enabled default registry, then review Source Sync
again` to an operator who had just initialized a Registry. Every word of it was true and none of it
was actionable, because the Registry they had made was not yet published to its branch and not yet
subscribed to, and the advice named neither. It is the same complaint as `QA-075` from the next
screen over, and it takes the same answer (`D-228`): name what turns a created Registry into a
connectable one, and name it before the step that depends on it.

Writing that as two remediation lines did not work, and the reason is a real property of the domain:
`Diagnostic.__post_init__` normalises `remediation` with `tuple(sorted(set(...)))`. Remediation is
a *set* of independent remedies — deduplicated and canonically ordered so that a receipt records the
same advice however it was assembled — not a script. Alphabetical order is therefore the only order
a multi-line remediation can have, and "configure…" sorts before "publish…", which is exactly
backwards from the order the operator must act in.

So a sequence of steps that must happen in order is one remedy, written as one line. The alternative
— teaching `Diagnostic` to preserve authored order — would trade a canonical form that receipts and
comparisons depend on for a formatting convenience, and every other caller in the tree treats
remediation as an unordered set. The constraint is recorded here because the next agent who wants
ordered advice will otherwise rediscover it the same way.

## D-239 — An unchanged Candidate re-derives Registry state, not review history

Date: 2026-09-10 · Increment: QA-076 · Status: accepted

`reconcile_source_scan` used Candidate identity as proof that nothing relevant changed. That is true
of the observed Source but not of the target Registry: an operator can promote and publish the exact
Candidate between two Source Syncs. Returning the prior record before consulting `approved` therefore
left the Candidates screen saying `New` while Marketplace could already install the same version.

An unchanged, nonterminal Candidate is now passed through the same exact Registry comparison as a
freshly derived Candidate. Promotion requires the approved coordinate, Candidate ID, input digest
and canonical/payload digest all to match; an approved coordinate containing different bytes stays
the existing `registry-version-immutable` refusal, and approved entries for other coordinates do
nothing. Product Specification 164.10 says Collections are Candidates too, so the same transition
and immutability rule applies to unchanged Collection Candidates rather than leaving the same defect
on a parallel path.

The refresh deliberately does not reassess `PROMOTED`, `SUPERSEDED`, `REJECTED` or
`SOURCE_REMOVED`. Those states carry terminal facts or durable review history, the candidate domain
refuses several of their transitions, and INV-239 explicitly requires an unchanged rejected
Candidate to remain rejected. Registry movement can update the derived state of current reviewable
work; it does not rewrite historical decisions. This preserves `QA-062`'s separation between the
published record and current work instead of weakening it.

## D-240 — Screen 45 becomes a form only when it is opened as one

Date: 2026-09-10 · Increment: CP-21 step 9 · Status: accepted

Screen 45 now carries two explicit effects in sequence (`D-228`): the local commit, and then a push
to a review branch the maintainer names. The second needs typed input, so the screen has a form in
it — but only after `p` opens it. Interpreting keys for that form from the moment the commit merely
*exists* made the screen swallow every key it did not recognise, `q` included, and a screen that
cannot be quit is not a misprint: the shell asks for the next key forever, which is how three
acceptance walks turned into a hang rather than a failed assertion.

The rule is that a form owns the keyboard only while it is open. `registry_publication_configuring`
already existed as the state saying so and the row source already consulted it; key interpretation
did not, and the two disagreeing is the whole defect. Once they agree, the swallow is correct where
it happens — `q` is a legal character in a branch name, so a reader typing `review/q` must not quit
— and absent where it does not.

The same increment fixes the mirror of `QA-058`. The committed screen tells the reader to press `p`
while the legend listed no such key. `QA-058` was a legend advertising a key that did nothing; this
is a key that did something and was advertised nowhere, and both leave the reader guessing, so the
binding is now derived from the same state that enables the key.

## D-241 — A setup step is owed for a harness the artifact reached, not for every harness present

Date: 2026-09-11 · Increment: QA-078/QA-079/QA-080 · Status: accepted

The no-picker conclusion below is superseded by D-249 (2026-09-14). Setup following recorded
delivery and refusing explicitly requested incompatible targets remain accepted.

`D-231` settled what an empty `compatibility.harnesses` means and then deliberately did not land
the narrowing, because applying it inside `placement_for` produced a receipt recording one harness
while the machine still carried four, and `configured_consumer_completion` refused with
`configured-setup-invalid: setup requires one exact configured installation receipt`. It expected
the answer to arrive with the consumer setup path that CP-21 step 3 was rebuilding. Step 3 turned
out to be the promotion path, so that host never existed and the deferral's premise expired.

The refusal was right and it was pointing at the second half of the same defect. Setup iterated
`host.profiles` — every harness this build measured — and asked the receipt store for evidence
about harnesses the install had never touched. That is also `QA-080` exactly: four rows reading
`configure harness (configuration mutation)`, one per measured harness, for an artifact installed
into one of them. The operator's question, *"jak mam skonfigurowac harness?? nie rozumiem"*, had no
answer because three of those rows were about nothing.

So the rule is: **a setup step is owed for a harness the artifact was actually installed into.**
`receipt_profiles` already says which those are, and says it from the recorded effects rather than
from anything the install was asked for, which is the same principle one layer down. With that in
place the narrowing lands where `D-231` said it belonged all along, and the receipt and the machine
stop disagreeing because they are no longer being asked the same question.

Narrowing itself is one point in `placement_for` rather than a check inside each of the four
per-profile loops, and it reuses the `_skippable` asymmetry instead of inventing a second one: a
harness this build merely measured is left out, a harness somebody typed is refused by name, and
the refusal names the supported set with the same formatter Artifact Details uses — that shared
`supported_label` is why the two screens can no longer word the same fact differently.

Two consequences worth naming. Several fixtures declared one harness while asserting delivery to
several, which is the defect written down as a test; where the file's own subject was the
measured-versus-requested asymmetry the declaration was incidental and removed, with a comment
saying where the narrowing is held instead. And `QA-079` is closed by explanation rather than by a
picker: the set is derived from the machine and the manifest together, so there is nothing left to
choose, and the review now names it and says so instead of leaving the operator to find out after
the install.

## D-242 — The launch directory is the footer's caption, flush on its rule

Date: 2026-09-11 · Increment: QA-086 · Status: accepted, revises `D-235`

`D-235` moved `working at <path>` out of the header and made it a region of its own immediately
before the key legend. That answered where it belongs relative to the *content* and got where it
belongs relative to the *terminal* wrong, which only shows on a screen shorter than the terminal.
`anchor` pads above the footer, the footer began at the last rule, and the directory sat above that
rule — so the padding landed between the directory and the keys. The operator saw the line floating
at the top of a gap of eight blank rows and drew what they wanted instead: *"chce zeby working at
bylo tu - to sie tyczy wszystkich widokow"*.

So the directory is not a section that happens to be last. It is the **footer's caption**: the
first line of the footer block, standing flush on the rule with no blank between them. Flushness is
the claim, not a nicety — a blank would read as a section that merely sits last, and touching the
rule is what says the line belongs to the block below it, next to the keys that act on it.

Three things follow from putting it inside the block rather than above it, and they are the reason
this is a better answer rather than a differently-shaped one. The terminal's padding lands above
the caption for free, because padding has always gone above the footer. A body long enough to be
clipped keeps the directory the way it keeps the keys, instead of losing the one line that says
which checkout the keys would act on. And the frame still tells the terminal where its own footer
starts, without being told: `screen_frame` leaves a blank above every rule except the one under a
caption, so `footer_start` reaches back over text touching the last rule and needs no new argument,
no row number and no knowledge of what a screen contains (`D-234` holds).

`D-235`'s reasoning survives again, unchanged and one step further: the directory is frame chrome
every screen carries rather than a line a screen remembers to print, and it is grouped with the
keys because both are true of the session rather than of the view. Only its place changed.

## D-243 — A screen says what each block contains; it has nowhere to say where a block goes

Date: 2026-09-11 · Increment: QA-087 · Status: accepted, extends `D-234`

`D-234` gave every screen one skeleton and `screen_frame` composed it. The operator walked the
result and found the skeleton real but filled differently by every screen — *"kazdy widok powinien
miec ta strukture … bo teraz co widok jest inaczej mam wrazenie"* — and asked for the structure to
live in the code: *"to powinno byc w kodzie zeby nie bylo zbyt wielu wyjatkow od reguly"*.

The hole was that `screen_frame(*regions, footer=…)` composed positionally. What a region *was*
lived at the call site and nowhere else, so a screen could pass its prose as the region the cursor
rows were supposed to occupy and nothing could notice. One composer, and still every screen
arranged differently.

So the skeleton is a type. `Frame` names the blocks — trail, actions, described, help, status,
context, keys — and **the field order is the layout**: `render` derives the arrangement from
`dataclasses.fields` rather than repeating it, so there is no second place that could disagree and
a block added later cannot land somewhere else by accident. Its claims are stated as properties
over generated frames rather than examples, because they are claims about every screen: blocks
drawn whole and in declared order, a rule only between two blocks that both spoke, text touching a
rule only under a caption, the footer block being the caption and everything after it, anchoring
inserting nothing but blanks, and the keys holding the bottom rows at any height.

The block the operator named is the seam between `actions` and `status`: **"nigdy akcja i menu do
wyboru nie powinno byc w jednym bloku z statusem widoku"**. A reader scanning for something to press
should not have to read prose to find it, and prose standing between two rows reads like a row. So
`ConsumerScreenSource.lines` — one undifferentiated body, which is the hole the prose kept falling
through — becomes `actions`, and everything that only reads has `description` and `status` to be
said in.

Naming the blocks is not yet enough, because a screen can still answer the wrong thing. The
enforcement is a test over every screen with an explicit list of the ones that still mix, so the
exceptions are named in one place and shrink on purpose rather than being rediscovered one manual
run at a time. Two consequences on the dashboards, both of which follow rather than being separate
choices: the first-run welcome panel and the installed counts are two answers to *what state is
this in*, so they are one `status` that picks between them instead of a panel that replaces the
body; and the `Navigation:` and `Maintainer navigation:` labels are gone, because a block whose
contents are the navigation does not need to announce that it is the navigation.

## D-244 — A screen with no rows has no actions block, and the row model says so

`QA-091`. `CP-22` moved each screen's prose out of the block its rows live in, screen by screen,
and the review and result screens were the last group left. They are also the group where the
distinction is not a judgement call at all: a result, a review and a refusal have nothing a cursor
can move over, so everything they draw is the state of the view by definition.

Naming them in a set would have worked and would have been wrong in the way the operator asked us
to stop being wrong — *"zeby nie bylo zbyt wielu wyjatkow od reguly"*. `ConsumerScreenSource.rows`
already answers the question the set would have encoded, so `actions` returns nothing when there
are no rows and `status` carries the body, the view's own statement and then the notice.

The consequence worth stating: a screen that gains rows tomorrow moves its body back into the
actions block without anyone editing a list, and a screen that loses them stops mixing without
anyone noticing it should. This extends `D-243`, which gave a screen somewhere to say what each
block contains; this says where a screen with nothing to act on puts everything else.

## D-245 — What an action left behind is a block, not a paragraph in somebody else's

`QA-093`. The notice — why a run was refused, or could not be prepared — had been composed into
whichever block the screen happened to have: into `actions` when the screen had rows, into `status`
when it did not (`D-244`). On Rebuild Registry that put *"the current project is not a Registry, so
there is nothing here to rebuild"* among the five stages the reader was choosing between, which is
the fault `QA-087` exists to prevent, reached from the other side.

The reason it kept landing somewhere wrong is that it answers a question the skeleton did not have.
It is not a row; it is not what the cursor points at; and it is not the state of the view, because
the view is fine and one finished run is not. So `Frame` gains a `notice` field between `described`
and `help`, and `ConsumerScreenSource` gains the method that fills it. `actions` and `status` each
lost a branch rather than gaining one.

Placement is after `described` rather than directly under the rows, although the operator's sketch
drew it higher: `described` annotates the row under the cursor, and a notice standing between them
separates a row from its own explanation. The operator asked for it *"between the actions block and
the view-status block"*, and this is the slot inside that range which leaves the rest of the
skeleton intact.

## D-246 — A view's status is a list of statements, and one place decides how they read

`QA-096`. Two findings from the same manual run, settled together because they are the same
question: the operator read a status block as a paragraph — three unrelated facts drawn as three
consecutive lines — and found the same block starting some statements with a capital and others
without: *"zdecyduj sie czy zaczynamy to z duzej litery czy z malej bo tu sa rozne"*.

Marking is `bulleted`, and what counts as one statement is the blank line, which is already how
every composed block in `tui_layout` says "different thing" (`separate`). Continuations are
indented under their own marker, so a wrapped sentence can never read as a second item, and
`bulleted` is idempotent in the only sense that matters: bulleting a list again does not change how
many items it has. The operator chose *"zawsze, nawet pojedyncze"* — a lone statement is a list of
one, so no screen has to decide which kind of block it is.

Case is `stated`, and the interesting part is where it is *not*. The split ran along where the text
came from: a view writes prose, a refused run carries a diagnostic, and diagnostics are lower-case
everywhere they are produced for reasons of their own — they are also read by machines and printed
by the command line. Settling it in the diagnostics would be settling it in the wrong place. So it
is settled at the boundary where words become a screen, and conservatively: only a statement's first
line, and only when it opens on a plain lower-case word. A line opening on a coordinate, a file name
or an alias is a name rather than a word, and names keep their case.

The consequence worth stating: a producer that runs two statements together now renders them as one
item with a continuation, which is visible rather than silent. `doctor_status`, the Registries empty
state, the Maintainer Dashboard counts and `_refusal` were each separated for that reason, and a
screen that forgets will look like a paragraph rather than silently reading as one.

## D-247 — A registry's row says which registry, and its description says where it has got to

`QA-098`. Registry Maintainer described what a Registry is and never said where this project's had
got to. The fix makes the registry a row, because everything else on that screen the cursor can
reach is one, and it carries the short commit beside the name: two checkouts of the same registry on
different branches or remotes are the same name and a different thing.

The description is the lifecycle rather than a definition -- repository, branch, remote branch, what
is unpushed -- and it carries two sentences the operator dictated, which are kept as named constants
because they are claims about how AART behaves rather than phrasing: a change only reaches
subscribers once the branch is pushed and AART will not push it for you, and a maintainer may
subscribe to a branch while everyone else subscribes to the repository's `main`.

The hard part was the remote. Whether a branch exists on a remote is a network question, and drawing
a frame does no I/O -- CP-22's whole point is that a renderer composes and never observes. So the
reader answers from refs the checkout already holds: `@{u}` for the tracking branch and
`rev-list --count @{u}..HEAD` for what is waiting, both local, read once with every other durable
observation in `io/maintainer_views`. What the screen reports is therefore this checkout's
*knowledge* of its remote, and `[u] Check upstream` is the key that refreshes it.

That distinction needs a name, or the screen invents facts it never observed.
`MaintainerPublicationState` has four: `UNOBSERVED` (no Git answered, or nobody has counted),
`UNPUBLISHED` (a commit exists and no remote knows the branch), `AHEAD` (the remote knows it and is
behind), `PUBLISHED` (the remote has everything). A detached `HEAD` names no branch anybody could
push, so it reports none rather than reporting the literal `HEAD` Git prints.

The registry's name comes from `aart-registry.json` through `parse_registry_manifest`, the one
parser the rest of the repository reads that file with. A half-written or invalid marker therefore
names nothing and the directory answers instead, rather than the screen naming something wrong.

## D-248 — Close CP-22 by operator decision and track the next manual findings in CP-23

Date: 2026-09-14 · Status: accepted · Authority: explicit product-owner instruction

The owner requested a new CP-23 task set and then explicitly requested closing CP-22. Mark CP-22
and step 16 done, retaining the historical `make quality` evidence on `d60bdd5`. This is an
administrative acceptance of the completed increment, not evidence of a newly run full suite or
an exhaustive successful manual retest. The concrete screens reported on 2026-09-14 are open
CP-23 tasks, including regressions/refinements of previously implemented behavior.

The bootstrap initialization stage-history enhancement remains noncritical backlog. The earlier
unfinished QA-098 sentence is no longer a pending clarification; only concrete later requirements
are scheduled. CP-23 is planned with no implementation claimed. The untracked operator notes and
existing manual lab remain untouched.

## D-249 — Explicit manual-run revisions define CP-23's product contract

Date: 2026-09-14 · Status: accepted, implementation pending · Authority: product owner

Update Product Specification §164.7 and add §167 so the next implementer does not have to choose
between the owner's request and older product prose. The TUI must offer no push capability; local
commit guidance leads to manual push, required review/merge, checkout update and Registry Sync.
This supersedes D-228's TUI push decision, not an independently supported CLI contract. Merely
pushing a review branch must not be called publication to default-branch consumers.

Eligibility and target selection are different facts: the first is derived, the second is user
intent. Skill installation must offer a picker for one or many eligible harnesses. This supersedes
D-241's no-picker conclusion while preserving setup driven by actual recorded delivery. Detected
but unselected incompatible harnesses must not become repair tasks.

Initially the Candidate identity summary and Marketplace description were planned as Fast-visible
exceptions; the owner's subsequent all-screen clarification supersedes these through D-250.
Candidate file diffs use `v`; the redundant Validation `p` shortcut is removed while Enter retains
policy review. Actions on Success, Artifact Details, Remediation and Credential Action must be
backed by real input handling and separated from status, preserving CP-22's frame contract.

The report that a committed Candidate remains New is a required reproduction and lifecycle fix,
not yet a diagnosed root cause. Keep durable local promotion distinct from consumer-visible
approval and preserve the exact Registry baseline. Every task includes behavior/negative evidence;
scoped mutation analysis and full gates precede an implemented/verified claim.

## D-250 — One Verbose rule across screens, and credential guidance at the point of entry

Date: 2026-09-14 · Status: accepted, implementation pending · Authority: product-owner follow-up

The owner requires every view to follow the agreed skeleton and `v` to reveal the current row's
description. Remove the initial CP-23 Fast-visible cursor-description exceptions in tasks 02/07
and §167; retain one shared gate rather than a new per-screen exception. Required input guidance,
blockers and material risks remain in Fast (§§152.4, 154.1); optional cursor detail cannot hide
information needed to make an informed decision or provide a credential.

Add CP-23 task 14 as a catalog-complete screen/state audit with repairs and a checked evidence
matrix. It must test real populated composition, both frontends, navigation and live key behavior,
not merely assert that every enum member renders an empty fixture. New screens must require test
coverage. No all-screen compliance is claimed before that work is complete.

Add task 13 for explicit credential purpose/acquisition help authored alongside SecretInput in
the source manifest, preserved in canonical artifact.json and approved Registry state, and shown
immediately before secure entry. `InputGuidance` and missing-acquisition validation warnings already
exist, so trace and repair the pipeline before inventing a schema. Preserve compatibility for old
manifests, explain missing guidance honestly, and make new authoring examples complete. A manually
issued credential need not have a self-service URL. Never fetch unapproved help or infer a real
credential value. Final quality/manual acceptance moves from task 13 to task 15.

The owner further clarified that normal in-TUI screens have **no skeleton exceptions**. Every
screen uses the shared frame, including forms, credential/MCP screens, help, errors and normal
modal states. Essential credential guidance belongs to the existing information block rather
than an exceptional inline layout. Shared optional regions do not create exceptions. A necessary
external credential/MCP fallback is a handoff outside TUI, with restoration of the standard frame
and session on return; it is not an alternative in-TUI renderer. Task 14 must reject bypasses and
exception allow-lists, not merely inventory and accept them.

## D-251 — Source onboarding returns the Source identity and preserves it through inspection

Date: 2026-09-14 · Status: implemented · Scope: CP-23 task 01

Successful Add Source returns the connected alias as its completion subject, instead of a
timestamp that cannot identify a Source row. Its discovery guidance occupies the existing action
notice block; Sources retains its actual `[s] Sync` binding. Source Sync creates/refreshes
Candidates, including upstream versions; it neither promotes them nor updates installations.
Connection still acquires and validates an authoring snapshot using the existing transaction,
but creates no Candidate history until explicit Source Sync. No second discovery path is added.

The shared row loader first preserves a still-visible current row, then a visible subject focus,
then defaults to the first row. This restores the connected alias without overriding deliberate
cursor movement or altering selections. A Hypothesis property holds that precedence and the
absence of effects across generated row sets, including empty lists and missing subjects.

The real composed onboarding test also reproduced a second focus loss: Esc from Source Details
cleared the Source alias, so `[s]` on the returned list synchronized its first Source. Extend the
existing subject-preserving reverse edges for Details → Sources and Sync review → Details.
These optional inspections need no additional progress stage. The test cancels a review, returns
to Sources, discovers Candidates, repeats Sync unchanged, and then discovers a new version while
the approved Registry remains byte-for-byte unchanged. This fixes task 01's return path without
changing the Candidate/publication contracts scheduled later in CP-23.

## D-252 — The Candidate under the cursor is the Candidates screen's cursor description

Date: 2026-09-14 · Status: implemented · Scope: CP-23 task 02

`render_maintainer_candidates` returns only the `STATUS  ARTIFACT  VERSION  SOURCE` table, which
is the frame's actions block. The focused Candidate is `maintainer_candidate_detail`, supplied by
`CanonicalScreenSource.description` for screen 35, so the shared `described` block draws it below
the table's rule in Verbose and `v` collapses it in Fast (D-250). The `Under the cursor:` heading
is removed; the block's position says what it describes. No separator is embedded in a renderer.

The detail lists Artifact, Version, Source and Status first, then Candidate ID and Target registry.
The last two were already Verbose-only on this screen before the change; since the whole block is
now Verbose-only, keeping them loses nothing and adds no Fast text. The description reads the same
filter (`_candidate_filter`) as the rows, so a row excluded by the search text is not described even
before the rows reload. Consequence: in Fast a name truncated by the grid is no longer repeated in
full on screen 35; Verbose or Candidate Details shows it. That is the owner's stated rule, not an
exception to `QA-030`.

## D-253 — Candidate file diffs are the Verbose projection of screen 37

Date: 2026-09-14 · Status: implemented · Scope: CP-23 task 03

`render_maintainer_candidate_diff` shows the bounded, redacted file diffs exactly when the
session profile is Verbose. The screen-specific `[f] Files` binding, the `TOGGLE_FILE_DIFF` event
and the `ConsumerUiState.file_diff` flag are removed rather than left unreachable: the shared `v`
toggle is the one presentation switch (D-250, task 14's "not a second independent toggle").
Consequence: the choice now persists like every other Fast/Verbose choice; a Maintainer who
leaves the diff in Verbose finds file diffs on the next Candidate too. The previous flag reset on
every navigation. That is the owner's single-toggle rule, so no per-screen reset was added.

Fast ends with `Press v to view bounded redacted file diffs.`; Verbose ends with `Press v to hide
the bounded redacted file diffs.` Screen 37 has no rows, so its body is view status, and each hint
is its own blank-separated statement — its own list item after the file list, never inside it.
§167 asks for the hint in "its own block below the diff". No new Frame region or hard-coded rule
was added for it (task 03/14 forbid both). The status list's statement boundary is the existing
shared separation. If task 14's frame-order audit gives prompts a block of their own, this hint
moves with that shared rule. `d returns to summary` is removed. Enter still continues to Validation
in both profiles; the review stepper and focus are unchanged by toggling.

## D-254 — Validation reaches Policy only through Enter

Date: 2026-09-14 · Status: implemented · Scope: CP-23 task 04

Remove screen 38's `[p] Policy` binding. It was a second route to the same screen that also let
a Maintainer skip every check detail, and the owner asked for Enter alone. The route is Validation
→ Enter on a check → Validation Details → Enter → Policy Review → Enter → Promotion Review,
unchanged. No evaluation moved: Policy Review is composed from the same validation run and still
reports unmet required checks such as `live-acceptance`. `p` on screen 38 now maps to no event and
the footer no longer offers it. The two composed E2E walks replace their `p` with Enter, Enter.
The post-commit publication `p` is untouched here; task 05 removes TUI publication.

## D-255 — TUI promotion ends at the local commit; publication is manual Git

Date: 2026-09-14 · Status: implemented, superseded by D-312 · Scope: CP-23 task 05

Remove the whole D-228 terminal publication path rather than hiding its key: the
`REGISTRY_PUBLICATION` action, the configure/edit events, `RegistryPublicationDraft`, the
configuring/completed state flags, the publication form rows, the action handler's publish and
default-branch ports, the commit view's publication fields and the renderer's form arguments. A key
that is not bound but whose reducer still prepares a push would be a hidden route, so the
vocabulary itself no longer contains one. `registry_commit_applied` stays: it is what makes Enter
commit before the write and go on to Registry Maintainer after it.

Screen 45 keeps the exact reviewed local commit and baseline check unchanged. Before the write it
says AART does not push. After the write it lists, in order: push this Registry branch; where the
Registry is reviewed, open a pull request and merge into the branch subscribers read; update the
local checkout; run Registry Sync to observe the approved state. It never says "published", and it
does not mention Source Sync, which reads authoring Sources rather than an approved Registry.

The audit of related prose changed two sentences. Registry initialization no longer promises that
Registry Commit can publish. Screen 46's operator-requested sentence now says changes reach
subscribers *of this branch* once it is pushed. That scopes it next to the existing "everyone else
subscribes to the repository's main" line, so a pushed review branch is not presented as
consumer-visible. "AART does not push it for you" is kept verbatim.

The `aart-cli registry push` CLI command, `application/registry_publication.py`,
`io/registry_publication.py` and their tests are an independently supported contract and are
untouched. `registry_remote_default_branch` lost its only production caller (B-116).

## D-256 — Installation Success: working rows, Esc leaves the wizard, Undo explained not offered

Date: 2026-09-14 · Status: implemented · Scope: CP-23 task 06

Screen 11's three names are its actions block: `View installed`, `View receipt` and `Done`, in
that order, present only once a transaction or outcome exists. Each row is the Enter target it
names: Installed, Receipt Details and Marketplace. The Enter legend carries the focused row's
label instead of a generic "Open". The outcome report is the view's status and no longer prints
bracketed button prose. Verbose describes where the focused row goes; Fast collapses that
description. The old `Enter → Done` screen binding is removed because it shadowed every row.

`View receipt` opens the exact record this operation wrote. Success is entered focused on that
receipt's `recorded_at`, and `(SUCCESS, RECEIPT_DETAILS)` joins `_KEEPS_FOCUS`, so the receipt
screen opens that record rather than whichever row the cursor was on. `View installed` and `Done`
carry no subject.

Esc on Success goes where Done goes: Marketplace, rewinding the history to it. Walking back used
to reach Installing and a Ready screen still asking to confirm an install that had already run.
No key on Success can prepare or execute an action.

Undo is never a row. The product allows Undo only as a separately reviewed operation when the
recorded effects support safe reversal (§167, INV-192). This surface has no reviewed installation
undo: the CLI `receipt undo` reverses setup records, and mapping Undo to Uninstall would misstate
a removal as a reversal. So Success states either the recorded reason Undo is unavailable or, when
the effects are reversible, that no reviewed undo is offered here. Receipt Details words its
reversible case the same way instead of "Undo: available", so the two screens do not disagree.
The CLI install/update output shares `render_transaction_success` and loses the button line too.
Offering a real installation undo is B-117.

## D-257 — Marketplace describes the focused offer from its approved summary

Date: 2026-09-14 · Status: implemented · Scope: CP-23 task 07

The canonical approved metadata already has one description field: the manifest `summary`. It is
compiled into the Registry index and projected onto `MarketplaceArtifactRow.summary` and
`Collection.summary`. No new field or schema change is added. The live Source is not consulted.

The offer under the Marketplace cursor becomes the shared cursor description (D-250, §167). The
frame draws it below the list's rule in Verbose and collapses it with `v` in Fast. An artifact is
described by Artifact, Kind, Version, Source and Description; a Collection by Collection, Version,
Source, Includes (its own member count) and Description. Values wrap within `CONTENT_MEASURE`, so
a summary that the row line clips is readable in full. The rows keep their `key  summary` line.

The description reads the same search filter as the rows, so a row the search removed is never
described, even before the rows reload. It reads only the already-projected offers. An offer whose
summary carries no words says "No description was approved for this offer." rather than
inventing text. Manifests require a non-empty summary, so this fallback is defensive. Collection
Preview and Customize describe nothing from the Marketplace.

## D-258 — Remediation states AART's changes; Continue is a row; harness-only plans skip the stop

Date: 2026-09-14 · Status: implemented · Scope: CP-23 task 08

Remediations are the resolutions AART itself can apply to an unmet requirement, filtered by
policy. The TUI accepts the whole offer (`selected_remediations=None`), so screen 08 has never
been a picker. It is the point where somebody sees and agrees to material changes before the final
review. The screen now says so. Its heading is "AART will make these changes after you confirm the
final review:", replacing "N thing(s) need preparing first". Each change is an outcome that names
its subject (`remediation_change`), for example "Configure the claude integration for this
artifact" or "Store the credential it needs securely in macos keychain". Fast keeps material impact
in plain words: a credential will be stored, software will be installed on this machine, network
access will be configured. The effect vocabulary, risk class and owners are Verbose. "Nothing
outside this installation will be modified." is removed because no plan establishes that
guarantee.

Continue is the screen's only row (target Ready), with an `Enter Continue` legend and a Verbose
description saying that nothing has changed yet. It emits only `LOAD_SCREEN`; the mutation is
still confirmed on Ready.

The stop is conditional under one rule, `remediation_needs_decision`, which `install_flow_screens`
and every `detail` route share. Configure-harness is routine: it is derived from where the
artifact is delivered, and task 10 makes that choice explicit. A plan whose only remediations are
harness configuration goes straight to Ready. Every other kind (credential, alternative provider,
runtime, executable, Python packages, network) still stops. Ready discloses every remediation in
the same outcome wording ("AART will also: …"), and the Fast-risk property now checks that
wording. The real composed installs in the E2Es are harness-only, so their key sequences lose the
Remediation Enter.

## D-259 — Whether a Candidate is already promoted is read from the Registry trees

Date: 2026-09-14 · Status: implemented · Scope: CP-23 task 09

Root cause of the `New` row after a committed promotion: Candidate state only becomes `promoted`
when Source Sync reconciles against the *synchronized* approved Registry. A local commit is
deliberately not a sync (D-249), and screen 48 was the only reader of the checkout's version and
audit evidence. So after the commit the Candidates row, the promotion review (both modes), the
Registry diff and bulk promotion all still treated the same Candidate as promotable. Only the
execution-time baseline check (checkout ahead of the synchronized snapshot) would have stopped a
second commit, and it named the baseline rather than the duplicate.

Choice: `CandidatePromotionRecord` (`not-promoted`, `promoted-locally`, `promoted`) is derived on
every composition by `candidate_promotion_record` from what the trees record for the exact
Candidate ID in its target registry. The synchronized approved versions win (`promoted`); a record
only in the attributable local checkout is `promoted-locally`; an unreadable tree records nothing.
Nothing is written beside Candidate history, so the history, audits and superseded/rejected records
are untouched, and a restart derives the same answer from the same trees. The Source Sync
reconciliation (CP-21) still moves the stored state to `promoted` once Registry Sync has observed
the published commit.

- `MaintainerCandidateView.promotion` carries the record. Its status reads `Promoted locally` or
  `Promoted` (table, cursor detail, Candidate heading) and never `New`, `Ready` or `Published`.
- The promotion review, Registry diff and bulk selection take the record and refuse with the way
  on: publish with Git, then run Registry Sync (local), or run Source Sync (synchronized).
- `prepare_promotion_transaction`, the one choke point for execution, refuses any Candidate the
  workspace or the synchronized state already records, by name, before the baseline comparison.

A different Candidate ID is never covered by another's record: a genuinely new version and a
same-version content change each get a new ID and stay promotable in the views (execution still
enforces the baseline and version conflicts). The Source counts and the Status filter still count
stored state (B-118).

## D-260 — Installation harnesses are explicit user intent and narrow the reviewed plan

Date: 2026-09-14 · Status: implemented · Scope: CP-23 task 10 · Supersedes: D-241's no-picker choice

The first installation preparation measures eligibility from the draft placements already narrowed
by artifact compatibility, platform, scope and policy. MCP `targets`, artifact `deliveries` and
shared-file `merges` are projected in measured-host order as screen 05 rows. Even one eligible
harness is a choice. The rows begin unticked, support several selections and state which artifacts
each harness can host in Verbose.

Harness intent is separate from artifact selection in `ConsumerUiState.targets`. Ticking a target
re-prepares the same original request. A choice is valid only when every named harness is still
eligible and every selected artifact has a chosen host; stale names remain visible with a refusal.
Screen 05 cannot continue until the current projected plan was prepared for exactly that choice.

For a valid choice, the I/O boundary prepares again with the host profiles narrowed to the chosen
tuple while retaining `profiles_requested=False`. The narrowed canonical plan supplies review,
effects and execution; receipts therefore record exactly those profiles. The execution boundary
also refuses a pending installation with eligible targets and no confirmed choice, so bypassing
the screen cannot turn an empty choice into installation across every measured harness. Eligible
and chosen targets are included in the complete machine projection.

Updates keep the harnesses recorded by the installed state and have no picker in this slice
(B-119). The disposable lab Skill and MCP declare Claude, OpenCode and Tabnine compatibility so
manual acceptance can exercise the same choice. Isolated filesystem E2Es prove OpenCode and
Tabnine MCP settings and Skill directories, including a multi-target receipt.

## D-261 — Artifact Details and installation read one eligibility rule

Date: 2026-09-14 · Status: implemented · Scope: CP-23 task 11 · Refines: D-231, D-260

Artifact Details and installation disagreed in the production composition. The E2E Skill
`company/skill/code-review@1.2.0` declares `harnesses: ["claude"]` and no platforms. Details said
`platform 'darwin' is not supported; supported platforms: none` for every detected harness and
listed codex/opencode/tabnine under "What it needs". Screen 05 still offered Claude, and
installation delivered it. A Skill declaring only `windows` also installed on darwin, so D-260's
claim that placements were already narrowed by platform was not true.

The rule is now one rule, applied in both places:

- An empty `compatibility.harnesses` or `compatibility.platforms` declaration is unconstrained.
  This is the D-231 rule, which placement already applied to harnesses. `evaluate_compatibility`
  now applies it to both lists, so an author who wrote nothing is not reported as "none".
- A non-empty platform declaration that excludes this machine refuses placement by name
  (`io/artifact_placement.py` `_declared_narrowing`), whoever named the profiles. A platform is
  not a harness choice, so D-231's measured/requested asymmetry does not apply to it.
- Details treats an artifact as available when at least one detected harness is eligible. It lists
  the eligible harnesses first and the detected-but-not-eligible ones separately, and gives reasons
  only when none is eligible. A harness nobody selected is never shown as something the user must
  fix. A harness somebody names explicitly and that is unsupported is still refused by the
  placement (`declared_harness_narrowing_test`).
- Details' decorative `Actions: select, install, verbose.` is gone. Space selects or deselects the
  focused artifact itself (not a cursor row, since Details has none), the footer advertises it with
  a Select/Deselect label, and the view status says whether it is selected. `i` installs from
  Details without a Marketplace tick.

Evidence: an E2E over the production composition asserts that Details' eligible harnesses equal
screen 05's target rows for one, three and undeclared harness sets. For an excluded platform, both
screens say unavailable and nothing is delivered. A Hypothesis property covers declared/detected
harness subsets and platform declarations.

## D-262 — Credential Action's permitted actions are rows planned by the credential lifecycle

Date: 2026-09-14 · CP-23 task 12 · Supersedes: the 24 → 26 catalog route

Screen 24 printed `[ Verify ]` and `[ Replace ]` over a screen with no rows, so no key did what
those labels promised. Nothing in the runtime could replace or delete a credential:
`application/credential_lifecycle.py` was a deliberately unreachable module (B-074).

- **The rows are the actions the record permits.** Verify and Replace are always rows. Delete is a
  row only when nothing installed depends on the reference. Enter requests the row under the
  cursor, and the legend names it: `Verify`, `Review replacement`, `Review deletion`. The subject
  stays the screen's focus (the credential reference) through the review and back, so moving among
  the verbs never changes what they act on. Usage, the in-use restriction and "AART never reads or
  shows its current value" are view status below the rows.
- **One review screen, 24a (`24a-review-credential-action`).** It follows the 21c/21d precedent: a
  row's action gets its own review screen rather than an in-place mode. A replacement names every
  installation that will use the new value (INV-057) and says the provider asks for it (INV-056).
  A deletion says it cannot be undone. Esc cancels back to 24.
  - A finished replacement lands on Credential Details. A finished deletion lands on Credentials.
  - The outcome is a notice on the landing screen.
- **Verify is answered while it opens.** Preparing it asks the provider and re-reads the machine.
  Like a repository scan, it leaves nothing to confirm. 24a states the observed health and
  "nothing was changed", and Enter returns to Credential Details.
- **Planning is `plan_credential_mutation`, and execution is `CredentialEffectInterpreter`.**
  - The adapter reads the observation and dependants live, not from the drawn list.
  - Policy, provider availability and the in-use deletion rule are the lifecycle's own. A
    replacement's dependants are acknowledged by confirming the review that named them; a deletion
    is never acknowledged from the TUI.
  - The review digest is the canonical JSON of the plan, which holds no value.
  - Execution lends the terminal to the provider's prompt (`QA-081`), then inspects the provider
    again (INV-176). A replacement not reported `present`, or a deletion not reported `absent`, is
    a failed run rather than a success.
- **Effects name the whole reference.** `credential_lifecycle` named effects by input
  (`github-token`), while `installed_state` and the interpreter use the whole reference
  (`github-token@macos-keychain:github.com/work`). The planner could never have driven the
  interpreter. It now uses the whole reference, which also disambiguates one input bound through
  two providers or accounts.
- **No Activity receipt yet (B-120).** Receipts are per-artifact lifecycle outcomes, and a credential
  action is about a reference that may serve several artifacts or none. The 24 → 26 catalog route
  promised a receipt that nothing could record, so it is replaced by 24 → 24a → 23/22.
- **Delete is not yet reachable for a real reference.** The Credentials list is derived from
  installation receipts, so every listed reference has at least one dependant. Unused deletion is
  held at the projection, reducer and planner, and the adapter refuses in-use deletion. The row
  appears when a list source can report unused references.

## D-263 — Credential guidance is said where the value is asked for: screen 07, the lent terminal and the CLI

> **CP-26 supersession (2026-09-19):** The guidance contract remains. D-333 withdraws one prompt/shared reference for multiple owners: guidance may be consolidated, but values, prompts and provider items remain separate.

Date: 2026-09-14 (CP-23 task 13).

**Context.** An author's `help` for a secret input already survived compile, promotion and the
vendored Registry into installation. Three of the places that ask for the value were incomplete:

- Screen 07 printed the label, format and link. It dropped what the credential is for and which
  artifact needs it, and had no fallback when there was no guidance.
- When the terminal was lent to the provider (QA-081), nothing at all was written. The operator
  met a bare `password data for new item:`.
- The CLI's refusal for an unanswered credential listed only `github-token (credential)`.

Guidance strings only refused line breaks, so an escape sequence, a C1 CSI or a bidi override in
approved help would have been written straight to a real terminal. `help.obtain_from` required a
URL, so a manually issued credential could not say how to get it without inventing one.

**Decision.**

- `application/credential_guidance.py` is the one place these words are made. It groups what
  each owner declares about a credential by what they say. Owners with identical help share one
  explanation; owners whose help differs each keep their own, and every owner appears exactly once
  (a Hypothesis property). The lines are:
  - `<label> — needed by <owners>`;
  - the description (what it is for);
  - `Get it: <instruction>[ → <url>]`;
  - `Format: …`;
  - the validation/permissions hint.

  With no acquisition guidance they say `Where to get it is not stated; ask the maintainer of
  <owners>.` and no link is invented. A secret's example is never used (INV-168).
- Screen 07 draws these lines in Fast, because they are essential form information (§167). The
  earlier test that Fast leaves a secret's description out was changed to the owner's newer
  requirement. Provider, reference and binding stay Verbose.
- `TerminalHandover` now receives a briefing. `CredentialEffectInterpreter` builds one for Store
  and Replace from the per-reference guidance `interpreters_for` gathers from every installation's
  bound inputs: a heading, the lines above, and `<provider> asks for it (the new value) next. Type it
  there; AART never sees or keeps it.` `_CursesHandover` writes it after `endwin` and before the
  provider speaks, wrapped to the terminal width with links never broken. It writes it too when
  unbound (a text terminal), because the prompt still happens there. Verify and Delete brief nobody.
- The CLI refusal prints the same lines under each unanswered credential. Its JSON gains
  `inputs[].guidance`.
- Input composition treats help as each owner's explanation, not part of the input's identity. Two
  artifacts that word a shared credential differently no longer refuse the install; a different
  kind, binding or requirement is still a conflict.
- The domain refuses Unicode Cc/Cf/Cs characters in every guidance string. `help.obtain_from.url` is
  optional (the label is the instruction); when present it is still a plain http(s) URL with no
  userinfo.
- The author warning for missing acquisition guidance now names the fix: `add help.obtain_from with
  a label, and a url when there is one`. A label-only instruction satisfies it.
- The lab's `dummy-mcp` declares complete guidance, including a manual instruction that says the
  value is disposable text.

**Consequences.** A person entering a credential through either frontend reads the same author
words, in Fast, immediately before entry. Emoji joiners and other format characters are no longer
accepted in guidance text; nothing that explains an input needs them. Sharing one credential across
two artifacts in one transaction still fails the second artifact's pre-check. That defect already
existed without these changes and is B-121.

## D-264 — Configuration values live per harness beside the installed artifact; the launcher reads them

> D-332/D-333 (2026-09-19) retain installation-local ordinary configuration but withdraw the
> shared launcher and any cross-installation input sharing.

Date: 2026-09-14 (CP-23 task 16, first increment).

**Context.** The owner asked that ordinary per-user values such as a user name or an `https` site
URL be asked at install and kept "in the place the artifact is installed to", manageable from the
TUI, per harness or for all harnesses, and never kept in AART's own files. §96 allows
non-secret configuration in AART-owned local state, and §97 allows embedding it in the generated
launcher. Until now the values were embedded in the single launcher shared by every harness, so
they could not differ per harness, and changing one meant regenerating the launcher.

**Decision.**

- §96 is narrowed to the artifact's own installed location. Each harness an artifact is installed
  into gets `<artifact root>/config/<harness>.conf`, holding that harness's values, and nothing
  else. AART's state keeps only the file's path and digest, on the receipt
  (`InstallationReceipt.configuration_files`), never a value.
- The format is the plainest a POSIX shell reads without evaluating anything: comment lines and
  `input-id=value`, where the value is everything after the first `=` and is one safe, trimmed
  line. `domain/configuration_files.py` renders and strictly parses it; a hand-edited file in any
  other shape is reported rather than guessed at. A credential-shaped value is refused, so a token
  pasted into a configuration answer is never written to disk (INV-161).
- The launcher holds no configuration value. A launcher for an artifact with configuration is
  started with one argument, the harness that started it, and reads that harness's file with
  `IFS= read -r` into variables that are only expanded inside double quotes. A missing harness
  argument, a missing file, a missing or repeated value each stop it with exit status 76 and a
  message naming what to set, so a server never starts half configured. An artifact without
  configuration keeps the previous argument-free launcher and registration.
- Planning emits one `ConfigurationProjection` per registered harness and gives each registration
  `arguments=(harness,)`. `PlannedInstallation` refuses a plan where a configured artifact's
  registered harnesses and files differ, a registration does not name its harness, or a file holds
  anything but the reviewed values.
- Each file is its own reconciliation component, `configuration:<harness>`, written by
  `WriteFile(path, digest, executable=False)`. Observation measures each file's presence and
  digest: as written is matched, edited is divergent, deleted is absent, unreadable is unknown.
  A receipt-only repair cannot rewrite a configuration file, for the same reason it cannot rewrite
  a launcher: the receipt holds no content. Re-establishing values is the configuration edit's job.

**Consequences.** §97's "launcher may embed non-secret values" is no longer used; values reach the
process through the harness's file instead. That is a candidate Product Specification revision
(like §167) and is recorded with task 16's evidence. Hand-built fixtures that register a
configured artifact now pass the harness argument, and tests that start a server start it with the
recorded command and its arguments, as a harness does.

## D-265 — Required configuration is an explicit pre-review screen-07 form

Date: 2026-09-14 (CP-23 task 16, second increment).

**Context.** The installation review digest binds the exact non-secret configuration projected
into each chosen harness file. Collecting a value after screen 05 would therefore make the reviewed
plan differ from the plan eventually executed. A declared default is guidance rather than consent,
and SecretInputs must retain their provider-reference path even when the same artifact also has an
unanswered ConfigInput.

**Decision.** The first INSTALL preparation resolves and materializes immutable source content,
auto-binds available credential-provider references, and, when ConfigInputs remain, returns screen
07 in form mode instead of declining. Its rows are the input ids and a final Continue control. The
session holds a non-persistent `InstallationConfigDraft`: defaults are prefilled, typing and paste
edit them, Backspace trims them, and each field becomes an answer only after Enter accepts it.
Acceptance calls both `configuration_value_problem` and the declaration's `validate_config_value`;
a credential-shaped accidental paste is refused and masked in the rendered frame. Continue
re-issues the same PREPARE_ACTION with `PromptedConfigValue` answers, then screen 05 receives the
value-bound plan and the established 05 → 07 summary → remediation/Ready route continues. Harness
selection re-prepares with the same accepted answers, so narrowing the target set cannot fall back
to defaults or lose configuration.

**Consequences.** No configuration value is durably written before confirmation and no value is
added to AART's state model, receipt, object store or logs. Screen 07 has two modes with one
identity: a pre-review editable form when no InstallPlan exists, and the existing read-only summary
of the immutable plan after screen 05. Configuration and Credentials are rendered as visibly
separate sections; the credential provider still owns entry and storage and AART carries only its
reference.

## D-266 — Screen 22 groups runtime inputs by installed artifact and reads configuration from disk

Date: 2026-09-14 (CP-23 task 16, third increment).

**Context.** The former Credentials list was global and its rows were provider references. The
owner asked for one nearby management area in which ordinary configuration and credentials remain
different entities but are organised by the artifact that uses them. Configuration files can be
edited or removed outside AART, so a receipt alone cannot truthfully describe their current value
or health.

**Decision.** Screen 22 is now **User variables and credentials** and its rows are installed
artifact coordinates. Screen 22a shows that artifact's inputs in two explicit sections:
Configuration contains each input's per-harness value and observed file state; Credentials contains
only provider reference health and routes into the accepted screens 23/24/24a. Composition reads
each receipt's `configuration_files` from its absolute artifact-owned path. Strict parse plus the
recorded digest yields `matched`, `changed-outside-aart`, `missing`, or `unreadable`; invalid or
unreadable content contributes no guessed value and no raw content to the view. Provider
observations remain the sole source of credential health and no credential value is read.

**Consequences.** The old credential actions are extended through an artifact group rather than
duplicated. Fast identifies configuration values by input and harness and credentials by input and
health; Verbose may additionally show the ordinary configuration path and provider reference.
Changing a file outside AART is visible without rewriting it. A provider reference with no local
dependant remains testable at the credential-action seam, but—as before D-262—no real unused row is
discoverable from installation receipts alone.

## D-267 — A configuration edit is a reviewed CONFIGURATION-only lifecycle; an absent credential is Set

Date: 2026-09-14 (CP-23 task 16, fourth and fifth increments).

**Context.** D-264 put ordinary values in one file per harness beside the artifact, and D-266 made
screen 22a show them. The owner asked to change them from AART, for one harness, a chosen set or
all, without editing JSON, and to establish credentials from the same place. INV-179 says a change
touches only the projections that depend on it. INV-180 says a credential is entered through its
provider. Before this, Credential Action offered Replace even when the provider held nothing, which
asked for a replacement of nothing.

**Decision.**

- Screen 22a's Configuration rows lead to three new screens:
  - **22b** chooses harnesses. It opens with every installed harness for that input and uses task
    10's toggle rows. An empty choice cannot continue.
  - **22c** enters one value with D-265's accept-before-continue form, validation and credential
    masking.
  - **22d** reviews the lifecycle plan.
- `application/configuration_edit.py` is pure. It takes the bytes that were read and:
  - refuses an empty, duplicate or stale harness choice;
  - refuses a credential-shaped value;
  - refuses a value that breaks the artifact's declared validation;
  - refuses a file whose digest is not the receipt's, or that does not parse;
  - refuses an unchanged value.

  Otherwise it renders the new file for each chosen harness. It returns only
  `configuration:<harness>` WriteFile replacements and the receipt with those digests updated. A
  diagnostic never echoes the value; a declared rule's own message, or the rule's kind, is used
  instead.
- `io/configured_configuration_action.py` runs the edit:
  - It refuses when the installation already has drift anywhere. A chosen file is named as changed
    outside AART. Anything else must be verified or repaired first, so a plan built by
    `configure_intent` cannot carry a repair.
  - It checks that the plan's steps are exactly the chosen components.
  - Completion checks the review digest, offers the rendered bytes to the file interpreter and takes
    the mutation lease.
  - Every inspection the lifecycle makes compares each chosen file against its reviewed or new
    digest, so an edit made outside AART after Review stops the action.
  - It then records the updated digest-only receipt as a `Reconfigured` Activity entry and re-reads
    the machine.
- The declared validation is read from the installed artifact's immutable object in the store,
  which is the approved description, rather than from a Source that may have moved.
- Credential Action offers **Set** (`CredentialIntent.STORE`, `replace=False`) for an absent
  credential, and only Verify for an unknown one. Present credentials keep Verify/Replace/Delete.
  Set and Replace both hand the terminal to the provider with task 13's briefing, gathered from
  every installed artifact that declares that input. Both then verify.

**Consequences.**

- Editing configuration never rewrites the launcher, a registration, another harness's file or
  anything outside the artifact root.
- A value appears only in the chosen files. The receipt, Activity and AART state stay digest-only.
- Values a person changed by hand are not overwritten: 22a shows *changed outside AART*, and the
  edit refuses until the file is reconciled.
- §97 ("the launcher may embed non-secret values") and §96 ("configuration in AART-owned local
  state") together make a candidate Product Specification revision:
  - configuration lives beside the installed artifact, per harness;
  - AART state keeps only path and digest;
  - changes are CONFIGURE lifecycles over those files.

  It is recorded here and in the CP-23 slice for the owner, like §167. The specification is not
  edited unilaterally.
- The manual lab's `dummy-mcp` gains an ordinary `dummy-user` input, so the manual run exercises
  the install form, the grouped area and a per-harness edit.

## D-268 — The shared Frame draws view status before notices, as §167 orders them

Date: 2026-09-14 (CP-23 task 14, first increment).

**Context.** §167's shared frame names the order: trail and stepper, action rows, cursor
description, view status, notices, workspace caption, key legend. `Frame` (D-243, QA-093) declared
`notice` and `help` before `status`, so on every screen a refusal was drawn above the state of the
view it was about, and the view's state stood between the refusal and the keys that answer it.

**Decision.** `Frame` declares `trail, actions, described, status, notice, help, context, keys`.
`render` already derives the drawn order from the declaration, so no screen changes. Help, which
§167 does not place, is the open key reference and stands after the notice, next to the legend it
documents. A test holds the declaration to the specified order, and a rendered Registry frame with
a notice holds it on a real screen.

**Consequences.** Every consumer and maintainer screen and both terminals change together, because
the order lives in one type. Existing structure tests needed no changes: none depended on a notice
standing above the status.

## D-269 — A form's keys follow the row under the cursor

Date: 2026-09-14 (CP-23 task 14, second increment).

**Context.** §167 keeps text entry literal. The task 14 audit pressed every key each form's legend
offered, and found three problems:

- On a text field, `v`, `?` and `q` were typed, as §167 requires, while the legend still offered
  Fast / Verbose, Help and Quit.
- On a toggle or the submit row, the same letters did nothing, so Help and Quit could not be reached
  from any form.
- Backspace was offered on rows that hold no text, and Space on rows it does not toggle.

Separately, Add Source was missing from the reducer's list of screens that accept a whole paste, so
a paste into it raised instead of being typed. The shell kept a second copy of that list.

**Decision.**

- The reducer knows each form's text rows: the fixed forms name theirs, and the two configuration
  forms use their draft's field ids.
- `typing_text(state)` is true while the cursor is on one of those rows. Then printable keys,
  pastes included, are text, and the legend offers `Type`, `Backspace`, `Enter` (Next), `↑/↓` and
  `Esc`, with no `v`, `?` or `q`.
- On every other form row, `v`, `?` and `q` are the universal commands again and are advertised.
  Space is offered only on the row it toggles. Enter is offered only where it acts: "Next" on a field
  or toggle, "Continue" on the submit row.
- The shell reads literal input from `typing_text`, so there is one list of text rows.
- The legend's split between a screen's own keys and the ways out counts the trailing universal
  keys instead of assuming four.
- `tests/frame_contract.py` states the key laws once:
  - every advertised key dispatches;
  - a universal key means its one command;
  - a text field types the letters it does not advertise.

**Consequences.** A form's legend changes as the cursor moves. To reach Help or Quit from a form,
move to a toggle or Continue, or leave with `Esc`. Legend expectations in the contextual-legend and
block-structure tests changed from `[Enter] Next / continue` on a text field to `[Enter] Next`.


## D-270 — A Collection's details summarize it; its Contents are the member rows

Date: 2026-09-14 (CP-23 task 14, fourth increment).

**Context.** The task 14 audit found four consumer screens breaking §167's frame:

- **04 Collection and 04a Contents.**
  - Both drew the coordinate, counts, selection count and warning where rows belong, and drew no
    member as a row, while Space ticked members.
  - Verbose listed the members a second time, which is a redraw by `v`.
  - The frame's generic "N selected" line repeated the screen's own "N / M selected".
- **07 Required Inputs.** The install form drew its introduction, the credential section and
  Verbose bindings at row level.
- **22c Edit Configuration Value.** The artifact, the harnesses and the explanation sat among the
  field and Continue rows.
- **05 Review Selection.** Enter was advertised before the prepared plan matched the chosen
  harnesses, where it does nothing.

§161.4 settles the Collection shape. The details "summarize artifact counts and aggregated
prerequisites rather than dumping all members immediately", and the Contents "support member
selection" and show "7 / 8 selected" with the custom-selection warning.

**Decision.**

- **04** has no rows. The summary is its view status:
  - coordinate and summary;
  - Includes and counts;
  - what you will need;
  - N / M selected, and the warning when the selection is custom;
  - in Verbose, the contents and the selection identity.

  Enter still opens the Contents, and `i` still installs.
- **04a** draws the members as `[x]`/`[ ]` cursor rows. Its status is the same summary, without a
  Verbose contents list, since the rows are the contents. Verbose describes the member under the
  cursor with its Marketplace description, when that member is offered on its own.
- **The session's "N selected" line is dropped when the view status already states a selection
  count.** This is read off the status lines rather than off a list of screens.
- **07's form** keeps only the "Configuration" heading, the field rows, what a field says under
  itself (example, problem, hint) and Continue. The introduction, where values are kept, and the
  credentials are the view status. Credential guidance stays a Fast fact (D-263). A field's binding
  is its Verbose description.
- **22c** keeps the field and Continue rows. The artifact, the harnesses and the explanation are its
  view status.
- **05 offers Enter only once it advances.** That means the prepared plan matches the chosen
  harnesses. Until then the status already names what is missing. This revises the code's earlier
  "always advertise the next step" reading of D-260.
- **The checker's `v` law** now allows a drawn row to change only by naming the new detail level in
  place of the old one. The previous comparison state could not exist, because `ConsumerUiState`
  keeps the stored and session profiles in step, so Settings was always reported.

**Consequences.**

- Space no longer ticks members on screen 04; the Contents are where members are chosen. The
  Marketplace shell tests now open the Contents before pressing Space.
- A legend on screen 05 gains `[Enter] Continue` when the re-prepared plan arrives.

## D-271 — Maintainer lists: rows are what the cursor acts on, the rest is status or description

Date: 2026-09-15 (CP-23 task 14, fifth increment).

**Context.** After D-270 every Consumer screen passed the task 14 audit. The remaining findings were
all Maintainer lists breaking §167's frame:

- **35 Candidates.** The cursor sat in a table gutter outside the grid, so the header and rows did
  not share a left edge with any other list's rows.
- **38 Validation and 47 Bulk Promotion.** Enter and Space act on a check or a Candidate, but no
  cursor was drawn. Bulk promotion drew refusals, `Not promotable` lines and `N selected` among its
  rows.
- **46d Scan Result and 46f Adopted Artifacts.** They explained their keys in prose among the rows
  (`Space selects…`, `Enter checks…`). Scan Result drew artifacts that cannot be adopted as rows
  that Space could not tick.
- **46 Registry Maintainer, 51 Collection Candidates and 53 Candidate Filters.** `v` redrew the
  rows: full digests, members and match counts appeared inside them. Registry Maintainer drew one
  registry as several unindented lines, and with nothing subscribed it described a row that did not
  exist. Filters offered `Space/Enter` with no value to toggle.

**Decision.**

- **A row is only what the cursor acts on**, with a `> ` gutter and what the row says under itself
  indented past it.
  - A table's cursor is carried inside its first cell, so the later columns stay on one grid. The
    column heading is flush left like every heading over rows.
  - Scan Result's rows are the adoptable artifacts. Non-adoptable artifacts, with the reason, are
    the view status, and "Nothing in this repository can be adopted." when there are none.
  - Bulk promotion draws a registry heading only over Candidates. Its refusals, "No Candidate…" and
    `Not promotable: …` are the view status. The frame's `N selected` is the only count.
- **What a screen found is its view status**: the scan's URL and commit, the validation verdict,
  and `Search / Filtered / Showing N of M`.
- **What `v` adds describes the row under the cursor**, and the rows are the same in both profiles:
  - a check's detail;
  - a filter value's match count;
  - a Collection Candidate's source, manifest and members;
  - a scanned artifact's kind, name and version;
  - an adopted artifact's full commit, manifest and recorded input;
  - a registry's full revision, snapshot, working-tree digest and promotion ids.
  A registry row shows those digests shortened in both profiles.
- **With no row, nothing is described.** Registry Maintainer's QA-095 explanation of what a
  subscribed snapshot is for is added to the Verbose view status instead, so it still obeys `v`.
- **A key is offered only where it acts**: Candidate Filters offers `Space/Enter` only when there
  are rows.

**Consequences.**

- Renderers no longer take a presentation profile for these screens; `profile=` arguments were
  dropped from their callers and tests.
- `tests/maintainer_screen_rows_test.py` holds the frame, `v` and key laws on every cursor of each
  screen in both profiles.
- The task 14 frame audit reports no violation on any recorded frame.

## D-272 — A frame says each change once, names a review for what it reviews, and fits its trail

Date: 2026-09-15 (CP-23 task 14, sixth increment).

**Context.** Four findings recorded for task 14 by tasks 12, 13 and 16 remained after the audit's
frame laws were clean:

- **Ready (09)** counted stored credentials twice: once from the plan's `store-credential` effects
  and once from its credential inputs. Where the plan stores nothing, because the credential already
  exists, the inputs line still said one would be stored.
- **Credential Details (23)**, Installed Artifact Details and Installed Collection Details closed
  their facts with `Actions: verify, replace.` The legend already offers those keys, and §167's
  Artifact Details rule says a printed `Actions:` sentence alone is insufficient. The artifact's
  sentence could also name `update`, which that screen does not offer.
- **Review 24a** was titled `Review Credential Action` whether it reviewed a replacement, a
  deletion or a setup, or showed what Verify found.
- **Trails** five places deep ran past the content measure (24a at 142 characters, 22d at 126), so
  the frame's first line wrapped.

**Decision.**

- Ready's counts come from the effects alone. The credential inputs add no line of their own.
- The three details screens drop the `Actions:` sentence. Installed Artifact Details keeps "No
  action is offered until it is observed." because that is a fact about the artifact, not a list of
  keys. Doctor's "repair issues using minimal reconciliation plans" stays: it says what the repair
  does, not which key runs it (QA-087).
- 24a's title follows the pending action: `Review Replacement`, `Review Deletion`, `Review Setup`.
  With no action pending the screen is Verify's answer, `Verification`. The titles echo the Enter
  labels on screen 24.
- A trail longer than `CONTENT_MEASURE` replaces its middle places with `…`. It keeps `AART`, the
  first place (the area), the last place passed through (where Esc goes) and the screen's title. If
  that still does not fit, the area goes too. A trail that fits is drawn whole.

**Consequences.** The history is unchanged, so Esc still walks back through every elided place. The
frame checker's self-naming rule reads the last trail segment, which elision never removes.

## D-273 — An edit opens on the value held, and its review names the change

Date: 2026-09-15 (CP-23 task 14, seventh increment).

**Context.** Task 16's close-out recorded two findings for task 14 in the per-harness configuration
edit:

- **22c** opened with an empty field, although the harnesses chosen on 22b already hold a value.
  The only way to see that value was to go back to 22a.
- **22d's Fast review** was the generic lifecycle text: `Review configure for …`,
  `Components changing: configuration:claude.` and a review identity digest. It named neither the
  input nor what the value becomes.

**Decision.**

- **22c opens holding the value when every chosen harness holds the same one.** The value is not
  accepted, using screen 07's default contract: Enter must accept it before Continue.
  - When the chosen harnesses hold different values, or some hold none, the field opens empty. The
    screen has no business choosing one of their values for the reader. The status says they
    differ and lists what each harness holds.
  - The value is seeded once, on the way into the screen, through a new
    `ConsumerScreenSource.drafted` beside `selected`. `_reload` sends it as an ordinary
    `EDIT_CONFIGURATION` event, so the reducer stays pure and a later reload never overwrites what
    was typed.
- **22d names the change.**
  - Fast shows `Change <input> for <artifact>`, one `harness: old → new` line per harness and the
    plan's risks.
  - The harnesses are the prepared plan's own `configuration:` components, not the 22b ticks, so
    the review states exactly what confirming writes.
  - The review identity is Verbose's: it pins the plan rather than describing the change.
  - If the accepted value is unavailable, the generic lifecycle review is still drawn.

**Consequences.**

- Typing on a freshly opened 22c appends to the current value. The configuration shell E2E now
  clears the field before typing, and asserts both the prefilled row and the `old → new` line.
- 22a's values are shown as held, so 22c and 22d show them the same way.

## D-274 — The all-screen frame contract is held by an explicit recorded-state matrix

Date: 2026-09-15 (CP-23 task 14, eighth increment).

**Context.** The incremental frame audit had exercised every catalog screen somewhere in the UI
tests, but no one test proved that the complete Consumer and Maintainer catalogs obeyed the same
laws. Deriving the expected catalog from the enums inside the fixture builder would make that test
self-fulfilling: a newly declared screen would silently gain an empty fallback state and still count
as covered. Twenty-two action/result screens also cannot be reached by an ordinary key walk without
performing imperative work.

**Decision.** `tests/screen_cases.py` is the recorded state inventory for the frame contract.

- Its expected catalog is an explicit tuple, deliberately not derived from either enum. Adding a
  screen therefore fails until a meaningful state is recorded for it.
- Ordinary states reuse the real Dashboard, Marketplace, installation and maintainer projections.
  Reviewed/results screens use the existing typed fixtures for registry actions, configuration,
  Activity, source sync, validation, promotion, lifecycle/provenance, immutable-version conflicts,
  Collection Candidates and the approved Registry. They do not imitate imperative work in the
  renderer.
- Modal states are recorded separately: search entry/result, Help, quit confirmation, both
  configuration forms, a refused review and a failed action.
- `tests/frame_matrix_test.py` applies the shared frame, advertised-key, literal-input and `v` laws
  to every cursor in Fast and Verbose. It also proves every offered row acts, both terminal
  projections receive the composed frame, clipping preserves the footer, and generated interleaved
  move/`v` sequences retain the laws.

**Consequences.** The matrix contains all 74 declared screens plus eight conditional states. It
confirmed that the suspected empty-22b and no-row-21d cases do not advertise the reported controls
when their real sources and entered state are used, so 14.8 needs no production exception or repair.
A future screen or conditional mode must supply a real recorded state and pass the same laws; there
is no per-screen frame-law allowlist.

## D-275 — One unversioned schema freeze, held at pull request time

Date: 2026-09-15 (release readiness for the first Release Please release, PR #1).

**Context.** `scripts/release.py check` failed with `schema-freeze-stale`: the refactor changed
`protocol/native_models.py`, `protocol/native_schema.py` and `setup.py`, and
`docs/release/schema-freeze-v18.json` predates them. Nothing compared the freeze before the release
run, which Release Please starts only after it has created the tag and the GitHub Release, so the
first release would have been published with no wheel attached. The rule of record (D-154) was a
numbered contract series: an issued freeze is never rewritten, and a format change issues
`RELEASE_CONTRACT_VERSION + 1` with its own freeze, a hand-written `compatibility-vN.md` and a
`release-checklist-vN.md`. `docs/release/` held 66 such documents plus `migration-v1.md`, every one
describing releases 1.0.0–2.8.5 of the project `aart-cli` was cut from; `aart-cli` itself started
again at `0.0.1`. The owner decided that history is not wanted and that one file should replace
three.

**Decision.**

- `docs/release/schema-freeze.json` is the only freeze. It is overwritten in place by
  `make release-freeze` in the change that moves a schema input; git history is its record. It
  carries no `release_version`: that would be a second copy of the number Release Please owns
  (INV-091, INV-098). `RELEASE_CONTRACT_VERSION`, `frozen_release_version` and
  `freeze --release-version` are removed.
- No compatibility page or checklist document is required per format change. What changed reaches
  the CHANGELOG through the Conventional Commit; whether it breaks anyone is the `!` in the title
  that decides the version. The procedure is `release-model-v1.md` and the checklist is the script.
- `REQUIRED_RELEASE_DOCS` is the changelog and the three onboarding tutorials;
  `REQUIRED_PERSISTENT_DOCS` is gone with `migration-v1.md`.
- The unit gate holds the freeze: `tests/release_test.py` asserts the committed freeze equals the
  tree's, so a schema moved without its freeze fails the pull request. The release run still checks
  it at the tag.
- The numbered compatibility, checklist, freeze and GitHub release documents and `migration-v1.md`
  are deleted. `tests/source_remediation_test.py` read the names of removed top-level commands out
  of the compatibility tables; it now holds those nine names explicitly, so the set it checks is
  unchanged. The residue register stops listing `compatibility-v18.md` and
  `release-checklist-v18.md` as checked documents.

**Supersedes.** D-154's immutability rule for issued freezes. D-154's point about path-referenced
consumers stands: `domain/outcomes.py` is still a schema input, and retiring it is now an edit to
`SCHEMA_INPUTS` plus a refreshed freeze in the same change rather than a new contract series.

**Consequences.** The release checklist no longer fails on this tree for the freeze. Older plans,
PROGRESS entries and the CHANGELOG's hand-written sections that link to the deleted documents are
reduced to plain text where a link would break; their prose is historical and left as written.

## D-276 — The repository starts its history at 0.1.0

> **CP-26 supersession (2026-09-19):** Historical release cleanup only. The decision to retain aart_cli, old commands and old tool-owned paths is superseded by D-332/CP-26.18a.

**Context.** The repository was cut from a predecessor project and carried its history:
- `PLAN.md`, `PROGRESS.md`, `TODO.md` and `feedback.md`;
- `docs/plan/`, `docs/design/`, `docs/product/`;
- per-iteration live-acceptance progress files, briefs and the residue register in `docs/testing/`;
- task-era boundary notes (`docs/compiler`, `docs/installation`, `docs/store`, `docs/state`,
  `docs/tui`, `docs/configuration/config-policy-v1.md`, `docs/marketplace/federated-marketplace-v1.md`,
  `docs/distribution`, two `docs/registry` notes);
- a 1,000-line CHANGELOG of predecessor releases.

Code comments cited finding ids (`LAF-`, `RS-`, `AD-`), work-program tags (`WP-`, `RR-`, `SI-`,
`VI-`, `VN-`, `SL-`) and predecessor version numbers. The owner asked for the repository to read as
a product that has just started.

**Decision.**
- The files above are deleted; git history keeps them. The Product Specification is the only design
  authority, and code references to deleted design documents point to it or are removed.
- `TODO.md`'s manual-acceptance items move to `docs/testing/manual-acceptance.md`. The residue
  register's open rows are summarized, unverified, in B-125.
- `CHANGELOG.md` is reset to its header. Release Please writes the first entry at `0.1.0`.
- `scripts/docs_check.py` keeps DOC001/DOC002 (Markdown and links). DOC003–DOC010 checked the
  structure of the deleted plan, progress and register documents and are removed with their tests.
- Comments state current behaviour. Finding ids, program tags and "this used to…" narratives are
  removed. `D-`, `B-`, `CP-`, `INV-` and `QA-` ids stay, because `docs/refactor/` still defines
  every one of them.
- Kept on purpose: `docs/refactor/` (the handoff record), `REFERENCE_REGISTRY_ORIGIN`, the
  `aart_cli` package name, the `.agent-artifacts/` project directory, the `agent-artifacts`
  command alias (B-128), and legacy-rejection fixtures that name the predecessor repository.
- `docs/ci/github-enterprise-rollout.md` and `docs/ci/workflows-v1.md` describe rolling the tool
  and a registry out on GitHub Enterprise Server.

**Consequences.** Older entries in `docs/refactor/` still name deleted files. They are history and
are left as written.

## D-277 — Release tags are `vX.Y.Z`, and the README names no release

**Context.** The first release PR (#2) could not have become a working release, for two reasons:
- Release Please names a tag `<component>-v<version>` by default, so it would have tagged
  `aart-cli-v0.1.0`. `release.yml` and `release_artifact.py` accept only `vX.Y.Z`.
- Its `pr-check` failed on every Python version. The generic updater rewrites only the first version
  on a marked line and reads anything after a hyphen as a pre-release. In the README install table
  one of three versions per row moved, and `aart_cli-0.0.1-py3-none-any.whl` became
  `aart_cli-0.1.0-none-any.whl`. The README's example commands naming `v0.1.0` also became unmarked
  mentions of the release.

**Decision.**
- `include-component-in-tag: false`. A test derives the engine's tag from the committed config and
  parses it with `release_artifact.released_version`.
- The README writes `X.Y.Z` wherever a command needs a release, like `<repository>` for the address.
  The exact commands come from `scripts/install_commands.py` and the release body. `README.md` is
  no longer an `extra-files` entry.
- The prose-mention test is replaced by two tests: every line a generic updater rewrites holds exactly
  one bare version, and the README quotes no tag, wheel or index pin of a release.

**Consequences.** INV-101 holds with no copy of the version in the README at all, rather than a
copy the engine keeps. Release-time verification of the merged release tree (ancestry aside)
passed locally: `release.py check --without-registry`, `packaging_check.py`, `build_wheel.py` and
`release_artifact.py --tag v0.1.0`.

## D-278 — The release configuration names no component

**Context.** Release PR #2 merged, and Release Please created no tag, GitHub Release or wheel. Its
run logged `PR component: undefined does not match configured component: aart-cli`. With one pull
request for the manifest, the release branch is `release-please--branches--main` and names no
component. Release Please 17.3.0 (`BaseStrategy.buildRelease`) compares that component with
`component || package-name`. `package-name` was `aart-cli`, so the merged PR was skipped. The label
stayed `autorelease: pending`.

**Decision.** `package-name` is removed from `release-please-config.json`. The Python strategy
takes the project name from `pyproject.toml`, so no version update is lost.
`test_a_merged_release_pr_is_one_the_engine_will_release` requires the configured component to be
empty whenever release PRs are not separate. The fix is titled `ci:`, a hidden changelog type, so
it does not open a 0.1.1 release PR.

**Consequences.** The next Release Please run on `main` finds PR #2 still labelled
`autorelease: pending` and releases it as `v0.1.0`. That run's `artifact` job then builds the
wheel and attaches it. No tag or release is created by hand (INV-101).

## D-279 — The release run installs the locked build tools; 0.1.0 is superseded by 0.1.1

**Context.** After D-278, Release Please created tag `v0.1.0` and its GitHub Release. The `artifact`
job then failed `release-package-invalid`: `scripts/build_wheel.py` runs the Poetry CLI, and the
release action installed no tools. Pull requests never saw this, because the quality action
installs the locked developer tools before its gates. The local simulation before release used a
developer environment that already had Poetry. A clean Python 3.11 virtualenv reproduces the
failure.

**Decision.**
- `.github/actions/release/action.yml` points pip at the fork's index (`./.github/actions/pip-index`)
  and runs `scripts/dev_tools.py install` before the checklist.
  `test_the_release_run_installs_the_build_tools_before_it_builds` holds the order.
- Every release step passed in a clean Python 3.11 virtualenv with only those tools: checklist,
  packaging check, commit injection, wheel build and `release_artifact.py --tag v0.1.0`.
- The workflow's local action is read from the tag, so `v0.1.0` cannot pick up the fix. The owner
  chose a new patch release over moving a published tag (INV-101). The fix is titled `fix:`, and
  Release Please releases it as `0.1.1` with its wheel. `v0.1.0` stays a GitHub Release with no
  asset.

## D-280 — Candidate history that does not bind the pin is ignored, not fatal

**Context.** CP-24 task 01, reported by the product owner as issue #8 against `v0.1.1`. One Source
of several held a Candidate history recorded at a revision other than its pinned snapshot. The
whole application then refused to load:

```
The local AART state could not be loaded.
  error [maintainer-composition-invalid]: cannot bind Candidate history for example-mcp-servers:
  maintainer Source scan does not bind the current pinned Source
```

`project_maintainer_source` raised on the mismatch, `read_maintainer_views` turned the raise into a
refusal of every view, and one inconsistent Source hid every other Source, every Candidate and
every Registry. The only recovery was deleting a file inside the data root by hand — and the
message named neither the file nor any command. `aart-cli source sync` did not clear it, because it
refreshes snapshots and never rewrites Candidate history (CP-24 task 03 owns the repair path).

The earlier contract was deliberate: a projection must not present a Scan from one revision as
Candidate data for another. That part stands. What did not follow is that the reader must refuse
everything else along with it. A Sync pins the snapshot before it records the Scan (CP-24 task 02),
so any interrupted Sync leaves exactly this state; it is a field state, not a corruption.

**Decision.**
- `scan_binds_current_pin` (`aart_cli/application/maintainer_views.py`) decides, once, if a
  stored Scan is Candidate data for the snapshot pinned right now. `project_maintainer_source`
  projects only a Scan that binds: an unbound one contributes no manifests, no Candidate states and
  no target registries, the Source reads `ATTENTION`, and its diagnostics carry
  `UNBOUND_SCAN_DIAGNOSTIC`, which names the remedy — synchronize this Source again.
  `tui_maintainer` already renders diagnostics as `Attention: …`.
- `read_maintainer_views` (`aart_cli/io/maintainer_views.py`) uses the same predicate before
  it adds a Scan to the list that feeds collection candidates and validations, so tolerating the
  Scan for the Source view cannot leak its Candidates into the rest of the composition.
- A Scan carrying **another Source's alias**, and health belonging to another alias, still raise
  and still refuse the composition. Those are misfiled data, not a state a Maintainer can repair.
  Unreadable history (`candidate-history-invalid`) still refuses too: nothing can say what it holds.
- This reverses the refusal half of the CP-14 contract on the owner's authority (issue #8).
  `test_history_from_the_previous_pinned_revision_refuses_composition` and
  `test_source_projection_refuses_a_scan_from_another_revision` are replaced by tests of the new
  contract rather than deleted.

**Consequences.** Sources are independent again: one Source in this state costs its own Candidates
and nothing else. A Hypothesis property over pinned/stored revision pairs holds that loading never
fails the composition. Targeted mutations: making the revision comparison always true, and dropping
the predicate from the reader, each turn the characterization tests red.

## D-281 — A Source Sync publishes the pin only after everything that can refuse has refused

**Context.** CP-24 task 02, the writing end of the state D-280 now tolerates. `execute_source_sync`
advanced the pin inside `sync_source_while_locked` and only then compiled the snapshot, reconciled
the Scan and wrote Candidate history. Every refusal in between — a compile failure, a reconcile
failure, an attempted registry mutation — left the Source pinned at a revision whose Candidates
were never recorded. That is exactly the store the product owner reported in issue #8.

The slice offered three shapes: write both in one transaction, do not publish the pin until the
history is ready, or record that the two are known to disagree. There is no transaction across the
snapshot store and the Candidate store, and recording a disagreement adds a third state without
removing the second.

**Decision.** The pin is published last. `aart_cli/application/sources.py` splits
`_sync_locked` into `_resolve_locked` (read current, offline, acquire, validate, identity) and
`_publish_locked` (publish, receipt check, disposition), exposed as `resolve_source_while_locked`
and `publish_source_while_locked` with `ResolvedSourceSnapshot` between them.
`sync_source_while_locked` composes the two and behaves exactly as before, so `aart-cli source sync`
and every other caller are unchanged.

`execute_source_sync` resolves, compiles and reconciles against the *resolved* candidate, and only
then publishes the pointer and writes the history. An `Ok` carrying a `SourceSyncOutcome` from the
resolve step is a synchronization that already ended — offline, or a refusal the request's fallback
retained — and its snapshot is the one already pinned, so it compiles from that and publishes
nothing.

**Consequences.** The window is now two adjacent writes: publishing the pointer and writing the
history. A failure between them still leaves a pin the history does not bind, which is why D-280
stays — the two tasks are one defect seen from both ends, and the reader must survive it. Everything
that actually refused in the field happens before the first write.

Evidence: `test_a_compile_refusal_never_advances_the_pin_it_could_not_reconcile` and
`test_a_refusal_after_a_pin_already_exists_keeps_that_pin_and_its_history` at the application
boundary, and `test_a_sync_that_fails_after_the_fetch_leaves_the_store_readable` over a real Git
repository and a real store, which ends by loading the Maintainer views. Targeted mutation: moving
the publication back in front of the compile turns all three red.

## D-282 — `aart-cli doctor` reports an unbound Candidate history; Source Sync is the repair

**Context.** CP-24 task 03. After D-280 and D-281 the state is survivable and no longer created,
but a store already in it had no way back. Three things were wrong at once:

1. Nothing outside the Maintainer screens said the Source was in that state.
2. `aart-cli source sync` refreshes the managed snapshot and writes no Candidate history — writing it
   is Maintainer authority — so running it on a Source whose pin had moved *created* the state and
   reported `unchanged` the next time.
3. The one command that does write Candidate history refused to run: `prepare_source_sync` called
   `_baseline`, which returned `Candidate history does not bind the current configured Source
   snapshot`. The only writer of the history refused to run over a store it had written itself, so
   the owner's only recovery was `mv …/candidates …/candidates.bak`.

**Decision.**
- `_bound_history` in `aart_cli/application/maintainer_sync.py` decides whether stored
  history describes the pinned snapshot. `_baseline` starts a Sync from *no* baseline when it does
  not, instead of refusing, and `execute_source_sync` carries Candidate state forward only from
  history that binds — a Scan at another revision is not a previous observation of this one.
  History carrying another Source's alias still refuses; that is misfiled data, as in D-280.
- `read_unbound_candidate_histories` (`aart_cli/io/maintainer_views.py`) reads the same
  disagreement for anything outside the Maintainer screens, and `aart-cli doctor` reports it under
  `candidate_history.unbound`, naming the recorded revision, the pinned revision and the remedy.
  A doctor run that finds one exits non-zero: the tool is not showing what the machine holds.
- No new repair kind was added to `aart-cli doctor --repair`. That machinery reviews and applies
  *installation* plans for one installed coordinate; rebuilding Candidate history is a Maintainer
  Source Sync, which is already reviewed, already leased, already refuses registry mutations, and
  already rebuilds the history for the pinned snapshot even when the revision has not moved. Doctor
  names it; Sync performs it.

**Consequences.** The repair is a command the report names, and the report is where somebody
already looks. The walkthrough records the whole loop as a check.
`test_doctor_names_a_history_that_does_not_bind_the_pin_and_sync_repairs_it` proves it end to end
over a real Git repository: refresh outside the screens, doctor exits 1 and names the remedy, run
Source Sync, doctor exits 0 and the Candidate is back. Targeted mutations: treating unbound history
as bound turns the review test red; dropping the finding from doctor's verdict turns the end-to-end
test red.

## D-283 — One dependency contract is one offer, naming the backend that will run

**Context.** CP-24 task 04, from issue #7: a review of one artifact listed both `Install its Python
dependencies with pip` and `Install its Python dependencies with uv`. Two mutually exclusive offers
read as two changes AART will make. The planner produced them: `_possible_remediations`
(`aart_cli/application/installation_planning.py`) returned one `InstallPythonPackages` per
backend in `readable & available`, while installing has only ever run one of them —
`select_python_installer` takes the preference when it is usable and otherwise the first by name.
The review and the install disagreed about how many changes there are.

**Decision.** The tie-break moves into the domain as `chosen_installer`
(`aart_cli/domain/python_runtime.py`): given every backend that could run, it returns the one
that will, honouring a preference only when that preference is among them. `select_python_installer`
now ends in it, and `allowed_remediations` reduces each dependency contract to that one offer
(`_one_installer_per_contract`) *after* the policy filter, so narrowing policy narrows which backend
is named rather than removing the offer. Nothing about the rendering changed: `remediation_change`
renders one line per remediation, and there is now one remediation.

**Consequences.** A review names the backend that will run, and approving it approves what happens.
The choice is one rule in one place, so the two cannot drift apart again: a review listing a backend
the installer would not have chosen is now impossible by construction rather than by coincidence.
Where the reader should genuinely choose between backends, that is a selection to design (B-132),
not two changes to approve. Targeted mutation: making the reduction a no-op returns both offers and
turns `test_two_usable_backends_are_one_offer_naming_the_one_that_will_run` red. Verified.

## D-284 — A review counts what a change is, not which effect kind carries it

**Context.** CP-24 task 05, from issue #7: installing one MCP server reported `2 launcher(s)
written`. Both files are `WriteFile` effects, and `_OUTCOMES` (`aart_cli/tui_consumer.py`)
maps one effect kind to one phrase, so the counter called both launchers. They are not the same
thing: one is the executable launcher a harness runs, the other the configuration file that harness
reads, one file per harness (D-264, INV-179). Installing into two harnesses said `3 launcher(s)
written`. The same table left a placement -- a Skill delivered into a harness, which has no launcher
at all -- as `1 other change`.

**Decision.** `EffectView` carries an `outcome` alongside its `kind`: what the change is to the
person reading it. `_outcome` (`aart_cli/application/consumer_views.py`) returns the kind
unchanged for every effect whose kind already says one thing, and splits `write-file` into
`write-launcher` and `write-configuration` on the `executable` flag the plan already carries -- read,
never guessed, because the launcher is the file written executable. `_OUTCOMES` is keyed by outcome,
phrases the two separately, and names the delivery and merge effects a placement plans instead of
counting them as "other change".

**Consequences.** One server installed into one harness reads `1 launcher(s) written` and
`1 configuration file(s) written`, and into two harnesses `1 launcher(s) written` and
`2 configuration file(s) written` -- a number somebody can reconcile with their own request. The
canonical plan is untouched: this is projection and wording, so no review digest changes. Targeted
mutation: collapsing `_outcome` back to one phrase for every `write-file` turns the new tests red.
Verified.

## D-285 — An execution announces its steps to a callback it is lent, never to a terminal

**Context.** CP-24 task 06, from issue #7: the Ready screen lists what will happen, and then the
installation runs silently until it is over. The only place that knows how far a plan has got is the
loop in `execute_repair` (`aart_cli/application/execution.py`), and that loop is application
code: it must not reach for a terminal, and the rendering must stay a pure projection so the report
and the review cannot disagree.

**Decision.** `execute_repair` takes an optional `observe: ProgressObserver`. It announces each step
twice -- once when the step starts, with no status, and once with the `StepOutcome` it got -- as a
`StepProgress` carrying the component, the effect, `index` of `total`, the status and the detail.
The announcement is the plan's own steps in the order they run, so it is the review projected, not a
second list. `execute_installation` and `execute_lifecycle` thread `observe` through (a lifecycle
announces its primary run only, never a restoration), and `_member_observer` stamps the artifact on
each report of a transaction member. `project_running_installation`
(`aart_cli/application/consumer_views.py`) folds the reports into a `RunningInstallationView`
by keeping the latest report per index, and `render_running` (`aart_cli/tui_consumer.py`)
draws it in the same shape the finished report uses, with `▸` for the step that is running.

The shell binds the two. `run_consumer_shell` lends a reporting handler a redraw callback for the
duration of one execution and takes it back in a `finally`, exactly as the credential terminal
handover already does; the handler is recognized by the `ProgressReportingHandler` protocol, so a
handler that cannot report is simply never lent one. `LocalConsumerActions.observe_progress`
(`aart_cli/io/consumer_actions.py`) accumulates the reports and projects them, and passes no
observer at all when nobody is watching.

**Consequences.** The reader sees which step is running and which are done, inside the shared frame
every other screen is drawn in -- no screen-specific skeleton (CP-22/CP-23). Rendering performs no
IO and holds no state: the view is a fold over what the execution already said. Nothing is written
to the plan, the receipt or any digest, so an installation that reports and one that does not are
the same installation. Targeted mutation: disabling the shell binding so the handler is never lent a
reporter turns three shell tests red. Verified.

## D-286 — A survivor inside the slice's own claims becomes a test, not a number

**Context.** CP-24 task 07 ran the gates and the scoped advisory mutation work for the whole batch.
`make quality` and a standalone `make integration` were green. The mutation runs over the two
modules this slice gave new behaviour to were not: `aart_cli/application/execution.py` left
18 survivors inside task 06's own claims, and `aart_cli/application/consumer_views.py` left
16 in `project_running_installation`. `_member_observer` could be replaced by a no-op,
`execute_lifecycle` could drop its observer entirely, a finished step could be numbered or named
anything, and the fold could drop the artifact, the effect kind and the detail. The drawn count was
passing by accident too: a test asserting only that `(2 of 2 done)` appears somewhere is satisfied
by a count that is wrong at every step before the last.

**Decision.** Every one of those became a test, in the files that already claim the behaviour, and
each was verified by applying the mutation by hand and watching the named test turn red. The
production code did not change: what was missing was the claim, not the behaviour. The survivors
outside this slice's claims -- CP-12's transaction preflight guards, the diagnostic strings, and the
older Consumer projections -- stay as findings; B-122 already records the last of those.

**Consequences.** `make unit` went from 4,316 tests to 4,325, and the scoped `execution.py` run from
254 killed with 170 unreached to 327 killed with 57 unreached. The slice's evidence log now records
one targeted mutation per task and this run's classification, so the next agent can see which
claims are held rather than infer it from a percentage.

Also recorded, because it cost an hour: after mutating a file by hand, clear `__pycache__` before
re-running. `sum(1 ...)` and `sum(2 ...)` are the same length, so the byte-compiled cache of the
mutated source was accepted for the restored source, and the restored code appeared to fail its own
test. The tool's own runs are unaffected -- mutmut works in its own copy -- but a hand mutation in
the working tree is not.

## D-287 — A test whose subject is a permission stands down where permissions do not apply

**Context.** The owner's first container run of the gates on an Enterprise instance failed
`tests/manual_test_lab_test.py`'s sealed-lab test: it seals a directory read-only and asserts that a
blunt `rm -rf` fails, which is the whole reason the refusal prints a longer command. The job runs as
root, root ignores the mode bits, the delete succeeds, and the test fails for a reason that has
nothing to do with the behaviour it guards. Two other files had already met this and each had grown
its own inline `skipIf`, worded differently and testing the predicate differently.

**Decision.** One shared guard, `tests/privileges.py`: `running_as_root()` and
`skip_if_root(relied_on)`. The guard reads `os.geteuid` at call time rather than capturing it at
import, so a test can say what it would do on a machine it is not running on, and it takes what the
test relies on rather than a whole sentence, so every skip reason reads `root ignores <the thing>`
and names something concrete. The alternative — weakening the assertion so it passes as root too —
was rejected: it would delete the claim rather than place it. A test with no subject on this machine
should say so, not pass vacuously.

**Consequences.** `tests/scope_teardown_test.py` and `tests/fs_test.py` were moved onto the shared
guard and their private copies are gone. The guard itself is now held by `tests/privileges_test.py`,
because the failure it prevents is otherwise invisible: a guard that never skips looks exactly like
a test that never needed one, right up to the container run where it does. No product code changed.

## D-288 — An executable requirement names a file, and a file name is not a slug

**Context.** The owner's container run failed with `ValueError: executable requirement is invalid`
because the image's interpreter is `python3.11` and `ExecutableRequirement` was validating its name
with `_ID_RE`, the canonical-slug pattern `RequirementId` uses. `python3.11`, `node20` and `clang-15`
are ordinary executable names that no author could express. The Product Specification lists
`ExecutableRequirement` among the requirement types and constrains its name nowhere, so this was an
implementation choice to correct rather than a contract to break.

**Decision.** `executable_name(value, label)` holds the rule a file name really has: one non-empty
line, no path separator, no whitespace, no control character, not `.` or `..` — a name a shell could
look up on `PATH` by itself. A requirement says *which* executable, never *where*, so a path is
still refused, and `RequirementId` stays kebab-case, because an identifier is this project's to
shape while an executable's name belongs to whoever built the machine.

**Consequences.** `InstallExecutable` had to move with it. `allowed_remediations` derives one
whenever the environment advertises an installer capability under the requirement's own executable
name, and that dataclass was validating with the remediation module's `_token`: a machine that can
install `python3.11` would have crashed the planner at the moment it offered to. Both ends now share
`executable_name`. The remediation module's other names — credential providers, runtimes, harnesses
— keep `_token`, because those are this project's vocabulary rather than the machine's.

## D-289 — CI takes its interpreter from an image, and `actions/setup-python` is gone

**Context.** The owner's Enterprise instance does not carry `actions/setup-python@v5`, and their run
failed at "Set up job" with `repository not found` even with `AART_CI_IMAGE` set and the step
conditioned to skip. The reason is the resolution rule: a step-level `if:` decides whether a step
**runs**, not whether its action is **fetched**. Every action a job references is resolved during
"Set up job", before any condition is read. Only a job-level `if` — a skipped job — prevents
resolution. So the escape hatch the workflows and the rollout page both offered could not work, and
no amount of configuration could have made it work.

**Decision.** Remove the reference. No workflow and no composite action in this repository names
`actions/setup-python`, and the `python-version` and `setup-python` inputs went with it. Every job
runs in a container and takes its interpreter from the image. `AART_CI_IMAGE` unset falls back to
`python:${{ matrix.python-version }}` in `pr-check` and to `python:$AART_RELEASE_PYTHON_VERSION` in
`release` and `deep-quality`, so the public run still exercises 3.10, 3.11 and 3.14 — one official
image each, rather than one runner with three downloads. `AART_CI_IMAGE` still replaces all of them
and `AART_PYTHON` still names the interpreter inside the image, so a fork's configuration is
unchanged.

**Consequences.** The prerequisite list changed shape: a runner that can run container jobs, and a
registry it can pull from, in place of an action from github.com. The rollout page's two claims that
an image "skips" the action were wrong for the resolution reason above and are corrected, with the
rule written down where the next reader of that page will meet it. The tests that hold the workflow
shape were rewritten first, because they are where the old shape was written down.

Recorded rather than fixed: the same trap sits in the registry template `registry init` writes,
where `actions/upload-pages-artifact@v3` is referenced from an always-running job, which defeats the
documented `AART_PAGES=false` escape hatch. That is a separate contract with a migration attached —
`BACKLOG.md` B-134.

## D-290 — A release pull request is gated on what it changes, not on everything

**Context.** The owner asked why a Release Please pull request runs the whole gate set when the same
tree passed it hours earlier on the change pull request. The release pull request changes four
files: `pyproject.toml`, `aart_cli/__init__.py`, `.release-please-manifest.json` and
`CHANGELOG.md`. Running 4,338 tests on three interpreters to prove four version literals costs about
51 runner-minutes per release and proves, for the most part, what was already proven.

INV-096 required "the normal required quality contract", which is what the workflows did. But two
neighbouring invariants already say the opposite for the same reason: INV-097 forbids repeating the
complete source test suite for a tree that has already passed it, and INV-102 forbids conflating PR
CI and release CI into redundant pipelines. INV-096 was therefore in tension with its own
neighbours, and the resolution belongs in the Specification rather than in a workflow that quietly
disagrees with it.

**Decision.** INV-096 is rewritten: a release pull request MUST still pass a *required* gate, and
that gate MUST prove every property the release pull request itself can break — the release identity
written into the tree, the artifact that identity produces, and the documents it rewrites — while
not repeating the full suite. The narrowing is **conditional**: it holds only while the release pull
request changes nothing but release bookkeeping. A release branch carrying anything else is gated as
an ordinary change.

That condition is the load-bearing half. Without it, narrowing the gate on a branch name would let
any commit pushed onto `release-please--branches--main` reach `main` through a gate that never ran
the tests. The gate therefore checks the diff rather than trusting the branch it is running on.

**Consequences.** The version the owner is releasing, 0.1.2, was gated the old way; this takes
effect from the next release. The wording is narrower than before, not looser: it names what must be
proven instead of deferring to "the normal contract", so a future reader can tell whether a given
gate satisfies it.

## D-291 — CP-25 is the active stream for the open post-release field reports

**Context.** After tasks 01–03 landed, CP-25 already held the planned withdrawal of usage reporting
as tasks 04–07. The owner then asked to make CP-25 the new active stream and add every open issue in
`M1F1/aart-cli`. The open product reports are #9 (Candidate count), #10 (Marketplace information
hierarchy), #11 (installation scope and Python backend choices), #12 and #16 (two distinct Variables
and Credentials layouts), and #17 (installed paths).

**Decision.** Append tasks 08–14 to CP-25 and keep 04 as the next executable task. Issue #11 becomes
two tasks because scope selects ownership, destinations and receipt identity, while the Python
backend selects a remediation/interpreter; combining them would make one TDD step change two
independent contracts. Issues #12 and #16 also remain separate: one separates repeated artifact
groups on screen 22, the other separates semantic sections inside screen 22a. Issue #17 is its own
Installed Artifact projection task. The complete written scope is reviewed by the owner before
production implementation starts.

**Consequences.** `plan.json` now carries CP-25.01–.14 and the slice has red-first acceptance
criteria for every new report. B-132 is scheduled as task 11 and B-134 as task 06. This planning
change does not decide the release version for removing `aart reporting`; that remains the explicit
owner decision already recorded in the slice.

## D-292 — Future telemetry starts at an Activity port, not at the withdrawn GitHub reporter

**Context.** The owner approved withdrawing GitHub-issue usage reports, the registry's static
dashboard, GitHub Pages and their workflows, then clarified that a future server/telemetry
integration should still have an adapter boundary to attach to. The existing reporting package is
not that neutral boundary: its model, routing, consent and transport are shaped around one registry's
`github-issues` advertisement and a prefilled issue payload.

**Decision.** Remove that package and its GitHub adapter completely. Keep Activity/receipts as the
durable source and introduce a transport-neutral application port plus a disabled/no-op adapter over
Activity records. The port contains no network, URL, authentication or GitHub semantics, and the
runtime does not transmit anything merely because the port exists. A future explicitly configured
HTTP adapter may implement it without changing the Activity domain or receipt store.

**Consequences.** No obsolete `UsageReport` schema is mistaken for the future telemetry contract,
and removal of Pages/issues does not force a future implementation back through command or TUI
code. Secret-safety INV-052 still applies to any future projection; defining an outbound payload,
consent/configuration and retry semantics remains future product work rather than being guessed in
CP-25.

## D-293 — The Dashboard counts Candidates by whether a maintainer can still act on them

**Context.** `Candidates: N` on the Maintainer Dashboard counted every durable Candidate record.
Promoted, Superseded, Rejected and Source Removed are lifecycle states the audit contract requires
to persist, so a source whose Candidates had all been promoted reported work that nobody could do:
two promoted Candidates read as two Candidates pending (issue #9). Deleting the records, or
excluding them from storage, would have traded a display fault for an audit fault.

**Decision.** Split `CandidateState` into two frozensets in the domain --
`ACTIVE_CANDIDATE_STATES` and `SETTLED_CANDIDATE_STATES` -- and derive the Dashboard's arithmetic
from them. The projection owns the split once: `MaintainerSourceView` gains `active_count` and
`settled_count`, `MaintainerDashboardView` gains `lifecycle_counts` plus `active_candidate_count`
and `settled_candidate_count`, and the renderer reclassifies nothing. `candidate_count` keeps
counting every record, so the durable history is still visible and still totalled.

**Consequences.** The screen leads with what is waiting and names the settled records only when
some exist, so a registry that has never promoted anything reads exactly as before. The view
refuses a breakdown that does not sum to the total, which makes a renderer that invents or drops a
state a construction error rather than a wrong number on screen. The two halves are asserted to
partition the vocabulary: a state in neither would silently vanish from the counts.

**What the mutation found.** Moving `APPROVAL_REQUIRED` into the settled half survived the first
test suite. It is the most literally pending state there is -- the Candidate is stopped exactly
because it wants a maintainer's decision -- so the classification would have hidden the very work
issue #9 is about. Two tests now hold it.

## D-294 — A Marketplace row leads with installation state and harnesses, not with the description

**Context.** The Fast block on a focused Marketplace row rendered the complete artifact summary,
and Verbose rendered it again through Artifact Details. The list was therefore hard to scan while
omitting the two facts that decide anything on that screen: whether the artifact is already
installed on this machine, and which harnesses it can be installed into (issue #10). The long
summary was emitted unwrapped, which is what overflowed a narrow terminal.

**Decision.** Fast leads with the coordinate, the approval standing, the installation state and the
eligible harnesses. The description is progressively disclosed: Verbose carries it exactly once
through `render_artifact_detail`, and Enter still opens Artifact Details for the complete record.
Installation state is read from `MarketplaceArtifactRow.installed_statuses`, which the canonical
lifecycle projection fills, and harness eligibility from the approved artifact projection. The
renderer neither probes the machine nor infers state from the artifact kind.

**Consequences.** Search and filtering are unchanged and still read the summary, so a word that
appears only in the description still finds the artifact even though the row no longer shows it;
a test holds that, because it is the obvious thing to break when prose stops being rendered. The
state is named with its harness and its exact lifecycle status rather than as a flat "installed":
`current` and `update-available` are different answers to whether there is anything to do, and a
targeted mutation collapsing them was killed by three tests. `tests/consumer_views_test.py` held
the old contract with `assertIn(row.summary, fast)`; that assertion is replaced by its opposite
plus the Verbose claim, rather than deleted, so the reversal is recorded where the old promise was.

## D-295 — An installation's scope travels with the operation, not with the preference

**Context.** `Settings.default_scope` was read at the effect boundary when the plan was built, so
it was the only thing that could decide where an installation landed (issue #11a). Two faults
follow from that shape rather than from the value: nobody could install one artifact elsewhere
without changing a global preference first, and a preference changed between review and execution
would have moved files the operator had already reviewed as going somewhere else.

**Decision.** The scope is chosen per operation and travels on `ConsumerUiCommand.install_scope`,
empty meaning "follow the stored preference". `ConsumerActionsComposition._host` takes it as an
argument and never writes it back: a one-off choice is an answer about this operation, not a new
default. `offer_install_scopes` in the application layer computes what may be offered — the
intersection of every resolved artifact's declared scopes, minus `project` when no project target
exists — and refuses rather than guesses when that intersection is empty, because installing
members with no common scope has no correct answer. `InstallScopeChoiceView` cannot represent an
impossible offer: it is never empty and its selection is always one of its own options.

**Consequences.** The preference keeps meaning what Settings says it means. A Hypothesis property
holds the offer as exactly the intersection over every shape of declaration, so a future artifact
kind declaring a new scope combination cannot quietly widen it.

**What the work found.** The first targeted mutation — making `_host` ignore its argument and read
the preference again — survived every unit-level test in the module, because none of them actually
installed anything. The test that kills it drives the real TUI from a Project default to a User
install and asserts the files landed in the home and not in the project. Writing it also exposed a
third `PREPARE_ACTION` construction site, the re-prepare after harness selection on screen 05,
which did not carry the scope; without the drive the choice would have silently reverted there.

**The screen.** Review Selection draws the offer, and only when there is something to decide: a
selection with one possible scope states a fact rather than presenting a control. The rows follow
the harness rows rather than leading them, because row order is cursor order on that screen and the
screen's act is choosing what to install into — leading with the scope would have moved the first
keypress of every existing install onto a different control, which the fixture `_INSTALL` caught by
suddenly installing into the project a test had just chosen to leave. Harnesses are drawn as boxes
and the scope as a radio, so the one answer does not read as one more harness. The second targeted
mutation — marking every scope row selected — was killed by the two tests that read the mark.

## D-296 — The Python dependency backend is chosen per installation, not per machine

**Context.** `preferred_installer` already ran from `prepare_configured_installation` down to
`chosen_installer`, and nothing ever supplied it: every install took the name-ordered default
(issue #11b). It was inert plumbing, and no test noticed, because no test passed it. Settings had
no preference to supply either, so an operator who wanted uv had no way to say so.

**Decision.** The backend is a per-operation choice travelling on `ConsumerUiCommand.python_installer`,
empty meaning "follow the preference", alongside but separate from `install_scope` (D-295): where an
artifact's files land and what resolves its dependencies are two questions, and answering one is not
answering the other. `ConsumerSettings.python_installer` stores the preference and defaults to `pip`,
the backend every Python that can build an environment already has, so the default is never itself
the reason an install cannot run. A one-off choice does not rewrite it.

**What may be offered.** `usable_python_installers` names the intersection `select_python_installer`
was already taking — specification, platform, policy — so the offer and the plan are one rule rather
than two that can drift. `prepare_configured_installation` reports it per artifact on
`PreparedConfiguredInstallation.python_installers`, measured where the machine was measured;
deriving it again in the frontend would let a screen offer a backend the plan then refuses, which
the operator would read as a fault in their own choice. `offer_python_installers` intersects those
sets: empty input is not a choice with no answer but a question that does not arise, and an empty
intersection is refused rather than resolved, because running two backends for one reviewed install
is what `chosen_installer` exists to prevent.

**The screen.** Review Selection draws the backends after the scope rows, for the reason the scope
rows follow the harnesses: each is an amendment to a plan that already exists, and the cursor opens
on the screen's own subject. Backends are radios; only a real choice is drawn.

**What the work found.** Two targeted mutations. Dropping the preference inside
`plan_artifact_installation` was killed immediately. Pinning the composition's preference to `pip`
**survived** the whole module, exactly as the `_host` mutation did in D-295 and for the same reason:
every test that could see it worked on an artifact with no Python dependencies, so the composition
was never asked the question. The test that kills it authors an artifact that really declares a
`requirements` contract, puts a `uv` stub on `PATH` so the machine reports both backends without uv
being installed, stores `uv` as the preference and reads the mark off the drawn screen.

**A second finding.** Four tests reached settings rows by ordinal — `cursor=3`, `range(3)` —
so inserting a control above Maintainer Mode silently toggled its neighbour instead. They now count
from `SETTING_ROWS`. A test that addresses a row by its position is a test that passes for the wrong
reason as soon as the screen grows.

## D-297 — A grouped list separates its groups, and nothing else changes

**Context.** Screen 22 draws each installed artifact as three lines — its coordinate, its
Configuration summary, its Credentials summary — and adjacent groups touched (issue #12). Reading
down the list, the only thing telling you whose Credentials line you were on was indentation, which
is exactly the work a grouped list is supposed to do for the reader.

**Decision.** One empty line between groups, drawn by the renderer when it already has lines, so
there is no leading blank and no trailing one. The separator is drawn, never a row: `rows` is still
one entry per artifact, so the cursor, search, selection and every keystroke mean what they meant.
Fast and Verbose are untouched, and the empty state is still its own single line.

**What the work found.** The targeted mutation — deleting the separator — fails only the
multi-artifact assertions, which is the shape a layout claim should have: the zero- and one-artifact
cases are about a list with nothing to separate and must stay green under it.

## D-298 — Two sections are drawn as two, and the spacing is never a row

**Context.** Screen 22a shows an artifact's ordinary configuration values and its credential
references — values AART stores and references it deliberately never reads. Both headings sat
against their own first row and against the other section's block, so the two read as labels on one
list rather than as the boundary between two kinds of thing (issue #16).

**Decision.** One empty line after each heading, and one between a completed Configuration block
and the Credentials heading. Nothing opens or closes the view with a blank: the boundary line is
appended only when there are already lines, so credentials alone still start on their own heading.

**The spacing is layout, not content.** `rows` is built from the identifiers and references
themselves, never from the drawn lines, so a separator cannot take a cursor, cannot be pressed and
cannot read as a harness holding nothing. Two tests hold that from the real screen source rather
than from the renderer alone, because a renderer's lines are not yet a screen. The credential
boundary is unchanged and tested where it lives: a reference is drawn by name and health, and the
view has no material in it to leak.

**What the work found.** The targeted mutation — dropping the blank between a completed
Configuration block and the Credentials heading — fails only the two-section assertions. The
configuration-only and credentials-only cases stay green under it, which is correct: a view with
one section has no boundary to draw.

## D-299 — Installed Artifact Details names recorded paths, and says when nothing measured them

**Context.** The view reported health, ownership and drift and never answered the first question
anybody opens it with: where is it (issue #17). The paths were available all along — the receipt
written when the effects ran records the artifact's root and every destination — but nothing
projected them.

**Decision.** Every path in the view is read off the receipt. None is reconstructed from a harness
layout, because an assumed path is a claim about somebody else's disk: the day a harness moves a
file, a reconstructed path is confidently wrong, while a recorded one is merely historical. An
installation with no receipt therefore claims no location at all rather than guessing one.

**The join is by component identity, not by path.** Each recorded path is paired with the
observation for its `ComponentId` — `delivery:<harness>`, not a path string — because that is how
the reconciler already addresses these things. Matching on the path would silently stop working the
first time a destination changed, and the domain will not even let the qualifier be dropped: a
`ComponentId(Component.DELIVERY)` with no harness raises, so the join cannot quietly degrade into
one that matches everything.

**Unmeasured is reported as unmeasured.** `installed_state._reported` deliberately drops an
undamaged payload observation nobody desired, so a reopened session's current state can legitimately
carry a delivery and no payload. The path is still the artifact's and is still named; its state
reads `unobserved`. Calling it `matched` would report a verification that never happened, and
omitting the row would hide the location the reader came for. An absent or divergent component is
named too, with what was measured about it — a view that goes quiet exactly when something is wrong
is the failure mode this replaces.

**The scope is reported only where one was recorded.** Only an MCP registration writes a scope down.
A delivery records a harness and a destination, so reading a scope off that destination would mean
deciding which directories belong to a project and which to a home — the guessed layout this
decision rules out. Registrations that disagree collapse to nothing rather than to whichever came
first. Fast names the payload and the places a harness reads it from; Verbose adds the launcher and
the interpreter, which are owned and real but are not what "where is it" means.

**What the work found.** The targeted mutation — the join's default `unobserved` changed to
`matched` — fails exactly the two honesty tests and nothing else, which is the shape the claim
should have: every test about *which* paths appear stays green, because the mutation is about what
is said when nobody looked. A real-TUI drive confirmed the case in the wild: after installing and
reopening in a fresh composition, the delivery read `matched` and the payload `unobserved`, and
reading `_reported` showed that was truthful rather than a broken join.

## D-300 — Pull-request title validation precedes every expensive CI action step

**Context.** An Enterprise fork smoke PR titled `test` correctly failed the Conventional Commit
validator, but the validator was last in the shared quality action. The required matrix ran its
full quality gates first, so a cheap, actionable refusal arrived only after expensive work.

**Decision.** At the owner's explicit instruction, promote B-135 into CP-25.15. Move the existing
validator step to the beginning of `.github/actions/quality/action.yml`, before workspace trust,
release-scope checking, index setup, tool installation and the canonical gates. It reads only the
checked-out release configuration and Python already present in the job image, so it needs none of
those prior steps. Keep the event guard, `PR_TITLE` binding, accepted-type policy and `pr-check`
aggregation unchanged; there is no second workflow or branch-protection setting to coordinate.

**Boundary.** The `pull_request` trigger still does not include `edited`. Editing a PR title alone
will not start a fresh run; solving that event-policy issue is separate from making the next run
fail fast. The ordering test proved the intended position: temporarily moving the title step
behind workspace trust made it red, and restoring the first-step order made it green again.

## D-301 — Redaction tests assemble token-shaped values instead of committing them

**Context.** The first full `make quality` after CP-25.15 passed its preceding gates and failed
the final `secret-shape-check`. CP-25.13 and CP-25.14 had each added a quoted fake token assigned
to `SECRET`. The gate found both the assignment and the token shape on each line. Enterprise push
protection scans shapes, not intent, so a fake literal still threatens the branch push.

**Decision.** At the owner's instruction, include this gate repair as CP-25.16. Build both
redaction fixtures with the existing `tests.credential_fixtures.access_token()` helper. Keep the
redaction assertions and scanner unchanged; do not suppress or weaken the gate. The first
scanner run was red in exactly those two test files, the focused tests and scanner are green after
the change, and deliberately restoring one literal turns the scanner red again.

**Verification.** Full `make quality` passed after the fixture change: 4,441 unit tests (1
skipped), 86.07% branch coverage, packaging and docs checks, and the final secret-shape check.
The integration gate reported its 395 tests as already included in unit. No production Python
module changed in this task, so no module-scoped mutmut run is applicable; the targeted
literal-restoration mutation holds the gate's claim.

## D-302 — Release CP-25 as 0.2.0 through a feat-titled pull request

**Context.** With `bump-minor-pre-major: false`, a `feat!:` squash title would jump from the
current `0.1.2` directly to `1.0.0`; `feat:` gives `0.2.0`. The reporting withdrawal removes an
old public verb, so this was an owner decision rather than an agent inference.

**Decision.** The owner explicitly chose `0.2.0`. Rebase CP-25 onto current `origin/main`,
preserving its released version files, then open draft PR
[#18](https://github.com/M1F1/aart-cli/pull/18) titled `feat: complete CP-25 consumer fixes and
reporting withdrawal`. The title passes `scripts/conventional_title.py` and is the expected
release-semantic squash title. Do not add a breaking `!` or merge before the required `pr-check`
matrix is green and the owner approves the PR.

## D-303 — Show wheel-first installation without promising anonymous private access

**Context.** A private Enterprise fork's direct wheel URL gave `pipx` an invalid wheel, while
`git+` required the pinned `poetry-core` build backend unavailable on the user's index. The owner
asked for a small parameterized README example for `pipx` and `uv tool`, deferring checksum work.

**Decision.** Document a public-readable Release URL with only repository address and version as
inputs, download the already-built wheel once, check its ZIP archive shape, and choose one local
installer. The check is before install so an HTML sign-in page is refused before any package runs.
Do not claim that `curl` authenticates to private Enterprise, that ZIP validation is an
authenticity check, or that `git+` needs no build backend. A per-release checksum is B-136, not a
silent promise in this README example. No release or runtime code changes.

**Follow-up.** Put the inputs and download in each installer block so each is runnable on its own.
Use `pipx --python "$(command -v python3)"` because `pipx` may otherwise select a different cached
interpreter; the cached 3.14 on the test machine failed, while the active 3.11 succeeded. Require
an existing Release asset, not merely a planned version or tag.

## D-304 — The generated registry's AART step is POSIX sh, not bash

**Context.** A registry created by `aart-cli registry init` was pushed to a real Enterprise instance
and every gate job failed on the first line of `Provide AART`:
`set: Illegal option -o pipefail`. The step declares no `shell:`, and Actions serves `bash -e {0}`
only when the image has bash; otherwise it falls back to `sh -e {0}`. The organisation's container
image carries git and Python and no bash — the same image that, earlier, carried neither `curl`
nor `gh` and motivated the `urllib` fetch in the wheel arm. The step died before it had chosen an
arm, so no repository variable could have helped, and the two bash-only constructs after it
(`${PACKAGE//\{version\}/$PIN}`, and a shim asking for `/usr/bin/env bash`) would have failed the
same image in turn.

**Decision.** The `Provide AART` script is POSIX sh. `set -eu` replaces `set -euo pipefail`; one
`expand` helper replaces both `${v//a/b}` substitutions and runs them through `$PY`, the
interpreter every arm already requires; the shim it writes asks for `/bin/sh`. Do not fix this by
declaring `shell: bash` — the image that raised it has no bash, so that turns a wrong answer into
a refusal. `tests.enterprise_ci_template_test.TheStepRunsOnAnImageWithoutBashTest` runs the script
under a real `dash` per arm, because macOS `/bin/sh` is bash and accepts every construct above, so
no developer machine can see this class of defect by running the script.

**Scope.** Only the step that declares no shell and runs inside the organisation's image. The
aggregate gate step and `.github/actions/aart/action.yml` both declare `shell: bash` and run on
the runner rather than in that image; changing them is B-138, not this.

**Follow-up.** A registry already initialised carries the old workflow in its own history, so the
fix reaches it only when the file is regenerated — the version pin in `.aart-cli-version` does not
govern the workflow that fetches the tool.

## D-305 — The git arm takes a credential the way the index arm already does

**Context.** With D-304 in place the provisioning step ran to completion under `sh` on a company
runner and then failed in the git arm: `could not read Username`, exit 128. A company's copy of
AART is private, and that clone carried nothing to log in with — the step's `env` held no token and
the registry's own checkout persists none. Git is the arm reached when nothing is configured, so an
organisation that sets no variable lands on the one arm that cannot work for it. Of the four arms,
only `AART_PACKAGE` could authenticate (B-141).

**Decision.** `AART_GIT_CREDENTIALS_SECRET` names a secret, exactly as
`AART_PIP_INDEX_CREDENTIALS_SECRET` does. A *variable* never holds the credential: variables are
not masked and are readable by anyone who can open the settings page. The step assembles the clone
URL at run time, masks each half that came out of the secret, keeps the credential out of `how` so
no log line carries it, and resets the checkout's `origin` afterwards — `git clone` records the URL
it was handed in `.git/config`, where every later step in the job could read it.

**A secret holding only a token is taken as one.** A service account's token is usually already a
secret; requiring `user:token` would mean copying it into a second secret just to prefix a name,
which is one more place to rotate and one more to leak. A value with no colon is the token, used
with the user name `x-access-token`, which GitHub ignores when the password is a token. Only the
half that came from the secret is masked: `***` over a public constant hides nothing and reads as
though it had.

**Scope.** The git arm only. The wheel arm stays anonymous: a release asset redirects to storage,
and `urllib` carries an `Authorization` header across redirects, so the naive fix would hand a
company token to a host that is not the instance. It is also unnecessary — git yields the tagged
source, and AART needs no build step, so the wheel's only advantage is size. Left in B-141.

**Evidence.** `TheGitArmCanAuthenticate` runs the step under a real `dash` against a `git` that
refuses an anonymous clone the way the instance did, and asserts four things: the refusal without a
secret (so the rest is not vacuous), the clone with one, that no line outside `::add-mask::` carries
either half, and that the checkout is left holding the bare URL.

## D-306 — The registry workflow tells Git to trust the workspace before the gates run

**Context.** With D-304 and D-305 in place the provisioning step completed on a company runner and
the very first gate failed: `registry format --check` answered `registry mutation requires a
writable local Git checkout`, pointing at `/__w/<repo>/<repo>`. Nothing was wrong with the
directory. A container job mounts the workspace owned by root and then runs the job as another
user, and Git refuses a repository it does not own — `detected dubious ownership`. Every AART
command that touches a registry meets it, the read-only ones included, because AART proves its
target is a real checkout before it acts.

**Decision.** The generated workflow marks the workspace safe immediately after checkout:

```yaml
- name: Trust the workspace
  run: |
    git config --global --add safe.directory "$GITHUB_WORKSPACE"
```

`--global` is load-bearing rather than habit: Git deliberately ignores `safe.directory` read from a
repository's own config, since a repository could otherwise vouch for itself. The grant covers one
directory — the one the job checked out a moment earlier — and lasts as long as the container.

**Why not fix it in AART.** The ownership rule is Git's, and working around it inside the tool
would mean AART deciding on a user's behalf which foreign-owned checkouts are safe to write. The
job knows the answer and Git provides the switch; the tool should not second-guess either.

**Evidence.** `TheWorkspaceIsTrustedBeforeTheGates` runs the emitted line under a real POSIX shell
against real Git and then asks Git what it now trusts, so a misspelled key or a variable the runner
never sets fails rather than passing on the text alone. Dropping `--global` turns the test red and
nothing else in the file.

## D-307 — A refusal only Git can explain repeats what Git said

**Context.** The failure above reached a maintainer as `make /__w/<repo>/<repo> writable and repair
its Git checkout, then run git status` — true, and unactionable. `verify_mutation_target` guesses
at a cause from what it can see (no `.git`, a registry nested inside a larger checkout) and falls
back to that sentence when every guess misses. But it had already run Git and thrown Git's answer
away, and Git's answer named both the cause and the remedy.

**Decision.** When no structural guess applies, the refusal carries Git's own sentence ahead of the
standing advice. `run_git_process` already reports a failure as `<label> for Git command <argv>:
<what git wrote>`; `_git_said` drops the argv half, which is this repository's own plumbing and
tells a reader nothing, and keeps the tail.

**Evidence.** `test_a_refusal_git_alone_can_explain_repeats_what_git_said` drives the one shape a
test can reproduce without a second user — a writable directory whose `.git` is not a repository —
and asserts both that Git's words arrive and that the standing remedy is still there. Silencing
`_git_said` turns that test red alone.

## D-308 — A registry that has chosen one representation refuses the other's verbs

**Context.** B-142. A real registry was left in a state no command could clear: one early
`publish` on the still-empty checkout wrote `aart.lock.json` and `aart.index.json`, a later
`promote` added the approved representation, and from then on `publish` skipped locking (by design,
`test_publish_gates_the_approved_representation_without_locking_it`) while `validate` kept checking
the files publish would not touch. The remediation it printed named two verbs that do nothing to
that shape. Separately, `registry scaffold` succeeded on the same checkout, wrote the older
representation's unversioned path beside the approved tree, and printed the next three verbs to
run — leaving a registry whose `build` ignores the new package and whose `validate` refuses the
snapshot it no longer binds. One command, no warning, three red gates.

**Decision.** Both authoring verbs now refuse a checkout that publishes approved versions, and say
what to do instead:

- `scaffold` refuses whenever `registry/versions/` exists, and names the `scan` → `promote` route.
- `publish` refuses only when the checkout carries *both* shapes, and names the legacy files to
  remove. A clean approved registry still publishes, unchanged.

**Why a refusal and not a repair.** Which representation a registry keeps is the maintainer's
decision and it is not reversible by inspection: deleting the legacy pair is correct when nothing
was authored in place, and silent content loss when something was — the authored package stays on
disk but leaves `registry/index.json`, so consumers stop seeing it with no error anywhere. A tool
that guesses here guesses wrong half the time.

**Scope.** This does not close B-057. The older representation still exists, is still read by
`consumer/runtime.py` and `sources/validation.py`, and is still the only shape `scaffold`,
`lock` and `publish` know how to write. This makes mixing the two impossible; removing one of them
is a separate, larger slice.

**Evidence.** Two e2e tests over the real `init` → `scan` → `promote` chain. The guard's predicate
is held in both directions: making it see nothing turns the new publish test red, making it see
everything turns the existing "publish still works on an approved registry" test red, and each
mutation kills exactly one test.

## D-309 — Generated Registry content has no maintainer-specific default

**Context.** The owner found `M1F1/aart-cli` in the generated Registry README and workflow and
asked that neither this repository nor the `M1F1` organization be an operational default. The
same identity appears in other generated guidance, release tooling, and configuration docs.

**Decision.** CP-26 gains step 17. Generated output, operational defaults, and public setup
examples must derive the repository from explicit configuration, use a neutral example, or refuse
missing configuration clearly. The implementation will select the smallest valid choice at each
boundary and test the emitted result. Historical records and the canonical specification may still
identify the actual target repository; those facts are not defaults.

## D-310 — Reject credential-shaped source before installing quality tools

**Context.** PR #21's matrix passed its tests after the first repair, then failed at the late
`secret-shape-check` gate because two tracked test assertions contained credential-shaped URLs.
That gate needs only Git and Python's standard library, while the full matrix spends many minutes
installing tools and running tests before reaching it.

**Decision.** Assemble those test URLs through `credential_fixtures.credential_url`, and run the
scanner in the composite quality action immediately after Git trusts the checkout, before release
scope inspection, index setup, dependency installation, or full quality. Keep the scanner in the
canonical full gate list as well, so local `make quality` retains its contract. An ordering test
holds the early position and turned red when the step was deliberately moved after installation.

## D-311 — `registry publish` remains the canonical aggregate

Date: 2026-09-18 · Status: accepted · Scope: CP-26 steps 2–3 and 18

**Context.** The first CP-26 handoff grouped `registry scaffold` and `registry publish` as two
legacy authoring verbs to delete. Characterization disproved that grouping. `scaffold` can only
write the older unversioned package shape. `publish`, however, already has approved-Registry
behaviour: it builds the canonical catalogs, validates and audits the Registry, then creates the
reviewed local commit without pushing it. Product Specification §164.7 also preserves the
independent CLI publication contract.

**Decision.** Delete `registry scaffold`. Keep `registry publish` as the convenient canonical
aggregate. CP-26 step 3 removes its older lock/index branch along with the legacy branches of the
individual maintenance commands; it does not remove the aggregate. Its current canonical path runs
build → validate → audit → commit. Step 18 turns publication readiness into one shared contract for
CLI `publish`, TUI Push and the generated Registry workflow, adding any mandatory format, strict/
frozen, lock-check and compatibility gates that the narrower aggregate does not yet hold. `lock`
remains available as a read-only check and reports that immutable version and promotion records
already pin what the older lock file used to resolve. `push` remains a distinct explicit action.

For avoidance of doubt, step 3 retains the canonical `lock`, `build`, `validate`, `audit`, `format`
and `publish` command surfaces. It removes only their older-representation branches and legacy
preparation beneath Push. `publish` never absorbs Push; D-312 places that separate action on
Registry Maintainer.

## D-312 — Registry Maintainer owns Push and derives readiness from committed Registry state

Date: 2026-09-18 · Status: planned · Scope: CP-26 step 18 · Supersedes: D-255 for the TUI

**Context.** D-255 removed TUI publication and required the maintainer to leave AART immediately
after it had validated and committed Registry bytes. The owner restored the convenience requirement
but located it on Registry Maintainer, where accepted state from the consumer-visible branch and a
temporary local Registry snapshot are already visible together. Attaching Push to individual wizard
success screens would duplicate the action, lose it after restart and make a transient UI flag look
like quality evidence. The safety boundary is approval versus publication, not TUI versus shell.

**Decision.** Screen 46's local Registry workspace row owns `[p] Push`. Initialization, rebuild and
single/bulk promotion merely return there; connected Registry snapshots, Candidates and Sources do
not own the action. The row separately presents the accepted snapshot, the local snapshot/`HEAD`
and publication readiness. A local snapshot different from accepted is expected unpublished work,
not an invalid Registry.

Readiness is recomputed from durable state. The containing worktree and index must be clean; `HEAD`
must identify the exact local snapshot; generated outputs must already be reproducible; and the
mandatory Registry publication gates must pass over those committed bytes. One application
contract is shared with CLI `publish` and the generated workflow, covering format check,
strict/frozen validation, the canonical lock check, reproducible build check, audit and required
compatibility checks. No wizard flag or commit subject is evidence. The row shows `Push: ready` or
`Push unavailable` with every failed check and actionable diagnostic. The key is active only for a
ready composition, and preparation plus execution recheck so changed state fails closed.

The target is selected conservatively:

- if AART was launched in an existing named Registry branch that is neither `main` nor the default,
  that current branch is the only target; a missing remote branch is created by the ordinary push;
- if the checkout is on `main`, another default branch or in detached HEAD, the maintainer enters a
  new branch name, suggested from the most recent producing action when the session still knows it,
  otherwise `aart/registry-update`;
- literal `main` and the configured and remotely advertised default branch are refused, and no push
  is forced;
- the exact recorded commit is pushed, never whatever `HEAD` happens to mean later.

The Git worktree containing `working_at` must prove that its root is the canonical Registry workspace
represented by the row and owns the eligible commit. If it is a Source or any other repository,
resolution stops there: AART does not walk onward to a parent Registry. The row remains visible with
the refusal so the operator can see why Push is unavailable. Existing CLI publication application
and I/O boundaries are reused; AART still does not merge or open a pull request.

This explicitly supersedes CP-23 task 05/D-255's product direction that removed Push throughout the
TUI. That task remains historical evidence for the earlier state; it is not an active acceptance
criterion. Push is restored only on Registry Maintainer's local-workspace row, not on promotion or
other wizard success screens.

## D-313 — Registry alias and installation target qualify configuration and credential bindings

> D-333 (2026-09-19) supersedes the explicit-sharing exception and shared-reference tests below.
> Each installation now requires separate input entry and a private provider item.

Date: 2026-09-18 · Status: accepted · Scope: general consumer input state / B-144

**Context.** Configuration and credentials belong to consumer installations regardless of whether
the Registry was synchronized from a remote URL or a local checkout. Marketplace and installation
coordinates already carry the alias, but the current input composer merges equivalent declarations
globally by `InputId`. The TUI's default macOS Keychain reference likewise derives one service from
user home and the account from input id, not from the owning artifact and target. Two remote-
Registry installations into different projects, as well as copies from `company` and
`company-local`, could therefore receive one value or credential binding merely because both
declare `token`.

**Decision.** Runtime input state belongs first to a stable alias- and target-qualified installation
owner: Registry alias, artifact kind and name, normalized destination context (project/user scope
and its concrete root), and harness/profile. The declared input id is unique only inside that owner.
Versions do not create a fresh owner by themselves, so a compatible update within that exact target
may preserve inputs under the existing migration rules; changing the Registry alias, project/user
destination or harness/profile always creates a different owner and never copies state implicitly.
The same MCP installed into two projects and one user-level harness therefore has three independent
configuration and credential-binding namespaces.

Ordinary configuration values, provider references, setup state, receipts and lifecycle dependency
edges all preserve this owner. Secret material remains solely in the provider. A user may explicitly
bind two owners to the same provider reference; only that deliberate equality creates a shared
credential and its dependant warnings. Equal input ids, names or payload digests never do. Updating,
reconfiguring, rotating or uninstalling one owner must leave the other's state untouched unless an
explicitly shared provider reference is itself the reviewed target.

For macOS Keychain, the complete logical key is exactly `Registry alias + artifact + project/user
root + harness/profile + input_id`; each distinct key creates or selects a distinct Keychain item.
The `service`/`account` encoding must be deterministic and collision-resistant. It should encode a
digest or other opaque identity for filesystem roots instead of publishing raw paths into Keychain
metadata. This rule is transport-neutral and applies to remote URL Registries today.

**Consequence.** B-144 owns the general correction. Its tests must turn the current
`InputId`-global composition, one-source-for-all-targets projection and Keychain-account derivation
red, then prove independent remote/local and project/user/harness values plus explicit shared-
reference behavior. B-143 consumes this capability; it is not where the identity rule originates.
Guidance text may still be deduplicated visually, but value ownership may not be. Receipts retain
enough non-secret target evidence to explain ownership.

## D-314 — B-144 precedes B-143 inside CP-26

Date: 2026-09-18 · Status: accepted · Scope: CP-26 steps 19–20

**Context.** The owner promoted the two newest backlog findings into CP-26. B-143 adds a local Git
checkout as a configured canonical Registry transport. Its issue review exposed B-144: consumer
configuration and credential references are currently composed by `InputId` rather than by the
complete installation target, a collision that already exists for remote Registries and would be
more visible when local and remote aliases expose equal packages.

**Decision.** CP-26.19 closes B-144 first by establishing the stable alias-qualified installation
target as the owner of ordinary input values, provider references, setup state, receipts and
lifecycle edges. CP-26.20 then closes B-143 by routing local Git acquisition through the same
Registry admission, validated snapshot, Marketplace, resolution and installation contracts as
remote Git. Transport never defines trust or input ownership.

The promotion did not reorder the active work: step 2 remained next when this decision was made and
is now complete. Step 19 is a prerequisite only for step 20. This makes the dependency explicit
without widening the legacy-removal increments now in progress.

## D-315 — CP-26 executes as ordered dependency phases and preserves command roles

Date: 2026-09-18 · Status: accepted · Scope: CP-26 ordering and terminology

**Context.** The owner requested a contradiction and sequence audit after the step-3 summary could
be read as deleting `publish` or Push. The plan also placed the README install-command execution
gate before the README rewrite, pointed the remaining author kinds at step 8 instead of step 12,
and ended with an unresolved Registry-authoring question despite the slice already depending on a
Source-owned authoring boundary. Historical CP-23 records still described D-255's now-superseded
removal of Push from the TUI without always naming the supersession.

**Decision.** Execute CP-26 in ordered phases: canonical Registry cleanup (1–5), author loop
(6–12), final README and executable documentation contract (13–17), explicit Registry Maintainer
Push (18), target-safe local Registry consumption (19–20), and one full-slice verification (21).
The README execution gate follows the rewrite; subsequent install-line edits rerun it.
Registry-origin authoring is outside CP-26.

Canonical `lock`, `build`, `validate`, `audit`, `format` and aggregate `publish` survive the legacy
removal. `publish` ends at the reviewed local commit and never pushes. Push is separately reviewed
and belongs only to Registry Maintainer's local-workspace row. CP-23 task 05/D-255 remains
historical evidence and is explicitly superseded by Product Specification §164.7/D-312/CP-26.18.

## D-316 — README is a consumer quick start and documentation index

Date: 2026-09-18 · Status: accepted · Scope: CP-26 steps 13–17 / Product Specification §168

**Context.** The prior CP-26 plan treated README as a page for two competing audiences and reserved
its second half for an authoring tutorial. The owner instead wants the ordinary user who needs to
install artifacts quickly to be the primary audience. Detailed explanations remain valuable, but
their presence inline currently buries adoption under authoring, Registry, Enterprise, quality and
release material.

**Decision.** README begins with the shortest complete route from installing AART to installing and
verifying an artifact. The TUI is the primary human route and a compact deterministic CLI path may
follow. Only after that working quick start does README briefly explain what AART is. A categorized
documentation index then links to the detailed consumer, authoring, Registry, Enterprise,
security/protocol, contributor/testing and release material moved into focused documents.

The current MIT License wording and copyright/footer remain the final README content. Detailed
material is moved, not discarded. The documentation gate executes the install forms and holds the
section order, bounded explanation, valid links and final License placement. Step 17 reruns it when
its removal of maintainer-specific defaults changes README.

## D-317 — Broad CP-26 gates run once at the end; each task proves only its damage radius

Date: 2026-09-18 · Status: accepted · Scope: CP-26 tasks 2–21

**Context.** Running the entire quality and integration surface after every CP-26 task would repeat
thousands of unrelated tests and slow the critical path without improving the evidence for the
increment just changed. The owner requires broad, full-scope testing only at the end of CP-26 while
retaining strong TDD and mutation evidence for each task.

**Decision.** Tasks 2–20 run red/green tests for the changed behavior, format/lint/type checks for
changed files and the measured damage radius, only the integration/E2E modules whose boundary is
affected, Hypothesis for universal claims, and scoped `mutmut` for changed production modules.
Specialized docs, schema, packaging or secret gates run when their inputs change. No task claims
completion without its targeted mutation and focused evidence.

CP-26.21 runs the broad repository closeout after all implementation tasks are done: full
`make quality`, full standalone integration/E2E where not already included, packaging, docs,
secret-shape and final cross-phase acceptance. Failures are narrowed and repaired with focused tests
before the necessary closing gate is repeated. CP-26 cannot be marked verified before task 21 is
green and recorded in the durable handoff.

## D-318 — `registry init` chooses the canonical representation before the first version exists

Date: 2026-09-18 · Status: accepted · Scope: CP-26 steps 3–5

**Context.** The old dispatcher treated a Registry as canonical only after a path appeared under
`registry/versions/`. A freshly initialized Registry therefore ran the retired lock/index compiler,
so its first `lock`, `build` or `publish` created the representation CP-26 removes. Presence of a
version cannot be the sole discriminator because an empty Registry is valid and useful.

**Decision.** The root `aart-registry.json` and `aart-source.json` manifests identify an empty
canonical Registry when no retired path is present. Any approved version record is still decisive,
so mixed state is recognized as canonical-plus-retired and refused rather than sent through a
legacy repair path. Retired paths are `entries/`, `aart.lock.json`, `aart.index.json`, and
unversioned package manifests/provenance. All retained maintenance commands and CLI Push refuse
those paths. Canonical `lock` is read-only, `build` writes the two `registry/` catalogs, and
`publish` remains build/validate/audit/local-commit without Push.

**Consequence.** Old `promote-native`/`vendor` tests that expect the retained gates to accept an
unversioned package describe the removed representation. Step 5 deletes that planning surface and
its fixtures rather than preserving a second definition of Registry validity.

## D-319 — Committed registry attestations bind the canonical registry state, not a compiled index

Date: 2026-09-18 · Status: accepted · Scope: CP-26 step 4

**Context.** `consumer/runtime.py::_registry_security_evidence` decided whether a committed
`security/index.json` described the registry in front of it by reading `aart.index.json` and
comparing `registry_id` and `registry_inputs_digest`. That file belongs to the retired
authoring-workspace representation. Step 4 removes the branch that produced it, so on every
canonical Registry the reader returned no evidence at all — silently, because absent attestations
are a legitimate state.

**Decision.** The reader recomputes `registry_state_digest(snapshot)` and compares the attestation
set's `registry_inputs_digest` against it, and compares the set's `registry_id` against the
already-validated `current.declared_source_id`. No catalog is consulted. Recomputation is the
stronger form: a commit that rewrote a catalog cannot assert the state its evidence was made for.

**Consequence.** `SecurityIndex.registry_inputs_digest` now carries the canonical registry state
digest. The field name is left alone in this step — renaming it touches the security schema, its
parser/serializer and the generated Registry CI, none of which step 4 owns. B-147 records the
rename and the fact that no shipped command writes a `security/index.json` for a canonical
Registry.

## D-320 — The consumer content port goes with the reference mechanism it served

Date: 2026-09-18 · Status: accepted · Scope: CP-26 step 4

**Context.** `load_local_consumer_service` built a content port that fetched an artifact from a
third repository by the commit pinned in `aart.lock.json` before an install could proceed. That is
the retired representation's external-reference mechanism: the approved representation records a
`REFERENCED` version as *declined* (`io/configured_offers.py::_declined`) precisely because the
snapshot holds no verified content for it.

**Decision.** The reference bindings, the acquisition helper and the port that consumed them are
deleted with the branch that produced them. The service takes the default
`_content_already_available` port. Approved content is vendored in the registry snapshot, and
`io/configured_installation.py::_materialize` publishes the exact approved object at install time,
so nothing is fetched behind the operator's back.

**Consequence.** `tests/consumer_runtime_test.py::test_registry_reference_is_fetched_by_locked_commit_only_for_selected_content`
characterized the removed mechanism and is deleted, not repaired. Offline behavior for approved
content is owned by the installation path and is covered there.

## D-321 — The native-reference verbs are withdrawn with the representation they wrote

Date: 2026-09-18 · Status: accepted · Scope: CP-26 step 5

**Context.** `aart-cli registry promote-native` and `refresh-native` are the only callers of
`plan_native_promotion` / `check_native_reference`. Both write exactly three files: an
`entries/<kind>/<name>.json` reference record, `aart.lock.json` and `aart.index.json`. That is the
retired authoring-workspace representation in full. (`aart-cli registry check-upstream` is a different
command on the canonical side — it re-resolves a *repository-adopted* package through
`io/registry_adoption.py` — and it stays.)

Step 4 removed the last reader of it. The approved consumer projection declines a version it cannot
verify content for, the Registry source validator refuses a checkout carrying those paths by name,
and canonical maintenance refuses the same shape in `_canonical_current`. So these two verbs
produce a shape that no AART consumer will install and no AART maintenance command will read.

The canonical representation has its own external-reference mechanism and has had one throughout:
`PromotionMode.REFERENCED` records a pinned source revision under `references/<digest>.json`, and
`registry_state_digest` digests `references/` alongside `artifacts/`. Nothing is lost by removing
the retired one; the capability exists on the canonical side of the strangler.

**Decision.** `promote-native` and `refresh-native` are removed from the CLI, from
`commands/registry.py`, from `CurationAction`, and from the curation runtime, together with
`plan_native_promotion`, `check_native_reference`, `plan_registry_entry_add`,
`resolve_native_acquisition` and the `NativeAcquirer` wiring that existed only to serve them. The
route an operator takes instead is the one `_canonical_current`'s remediation already names: author
in a Source checkout, then `aart-cli registry scan` and `aart-cli registry promote`.

**Consequence.** `RegistryEntry` and its parser go with them — nothing else constructs one. This is
a product-surface removal, not a refactor, and it is recorded as such. Backward compatibility is withdrawn for this repository (owner, twice),
so there is no deprecation period and no shim. Two documented commands stop existing in this
step.

## D-322 — `aart-cli security scan` reads the approved Registry, not an operator-supplied index

Date: 2026-09-18 · Status: accepted · Scope: CP-26 step 5

**Context.** B-147 recorded that `security scan` requires `--index FILE` and accepts `--lock FILE`,
both parsed with the retired lock/index schema, and that no shipped command produces either file
for a canonical Registry. The command therefore asks an operator for artefacts AART no longer makes.

`assess_installation_risk` needs an `IndexArtifact`, which is canonical and is exactly what
`registry_maintenance/promoted.py::promoted_registry_artifacts` projects out of an approved
Registry checkout.

**Decision.** `--index` is replaced by `--registry DIR`, an approved Registry checkout, and the
artifact is selected out of its projected catalog by the same `KIND/NAME` identity as before.
`--lock` is withdrawn: an approved version record already carries origin, revision, path and the
three digests, and `IndexArtifact.provenance` is built from it, so a second file asserting the same
facts is not evidence — it is a second thing to keep in sync. `BaselineScanRequest.lock` and the
`lock-missing` / `lock-evidence-mismatch` findings are deleted with it.

**Alternative rejected.** Withdrawing `security scan` entirely. It is the only way to obtain a
baseline attestation for one object without running a whole registry audit, `aart-cli security show`
and `verify` consume what it writes, and the canonical source for its one missing input exists. A
command whose input can be supplied honestly is fixed, not deleted.

**Consequence.** The `provenance-lock` finding keeps its meaning — it fires when an indexed artifact
and its provenance record disagree — and no longer has a lock to disagree with. `security/baseline.py`
loses its last import from the retired schema, which is what makes B-147 closable here.

## D-323 — D-318's "delete the inherited red set" holds for the lock/index tests and not for the vendoring ones

Date: 2026-09-18 · Status: accepted · Scope: CP-26 step 5, correcting D-318

**Context.** D-318 recorded that the thirteen tests inherited red from step 3 "describe the removed
representation" and are deleted with their fixtures in step 5 rather than repaired. Executing that
verbatim in step 5 showed the claim is true of one group and false of the other.

True of `tests/registry_quality_planning_test.py`'s lock/index tests: they assert that `validate`
requires a committed lock and index, that a compiled index must agree with a lock, and that
`lock` then `build` produces both files. Nothing produces those files any more, so the tests
describe a representation that is gone. Deleted here.

False of `tests/registry_vendor_license_test.py`: its twenty tests assert license discovery from a
taken subtree, the stated-over-discovered rule, copy-integrity failure on a hand-edited provenance
record, upstream drift reporting, and the QA-015 / LAF-45 note vocabulary. None of that is the
retired representation. They are red for a different reason — `aart-cli registry vendor` writes an
unversioned package that canonical maintenance refuses — which is a defect in a shipped command,
recorded as B-149 and promoted to critical.

**Decision.** Delete the lock/index tests. Keep the vendoring tests red, with B-149 naming the
defect they are failing on and why step 5 is not the slice that fixes it.

**Alternative rejected.** Deleting them to reach a green suite. That would remove the only coverage
of vendoring's license and drift behaviour and would erase the evidence that a documented command
bricks a canonical Registry. A red test that names a real defect is worth more than a green suite
that does not.

## D-324 — the README and the maintainer docs lose the withdrawn native-reference verbs

Date: 2026-09-18 · Status: accepted · Scope: CP-26 step 5

**Context.** D-321 withdrew `aart-cli registry promote-native` and `refresh-native` with the reference
mechanism they wrote. `tests/adoption_first_contact_test.py::test_the_readme_invents_no_command`
caught the README still naming `promote-native` in a worked example, in the prose that contrasts it
with `vendor`, and in the `## Interface` command tree; `docs/registry/maintainer-commands-v1.md`
and two tutorials named both verbs as the thing to use instead of vendoring.

**Decision.** Delete the verbs from every reader-facing document rather than describe them as
removed. Where a document told a maintainer to reach for `promote-native` because the upstream is
already a native source, the replacement instruction is `registry scan` + `registry promote`, which
is the shipped route for a reviewed Candidate from a native source.

**Alternative rejected.** A "removed in this version" note beside each mention. Backward
compatibility is withdrawn for this repository; a reader learns the command surface from these
documents and a withdrawn verb is not part of it.

**Consequence.** The README's command tree now matches `cli.build_parser()` exactly, which is what
the adoption guard compares against, and `docs/tutorials/vendoring-v1.md` no longer offers a
"when not to vendor" route through a command that does not exist.

## D-325 — the dependency and collection graph is checked in the approved representation's own path

Date: 2026-09-18 · Status: accepted · Scope: CP-26 step 5

**Context.** `validate_registry_graph` enforces two rules: `requires` resolves inside one registry,
and collection membership is derived from the collections rather than declared by the artifacts. Its
only caller was `build_registry_index`, which compiled the retired workspace's `aart.index.json`.
Deleting that function in step 5 left the validator with no caller at all, so an approved Registry
reached `validate`, `audit` and `publish` with neither rule checked.

**Decision.** Bind the validator into `registry_maintenance/planning.py::_native_registry_content`,
in the promoted branch, over the artifacts `promoted_registry_artifacts` compiled and the
collections `_collections_without_index` read. It is representation-independent — it takes
`IndexArtifact` values — so it moves to the path every maintainer command already arrives on, and
the derived memberships flow out with the artifacts instead of into a second catalog.

**Alternative rejected.** Leaving the validator uncalled and recording the loss as backlog. A
deletion slice may not quietly drop a rule the Product Specification states; the smallest choice
that preserves the invariant is to rebind it, and it costs nine lines.

**Consequence, and one refusal that is now single-shaped.** `dependency_scope_error` had a second
wording for a dependency the registry *references* from another origin. That shape was the retired
workspace's `entries/` records: the only producer of `referenced_origins` was the workspace compiler,
so nothing can tell the two apart any more. The parameter is removed from `load_native_source` and
`_validate_declared_dependencies` and the refusal states the one thing that is true. If the
REFERENCED promotion mode should re-introduce the distinction, that is a task-19-or-later question,
not a compatibility shim.

## D-326 — close B-149 before CP-26.6 by promoting every vendored version

Date: 2026-09-18 · Status: accepted · Scope: B-149, before CP-26 step 6

**Context.** Step 5 left `registry vendor` writing an unversioned package that canonical maintenance
refuses. Its retained tests cover license discovery, copy integrity, drift and delivery. A further
red test showed that re-vendoring into a second immutable version also needed the Registry graph to
accept two versions of one identity.

**Decision.** Repair B-149 before starting step 6: a shipped command that makes its own Registry
unreadable blocks the CP-26.21 acceptance gate. The maintainer stages authored wrapper files inside
the destination version directory. `vendor` projects the package, assesses its exact bytes, then
uses `plan_bulk_promotion` to write the immutable version, promotion record and derived catalogs in
one reviewed workspace plan. `revendor` reads the latest approved version, reports drift against
that copy, and writes a new version without altering the prior package. The Registry graph keys
duplicate detection by identity **and version**; dependencies pass when an approved version matches
their bounds, while collection membership is assigned only to matching versions.

**Consequence.** B-149 closes when the retained vendoring modules and canonical Registry gates are
green. The old unversioned authored wrapper and `promote-native` expectations in those tests are
replaced with versioned staging and current commands. CP-26.6 follows this repair; the numbered
plan's remaining steps stay in order. No compatibility route is added.

## D-327 — the authoring field surface is discovered, and what cannot be read is named

Date: 2026-09-19 · Status: accepted · Scope: CP-26 steps 6 to 12

**Context.** Steps 7 to 12 generate `aart.yaml` from the fields `protocol/authoring.py` accepts. A
generator holding its own copy of those names goes one field stale the next time the parser changes,
and no test fails. The first draft of the collector keyed on call sites that pass a `required=` or
`optional=` keyword, which silently dropped the two `_nested_type(value, "transport", path=path)`
sites — a call that accepts a field set by passing none.

**Decision.** The collector discovers field-accepting helpers from their signatures (a keyword-only
`required` or `optional` parameter) rather than from a list, and reads a wrapper's own fixed fields
out of its body, so every call to a helper is a site and carries what the helper itself demands. A
field set that cannot be resolved statically — a name, a set built with an operator, an f-string
label — is reported as `unresolved` rather than as empty, because an empty set would tell the
generator the site accepts no field, which is the one answer that produces a silently incomplete
manifest. It lives in `tests/`: runtime code never reads its own Python source.

**Consequence.** Seventeen sites are reported, three of them unresolved, all in the dynamically
dispatched input and descriptor parsing. A new parser field, helper or call site turns the surface
tests red.

**Amended 2026-09-19, while starting step 8.** "Unresolved" first meant "reports nothing", and that
lost real field names: `_parse_input` builds its optional set with `|`, and `_parse_dependencies`
assigns `required` in three branches and passes the variable, so `required`, `help`, `default`,
`validation`, `pyproject`, `lock` and `path` were reported by no site at all -- exactly the names a
skeleton could omit with nothing failing. An unresolved site now reports every name the reader
*could* see, including the literals inside a computed expression and the literals assigned to a
local variable anywhere in the function that passes it. The union over branches is an
over-approximation, which is why the site stays marked unresolved: the names are what could be
read, not a promise that there are no others. Reporting nothing was the worse error, because it
reads as "this site accepts no field".

## D-328 — the YAML emitter refuses rather than writes something that reads back differently

Date: 2026-09-19 · Status: accepted · Scope: CP-26 steps 7 to 12

**Context.** `aart-cli author init` writes `aart.yaml` and AART has no runtime dependencies, so the
emitter is ours. A hand-written YAML emitter's characteristic failure is not a crash: it is a
document that parses, and parses as something else -- a string `"true"` returning as a boolean, a
`#` turning the rest of a value into a comment, a sequence item reading as a mapping.

**Decision.** `emit_yaml` is specified as `parse_yaml`'s inverse and tested as one, by a Hypothesis
property over generated documents. Quoting is decided by asking `_scalar` whether the plain form
comes back identical, rather than by a second list of YAML's special forms. Where the subset cannot
express a value -- an empty block, an invalid key, an out-of-range integer, a bare scalar document
-- the emitter returns `Err` naming the position instead of writing something close. Comments are
addressed by path, and a comment aimed at a position the document does not have is a refusal, for
the same reason step 6's collector reports an unresolved field set rather than an empty one: the
silent version of that mistake produces a generated manifest nobody notices is wrong.

**Consequence.** Steps 8 to 12 generate documents by building a `JsonValue` and a comment map, and
cannot produce an `aart.yaml` that reads back as a different document. `str.splitlines` ends a line
on `\x85`, `\u2028` and `\u2029`, which `ord(c) < 32` does not catch; the plain-scalar rule
requires `text.splitlines() == [text]` and an exhaustive test derives that set from Python rather
than listing it.

## D-329 — a generated manifest is verified by the parser before it is offered to anybody

Date: 2026-09-19 · Status: accepted · Scope: CP-26 steps 8 to 12

**Context.** `aart-cli author init` generates `aart.yaml`. The static half of the anti-drift defence is
D-327's oracle: a test reads `protocol/authoring.py` and fails until the skeleton names every field
it finds. That holds the *field names*. It does not hold the rest of what the parser demands -- that
`artifact.name` is a slug, that an `mcp` has stdio transport and a python launch, that a secret
carries no `example`. A generator that wrote those rules out again would be exactly the second
authority on the schema §1.3 forbids, and the first person to discover the copy had drifted would
be an author being told their own edits were wrong.

**Decision.** `author_skeleton` parses the document it just emitted with the real
`parse_author_manifest` and returns that `Err` when it refuses. No rule the parser owns is restated
in the generator; `GENERATED_KINDS` names what this build can *build*, and everything about whether
the result is valid comes from the parser reading it. The CLI's `--kind` choices come from
`get_args(AuthorKind)` for the same reason.

**Consequence.** An `author init` that would have written a manifest the author's next command
refuses now refuses first, with the parser's own words. The cost is a parse per invocation, which is
microseconds on a document this size, and one import edge from `aart_cli.authoring` to
`aart_cli.protocol.authoring` -- both pure, so no effect boundary is crossed. It also makes
the emitter self-checking in production rather than only under test: an `emit_yaml` regression that
produced something the parser reads differently surfaces as a refusal instead of a bad file.

## D-330

**`aart-cli author check` reads the author's tree through the Source Sync reader.**

**Context.** `check` must issue the verdict `registry scan` will later issue. Discovery and parsing
are already shared functions (§1.4), but *what files exist* is a third input, and a checker that
walked the tree itself could disagree with the reader a Source Sync uses -- about size limits,
about what is excluded, about symlinks -- and then accept a manifest the scanner never sees, or
refuse one it would have read.

**Decision.** `read_author_workspace` is the only entry point, and it builds a
`LocalSnapshotRequest` for the real `read_local_snapshot` under a `working-tree` alias and a
synthetic `ConfiguredSource`. The command holds no walk of its own.

**Consequence.** `check` and a Source Sync see the same file set by construction, and any future
change to snapshot limits reaches both at once. The cost is that the author's root is described as
a local source for the duration of one read, which is a value built in memory and never written to
configuration.

## D-331

**A generated payload entry carries its executable bit.**

**Context.** `aart-cli author init --kind hook` writes a `run.sh` that the generated `hook.json` names
as `${SCRIPT_DIR}/run.sh`. `package_hook` refuses a package whose script is not executable -- "the
harness could not run it" -- and that check happens at install time. Compilation does not perform
it: probed directly, a hook with an unexecutable script compiles cleanly and would be promoted into
a Registry. An `init` that wrote the file without the bit would hand an author a workspace that
passes `author check`, passes `registry scan`, and then fails on somebody else's machine.

**Decision.** `AuthorSkeleton.payload` and `_Blueprint.payload` hold `PayloadFile(path, content,
executable)` rather than a `(path, content)` pair, and `write_author_skeleton` chmods the file when
the flag is set. The alternative -- telling the author in a comment to run `chmod +x` -- moves a
requirement AART can satisfy into a step an author can skip.

**Consequence.** One more field on a value that several tests unpack, which is why the change
touched them. The writer now makes a mode decision, which is a filesystem concern and belongs in
`io/` where it now lives; the generator only declares the intent. No other kind sets the flag
today.

## D-332 — One portable aart-cli home and harness-owned installed files

Date: 2026-09-19 · Status: accepted, implementation pending · Scope: CP-26.18a / CP-26.19

**Owner decision.** The product/distribution/executable and tool-owned namespace are `aart-cli`,
including `aart_cli` imports and `AART_CLI_` environment variables. Every active reader, writer,
manifest/schema identifier, generated template, CLI/TUI label, packaged entry point and public
example is reconciled by CP-26.18a. Historical records and third-party filenames are not renamed
into fictitious history. There is no compatibility alias, path fallback or migration command.

macOS and Linux use `~/.aart-cli` for all tool-owned user data, or an explicit normalized absolute
`AART_CLI_HOME`. The root contains tool configuration, immutable canonical objects, acquired Source/
Registry state, target-qualified installation receipts, activity/setup metadata, cache, locks and
transient state. Project receipts are also central metadata; there is no project-local receipt
mirror. No artifact configuration value or secret is stored as global state there.

A concrete installed artifact owns its files inside the selected harness's supported paths. MCP
payload, launcher, ordinary configuration and private runtime are together under its `aart-cli/`
namespace, qualified by Registry alias and artifact. Claude/user and Tabnine/project have separate
trees and registrations. Immutable objects may be shared centrally; mutable runtime trees and
input state may not. Built-in and custom profiles must provide safe distinct target paths or refuse.
Keychain/other providers and administrator policy retain their separate ownership. Machine policy
cannot be bypassed by selecting another application home.

**Supersession.** D-071's shared multi-harness runtime premise and central runtime placement are
withdrawn. D-264's local ordinary-value ownership is retained and narrowed to one complete
installation; its shared-launcher premise is withdrawn. Product Specification §§84–85, 96, 169 and
INV-244–247 are authoritative. One home simplifies path resolution; it does not eliminate OS secret,
process, dependency or harness adapters.

**Execution order.** Add CP-26.18a before 19 without renumbering existing tasks: the plan now has 22
tasks and task 21 remains the final broad verification. 18a changes namespace/home policy and
establishes target path contracts; 19 wires installation identity, private trees, inputs and
lifecycle end to end. This planning segment changes no live installation or runtime code.

## D-333 — No cross-installation configuration or credential sharing

Date: 2026-09-19 · Status: accepted, implementation pending · Scope: CP-26.19 / B-144 / B-150

**Owner decision.** Selecting four harnesses creates four installations. Every new installation
collects its required ordinary configuration and secrets separately, even when declarations or
user-entered text match. Two variables and one secret on four harnesses mean eight ordinary input
fields, four secure entries, four ordinary files and four distinct Keychain items for that secret.
The provider creates those records. Identical manually entered secret text is permitted without
comparing values or requiring four upstream tokens.

No cross-installation reuse, copy-answers option, prefill, credential picker or shared-provider
binding is offered by TUI, CLI or automation. Headless execution supplies each target's bindings
independently and fails with a target-qualified diagnostic if any are missing. Compatible inputs
may survive update/repair only for the same stable owner: Registry alias + artifact kind/name +
scope + concrete normalized target root + harness/profile, then input id. Version is not an owner.

Receipts and Credentials/Installed views may aggregate metadata centrally. Configuration values
stay with the installation; secret values stay with its provider item. An uninstalled owner's
retained credential does not become a global reusable credential. Uninstall, rotation or repair
cannot mutate another installation's files or inputs. Collection ownership reasons may share one
existing complete owner; they do not join different targets or provider items.

**Supersession.** D-313's explicit-sharing exception and its shared-reference acceptance test are
withdrawn. Product Specification §§38–39, 96, 154.6, 161.5–8, 169 and INV-057/190/196/243/246 now
state independent ownership and separate entry. Shared guidance may be deduplicated, input fields
and answers may not. B-150 is promoted into mandatory CP-26.19 acceptance; B-144 and B-143's tests
must reject cross-owner binding rather than establish sharing. No sharing feature is scheduled.

## D-334 — CP-26 may break old contracts; implementation checks stay proportional

Date: 2026-09-19 · Status: accepted · Scope: all of CP-26

The owner explicitly accepts breaking changes across the entire epic: the product is starting and
has no users requiring preservation of old commands, paths, names, schemas, formats or internal
rules. Implement the accepted Product Specification directly. Do not build compatibility aliases,
old-format readers, parallel state, migration commands or deprecation periods solely for prior
behavior. Historical evidence remains history; tests for withdrawn behavior may be updated or
removed, while still-required behavior and external harness contracts remain held.

The owner also requests proportionate implementation testing. Use focused existing tests and
small smoke checks for actual changed claims: new command/path behavior, complete installation
identity, distinct Registry paths, and no file/configuration/credential interference between
owners. No compatibility matrix, new assertion per mechanical rename, broad repeated suite or
unrelated mutation campaign. Record the required targeted semantic mutation and scoped mutmut for
material behavior within the task; namespace substitutions are not separate semantic claims.
D-317 still assigns full quality/integration/release-facing verification to CP-26.21. Do not weaken
those gates or hide failures of the accepted contract. This planning-only segment needs document
and plan checks, not application tests or mutation of unchanged runtime code.

The owner's additional Registry clarification is mandatory: remote alias `company` and local alias
`company-local` denote separate installation entities even when upstream identity, version and
package digest match. Runtime paths include the alias, for example
`~/.claude/aart-cli/mcp/company/github/` and
`~/.claude/aart-cli/mcp/company-local/github/`; registration keys, receipts, inputs and Installed
rows remain distinct. CP-26.19 holds the identity/path rule and CP-26.20 exercises both acquisition
routes. Immutable package objects alone may share storage.

## D-335 — Revised product contracts require revised evidence and a current handoff

Date: 2026-09-19 · Status: accepted, documentation aligned · Scope: CP-26 planning audit

The owner requested a consistency/readiness audit before implementation. Product Specification
§169 controls the installation revision. Its earlier runtime, Collection, input, registration and
version-invariant wording is aligned directly, so readers do not need to infer which contradictory
paragraph wins. Collection reasons may retain one exact owner; host prerequisites/help may
aggregate; installation values, provider items and runtime state may not cross owners. Bulk
transaction receipts link per-owner receipts. Shared harness files require coordinated fragment
updates even across application homes.

Historical VERIFIED slices and passing tests remain evidence of the contract tested then. They
are not proof of the revised contract. INVARIANT_TRACEABILITY now includes INV-243–247 and marks
affected claims PARTIAL/CONFLICT with explicit CP-26.18a/19/20 proof obligations. Earlier decisions
and slices carry supersession notices. B-121's shared-reference repair is absorbed by independent
ownership in 19; B-076 may group guidance but must not merge required input fields.

Root execution instructions follow D-317/D-334's proportionate checks and final gate at 21.
CODEX_GOAL, slice index, NEXT, status and local handoff identify the current 13/22 checkpoint and
14 as next. Public guides containing retired protocol descriptions are labelled historical pending
B-151; warnings do not count as completing their rewrite. Current code/examples remain actual
baseline evidence until the implementation task updates them; the accepted specification shows
the target. CONTRACT_ALIGNMENT records the audit scope, resolved conflicts and remaining work.

No blocking product contradiction was found in the reviewed installation contract. No runtime
change, installation claim, task completion or release readiness follows from this audit. The
existing implementation order is retained, and no broad suite is run for documentation changes.

## D-336 — A public document nobody links is not documentation

Date: 2026-09-19 · Status: accepted · Scope: CP-26 steps 14–16 / Product Specification §168

**Context.** `scripts/docs_check.py` reads every link in the repository and refuses one whose
target does not exist. Nothing read the documents and refused one that no link reaches. At the
start of CP-26.14 the README linked 15 of the 25 documents under `docs/`; the other ten were
written, reviewed and merged, and no route on the page reached any of them.

Unreachable is the commoner of the two failures and the quieter one. A broken link is reported by
the person who clicks it. A document nobody links is found by nobody, and the page goes on sending
readers to the subset somebody remembered while the rest ages out of agreement with the product.

**Decision.** The README's `## Documentation` index links every Markdown document under `docs/`,
and `DocumentationIndexTest.test_every_public_document_is_reachable_from_the_index` fails by name
for any that it does not. Adding a public document therefore includes adding its index line.

`docs/refactor/**` is excluded and a separate test refuses any link into it: those files are the
migration's working record, addressed to the next agent, and are not part of what a reader is
offered. A document that genuinely has no public reader belongs there, not under a category
heading — the choice is where it lives, not whether it is indexed.

The index is grouped, and no link sits outside a group: twenty-five links under one heading is a
directory listing, which the reader already had. The Product Specification is the first group
rather than a lead sentence, so the rule carries no exception.

**Consequence for step 15.** Moving a README section into a focused document is not complete until
that document is in the index. Step 16's executed gate inherits both claims.

## D-337 — The README is the route, the orientation, the index and the licence

CP-26.15 moves §1.6.4's detail off the page. Six hundred and thirty-nine lines of it went, verbatim,
into eight documents: `docs/install/installing-aart-v1.md`, `docs/using/consumer-lifecycle-v1.md`,
`docs/authoring/authoring-an-artifact-v1.md`, `docs/registry/maintaining-a-registry-v1.md`,
`docs/ci/running-inside-a-company-v1.md`, `docs/development/packaging-and-interface-v1.md`,
`docs/development/quality-gates-v1.md` and `docs/release/releasing-v1.md`. Each is in the index,
which D-336 requires and which is what makes this a move rather than a deletion.

**Decision.** The page is exactly four sections, in this order: `Install an artifact`,
`What AART is`, `Documentation`, `License`. Held as the whole list by
`OrientationTest.test_the_page_is_the_four_sections_it_is_meant_to_be_and_ends_at_the_licence`
rather than as "the licence is last", because a section growing back onto the page is the failure
the move was for and it would pass a claim that only looked at the end.

**Heading levels.** A document holding one moved section takes that section's heading as its `#`
and promotes its children; a document holding several takes a new `#` and leaves the moved levels
where they were. Both are the same rule -- the document's top level is `#` and relative depth is
preserved -- and neither rewords anything.

The one wording change is the quick start's pointer, which was an anchor into a section on the same
page and is now a link to `docs/install/installing-aart-v1.md`. Held by
`InstallDocumentTest.test_the_quick_start_still_hands_the_reader_this_document`.

## D-338 — The command surface is the README and the documents it links

`ReadmeCommandSurfaceTest` required every shipped top-level command to be named on the README. After
D-337 most of them are named one link away, and the choice was to narrow the claim to what is left
on the page or to widen it to what the page reaches.

Narrowing would have made the move look like deletion: a command documented only in
`docs/release/releasing-v1.md` would count as undocumented. Widening to all of `docs/` would let a
command be "documented" by a file no route reaches, which is the failure D-336 exists to refuse.

**Decision.** The surface is the README plus the documents it links, read from the page's own links
rather than listed in the test. `DocumentedCommandSurfaceTest` holds both directions as before: no
shipped command without a route to it, and no invented subcommand. Its third test refuses the
degenerate reading in which the linked set is empty and the claim becomes vacuous.

## D-339 — A fork-safe link's depth is read from where the file sits

`../../releases` resolves against `host/owner/name/blob/branch/<the file's directory>/`, so the two
steps up that reach the repository root from the README reach `blob/branch/` from a document two
directories down -- a page about a file, not the releases. `docs_check` had the root-level form in a
literal allowlist, so moving the install text under `docs/install/` would have made the correct link
a DOC002 and the incorrect one pass.

**Decision.** `_repository_relative(path, root)` computes the allowed forms per file: one step up
per directory between the file and the root, plus two. Held by
`RepositoryRelativeLinkTest.test_the_count_of_steps_up_is_read_from_where_the_file_sits`, which
also refuses both the too-short and the too-long form from a nested file.

## D-340 — The install lines are executed by the gate that already builds a wheel

Step 16 asks for the documented install lines to be run rather than described. Three questions had
to be answered to do that.

**Where the gate lives.** Not as an eleventh entry in `QUALITY_GATES`: the `integration` gate
discovers `*e2e_test.py`, and `tests/install_routes_e2e_test.py` is picked up by it and by `unit`
without a new gate, a new row in the gate table or a heading that says eleven. The driver is
`run_install_routes` in `scripts/distribution_smoke.py`, which already builds and validates a local
wheel for the lifecycle smoke; this is an extension of it rather than a second one.

**What counts as a documented line.** Every fenced `sh` block in
`docs/install/installing-aart-v1.md`, read from the document rather than transcribed into the test,
with `X.Y.Z` replaced by the version just built and the line handed to a shell exactly as written --
`$(pbpaste)` included, because the substitution is part of the line and a line that only works
without it is not the line on the page. Each block is classified: `clipboard`, `disk` and
`authenticated-download` are run; `network` and `consumer-example` are declined with that reason
recorded; anything else is `unclassified` and fails the gate. A line added to the page therefore has
to be declared runnable or unrunnable by the person adding it, which is the last moment anyone will
be asked.

**What the stand-ins prove, and what they do not.** `pbpaste` prints the path a reader would have
copied. `gh` parses its arguments the way `gh release download` does and refuses anything else, so
the documented flags are under test rather than the stub's tolerance. Neither proves that a remote
answers; the route is named for the download, not for the release, and the URL row stays declined as
`network`.

**Isolation is part of the claim.** `UV_TOOL_DIR`, `UV_TOOL_BIN_DIR`, `PIPX_HOME` and
`PIPX_BIN_DIR` are redirected into the workspace and every route gets its own environment. Without
that, running this gate would reinstall the developer's own `aart` from a throwaway wheel. A gate
that damages the machine it runs on is worse than the drift it was written to catch.

`uv` and `pipx` widen the proof where they exist and are recorded as `unavailable` where they do
not. `python -m pip` is required, because every environment has it.

**One line was added to the page**, not merely executed: `gh release download` is the concrete
authenticating CLI the Enterprise section previously only alluded to, and the slice names it as one
of the two routes a first-time reader takes.

**Both halves in one gate.** The section order, the bounded explanation, link reachability and the
final licence are held by `adoption_first_contact_test` under `unit`; the e2e test loads those cases
too, so the integration gate does not prove the lines work on a page whose shape it never checked.

## D-341 — An unset tool repository is a refusal, not a fallback

D-309 required step 17 to derive the repository from configuration, use a neutral example, or
refuse missing configuration clearly. The one place needing a choice recorded before implementation
is the generated workflow's Git arm: it was the only arm carrying a shipped default, so removing
the default leaves it with nothing when a company sets no variable.

**Decision: refuse, and name the four variables.** `TOOL_URL` is now empty when neither
`AART_TOOL_URL` nor `AART_REPOSITORY` is set, and the Git arm stops with a message listing
`AART_PACKAGE`, `AART_WHEEL_URL`, `AART_TOOL_PATH` and `AART_TOOL_URL`/`AART_REPOSITORY`, and says
to set it on the organisation. Where AART comes from is a fact about a deployment and only that
deployment knows it; a shipped default sent every company's registry to a repository nobody in it
had chosen, and failed with a git error naming that repository rather than with a question.

`tests/maintainer_default_test.py` runs the emitted shell with every variable empty and requires
exit 1 and those names, for the reason step 16 runs the install lines: a refusal that exists as
text and not as an exit code is a refusal nobody has seen happen.

**The release checklist loses its constant the same way.** `approved_registry_origin()` returned
the maintainer's registry when `REFERENCE_REGISTRY_URL` was unset, so a fork's release reconciled
against somebody else's registry. Unset now means there is no approved registry and the diagnostic
says `(none configured)`. The release tests set the variable in `setUp`, which is what a real
release run does -- they previously passed by agreeing with the constant.

**What is a fact and stays.** `pyproject.toml`'s project URLs say where this distribution is
published; they named the predecessor `M1F1/agent-artifacts` and are corrected to `M1F1/aart-cli`.
The Product Specification's identification of the target repository, the CHANGELOG's release links
and the refactor records are records of what happened. None of them is a value another deployment
inherits, which is the distinction D-309 draws and the one this step enforces.

## D-342 — one publication gate list, and it says where each gate runs (CP-26.18)

`registry_commands/publication.py` is the single list step 18 asks for: `publish`, Push readiness
and the generated workflow all read it instead of keeping a third copy. Rendering it whole into the
workflow, however, is not the same thing as sharing it, and the first attempt put `lock` back into
every generated registry's CI -- the gate CP-26.5 removed, because over the approved representation
a lock resolves nothing and the step can only ever report "nothing to resolve". It remains a real
gate over the local workspace, so removing it from the list would be equally wrong.

The spec therefore carries `in_generated_workflow`, and `compatibility` stays a template line
because CI already runs a matrix over the two targets -- the shape there is the workflow's, not the
list's. `registry_init_scaffold_test` counts the workflow's five gates per container shape and
`registry_publication_readiness_test` names the one gate CI does not run and why.

The gate set the slice describes as "strict/frozen validation" is `aart-cli registry validate
--source .`: the two flags never existed (B-156).

## D-343 — screen 46j draws its facts as the view's status, not among its rows

§167 gives the actions block rows and nothing else; a labelled value is the state of the view. The
Push review had six labelled facts and a sentence sitting between the branch field and Continue,
which the recorded frame matrix caught the moment the screen was recorded in it. The facts moved to
`maintainer_registry_push_status`, and `render_maintainer_registry_push` now returns the two rows --
or, on a checkout already standing on its own branch, the facts and the one line addressed to the
reader, because there is nothing left to choose and so no actions block at all.

The matrix cannot catch facts that stop being drawn, only facts drawn in the wrong block, so
`RegistryPushReviewFrameTest` asserts what the status says and that the actions block is exactly the
two rows. A deliberate mutation that drops the status turns eight of its assertions red.

Two further repairs came out of recording the screen: `MaintainerScreen.REGISTRY_PUSH` answered
every key itself and so swallowed `v`, `?` and `q` on its `continue` row while the legend went on
offering all three (D-269 keeps them working on a form's non-field rows), and
`needs_a_new_branch` now names once the question the rows, the renderer, the workspace detail and
`_prepare_registry_push` were each answering with their own copy of `{None, "main",
default_branch}`.

## D-344 — one application home, and the one thing it cannot move (CP-26.18a)

`resolve_config_paths` had three roots and a platform branch: `Library/Application Support` beside
`Library/Caches`, or `XDG_CONFIG_HOME` beside `XDG_DATA_HOME` beside `XDG_CACHE_HOME`. §169.2
replaces all of it with `AART_CLI_HOME` if it is set and `<user-home>/.aart-cli` otherwise, the same
on both platforms. The layout underneath needed no design: `object_store_paths` and
`source_store_paths` already composed `objects/sha256`, `objects/quarantine`, `sources/`, `state/`,
`locks/` and `tmp/` under one `data_root`, so that root simply became the home and `cache/` moved
inside it.

An unusable explicit home raises rather than falling back to the default. Falling back is the worse
failure: a CI job whose variable is misspelt would write its state into the developer's own home and
look like it worked.

Machine policy does not move with it. An administrator writes `/etc/aart-cli/policy.json` or
`/Library/Application Support/aart-cli/policy.json`, and a rule that one environment variable can
step around is not a rule -- so `policy_file` stays platform-owned, outside the home, and a test
asserts that choosing an application home leaves it exactly where it was.

`PathOverrides` is gone. Its four independent roots existed so tests could take the platform branch
apart; with one home there is one thing to point somewhere else, and `policy_file` stays a separate
argument precisely because it is the thing the home does not govern.

## D-345 — reset names the entries, never the home (CP-26.18a)

`plan_factory_reset` used to protect itself by name and by containment: a target's basename had to
be `agent-artifacts`, and it had to be inside the user's home. Neither survives §169.2. The home can
be `/runner/work/state`, whose basename is nothing in particular and which is nowhere near the
user's home -- so both guards would refuse the case the specification exists to support.

The replacement is stronger rather than looser: the plan names the seven entries §169.2 lists plus
the configuration lock, each a direct child of the home, and never the home itself. A reset then
cannot delete a directory somebody pointed a variable at, because no plan ever contains one. Two
homes are still refused outright, since for those even the entries are not ours: a filesystem root,
whose `tmp` and `state` are the machine's, and the user's home directory, whose `cache` and
`objects` could be anything.

It also means a file the tool did not write inside its own home survives a reset, which the previous
`rmtree` of the whole data root did not. `commands/reset.py` anchors its symlink walk on the
application home for the same reason -- a symlinked `~/.aart-cli` is now the case worth refusing.

## D-346 — the installation tree policy is written here, the harness roots are measured in 19

§169.3 reverses `domain/placement.py`: a tree belongs under the harness that selected it, because
the owner is the installation rather than the artifact, and a second harness is a second
installation. `domain/installation_tree.py` holds that rule -- `<harness root>/aart-cli/<kind>/
<alias>/<name>`, alias-qualified so two connections to one upstream never share a tree, and without
the version, so an update reconciles the installation that is there.

The harness root is an argument rather than a table. Which directory each harness tolerates a
private subtree in is a measured fact per harness and scope, CP-26.19 is the step that measures and
wires it, and a table of guesses written here to look complete would be evidence-shaped without
being evidence. `domain/placement.py` keeps its authority until 19 replaces it: removing it now
would leave every lifecycle writer pointing at nothing.

The alias and the artifact name are operator and Registry input, so both are held to the same slug
the configuration and protocol schemas already validate them against, and refused rather than
encoded -- an encoded component is a path nobody can read back to the installation it belongs to.

## D-347 — Push branch suggestions come from the producing action in session

The commit subject cannot identify the action that produced a Registry commit: init and rebuild
both finish through `publish`, and a subject is prose rather than product state. Persisting another
origin marker would create a second authority in the Registry solely to improve an editable branch
suggestion.

**Decision.** A successful init, rebuild, single promotion or bulk promotion records a typed
`RegistryCommitOrigin` in the current reducer state. Single promotion additionally carries the
artifact name and version from the reviewed transaction. `domain/publication.py` maps that context
to the `aart-cli/` branch namespace, while the command field for an explicitly chosen publication
branch stays separate. The adapter uses the explicit choice first, the session suggestion second
and `aart-cli/registry-update` last. An eligible current branch remains the target regardless of a
suggestion.

This makes the useful name precise during the run that created the commit and makes restart
behavior honest: after process state is gone, Push offers the stable generic name. Missing origin,
missing context and any promotion subject that cannot compose a valid Git branch use the same
fallback. Nothing reads a wizard flag or commit prose, and no durable metadata is added for a UI
default.

## D-348 — local smoke verification keeps the full hierarchy and permits only declared reads

**Accepted by the owner, 2026-09-19; Product Specification §170; CP-26.20a; issue #27.** The first
surface is a CLI command for all or selected already installed MCPs in the local environment.
Candidate Test Installs and local Registry installs support author validation; ordinary installed
MCPs from remote Registries support consumer batch diagnostics. Uninstalled artifacts cannot be
tested by this command. No TUI, scheduled CI, implicit setup mutation or publication gate is added.

Keep separately evidenced configuration, MCP startup/protocol, MCP/service, harness/model-provider
and actual harness/MCP/service stages. OpenCode CLI and Tabnine CLI are mandatory acceptance
targets; Claude Code is an additional adapter, not a substitute for their proof. Model-provider
failure does not erase independent direct-MCP evidence.

The safety boundary is an explicit artifact-owned smoke declaration with a reviewed read-only
tool, explicit arguments, bounded timeout and deterministic assertions. Both execution routes
enforce it before calling tools; no name guessing, readOnlyHint-only authorization, model-chosen
substitutes or shell/HTTP bypass. Missing declarations are not configured, not automatically
replaced with arbitrary reads. Read-only is not a technical guarantee about arbitrary server
code; testing must not silently substitute another token or installation to claim safety.

The same installed owner supplies its launcher, config and provider references. Results contain
safe metadata and assertion outcomes, never secret/config values or raw response/transcript data.
Pure planning and result evaluation remain separate from execution; zero runtime dependencies
remain a constraint. Author/maintainer guidance recommends local install → smoke → public Registry
publication and retesting changed content; consumer guidance covers installed-MCP batches.

Insert 20a after 20 and before 21; existing statuses and ids are unchanged. B-073 remains open for
scheduled live CI, which this user-triggered command does not implement. No other GitHub issue is
promoted into CP-26 by this decision; those need a separate product discussion.

## D-349 — Versionless installed names and Keychain addresses belong to CP-26.19

**Accepted by the owner, 2026-09-19; Product Specification §169.7, INV-253; issues #26/#28.**
Extend the existing installation/lifecycle task 19; do not add a new task or mark implementation
complete. Harness-visible installed names carry artifact, Registry alias and scope. Version is
shown in AART CLI/TUI and metadata, never part of installed naming identity. Canonical artifact
names/content remain unchanged; private installed projections and their digests are recorded.

Actual external harness contracts constrain the spelling and location. A skill example is
`github-company-project`, not `github--company--project`: OpenCode/Agent Skills disallow consecutive
hyphens, limit names to 64 characters and require directory/frontmatter agreement. Keep supported
Tabnine/OpenCode discovery roots and depth; measure supported versions rather than inheriting stale
adapter tables. MCP registration keys carry the namespace while private runtime trees may retain
their structured paths. Fixed filenames use supported owned fragments/keys. Reject length and
collision conflicts before writes; readable names cannot replace the full installation owner.

The owner explicitly extends this convention to Keychain. Deterministic service/account addresses
identify the complete Registry-alias/artifact/scope/root/harness-profile owner plus input id.
Readable labels expose artifact/alias/scope/harness/profile/input with an opaque owner discriminator;
raw roots, versions and secret-derived material are excluded. Implementation records the exact
collision-resistant encoding and refuses conflicting existing ownership before provider mutation.
Same-owner updates preserve references; independent owners and inputs remain separate even for
equal secret values. Rotate/delete/retain only the selected owner's item, never copy credentials
or share provider items. Other providers keep equivalent isolation within their own contracts.

Acceptance includes actual discovery, canonical-versus-installed verification, length/join
collisions, independent owner/input addresses, stable updates and isolated credential lifecycle.
These are pending proof obligations, not evidence from documentation changes. The plan retains
23 tasks / 19 done and execution 19 → 20 → 20a → 21. Enterprise index release customization
(issue #24) is deferred by the owner until that release is pursued; track it in B-157 outside CP-26.

## D-350 — Local Registry testing uses an ordinary connection to a selected local branch

**Owner clarification, 2026-09-19; CP-26.20/20a; issue #23 and B-143.** The intended workflow is
to commit a candidate's canonical artifact to a branch of a local Registry repo, add that repo and
branch as a Registry, install through the normal consumer path and test the installed MCP with
the smoke command. Do not introduce or require a separate Candidate Test Install process for this
work. References in D-348 to candidate test installs do not schedule implementing that feature;
already supported installation origins remain eligible without adding a new installation flow.

The local Registry connection stores alias, normalized repo path and selected local branch.
Add/Sync resolves that branch to an exact commit and reads its canonical snapshot without checkout,
fetch, worktree mutation or inclusion of uncommitted edits. This supersedes current-HEAD-only local
acquisition wording. Missing branches and invalid successors preserve the last known valid state;
never silently substitute HEAD or the default branch. Record branch/commit provenance and retain
the same admission, policy, Marketplace, installation and ownership rules as remote Registries.

After committing changes, explicitly Sync/update the installation and rerun smoke tests. No push
or merge is needed to test locally, and local consumption is not evidence of remote publication.
Documentation and task acceptance now reflect this flow. Task ids, statuses and execution order
are unchanged; no runtime implementation or live smoke result is claimed by this planning update.

## D-351 — Minimal smoke declaration and generic MCP result evaluation

**Accepted by the owner, 2026-09-19; CP-26.20a; Product Specification §170.3–6.** Do not require
authors to change a tool's output or create a dedicated connectivity tool. The optional top-level
`smoke_test` manifest block requires only an exact `tool` and `read_only: true`. Omitted arguments
are an empty object, validated before invocation; the default tool-call timeout is 15 seconds.
Arguments, a bounded timeout override and deterministic `expect` conditions are optional. This
supersedes D-348's mandatory author-specified assertions, not its read-only execution boundary.

The default verdict uses tool discovery/input validation, bounded completion, valid MCP results,
absence of transport/JSON-RPC/tool errors, and declared output-schema validation. Missing
`isError` follows the protocol default; malformed results or unsupported required validation
never silently pass. Supported text, structured data, images and empty results are valid without
any `{"ok": true}` convention. Optional expectations inspect existing output with a small bounded
parser-owned vocabulary; implementation records the exact syntax. No scripts, automatic resource
fetches, keyword heuristics or LLM judge are introduced.

The same evaluator judges both direct and harness calls; harness evidence must identify the actual
current call/arguments/completed result, not a final prose answer. Protocol success, optional
expectations and external-service evidence are distinct. A hidden textual error, cached data or
static result can satisfy the protocol without proving service access. Insufficient evidence is
NOT VERIFIED for that claim, preserving successful call evidence; a full-run pass still requires
all requested claims. Expectations prove only what they assert, not arbitrary service permissions
or a fresh request merely from output shape. Keep all hierarchy stages, owner-specific credentials,
read-only enforcement and safe reports. No new runtime dependency or installation flow is added.

§170, task 20a, author guidance and handoff now carry this contract and pending negative/property
acceptance. Existing task ids, statuses and order are unchanged; this is documentation, not a
shipped parser/runner. No noncritical implementation discovery arose in this planning segment.

## D-352 — the credential address is the whole owner, with the root as a discriminator

Date: 2026-09-19 · Status: accepted · Scope: CP-26.19 / §169.4-6, D-333, D-349

**Context.** §169 requires "deterministic collision-resistant service/account pairs from complete
keys with opaque roots", and asks for the exact encoding to be recorded here. What was shipped
derived the service as `aart.<first 12 hex of sha256(user home)>` with the declared input id as the
account, so every installation of one artifact on one machine addressed one item regardless of
harness, scope, Registry alias or project. Rotating or deleting a credential for one installation
silently did it for the others, which is the sharing D-333 removed.

**Decision.** `domain/installation_owner.py` composes

```text
service = aart-cli.<harness>.<profile|->.<scope>.<alias>.<kind>.<name>.<16 hex of sha256(root)>
account = <input id>
```

with every label held to the canonical slug the configuration and protocol schemas already use, and
the `.` separator chosen because no slug can contain one, so the address parses back to exactly one
owner. The profile keeps a slot even when the harness has none: a fixed label count is what stops
the components shifting, and `-` is not a usable slug so it can never be read as a profile.

The root is the one field that is hashed rather than written. A credential item's attributes are
readable by anything that can list the store, and a project directory is frequently the name of a
client; sixteen hex characters is sixty-four bits, which separates roots without naming them. No
version appears, so a compatible update keeps the values that owner already entered. Nothing in the
address derives from a value, so it can be computed before the secret exists and identically on
every retry.

An address longer than 255 characters is refused rather than shortened, because truncation is
exactly how two owners quietly become one item.

**Consequence.** The claim is held by property test over generated owners: two addresses are equal
if and only if the owners are. Wiring the live call site is the next commit in this step and is
what removes `domain.installation_owner` from the reachability exception list.

## D-353 — Input collection is keyed by the installation owner, not by the input id

**Context.** §169.4-6 and D-333 say each installation collects its own configuration and secrets,
with no sharing, no copy-answers and no cross-target prefill. The code says the opposite, in three
places that agree with each other and disagree with the specification:

- `application/installation_inputs.py` composes `InstallationInputField` as "one semantic form field
  and every artifact whose launch contract depends on it", keyed by `InputId` across artifacts, and
  refuses two artifacts that declare one id differently (`INPUT_DECLARATION_CONFLICT`).
- `domain/inputs.BoundInputs` enforces "each input binds exactly once" over the whole composition.
- `application/artifact_installation.plan_artifact_installation` binds once and then writes the same
  `config_values` into every harness's own file, so D-264's per-harness configuration files are four
  copies of one answer rather than four answers.

The visible consequence is the one the acceptance names: an artifact with two configuration
variables and one secret installed on four harnesses collects three fields, not the eight ordinary
fields and four secure entries it must.

**Decision.** The unit of collection is `InstallationOwner`. A field is one owner's own use of one
declared input, and the composition is unique on `(owner, input id)` rather than on `input id`.
Sources arrive owner-qualified, each owner binds its own `BoundInputs`, and planning binds once per
target rather than once per artifact.

Three things follow, and each is a deletion rather than a setting:

`INPUT_DECLARATION_CONFLICT` goes. Two artifacts declaring one id with different semantics is no
longer a conflict to refuse -- they are two owners, so they are two fields, and each keeps its own
declaration and its own guidance. The conflict existed only because the id was the key.

`InstallationInputField.dependants` goes. A field has exactly one owner, so a list of dependants is
a question that no longer has more than one answer.

`ArtifactPlacement.sources` becomes owner-qualified. A placement spans several harness targets, so a
single flat tuple of sources per placement cannot say which target answered what.

`BoundInputs` is not changed. Its "each input binds exactly once" is correct *within* one owner,
which is what it now holds, and narrowing the scope it is constructed over is what makes it true.

**Consequence.** Answering a field for one harness leaves the same input unanswered for the other
three -- which is the point, and is what the acceptance measures. The screen-07 row identity becomes
the owner-qualified key rather than the input id, because two rows now legitimately share an id.
This is what makes `domain/installation_owner.py` runtime-reachable and removes it from
`DELIBERATE_NON_RUNTIME_MODULES`.

## D-354 — Per-target values are collected now and planned later, and the gap refuses rather than shares

**Context.** D-353 makes collection per installation. Planning is not per installation yet, and the
reason is concrete: `application/runtime_projection.generate_launcher` renders the credential
reference *into* the launcher script, so one launcher can carry exactly one credential address.
`plan_artifact_installation` generates one launcher per artifact and registers it with every
harness, and `PlannedInstallation.__post_init__` requires each harness's configuration file to hold
`self.bound.config_values` -- one reviewed set, checked against every file. Four harnesses answering
differently has nowhere to land until either the launcher is generated per harness or it derives
its address from the harness argument it already receives for its configuration file.

**Decision.** Collect per owner now; refuse the gap rather than paper over it. Where one placement's
owners have answered the same input differently, `prepared_placements()` refuses by name
(`configured-installation-per-target-values-differ`) and says why. Where they agree, the placement
plans exactly as before.

The alternative was to keep collecting once and copying, which is the defect, or to collect per
owner and then quietly install the first owner's answer everywhere, which is the same defect with
more code in front of it. A refusal is the only option that does not silently install a value
nobody confirmed for that target.

**Consequence.** On this branch, answering four harnesses differently is refused at the offer, and
answering them identically installs as it always did. The refusal is the marker for the follow-up
task: per-harness launcher generation, which is what lets `credential_address` differ per target
and makes the acceptance's "four secure entries" reach four Keychain items rather than one. That
task is recorded in `docs/refactor/plan.json` and must close before CP-26.19 does.

## D-355 — One launcher composes its own credential address from the harness it is started with

**Context.** D-354 named the gap it refused: `generate_launcher` renders the credential reference
into the launcher's own text, so one launcher can hold exactly one credential address, while
`plan_artifact_installation` generates one launcher per artifact and registers it with every
harness. Four targets of one installation therefore reach one Keychain item, which is what §169.4-6
forbids.

**Decision.** The launcher composes its address instead of carrying one. `generate_launcher` takes
an optional `credential_service_template`: the installation's credential service with its harness
left open as `HARNESS_PLACEHOLDER`, produced by `domain.installation_owner.credential_service_template`
from the same join that `credential_address` uses, so the two cannot drift. Given one, the launcher
emits the harness preamble it already needed to find its configuration file (D-264), composes
`AART_CLI_SERVICE` from the template around `"$AART_CLI_HARNESS"`, and substitutes that variable for
the service element of the provider's resolution argv.

The alternative was one launcher per harness target. It was rejected because the launcher is already
harness-parameterised by D-264 -- it receives the harness as `$1` precisely so one file can read
four configuration files -- and reversing that would multiply launcher paths through registrations,
receipts, reconciliation and repair for no gain the composed address does not give.

**Safety.** Nothing composed is evaluated. The preamble holds `$1` to a canonical slug
(`''|*[!a-z0-9-]*` is refused with `MISSING_CONFIGURATION_STATUS`) before anything is built from it;
each side of the template is emitted single-quoted, so no part of an address is ever read by the
shell; and `credential_service_template` refuses a placeholder that is not letters, digits,
underscore or hyphen, so `$(id)` cannot become one. A template must leave exactly one slot open --
none has no harness to fill and two have no single one -- which also makes the partition it is split
on unambiguous.

A provider whose resolution argv does not name the service is refused
(`launcher-provider-unparameterised`) rather than silently given one fixed address for every
harness: that silence is the defect D-354 recorded, not a fallback.

**Consequence.** Without a template the launcher is byte-for-byte what it was, so nothing that calls
it today changes. Threading the template through `plan_artifact_installation` belongs with moving
the stored secret to `credential_address`, because a launcher that reads the new address before the
secret is written there would find nothing; until both land together, the D-354 refusal stands.

## D-356 — A credential component is named by its input only while that still names one item

**Context.** D-355 lets one launcher reach four Keychain items, and `io/consumer_actions.py` now
addresses each installation's secret with `credential_address` rather than one per-machine service.
That made the reconciliation vocabulary wrong rather than merely coarse: a credential component was
named `credential:<declared input>`, and four installations of one artifact declaring one input
produce four components with that one name. `DesiredState` refuses a state that names the same
component twice -- correctly, because nothing downstream could tell the four apart.

**Decision.** `domain.credentials.credential_component_names` names a whole set at once. An input
that still names exactly one item in that set keeps the name it always had, so every existing
message, receipt and screen line is unchanged. An input naming more than one is suffixed with the
first eight hex characters of the SHA-256 of the whole reference: stable across runs, distinct
between installations, and derived from an address rather than from any value.

Both sides take their names from that one function -- `application/installed_state` for the desired
state and `io/installation_observation.credential_component_states` for what was observed. Naming
them separately is how an observation silently stops answering the component it measured, which
reports a credential that is present as unobserved.

The alternative was to name the component by the whole address. It is unique without a digest, but
it is the length of a service label and it would have rewritten every line of every reconciliation
report for the ordinary case where one item still needs no disambiguation at all.

**Consequence.** `credential:github-token` remains what a single installation shows.
`credential:github-token.3f9a1c22` is what four harnesses of one artifact show, one per harness.
The recording provider in `tests/credential_action_rows_test.py` was corrected in the same change:
it held one `present` flag for every address, so storing one installation's item made every other
installation look ready. Per-reference state is what a provider actually has, and without it the
second of two artifacts failed its pre-execution check with "installed state changed after Review".

## D-357 — Screen 07 addresses an answer to one installation row

**Context.** D-353 made the application draft one field per installation owner, but Screen 07 still
collapsed those fields by input id and broadcast its one answer back to every owner. The visible
form therefore continued to collect once even though the domain model had already separated the
questions. Two fields legitimately share an input id, so the id cannot identify a cursor row or a
submitted answer.

**Decision.** Screen 07's internal row key is `<installation-owner>\t<input-id>`. The owner grammar
rejects tabs, and `InputId` cannot contain one, so the split is unambiguous. The same `row` property
is carried by the draft field and both input views. Navigation, editing, acceptance, rendering and
submission use it; the display spells out the owner beside both ordinary configuration and
credential status.

The action handler first composes the current authoritative installation draft, then resolves every
submitted row against that draft and creates one `OwnedInputSource` for the matched field. A stale
row is ignored rather than rebound to an installation that did not answer it. The collapsing and
broadcast helpers are deleted. Ownerless row keys remain only for isolated fixtures and generic
form tests; live installation composition always supplies the owner.

**Consequence.** Four selected installations require four independent entries even when the person
chooses equal text. Accepting one leaves the other three unanswered. This completes collection, not
private runtime placement: until each harness owns its runtime projection, D-354 still refuses
different ordinary values rather than copying one owner's answer to another.

## D-358 — The delivered copy is named, and only the delivered copy

**Context.** `installed_name()` existed and reached nothing. D-349 and §169.7 say a harness lists
one *installation*, not one artifact, so two Registries offering `code-review` are two directories
and the Skill's own `name:` has to agree with the directory it sits in. A Skill document names
itself, and Claude reads the frontmatter rather than the path, so renaming the directory alone
would install something the harness refuses to discover.

Three things then have to agree that cannot be derived from one another: the destination path, the
bytes at that path, and the digest a receipt records and a reconciler compares against. Digesting
the store's published tree while writing a rewritten one makes every clean install read as drift on
its first reconciliation.

**Decision.** The name is composed once, by `installed_name_for(coordinate, scope)`, which
`installed_name(owner)` also delegates to; `_deliveries` in `io/artifact_placement.py` calls it and
uses it for both the destination and the record. `ArtifactDelivery` carries `projected_name`,
`projected_description` and `projected_document` -- the payload-relative path whose own text names
the artifact, `SKILL.md` and only for a Skill. A hook's script and a guideline's document name
nothing, so they are delivered under the installed name and their bytes are untouched.

`package_delivery` takes an optional `projection` applied by payload-relative path *before* the
digest is taken, so what is recorded is the tree that will be on disk. `DeliveryEffectInterpreter`
applies the same `project_skill_document` to the same path after copying, borrowing owner write
access and giving it straight back so a read-only payload stays read-only. The payload this
installation owns is never rewritten: a repair still compares against the bytes the Registry
approved, and the test that proves the delivery is a copy now asserts the two differ.

`io/consumer_machine._targets_scope_and_profile` recomputed the expected destination from the
authored name to decide which installations belong to a status view. It now asks the delivery for
the name it was delivered under. Without that, `marketplace status` listed nothing at all after any
delivered install -- the failure was invisible in the delivery tests and visible only end to end.

**Consequence.** `<project>/.claude/skills/code-review-company-project/SKILL.md`, and the same
artifact at user scope is a second directory rather than a competitor for the first. MCP
registration keys follow the same name through `registration_name`, so `.mcp.json` holds
`github-company-project`. Forty-five tests spelled the authored name and were corrected;
`tests/placed_installation_e2e_test.as_delivered` is the one place that spells what a delivered
Skill looks like. Line endings are taken from the document rather than assumed: scoped mutmut showed
the `\r\n` claim unheld, and the fix was a real defect, not a test gap -- a name row written with
`\n` into a file an author commits with `\r\n`.

## D-359 — The managed tree's base is a measured row, and no row is a new observation

**Status.** Accepted, CP-26.19.

**Context.** `domain/installation_tree.py` has held the §169.3 policy since it was written --
`<harness root>/aart-cli/<kind>/<alias>/<name>` -- against a `harness_root` it takes as an
argument. That was deliberate (D-346): the rule could be stated and tested without anyone inventing
a directory for a harness nobody had looked at. It also means the module is unwired, and stays
unwired, until something can answer what that base is for a real harness at a real scope.

The question is not the one the rest of `domain/harness.py` answers. Every other table there says
where a harness *reads* something from, and every row in them was observed by running the build. A
managed tree is the opposite: a place for files the harness never reads -- payload, launcher,
runtime, configuration, receipt -- which have to sit under the harness that selected them so that
harness's own uninstall takes its own files and nothing more.

**Decision.** `MANAGED_TREE_TARGETS`, keyed by (harness, scope) like its neighbours, with a
`ManagedTreeTarget` that validates the directory stays inside its scope root. Eight rows, one for
every pair any other table in the module names: `.claude`, `.tabnine`, `.codex`, `.opencode` and
`.config/opencode`.

Two claims are held by tests rather than by this paragraph. **No row names a directory nobody
measured**: each managed root is a directory some existing measured target for the *same* harness
and scope already sits in, checked over the tables themselves, so this cannot quietly become the
place where locations get invented. And **every harness this build can place into has one**: a pair
another table names and this one does not would be an installation with nowhere to keep half of
itself.

Tabnine is the row worth saying out loud. Its project files sit in `.tabnine/agent`, and the row is
`.tabnine` at both scopes. `.tabnine/agent` is that build's *agent settings* directory, evidenced at
project scope only; `.tabnine` is evidenced at both, by the agent settings below it and by the
user-scope guidelines beside them. The row that has to be true is "a directory this harness owns at
this scope", and the narrower one is not that at user scope.

Putting a managed subtree inside the harness's own directory is a policy, not a measurement, and it
is safe only because of something that *was* measured: no observed build scans its own root
recursively. Every discovery location in this module is an exact path -- a skill is
`<root>/skills/<name>/SKILL.md`, not any `SKILL.md` below `<root>` -- so a payload under
`<root>/aart-cli/` is not a second installation to the harness that owns the root. A build that
scanned recursively would need a base outside its own directory, and that would be a different row,
not a different policy.

**Consequence.** `installation_tree_root` can now be composed against a real directory, which is
the prerequisite for the two steps that follow it: one receipt per installation owner rather than
one per coordinate, and one placement per (artifact, harness) rather than one per artifact. The
module stays in `DELIBERATE_NON_RUNTIME_MODULES` until those land. A redundant trailing-separator
guard was dropped from the validator when a targeted mutation showed the empty-path-part check
already covered it -- unheld code, removed rather than given a test of its own.

## D-360 — One placement per harness, one record per installation; D-354 and D-355 are deleted

**Date:** 2026-09-20. **Status:** accepted, implementation in progress on
`refactor/cp-26-legacy-removal`. **Supersedes:** D-354, D-355.

§169.3 says the unit that owns a tree is the *installation* -- Registry alias, artifact, scope,
concrete root and harness together. Until now one placement covered every selected harness, and two
workarounds existed only to make that shape survive contact with §169.4-6:

- **D-354** refused an install where two harnesses answered the same ordinary input differently,
  because one placement had one configuration to write.
- **D-355** left the harness open in the launcher's credential service as `HARNESS_PLACEHOLDER` and
  composed the concrete address at start time from `$AART_CLI_HARNESS`, because one launcher was
  registered with several harnesses and could not name one item.

Both are now **deleted**, not deprecated and not disabled. `placements_for` returns one placement
per harness, so each installation has its own tree, its own launcher, its own configuration file
and one concrete credential address. There is nothing left for either mechanism to solve, and code
that solves nothing is code no test can honestly hold. `domain/placement.py` goes with them: its
`artifact_root` answered "where does this artifact live", which is the question §169.3 rejects.

**The consequence that had to be accepted, not worked around.** A coordinate no longer identifies
one thing on this machine. Every structure that keyed by it had to say which installation it meant,
and the ones that did not were not theoretical: two coordinate-keyed dicts were shadowing one
installation with another before any of this was written down. So `InstallationOwner` rides on
`PlacedArtifactReceipt`, `InstallationReceipt`, `DesiredState`, `PlannedPlacement`,
`PlannedInstallation` and `ArtifactPlacement`, and `LocalReceiptStore` digests it into the record
path. It is optional on each of them, and that is deliberate: `None` marks a caller below the
boundary that knows an installation, the same way `installed_name` already did, rather than a
default that would quietly make two installations one.

**What stays keyed by the artifact, and why.** What a package declares -- which object it came
from, what setup that object's manifest names -- is a property of the package, not of the
installation, and every installation of one coordinate came from one approved version.
`LocalReceiptStore.records_for(coordinate)` serves those readers. A reader that wants one
installation asks with the owner.

**Not yet done.** The Installed view and the TUI focus key are still keyed by artifact, which with
several harnesses makes two of three installations unreachable from the shell. That is tracked as
the next action in `NEXT.md`, and the suite is red until it lands.

## D-361 — One key addresses one installation, and it is composed in one place

**Date:** 2026-09-20. **Status:** accepted and implemented on `refactor/cp-26-legacy-removal`.
**Completes:** D-360's "not yet done".

D-360 made a coordinate stop identifying one thing on this machine and left the Installed view and
the TUI focus key still keyed by it. Rows built from the coordinate collapsed three installations
into one row, which made two of them unreachable and aimed configure, repair and uninstall at
whichever a dictionary had kept. The key is now `installation_key(coordinate, owner)` in
`domain/installation_owner.py`: `<coordinate>#<harness>` with `+<profile>` where the harness has
profiles, and the bare coordinate where a record names no owner.

**Composed once, on purpose.** `InstalledInspection.installation`, `InstalledArtifactView.row`,
`ConfigurationFileView.row` and the TUI's row list, `screens.artifact()`, `_inspections`,
`credential_dependants` and health map all read that one function. A key spelled one way where it
is written and another way where it is looked up addresses nothing, and the two spellings would
not disagree until a harness with a profile appeared.

**`#` rather than a second `/` or a space.** No alias, kind, name or version may contain it, so a
key cannot be read as a coordinate and a coordinate cannot be read as a key. Both travel through
the same string-typed `focus` field, so that has to be true by construction rather than by
convention.

**Supersession is keyed the same way.** `propose_installation` matched each previous state to a
planned installation by unversioned coordinate. Two installations of one artifact name that
coordinate twice, so `marketplace update` on an artifact installed into two harnesses was refused
outright -- "an artifact was superseded twice" -- which is the update half of §169.3's acceptance
failing, not a backlog nicety. It is keyed by the owner the previous state already carries, with
the unversioned coordinate as the fallback for callers below that boundary. B-160 was reclassified
critical for that reason and is closed by this change.

**Found on the way, fixed here.** `application/skill_projection.py` read the installed document's
line ending off `str.splitlines`, which breaks on a lone `\r` as well as on `\r\n` and `\n`. A
canonical document with a stray carriage return in its prose therefore had its whole frontmatter
written with `\r` as the row terminator -- one header no parser reads. Detection is now `\r\n` or
`\n` and nothing else. A Hypothesis property in `tests/skill_projection_test.py` found it; an
example test pins it.

## D-362 — A Registry is addressed by the alias it is configured under, not by the name inside it

**Date:** 2026-09-20. **Status:** accepted and implemented on `refactor/cp-26-legacy-removal`.
**Implements:** CP-26.20 (B-143) under D-350.

D-350 allows one Registry to be configured twice on one machine -- a checkout of it on this disk
and its remote -- and requires the two to be *distinct aliases*. Implementing that turned out to be
mostly about one confusion the second connection makes visible: three places treated a Registry's
own identity, which is content, as the name this machine calls it by.

**A version record's `registry` field is content.** `registry/versions/<kind>/<name>/<v>.json`
names the registry that approved it. The maintainer writes it once; every branch, mirror and
checkout of that repository carries it unchanged. `io/configured_selection._approved_snapshot`
required it to equal the configured alias and refused the source otherwise -- so a Registry could
be configured only under the name its own content happened to use, and the second connection to it
was refused as "inconsistent approved version identity". The alias now wins, which is what the
Marketplace path already did: `project_configured_registry` re-roots every offered artifact under
`configured.alias` without consulting the stored name.

**Re-addressed in one place.** `application/promotion.load_configured_registry_versions(snapshot,
alias)` is the only reader of a configured Registry's published versions; all four consumers --
selection, offers, installation and offline readiness -- go through it. A version addressed one way
where it is resolved and another way where it is installed is a version no install can find, and
that is exactly what happened first: with only the resolver re-aliased, `marketplace install`
refused with "configured registry local-registry no longer contains the resolved approved version".
Dependency requests take their source from the same coordinate, so they still resolve inside the
alias the request came in through -- the containment the equality check used to give.

**The duplicate source-ID rule is deleted.** `compiler/graph.compile_marketplace_graph` refused two
configured sources declaring one `source_id`, which is the same confusion one level up: two
connections to one Registry legitimately declare it. Nothing keyed anything by it -- the graph keys
`(alias, identity)`, and `source_id` is used for trust and attestation matching, where both
connections genuinely *are* that registry. One test did hold the rule, as a case in
`compiler_graph_test.test_duplicate_or_mismatched_sources_and_collections_fail_closed`; that case is
now the positive claim `test_one_registry_reached_two_ways_compiles_under_its_two_aliases`, and the
other five fail-closed cases are untouched. The alias remains unique, and that is still held there.

**A selected branch resolves only as a branch.** `sources/git._resolved_expressions` resolves an
unqualified ref as a remote branch *or* a tag, which is the right reading of a ref somebody typed.
For a local checkout the configured field *is* the branch, so `GitSnapshotRequest.ref_is_branch`
(set from `is_local_checkout`) drops the tag expression. Without it, deleting the selected branch
was not the end of it: a tag of the same name resolved in its place, `source sync` reported success,
and the last-known-good snapshot D-350 requires was replaced by content nobody selected.

**Both transports are offered where a Registry is connected.** Screen 21a gains a Transport row
that Space cycles over `REGISTRY_SOURCE_KINDS`, exactly as screen 31a cycles the authoring kinds,
and the form relabels itself: `Repository path` and `Branch` rather than `Registry URL` and `Branch
or tag`, because a local checkout has no default branch to fall back to and no tag to accept. The
source stage's "is this a registry" questions were spelled `kind is REGISTRY_GIT` while there was
only one transport; the ones that mean *registry* now ask `is_registry`, so a local checkout is
selectable, can be the default, and shows its path instead of "invalid Git origin".

**What is deliberately still `REGISTRY_GIT`.** `configuration/policy.py` and the two
`allow_direct_sources` checks in `tui_sources.py` ask whether a source is a *reviewed remote*
Registry, and a local checkout is not one: an organization that forbids direct sources is forbidding
content read off a developer's disk, whatever approves it. `marketplace/catalog._company_identity`
likewise needs a host and a repository, which a path does not have.

**What re-addressing does for dependencies, and what cannot yet be shown end to end.** `requires`
resolves inside one Registry -- `registry build` refuses a dependency the registry does not publish
-- and `io/configured_selection._dependency` takes a request's source from the coordinate of the
version that declared it. Re-addressing therefore keeps a closure inside the connection it arrived
through rather than sending it to whichever alias carries the same content. That consequence cannot
be demonstrated through the product's own authoring path today: the authoring manifest has no
`requires` field (`protocol/authoring` neither parses nor emits one), so no artifact a maintainer
can author reaches a registry carrying a dependency, and a test would have to invent content
promotion never writes. `tests/configured_registry_alias_test.py` holds the re-addressing itself
against the real reader, and the authoring gap is recorded as a backlog finding rather than papered
over with a fabricated fixture.

**Where the five provenance facts live.** The installation record names the alias and the
`marketplace install` receipt names the exact commit; `source list` names, for that alias, the kind,
the origin, the branch, the resolved commit and the snapshot digest. Branch and origin belong to the
configured connection rather than to one installation, and re-pointing an alias at another ref
produces a different `source_instance_id` and therefore a different managed store, so the two cannot
silently swap under a recorded installation.

## D-363 — MCP smoke declarations are parser-owned, bounded and evidence-separated

**Date:** 2026-09-20. **Status:** accepted and implemented in CP-26.20a, whose live acceptance is
still pending.

The optional MCP-only `smoke_test` block requires `tool` and literal `read_only: true`. It defaults
to `{}` arguments and 15 seconds, accepts 1–60 seconds, and permits fixed JSON values or explicit
references to installation-local non-secret configuration inputs. Its optional expectation is
exactly `text_contains`, or `structured_path` plus `equals`; scripts, fetches and model judgement
are outside the vocabulary. The parser normalizes this into `aart-cli.authoring`, so compilation,
installation and testing do not create a second schema authority.

Protocol completion, expectation and external-service evidence remain separate. A normal or cached
response can pass protocol and expectation while service stays `NOT VERIFIED`. Only an explicit
controlled observer can make service PASS. Reports retain owner/content/version/time and bounded
reasons, never configuration values, secrets, raw payloads or harness transcripts.

## D-364 — A harness prompt runs only behind a verified pre-invocation operation ceiling

**Date:** 2026-09-20. **Status:** accepted; OpenCode and Claude implemented, Tabnine blocked.

OpenCode runs against real project discovery with a deny-all permission overlay granting only the
declared server/tool. Claude disables its general tool set and grants only the exact MCP tool. Both
require a current structured event with exact arguments and completed result; prose cannot supply
evidence. Tabnine's documented headless CLI currently exposes no verified equivalent. Therefore
AART detects its version but returns `UNSUPPORTED` before submitting a prompt. Prompting and
checking afterward would violate INV-250 rather than satisfy it. B-162 tracks the critical live
acceptance obligation.

## D-365 — Capability-dependent MCP smoke coverage and English harness assessment

**Owner decision, 2026-09-20; accepted, implementation pending.** Supersedes D-348/D-364 where
they require a Tabnine harness run, and D-351/D-363 where they prohibit a separate model assessment
or opt-in current response output. Product Specification §170 is updated accordingly.

This supersedes earlier requirements for mandatory Tabnine harness execution, blanket prohibition
of model assessment and unconditional suppression of response display. Implement revised Product
Specification §170 / INV-250–252. Unsupported allowed-tools capability means direct MCP testing with
that installation's credentials and an explicit excluded harness stage; it does not block completion.
Eligible harnesses have a 120-second deadline, exact operation/argument enforcement and an English
prompt requesting `status` (`ok`, `error`, `uncertain`), `summary`, and `possible_error`. Human-readable
fields are English. Assessments remain separate from deterministic checks and service evidence.
Add default-off `--show-response` for bounded current-output inspection, without application
persistence. Keep zero runtime dependencies; use Python's standard library.

Implementation is pending for this revision. Required evidence includes direct-only Tabnine coverage,
capability-based aggregation, deadline/process cleanup, malformed assessment and uncertain/error
cases, argument enforcement, bounded opt-in display and default non-disclosure. Existing tests do not
establish these new claims. CP-26.20a remains in flight; do not mark it done.

## D-366 — The external-service stage is graded from a declared claim and a declared expectation

**Date:** 2026-09-20. **Context:** CP-26.20a, B-164, §170.2/§170.3/§170.5, INV-250.

`McpCallResult.service_observed` was the only thing that could turn `mcp-to-external-service` into a
`PASS`, and nothing in the product ever set it. Measured, not reasoned: a real stdio server, a real
`execute_stdio_smoke`, a fully successful call, and the stage still read `NOT VERIFIED`. Because the
stage was unconditionally in the required set, `aggregate_success` was always false and
`aart-cli mcp test` returned non-zero for every installation that worked perfectly.

B-164 offered two readings and **the Product Specification rules out both**:

* *(a) any declared expectation upgrades the stage* contradicts §170.3 — "Optional expectations
  strengthen only the claims they actually test: output shape alone does not prove a fresh network
  request, authentication or all permissions."
* *(b) `NOT VERIFIED` does not block a zero exit* contradicts §170.5 — "Empty selections, failed
  prerequisites, or unverified required stages cannot pass."

The specification supplies the third reading itself. §170.3 says the judgement is made from "the
selected tool's reviewed behavior **and** the observed result", and that an "absent declaration is
`NOT CONFIGURED` for operation-dependent stages"; §170.5 keeps an absent optional declaration outside
the required set. So the stage has two declared inputs and neither stands alone:

| declared | observed | stage |
|---|---|---|
| no `reaches_service` | anything | `NOT CONFIGURED`, outside the required set |
| `reaches_service`, no `expect` | anything | `NOT VERIFIED` |
| `reaches_service` + `expect` | expectation failed | `NOT VERIFIED` |
| `reaches_service` + `expect` | expectation held | `PASS` |

`smoke_test.reaches_service` is a new optional manifest field: the author's reviewed statement that
this tool performs a real read against the configured service with this installation's credentials.
Only `true` is accepted — a field that also took `false` would let a manifest carry the word without
carrying the statement. The minimal declaration stays `tool` + `read_only` (INV-249).

`service_observed` is deleted rather than deprecated (§169.1, no compatibility windows). Its
replacement is not a flag any runtime code sets, which is the point: nothing the product observes at
the protocol level may promote itself into a service claim, so the promotion is carried by what the
author declared and what the evaluator then checked.

**Evidence.** `tests/mcp_smoke_stdio_test.py` reaches `PASS` against a real launcher with the
declaration present and does not reach it with the expectation removed. Targeted mutation:
relaxing `expectation.outcome is not PASS` to `is FAIL` in `_service` — which would let the author's
word alone carry the stage — turns exactly two tests red, the evaluation test that names the claim
and the CLI test that keeps the exclusion narrow, and nothing else.

## D-368 — Harness verification is operator-run: AART composes a prompt and grades a report

**Date:** 2026-09-20. **Owner-directed.** Revises §170.2/§170.3/§170.4/§170.5 and replaces INV-251.
Supersedes D-364 entirely and the adapter half of D-365. Closes B-165; dissolves B-162.

### The change

AART no longer launches a harness, submits a prompt to one, or reads its session. `aart-cli mcp test`
composes a prompt naming which installations to verify and which predeclared read-only tool to call
for each; a person runs it in their own harness session; the harness writes a JSON report; a single
command parses that report and shows what works and what has a problem. The harness route is
optional and a run without a report is complete without it.

### Why this is better than the design it replaces

The whole enforcement apparatus existed because AART was starting a model: the verified
pre-invocation allowed-tools boundary, the 120-second whole-run deadline, owned-process-group
cleanup, per-harness event parsing, and the capability gate that made Tabnine a special case. None
of it is needed by a prompt a person chose to paste into their own session. The party running the
session is the party observing it.

Measured on `aart_cli/io/harness_smoke.py` (381 lines): `run_harness_smoke` (101), `_claude_result`
(35), `HarnessRunner` (28), `_opencode_result` (24), `_events` (17), `_version` (10) and
`HarnessProcessResult` (5) are removed outright -- **220 lines**. The remaining 140 (prompt
composition, assessment parsing, result conversion) have no effects and move to the application
layer, so the module stops being an IO module. Adding a harness stops costing code entirely,
because no harness is driven.

*Corrected while measuring:* an earlier note in this session claimed `_thaw`/`_freeze`/
`_as_call_result` (38 lines) were deleted too. They are not. The report still carries an MCP result
that must become an `McpCallResult`, so that conversion survives and merely moves; it is now
exercised by one path instead of two. The honest figure is 220 removed, not 258.

### What is given up, stated plainly

Report evidence is **operator-attested**. AART cannot establish that a report came from a real
session, that the session was current, or that a tool result was copied faithfully. This is a real
reduction in assurance against the previous contract, which observed the call itself. It is carried
by a distinct declared coverage value (`direct-and-attested`), never conflated with direct evidence,
and INV-251 is replaced rather than quietly reinterpreted.

`aart-cli mcp test` can no longer produce harness evidence on its own. The harness stages are
`NOT RUN` until a report is supplied, and that absence never fails an otherwise successful direct
run.

### What keeps it honest

A fabricated or careless report is caught by D-366: an external-service claim requires
`reaches_service` plus a declared `expect`, and `expect` must carry a value only the configured
service returns. An invented or unfaithfully copied result fails rather than passes. The runner
also keeps the verdict -- carried results are graded by the same deterministic evaluator the direct
route uses, and the model's English assessment stays separate evidence under its own stage.

The direct route is untouched. It remains the only part of this subsystem that observes anything,
and it is where "does this MCP work, with these credentials" is actually answered.

### Shape

* `aart-cli mcp test --prompt` prints the generated prompt (installations, tool and arguments per
  installation, the required report structure and its destination path).
* `aart-cli mcp report <path>` validates a report's shape, so a harness session can check its own
  output before handing it over. A separate action rather than a flag on `test`, because the
  session knows only the file: `test --report` also needs a scope, a project root and a harness
  name. It checks shape alone and says so -- correlation against the selection belongs to
  `test --report`, which has one.
* `aart-cli mcp test --report <path>` grades the report and renders the result.

### Not a runtime dependency

Pydantic and pydantic-ai were considered for the report schema and are refused by §26
(`dependencies = []`). `protocol/json` and the repository's own schema validation cover it.

## D-369 — Installation-route verification must work without optional host tools

**2026-09-20, CP-26.21 CI finding.** PR #29's Python 3.10/3.11/3.14 unit jobs exposed a host
assumption in the documented-install route gate: only clipboard installation ran on images without
uv, pipx and gh. The install guide's disk commands covered only uv/pipx, despite pip being the
portable required installer. Add the explicit pip-from-downloaded-wheel block. The download route
already injects a bounded gh stand-in, so its execution must not depend on a real host gh.

Keep optional real installers optional, and keep both disk and authenticated-download coverage
mandatory. The existing E2E case now simulates absent optional executables on every host while
building/installing the real wheel through pip and executing the documented download flags through
the stand-in. This proves command execution, not live authentication to a GitHub instance. No
product behavior, runtime dependency or quality threshold changes.

## D-370 — The release smoke runs the console script by the name the distribution declares

**2026-09-20, after the v0.4.0 release-artifact job failed.** `scripts/release_artifact.py::smoke`
installed the built wheel into a throwaway environment and then executed `("aart", "--version")`
and `("aart", "--help")`. `aart` is the pre-§169 executable. The wheel installs `aart-cli`, so the
runner resolved a path that does not exist and the job died with `[Errno 2] No such file or
directory: .../env/bin/aart` before it could produce a diagnostic. The v0.4.0 tag was created with
no wheel attached.

The rename was half-applied: the adjacent failure messages already read `aart-cli`, and the version
comparison already used the `PROJECT` constant. Only the two executed argument tuples were missed,
and `tests/release_artifact_test.py` asserted the broken tuples verbatim, so the gate that exists to
catch exactly this could not.

The name is therefore taken from `PROJECT`, the same constant the version assertion uses, rather
than written again as a literal. `PROJECT` is `aart-cli`, which is both the distribution name and
the console script `pyproject.toml` declares, so the executed name and the reported name can no
longer drift apart. The three helper scripts whose `--aart` default still named the old executable
(`collection_new.py`, `registry_publish.py`, `vendor_scan.py`) are corrected with it; the tutorial
documents invoking `registry_publish.py` without that flag, so its default was reachable and wrong.
`.github/actions/aart/action.yml` is left alone and recorded as B-167: it is self-consistent, and
whether its shim name is an external contract cannot be decided from this repository.

Evidence: the corrected assertion failed against the old source and passed against the new one, and
the real check now passes end to end locally — `poetry build -f wheel` followed by
`scripts/release_artifact.py --tag v0.4.0 --dist dist` reports
`release artifact passed: aart_cli-0.4.0-py3-none-any.whl`, which is the job that failed in CI.

The v0.4.0 tag is left as it is. The release job checks out the tag it builds, so re-running it
would rebuild the same broken tree, and moving a published tag to make an old release whole is a
worse trade than one release without a wheel. The owner decided this on 2026-09-20; the first
attached wheel is the next release's.

## D-371 — The documented download names the repository it downloads from

**2026-09-20, owner's reading of the install guide.** The page's one authenticated-download line was
`gh release download vX.Y.Z --pattern '...' --dir .`, with no repository anywhere in it. `gh` then
resolves the repository from the git remotes of the current directory: outside a checkout the
command fails with `not a git repository`, and inside a checkout of another project it asks that
project for a wheel it does not have. The section is explicitly the one for a reader installing
*without* a clone, so the one thing it could not rely on was the reader standing in a clone.

Every other line on that page already answers this, and the page says why it must: an address
written into the file would be wrong in a fork on a company instance. So the fix is the page's own
convention rather than a new one — `--repo "<repository>"`, the same placeholder the git and URL
rows use, which `gh` accepts as a full URL. It is quoted because a bare `<` is a redirection; the
E2E caught that on the first attempt, which is the second defect this change closes.

**Why no gate caught the original.** `_stand_ins` builds a `gh` whose parser knows `tag`,
`--pattern` and `--dir` and copies from a fixed local directory. It has no concept of a repository,
so it could not notice one was never named. Requiring `--repo` in that parser makes the omission a
red, which is how this was fixed: the stub refused the documented line before the page was touched.

**The ordering trap.** `classify_command` tested `<repository>` first and returned `network`, which
is not runnable. Adding the placeholder to the download line would therefore have deleted the only
executed download route while leaving the suite green -- a silent loss of coverage as the price of
a documentation fix. The `gh release download` test now runs before the placeholder test, with a
comment saying so. A targeted mutation restoring the old order reclassifies the line as `network`.

What the stand-in still cannot prove is unchanged: that a real instance answers, or that the
address is the right one. What it now proves is that the documented line names an address at all.

## D-372 — The README leads with the authenticated install, and with the TUI

**2026-09-20, owner's direction.** Two orderings on the adoption page change.

**The install route.** The page led with `uv tool install "git+<repository>.git@vX.Y.Z"`, which is
the public-repository shape: it works when an unauthenticated fetch of the repository works. The
product is meant to be run from an organization's own instance, where it does not. The two
authenticated routes come first now -- `gh release download` for someone with the GitHub CLI, and
the Releases page by hand for someone with nothing installed -- followed by installing from the
downloaded file with `pip`, `pipx`, `uv tool` or `uvx`. Installing straight from a public
repository moves to `docs/install/installing-aart-v1.md`, which already carried the rest of it.
§168 does not fix which install shape leads, so this is a free choice; what it does fix is that no
value that cannot be universal becomes a default, and `<repository>` stays a placeholder.

`uvx` is listed as what it is: it runs the wheel and keeps nothing, so it answers "look at it
first" rather than "install it". Verified against a real 0.4.0 wheel --
`uvx --from ./aart_cli-0.4.0-py3-none-any.whl aart-cli --version` prints `aart-cli 0.4.0`.

**The TUI.** §168 already says it: "The TUI is the primary human route; a compact deterministic CLI
equivalent may follow." The page had it inverted -- five CLI steps, then `### Or do all five in the
TUI` at the end. This is a correction of a divergence, not a new contract. Connecting a Registry is
now shown in the interface first, and the commands follow under one heading for somebody scripting
it.

**The screen is generated, not drawn.** The illustration is a real frame, composed through the same
`compose_frame`/`render` the shell draws with, and `tests/readme_tui_screen_test.py` recomposes it
and compares. A picture of the product is the claim on an adoption page most likely to rot, because
renaming a field is not a change anyone expects to break a README. A targeted mutation -- one field
label altered in the pasted block -- fails the comparison. No screenshot or recording is committed:
none can be produced here, and an image would be the one thing on the page no gate could check.

**Amended after the owner read it.** Three things the page said badly. The opening was one
sentence carrying four prerequisites and a note about angle brackets, and it is now a list of what
you need, with aart-cli named as an item and pointed at the steps that install it -- the reader
asked for it in the list rather than inferred from the absence of it. "Everything in angle brackets
is yours to fill in" said nothing to the person it was written for: the page now says they are
blanks, says to replace them brackets and all, shows `--alias <alias>` becoming `--alias company`,
and says why they are left blank.

The harness list is no longer transcribed. `adoption_first_contact_test` reads `profiles.builtin`
and compares it to the line that offers the harnesses -- both halves, because completeness alone
would pass a page that also offered a harness this build does not have. Dropping `vibe` from the
page fails it. The owner asked whether the README should parameterize such things; this is that,
without templating the file, which would cost the page its plain readability on a repository front.

The orientation said Marketplace was "your view of that Registry", which reads as though there can
only be one. Several can be connected, and the catalog spans them: `load_read_only_marketplace`
iterates every enabled source into one graph, and `compile_marketplace_graph` keys artifacts by
`(SourceAlias, ArtifactIdentity)`. Verified rather than read -- two sources holding the *same*
`skill/reviewer` compile to two entries with no diagnostic, and reusing one alias is refused with
`duplicate source alias`. So the page now says one or several, and says an artifact keeps its
registry's alias, which is the question "several" immediately raises.

## D-373 — A release may bake one default Registry; it is a default, never a restriction

CP-27 opens with the question the owner asked of issue #39: a first run has nothing configured, and
in an Enterprise fork the Registry address it is about to ask for is the same for everybody and was
already known at release time. So a release may carry it.

**One Registry, alias included, supplied per fork.** The repository variable is
`AART_CLI_DEFAULT_REGISTRY_ALIAS_AND_URL` and holds `<alias>=<url>`. Not a list: a list needs an
answer to "which of these is *the* default" and a parser for the separator, and neither buys
anything the second Registry's Add Registry cannot. The alias is inside the variable rather than
derived from the repository name because an alias is stamped into the path of everything installed
from that Registry (D-359, INV-253) -- two repositories of the same name in different organizations
would collide exactly where it is hardest to undo. Unset bakes nothing and is not an error; that is
the public build's state, and it keeps the public wheel byte-identical to today's.

**Neither half of the mechanism is new**, which is why this is a short epic. `aart_cli/_commit.py`
is already a generated module holding a neutral default in the tree, overwritten by
`scripts/inject_commit.py` in a *copy* of the tree immediately before Poetry builds
(`scripts/release.py:169-179`). `AART_CLI_REFERENCE_REGISTRY_URL` is already a per-fork repository
variable whose comment explains why it deliberately has no default (D-309). CP-27 adds a second
client of the first and a second instance of the second.

**A default, not a restriction, and the distinction is not stylistic.** The alternative considered
was baking an allowlist of permitted Registry addresses. It was rejected: a wheel is a file on the
user's own machine, which they may edit or replace, so an allowlist baked into it restricts nobody
and only resembles security. Authority over what may be connected stays in the machine policy file
an administrator owns, outside any directory the user names. A baked *convenience* promises nothing
it cannot keep.

**Three boundaries that make the convenience safe.** It applies only when `sources` is empty, so an
upgrade never overrides a choice the person made -- including a local Registry, which is a choice
too. A seed that cannot be used (unreachable host, unparseable manifest, no network) degrades to
today's `SETUP REQUIRED` screen and writes no partial entry, because a baked default must not turn a
tool that works offline into one that will not start without a VPN. And the first run reports the
alias and URL it added, since the person did not choose them and a silent seed cannot later answer
"where did this come from".

**Implemented 2026-09-21, and one thing the implementation settled.** The variable carries the
alias as well as the URL and names exactly one Registry; a list was considered and dropped, because
it needs an answer to "which of these is *the* default" and a separator to parse, and buys nothing
the second Registry's Add Registry cannot. The seeded source is tracked at `main`, which is the ref
`configuration/schema.py` already reads when an entry names none, so the seed agrees with a
hand-written `config.json` instead of introducing a second answer. Seeding is composed in `tui.run`
rather than in `load_runtime_configuration`, whose contract is that it makes no implicit source or
configuration mutation -- B-168 records that the flag-form CLI therefore does not seed yet.

**Two consequences recorded rather than deferred.** `config.json` already has a `default_registry`
field meaning *which connected Registry to use when no alias is given*; the seeded value carries a
distinct name in the code even though the first run sets both, so the two ideas stay separable. And
the wheel stops being reproducible from its tag alone and becomes reproducible from its tag plus the
repository variables in effect -- already true of `_commit.py`, and the same question #24 must
settle for the distribution name. The effective alias and URL go into the release receipt, so the
difference between two same-version wheels is documented rather than mysterious.

## D-374 — A Git location carrying surrounding whitespace is refused, on every interpreter

CP-27's seed test pinned `" https://example.invalid/team/registry.git"` as invalid. It was, on the
interpreter it was written on, and it was not on the one CI runs -- the release gate caught a
disagreement no local run could have.

The cause is in `urllib.parse`, not in the test. Stripping leading C0 control characters and spaces
from a URL arrived as a security fix in 3.10.12, 3.11.4 and 3.12, so whether `urlsplit` reads a
padded location as a relative path or as a clean URL is a *patch-level* property of the machine.
Newline and tab have been stripped for longer still, which means one interpreter can disagree with
itself about which whitespace matters.

`git_location_parts` is where the product decides which Git locations exist -- every configured
source, policy check, marketplace coordinate and installed-state key goes through it. Leaving that
decision to the interpreter would make a source the maintainer configured work on one machine and
fail on another, with nothing either machine could show to explain it.

So the padding is settled before `urlsplit` sees it, and settled by **refusing**: a location that is
not exactly its own `strip()` was mistyped. Trimming silently was the alternative and was dropped --
these locations are identity-bearing (INV-253 stamps an alias into installed paths, and
`git_origin_key` keys the source store by origin), and quietly repairing an identity is how two
things that differ come to look the same. Refusing costs nothing anybody wanted, and every accepted
location is now one no interpreter argues about.

It also strengthens the release gate rather than narrowing it. `render_from` trims the release
variable once, where the provenance is known -- a variable set from `echo` arrives with a trailing
newline, and that is the shell's whitespace, not the value's. Padding *inside* the value is another
matter: `AART_CLI_DEFAULT_REGISTRY_ALIAS_AND_URL="company= https://host/team/registry.git"` now
fails the build with `baked default registry URL is invalid`, on every interpreter, instead of
baking a URL with a leading space into the wheel wherever `urlsplit` happened to forgive it. A typo
in a repository variable is caught by the maintainer who set it, not by the first person whose
first run degrades.

## D-375 — Canonical Registry content enters only through a manifest in an external repository

**Owner decision, 2026-10-14.** The only way an artifact reaches a Registry's canonical form is a
manifest -- `aart-cli.yaml` or `aart-cli.json` -- committed in the repository that authors it. A
Registry is never a place where artifacts are defined; it is where externally authored artifacts
are reviewed, approved and snapshotted.

**This is a rule about authorship, not about storage, and the distinction is load-bearing** because
the word *vendored* names two different things in this product:

- `ArtifactSourceMode = Vendored | Referenced` (§80) is a property of a **promotion**. `Vendored`
  stores a durable canonical payload; `Referenced` stores only a pinned source reference.
- The `registry vendor` command family copies a subtree out of a repository that carries **no AART
  markers at all**, and makes the Registry the owner and version-declarer of the copy.

D-375 constrains the second and leaves the first untouched. `Vendored` mode stays the default and
stays mandatory: INV-204 (enterprise promotion vendors by default), INV-019 (approved vendored
artifacts are self-contained), INV-020 and INV-207 (they survive upstream loss), and §81 (an
approved snapshot is part of the trust and availability contract, not a cache). Reading D-375 as
"the Registry stores nothing" would mean `Referenced` everywhere, and INV-025 makes that
unworkable: the Marketplace declines a referenced row by name because its snapshot holds no
content, so nothing would be installable.

So the accepted shape is `adopt` (or `scan` + `promote`) in `Vendored` mode: the declaration lives
upstream, the approved bytes live here.

**Consequence.** The `vendor` family -- `registry vendor`, `vendor-batch`, `discover` and
`revendor` -- exists precisely to ingest an upstream that declares nothing, which D-375 forbids as
a route into canonical content. It is removed rather than deprecated, per this project's pre-1.0
stance. Removal is scoped as its own change because a grep for `vendor` reaches 21 source files, 39
test files and 33 documents, most of which are `Vendored` *mode* and must survive. `#41`/B-172 --
vendoring writing no `aart-cli.authoring` -- is closed by the removal rather than fixed, and leaves
the critical path for the same reason.

**Preferred native route.** `adopt` records the upstream branch or tag, so `registry check-upstream`
can later distinguish unchanged, changed, missing, unreachable and invalid. `scan` + `promote`
records no upstream reference, so nothing can be re-checked afterwards. Where both would work,
`adopt` is the one that keeps the subscription D-375 implies.

## D-376 — One word per question: adoption, content mode, upstream ref

**Owner decision, 2026-10-14. Needs an accepted Product Specification change (§80 renames a type).**

The owner could no longer tell which `vendor` was which, and that is a naming defect rather than a
memory problem: the word named two unrelated things at once. D-375 removes one of them, and this
decision renames the other so the collision cannot come back.

Three questions, three words, no overlap:

| Question | Term | Values |
|---|---|---|
| Where did the declaration come from? | **adoption** | always a manifest in an external repository (D-375); after the `vendor` family goes there is no second route, so the concept has no variants |
| What does the Registry hold for an approved version? | **content mode** | `SelfContained` or `PinnedReference` |
| What moved upstream? | **upstream ref**, read by `check-upstream` | unchanged, changed, missing, unreachable, invalid |

So `ArtifactSourceMode = Vendored | Referenced` becomes
**`RegistryContentMode = SelfContained | PinnedReference`**, and `promote --mode` takes
`self-contained` or `pinned-reference`.

**The words are the specification's own, not new coinage.** INV-019 already reads "approved
vendored artifacts are **self-contained**", and §80 already describes `Referenced` as storing "a
**pinned source reference** rather than a durable canonical payload". The rename promotes the
language the invariants use into the identifiers, which is why no invariant has to change meaning
for it -- only wording.

**`Adopted` was considered for the mode and rejected.** It would repeat the original mistake in a
new word: `registry adopt` is a command and `check-upstream` already speaks of a
"repository-adopted Registry package", so adoption names the *route*. A mode called `Adopted` would
collide with it exactly as `Vendored` collides with `registry vendor` today.

**This lands before #53, not after.** Today a grep for `vendor` reaches 21 source files, 39 test
files and 33 documents, most of them the mode, so the identifier is useless as a deletion list and
#53 carries a real risk of taking INV-019, INV-020, INV-204 and INV-207 out with the commands.
After the rename every remaining occurrence of `vendor` *is* the command family, and the grep
becomes exactly the removal list. The ordering is the whole point: it converts a judgement call
into a mechanical one.

## D-377 — The harness is chosen before any installation input is asked

**Implementation choice, 2026-10-14, CP-28 step 2 (#50). No Product Specification change: this
brings the TUI into line with §161.5.**

§161.5 orders the fast flow Review Selection, then Required Inputs, and §161.5/07 asks for "four
separate input sets when four harnesses are *selected*". The TUI did the reverse. An install whose
artifact declared configuration was prepared over every eligible profile, the unready answer
jumped straight from 05 to the 07 form, and the form held a field for every eligible harness --
three for a GitHub MCP eligible for claude, opencode and tabnine -- before anyone had said which
of them they wanted. The harness rows came only afterwards.

The order now matches the specification:

- **The adapter** measures eligibility over every profile, as before, because that is what the
  harness rows offer. While inputs are unanswered and the request names no valid choice
  (`harness_choice_problems`), it answers with the eligible harnesses (`install_targets` on the
  screen snapshot) and an *empty* draft, so no question exists without an installation behind it.
  Once the choice is valid it narrows the host to exactly those profiles before it builds the
  draft, so the form, the credential rows and the later plan all name only chosen installations.
- **The reducer** keeps an unready answer on 05 instead of opening 07, and drops any earlier plan's
  identities with it. Continue from 05 opens 07 as the form only while no plan has been reviewed
  and the draft has fields; after review, 07 is the plan's summary as before. Submitting the form
  returns to 05 by rewinding over it, so the stack never holds the form.
- **Screen 05 without a plan** draws only harness rows. Scope and the Python backend remain
  amendments to a plan and still appear once there is one.

`harness_choice_problems` is `target_choice_problems` over eligibility alone; the latter now
delegates to it, so the two cannot judge a choice differently.

Not changed, deliberately: changing the scope on the reviewed 05 re-prepares, and because an
installation owner includes its scope, a new scope is a new owner whose fields must be asked again
(no cross-installation prefill, §169). That is correct but repetitive, and is B-175.


## D-378 — Two smoke stages, and a test offered after installation

**Owner decision, accepted 2026-10-14. CP-28 step 3 (#31). §170 rewritten to match.**

The proposal first written under this number kept an advisory connectivity reading and added
`doctor --smoke`. The owner narrowed it further. In their words: keep only the two checks; the
test does not run automatically, it is offered right after installation; and it must not break the
installation transaction, only add to it.

Accepted, and now in §170:

- **Two stages and nothing else.** `installation-configuration`, then `mcp-startup-and-protocol`.
  No keyword reading, no `expect`, no `reaches_service`, no harness route (`--prompt`, `--report`,
  `mcp report`), no `NOT VERIFIED`. A protocol pass is not presented as proof of service access.
  §170.2 names the gap, a server that turns an upstream failure into a successful text result, and
  recommends the per-server check of breaking its configuration once and watching the protocol
  stage go red.
- **`smoke_test` is exactly `tool`, `read_only`, `arguments`, `timeout_seconds`.** Any other key,
  including the former two, is refused as unknown, with no tolerant reader (pre-1.0, owner rule).
- **The test after installation (§170.4, INV-251)** is offered on the success view once the
  transaction has committed, covers exactly the MCP installations it made, runs only when chosen,
  and no outcome of it changes the installation, its receipts or its reported success.
- **Doctor is unchanged.** `doctor --smoke` from #31 is not part of this decision; it is B-177.

INV-250 and INV-251 are restated; INV-249 loses the optional-expectation clause; INV-248 and
INV-252 are unchanged.

## D-379 — The post-installation MCP test is screen 11a, reached by a row action on Success

Implementation choice, 2026-10-14, under D-378 and §170.4.

- **The offer is a review screen of its own.** It is `11a-test-mcp-installations`, reached from a
  Success row that is an action rather than a destination. §170.4 requires the offer to name the
  installations, tools, arguments and the service before anything runs. A review screen that
  `Enter` confirms is the shape every other reviewed action here already has, so this adds no new
  confirmation mechanism.
- **Which installations.** The installations come from the receipt store after the commit. They
  are the MCP installations, in the reviewed scope, root and chosen harnesses, of members whose
  status is `completed` or `completed-with-attention`. A recorded installation of that coordinate,
  harness and root is the one this transaction wrote, because the install replaces it.
- **The test never touches the install's outcome.** Finding the installations, preparing the plan
  and running it are each guarded. A failure withholds the offer, or ends the test as failed, and
  Success keeps the transaction it showed: the adapter holds it and redraws it with every MCP-test
  update.
- **The answer stays on 11a.** `ACTION_RECORDED` for the test leaves the screen and clears the
  action, and `Enter` goes back to the same Success, whose focus is still the receipt.
- **The test seam is a port.** `McpTestPort` lets the end-to-end tests observe the records at the
  moment the test starts, and `LocalMcpTest` is the production implementation.

## D-380 — Required Inputs goes forward, and the form says nothing under it

Implementation choices, 2026-10-14, from an owner report. No Product Specification change: this
brings the TUI into line with §161.5.

- **The harness is not asked again.** Submitting the 07 form used to rewind to 05, which drew the
  harness rows a second time, and 05's Continue then reopened 07 as a summary, before Remediation
  and Ready. The canonical flow is Review Selection, Required Inputs, Remediation only when a
  decision is needed, then Ready.
  - Submitting sets `inputs_submitted` on the state.
  - The adapter's ready answer names the next screen (`_after_inputs`). That screen is 05 only
    while the plan still offers a real scope or backend choice; otherwise it is Remediation when a
    decision is needed, and Ready when not.
  - The reducer follows the named screen only when the form was just submitted, so re-preparing
    after a scope toggle stays on 05.
  - On 05 after the form, only the scope and backend rows are drawn, and Continue skips the 07
    summary.
  - Back to 05 clears the flag, so the harness is a choice there again.
- **The form is spaced and carries nothing else.** A blank line separates each field and Continue,
  as §161.5/07 draws them. The status under the form is deleted with `installation_config_status`:
  "kept beside the installed artifact", the credentials heading, every token's "Enter securely
  during installation" line and its guidance. That guidance still reaches the person on the lent
  terminal just before the provider's prompt (CP-23 task 13), which is the moment it is needed. The
  07 summary for a credential-only install is unchanged.
- **A NOT CONFIGURED protocol stage says why.** `declared_smoke` tells an artifact that declares no
  `smoke_test` apart from one whose declaration this version refuses, and names the refused keys,
  such as the `expect` that D-378 removed.

B-178 (the narrowed plan drops its choices) and B-179 (vendored packages lose `smoke_test`) are
backlog.


## D-381 — A defect in a running screen is reported, never mistaken for a missing terminal

Implementation choice, 2026-10-15, from an owner report: opening Doctor in the TUI dropped the
whole application into the line terminal (`Keys: one character, or up / down / enter / esc /
back`). ERR05 permits that fallback only when curses cannot start. `run_consumer` judged that by
whether the shell had *finished*, so any exception raised by a screen while it was running became
`CursesUnavailable`. `run` then restarted the application at the Dashboard, and the defect was
never reported.

Now `_ui` records that curses has started before the shell runs, and any failure after that
propagates as itself. `run` renders it as a `curses`-stage internal failure, with a traceback on
stderr under `AART_CLI_DEBUG=1`. The defect behind the owner's Doctor failure was not reproduced on
fixtures: an empty Doctor and one with an MCP needing attention, at five terminal sizes, under a
real pty. It is found from that report.

Neither path stays silent any more. An internal failure names where the package raised it, as
`at: aart_cli/<module>.py:<line> in <function>`: a package-relative path, never an absolute one,
and still without the exception message. It also says that `AART_CLI_DEBUG=1` prints the full
traceback. The real ERR05 fallback prints, before the text terminal starts, that the full-screen
terminal could not start. It gives the reason (the cause's type and its redacted message, since a
terminal's own refusal is about the terminal), where it was raised, and `TERM`. Evidence is
`tests/tui_fallback_boundary_test.py` (`TheReasonIsAlwaysShownTests`). Two targeted mutations each
turned exactly one test red: dropping the `at:` line, and reporting the wrapper instead of
`__cause__`.

## D-382 — Doctor addresses an installation, not an artifact

Implementation choice, 2026-10-15, from an owner report: opening Doctor in the TUI raised
`ValueError: consumer UI event is invalid`. The D-381 location exposed it. One MCP installed into
two harnesses, both needing attention, gave Doctor the same coordinate twice as rows, and rows have
to be distinct. Installed and repair already address an installation as
`InstalledArtifactView.row` (`coordinate#harness`, §169.3). Doctor's issues, its repairable issues
and its drawn rows now use that key too, so `r` reaches the installation under the cursor.
Evidence is `tests/doctor_installation_rows_test.py`. Two targeted mutations each turned one test
red: issues keyed by coordinate, and the drift lookup keyed by coordinate.

## D-383 — Screen 46 says why a registry's approved state did not read

Implementation choice, 2026-10-15, from an owner report: screen 46 said `registry aart-reg-test has
no synchronized approved state yet`. The adapter dropped `read_approved_registry_state`'s `Err` and
passed `None`, so every failure read as "not synchronized yet". That covers a registry that is not
a configured, enabled Git registry and a stored snapshot that does not read. The diagnostics now
come from the failed read through `unavailable_reasons`: each message, then its interactive next
step (falling back to the CLI one), redacted. The generic sentence remains only when no reason was
given. Evidence is `tests/maintainer_registry_view_test.py` (`AnUnreadRegistrySaysWhyTest`). A
targeted mutation dropping `unavailable` turned exactly that test red. The adapter wiring has no
end-to-end test yet.

## D-384 — A local Registry is a Registry on Registries and screen 46 too

Implementation choice, 2026-10-15, from an owner report. A Registry showed on screen 46 as having
"no synchronized approved state yet", and the owner could not remove it because Registries listed
nothing. D-350 added `registry-local`, and screen 46 lists every source that `is_registry`, but
three paths still accepted only `registry-git`:
- `project_registries`, which builds the Registries rows;
- `_prepare_registry_removal`, which handles Disconnect;
- `read_approved_registry_state`.

All three now accept either transport. The approved-state read also failed for any Registry
configured under an alias other than the name its version records carry. It now addresses those
versions by the configured alias, as `load_configured_registry_versions` does for the Marketplace.
It keeps the publication stage as written, because Source Sync and promotion read the durable
record (INV-242).

Evidence is `tests/local_registry_screens_test.py`, which uses a real local Registry checkout: it
is listed, its approved state reads, screen 46 names its revision, and Disconnect removes it. Four
targeted mutations, one per fix, each turned red only the tests for that fix. Other
`registry-git`-only checks are recorded as B-180.

## D-385 — A Marketplace row is the offer alone; its description is Verbose's Description

Implementation choice, 2026-10-15, from an owner report: a Marketplace row carried the offer's
summary after its key, so it ran past the width and was cut off mid-sentence. A row is now the key
alone, as D-250 and QA-089 already ask of other lists. The summary stays whole in the cursor
description's `Description` field, which the frame draws in Verbose. Search still matches the
summary. Evidence is `tests/consumer_marketplace_shell_test.py`
(`test_a_row_is_the_offer_alone_and_its_description_is_verbose`). Restoring the summary on the row
turned exactly that test red.

## D-386 — Every list is numbered, opens lower-case, keeps a blank line between items, and wraps

The operator asked for it in two messages: *"wypisuj te rzeczy jako lista z numerkami i zaczynaj
od malej litery podpunkt ... mozesz to zmienic wszedzie"*, then *"gdy tekst nie miesci sie w
linijce mozesz go zawijac? ... przy kazdym bullet albo podpunkcie mozesz je oddzielac pusta
linia"*. This reverses the capitalised sentences and `- ` bullets `QA-096` settled on.

- `tui_layout.bulleted` numbers each blank-separated statement (`1. `, `2. `, ...), and
  `numbered`/`numbered_item`/`under_item` do the same for the nested lists screens build (eligible
  harnesses, remediation changes, recent activity, diagnostics, validation details). Items stand a
  blank line apart. A placeholder such as `none` is no longer a one-item list.
- `lowercase_first` lowers only a plain capitalised first word (hyphens allowed, so `Re-run`
  becomes `re-run`). Names and acronyms such as `GitHub`, `MCP`, `AART` and identifiers keep their
  case, because lowering a name changes what it names. `stated` applies it to the first line of
  each statement and no longer adds a period. Rows, section headings and prose paragraphs that are
  not list items are left alone.
- `wrap_lines` wraps a line wider than the terminal with a hanging indent under the item text, a
  cursor row's label or the line's own indent. A rule made only of `─` is clipped, never split.
  `_CursesTerminal.draw` finds the footer on the composed frame and wraps body and footer
  separately: a wrapped frame no longer carries the full-width rule `footer_start` looks for, and
  wrapping first would have lost the keys on a narrow terminal.

Evidence is `tests/numbered_lists_and_wrapping_test.py` (including a Hypothesis property that no
line is wider than the terminal and nothing said is lost) and
`tests/maintainer_candidate_detail_test.py` for the legend on a narrow terminal. Making
`lowercase_first` return its input turned three tests red. Restoring the single-pass wrap in
`draw` turned the narrow-terminal legend test red. Test expectations across the TUI suites were
updated to the numbered, lower-case form. Direct renders that are not lists keep their case.

## D-387 — `registry promote` runs the evidence it records; nothing is typed in

GitHub #62 confirmed `QA-056` and two more faults behind it.
- No command emitted the `--validation-report`/`--policy-result` digests, so a CLI-only promotion
  had to invent them.
- One pair was written into every selected Candidate's provenance, although the validation digest
  is per Candidate.
- Any well-formed digest was accepted unverified. `maintainer-commands-v1.md` claimed otherwise.

`registry promote` now runs `validate_candidate` and `promotion_evidence` for each selected
Candidate against `EffectivePolicy()`. That is the same run and the same policy the Maintainer screens compose
(`read_maintainer_views`), and the run's state decides promotability as in D-101. The review (text
and `--json` `evidence`) states each Candidate's validation-report and effective-policy digests and
warnings. `--yes` records exactly those. The two flags and their `Request` fields are removed
(pre-1.0, no compatibility). This satisfies INV-238 and INV-240: the evidence is policy-driven and
auditable, and it names the run that actually judged the Candidate. A caller-supplied digest named
nothing AART could check.

Evidence is `tests/promotion_publication_boundary_e2e_test.py`: supplying either flag is refused by
the parser and writes nothing; the review states the policy digest; two Candidates record two
distinct validation digests, each equal to its review. Giving every Candidate the first one's
evidence turned exactly the two-Candidate test red. #62's clean-checkout and `.venv` point is
B-181. Its claim that `author check`/`mcp test` exit 0 on `ok: false` does not hold:
`commands/mcp.py` returns `ERROR` when not ok, and `author check` exits 1.

## D-388 — Promotion and Source Sync treat a local Registry as a Registry

The operator could not update a Registry connected as `registry-local`. Source Sync found the bumped
version and every review screen drew. Registry Diff then refused with "target registry company is
not configured and enabled", because `io/maintainer_promotion._configured_registry` looked for the
target among `registry-git` subscriptions only (B-180). The same kind test made the Maintainer side
treat a local Registry as an authoring Source: Candidate reads, Source Sync preparation and the
Source projection all asked "is it `registry-git`?" when they meant "is it a Registry?". All of them
now use `ConfiguredSource.is_registry`, as D-384 did for the consumer side.

Also in D-386's wording rule: an item opening with one of AART's two-word names (`Maintainer Mode`,
`Source Sync`, `Source Scan`, `Registry Sync`, ...) keeps its case. A heuristic on the second
word's case would also have kept `Choose Add Registry`, so the names are listed.

Evidence is `tests/local_registry_promotion_e2e_test.py`. It initializes, promotes and publishes a
Registry with the CLI, connects it by its local path, bumps the authored version, then walks the
real composition from Settings through Source Sync and the review screens to the commit. Restoring
the `registry-git` test in `_configured_registry` alone turned it red.

## D-389 — List items take a dash again; D-386's numbers are withdrawn

The operator, after living with D-386: *"jednak wrzucanie wszedzie tych cyferek bylo bledem teraz
to glupio wyglada zwaszlacza glwony dashboard gdzie te cyfy sa podwojne"*. On the Dashboard the
item number stood beside a count (`1. AART` / `2 installed …`), and a list nested in a numbered
statement numbered again, so the numbers read as data.

`tui_layout.MARKER` is `- ` (the `QA-096` marker), continuation lines hang two columns in, and the
helpers are `listed` / `list_item` / `under_item`. Everything else D-386 settled stays: items open
lower-case, a blank line separates items, and long lines wrap with a hanging indent. Targeted
mutation: `MARKER = "1. "` turns `tests/list_items_and_wrapping_test.py` red.

## D-390 — Source Sync targets the only enabled Registry when none is the default

The operator changed manifests in their authoring repository, pushed, and could not sync it from
Maintainer Sources: "Source Sync needs an explicit default target registry". Disconnecting the
default Registry clears the default and selects no replacement, and no command can make an
already-connected Registry the default (B-182), so the refusal could not be cleared from either
surface.

`io/maintainer_sync._target_registry` returns the configured default, or else the only enabled
Registry. With none, or several and no default, it still refuses, and the headline now says which.
A single enabled Registry is not a choice, so nothing is chosen on the operator's behalf. Evidence:
`tests/local_registry_promotion_e2e_test.py` connects the Registry with `--no-default`, then walks
Source Sync and the review screens to the commit. The mutation `len(registries) == 2` turns only
that test red.

## D-391 — Maintainer Sources removes an authoring Source, behind its own review (screen 31c)

The operator: *"i think deleting source also should be an option from tui and adding it one more
time"*. Registries could be disconnected from the TUI (21d). An authoring Source could only be
removed with `aart-cli source remove`, so a Source entered with the wrong origin, branch or kind
could not be corrected without leaving the TUI. The specification already lists `Source Removed`
among Candidate states (§164.3), so removal is part of the product, not a new surface.

`[d] Remove` on screen 31 opens `31c-remove-source`. That review states the Source's kind,
origin and ref. It says what goes (the Source, its AART-managed snapshot and its Candidates) and
what stays (every version already promoted into a Registry). Confirming runs the same port and
transaction as Disconnect and `aart-cli source remove`, bound to the reviewed identity. The
review digest names the operation, so a Registry review cannot confirm a Source removal or the
reverse. Adding it again is the existing Add Source form; nothing new was needed. The refusal
for a source repointed after Review now says "source", not "registry", because both paths share
it.

Evidence: `tests/local_registry_promotion_e2e_test.py` syncs a Source, removes it from screen 31,
checks with `aart-cli source list` that only the Registry remains, adds it again through the Add
Source form, then syncs and promotes into the Registry. The mutation that offers removal only for
Registries turns that test red.

## D-392 — One dash per item: a heading over a list is not itself an item

After D-389 the operator found too many dashes: *"w market place w artifact details jest za duzo
myslinkow"*, then *"w Remediation tak samo podwojne myslinki"*. `bulleted` marked every
blank-separated group, and lists nested in a group kept their own marker, which caused three
problems:

- a heading over its list was dashed beside its items;
- a nested item was dashed twice;
- the second item of a nested list split off as a new statement (`-   - tune cache`).

`bulleted` now applies three rules:

- **A heading over its own indented block is drawn unmarked**, and the block carries the dashes.
  A heading is a first line that does not end like a sentence (`.`, `!`, `?`). Examples are the
  changes a review will make, one section of a record, and `recent activity:`.
- **A list nested inside a marked statement loses its own marker** and no blank line separates
  its items.
- **An indented line after a blank line continues the statement above it.**

A sentence that runs on keeps its marker. This narrows `QA-096` ("every status line is a list
item"): the invariant test now accepts a heading as the one unmarked line above its block.

Evidence: `tests/list_items_and_wrapping_test.py::OneDashPerItemTest`, including a Hypothesis
property that no drawn line is ever dashed twice. Disabling the continuation rule, or the nested
unmarking, each turns those tests red.

## D-393 — Installed ticks several installations and uninstalls them in one reviewed removal

The operator: *"w installed daj mozliwosc zaznaczania wielu artefaktow np do uninstall"*. An
artifact could only be uninstalled from its own details, one at a time.

What changed:

- **Installed (12) is selectable and binds `[u] Uninstall`.** With ticks it reviews them all.
  Without ticks it reviews the row under the cursor.
- **The removal path already handled several records.** `prepare_configured_uninstall` and the
  executor take a tuple of records and run one transaction. What was missing was the binding, the
  navigation edge 12 → 18, and a review that drew more than `lifecycle[0]`.
- **`LifecyclePlanView.also` carries the other plans.** Screen 18 draws one block per artifact
  and a single confirmation.
- **Uninstall and Repair now count ticks only from Installed, and only its current rows.**
  Selection is global and survives navigation until an action records. Before, ticks left on
  Installed (or Marketplace offers) outranked the one artifact an open details screen was about.
  Repair on Doctor had the same leak.
- **Two refusals are stated in words.** A Collection ticked together with artifacts is refused:
  a Collection is uninstalled from its own details. One artifact ticked in two harnesses is also
  refused (B-183).

Evidence: `tests/installed_multi_uninstall_e2e_test.py`, run on a real machine with two Skills.
It covers:

- both Skills ticked and removed by one confirmation;
- `u` without ticks removing only the cursor row;
- a leftover tick not reaching an open details screen;
- the review writing nothing;
- the two-harness refusal.

Two targeted mutations each turn their tests red: removing Installed from `_SELECTABLE`, and
passing the unfiltered selection.

## D-394 - a Marketplace row says where that artifact is already installed

The operator: *"i w marketplace chce widziec czy dany artefakt mam juz zainstalowany czy nie"*. Only
Artifact Details said so, and in the configured TUI not even that: offers are read once per
connection without lifecycle, so `installed_statuses` stayed empty there.

A Marketplace row now ends with `installed: <harness>, ...` when any version of that artifact is
installed, with the health beside a harness whose installation is not ready (`codex (update)`). It
is derived at draw time from `screens.installed`, which is re-read after every action, rather than
from the offers, which would go stale the moment an install from this screen succeeded. An offer
nothing installs keeps the bare key (D-385). Artifact Details still reads the offer's own field;
filling that from the same installations is not needed for this request.

Evidence: `tests/marketplace_installed_note_e2e_test.py`. Mutations: matching the versioned key,
dropping the health suffix, and dropping the note each turned exactly one of its tests red.

## D-395 - the MCP test is asked for from Installed, for one or several installations

The operator: *"w jaki sposob teraz w TUI moge sobie odpalic testy dla jednego lub wiecej mcp?"*.
The only TUI route was the offer on Success right after an install, and §170.1 said so; once past
it, an installed MCP was testable from `aart-cli mcp test` alone.

The Product Specification is amended first: §170.1 names Installed as a third surface, §170.4
describes it, and INV-254 states that it is selected, reviewed and inert. Then:

- **Installed binds `[t] Test MCP`** over what is ticked there, or the row under the cursor, and
  Installed Artifact Details binds it for its one installation, where that installation is an MCP.
- **The same screen 11a and the same `McpTestPort`.** The selected keys are installation keys
  (`coordinate#harness`), read back from the receipts through `installations(...)` and filtered to
  exactly those keys, so a test never covers more than was chosen.
- **A ticked non-MCP is refused by name** (`... is not an MCP`), an empty selection is refused, and
  a key with no recorded MCP installation is refused; nothing is silently dropped.
- **Ticks count only on Installed**, as for Uninstall and Repair (D-393): a tick left on the list
  does not reach an open details screen.
- **The prepare command carries the screen it was asked from**, which tells the after-install test
  from this one; the answer returns there (`Enter Back to Installed` / `Back to details`).

Evidence: `tests/installed_mcp_test_e2e_test.py` (six cases on a real machine with one MCP in two
harnesses and one Skill). Mutations: dropping the non-MCP refusal, the leftover-tick filter, and
the origin screen each turned their tests red. Dropping the per-installation filter survives,
because the harness filter of `installations(...)` already excludes the other installation in
that fixture; the filter stays for two different MCPs ticked in different harnesses.

## D-396 - Registry Maintainer Mode and Registry Maintainer Dashboard

The operator: *"zacznij nazywac Maintainer Dashboard i Maintainer Mode jako Registry Maintainer mode i
Registry Maintainer Dashboard, bo tu caly czas rozmawiamy o odpaleniu aart-cli w folderze registry
i zarzadzaniu tym registry z poziomu aart-cli"*. The mode exists to run AART inside a Registry
checkout and maintain that Registry; "Maintainer" alone did not say what is maintained.

- Every user-facing "Maintainer Mode" and "Maintainer Dashboard" is now "Registry Maintainer Mode"
  and "Registry Maintainer Dashboard": the Settings row and its consequence line, screen 30's title,
  the trail (`AART / Registry Maintainer / Sources`), refusals, the Product Specification and the
  manual test documents. Screen 30's id is `30-registry-maintainer-dashboard`.
- Screen 46 was itself titled "Registry Maintainer", which would have drawn
  `AART / Registry Maintainer / Registry Maintainer`. It is renamed for what it shows, the Registry
  checkout this project publishes: "Registry Workspace" (`46-registry-workspace`, §164.8).
- Code identifiers (`MaintainerScreen`, `maintainer_mode`, the stored `maintainer-mode` setting)
  are unchanged: they are not read by anyone, and renaming the stored key would discard a setting
  for nothing. Historical records (DECISIONS, slices, CHANGELOG) keep the names they were written
  with.

## D-397 - Remediation says each change once

The operator: *"informacje w Remediation mam wrazenie sa zduplikowane ... usun te nadmiarowe"*.
Under the list of changes, screen 08 added one line per kind of impact ("Software will be installed
on this machine.", "A credential will be stored; AART never shows its value.", "Network access will
be configured."), each a restatement of an item just above it. The list items already name the
credential and its provider, the runtime, the program, the installer and the host, so the summary
lines are removed (`_REMEDIATION_IMPACT` is gone). Material impact stays in Fast through the items
themselves; Verbose still adds the effect vocabulary and owners.

Evidence: `tests/remediation_changes_test.py`. The new case was red against the summary lines
before they were removed.

## D-398 - Fast shows less, and `[v]` is named More info / Less info

The operator, on Ready and the install flow: *"AART will also: configure the opencode integration i
Risks i Review [identity] sa zbedne dla widoku non verbose ... moze zostac show details for the full
plan, i zeby bylo ze klikajac [v] ... lepiej jakby bylo less/more info a nie fast/verbose"*, then
*"1 selected niemalze na kazdym widoku w trakcie instalacji tez wydaje mi sie zbedne ... minimalistyczne
intuicyjne TUI ktore nie przytloczy informacjami jesli nie wlaczy more info klikajac [v]"*, and
*"verbose widok jest spoko, tam nic nie zmieniaj"*.

- **Ready (09) in Fast** keeps the outcome counts and the Harnesses line and ends with
  "Press [v] for more info: the full plan." The `AART will also:` remediation line, the
  `Risks:` vocabulary and the review identity are left to Verbose, which is unchanged.
- **INV-151 still holds.** A material risk (§152.4) is said in Fast in plain words, once:
  "This install stores a credential / changes network access / runs high-risk code", leaving out
  the credential when a count has already said "credential(s) stored securely". Local,
  configuration and executable-install mutations are what installing is, and the counts already
  name them as outcomes. The property test that asserted every risk name and the digest on screen
  09 now asserts every material risk instead.
- **"N selected" in Fast is drawn only on screens where rows are ticked** (`selects_rows`, the
  existing `_SELECTABLE`). Ready, Installing, Success and the rest no longer repeat it. Verbose
  still draws it everywhere.
- **`[v]` is named for what pressing it gives**: `More info` in Fast, `Less info` in Verbose. Help
  reads `[v] More info / less info`, and Settings' detail level reads `Less info` / `More info`
  (`DETAIL_LEVEL_NAMES`). Stored values stay `fast` / `verbose`.

Installing (10) was checked on a real install: in Fast it draws only the steps, so the one change
there is the dropped selected count.

Evidence: `tests/fast_shows_less_test.py` and the rewritten Ready property and examples.
Mutations: counting ticks everywhere, dropping the material-risk line and a fixed `[v]` label each
turned their tests red.

## D-399 - the credential briefing on the lent terminal stands its statements apart

The operator: *"moment w ktorym TUI znika i pojawia sie informacja o wpisywaniu credentiali ... te
informacje sa bardzo zbite, dodalbym pustych linii miedzy zdaniami"*. The briefing written before
the provider asks (D-263) was one line after another on a bare terminal, run into the shell's
previous output above and the provider's prompt below.

`credential_prompt_briefing` now returns a blank line before, between and after its statements.
The statements themselves -- heading, guidance, who asks and that AART never sees the value -- are
unchanged, and so is `credential_guidance_lines`, which screen 07 also draws inside a frame.

Evidence: `tests/credential_guidance_test.py`, red before the change.

## D-400 - a finished uninstall returns to Installed

The operator: *"jak wykonam uninstall w widoku installed to po kliknieciu enter na samym koncu chce
wrocic do widoku z zainstalowanymi paczkami"*. An uninstall ends on Activity Details (26) with its
receipt. There Enter opened Receipt Details, the same lines again, and Esc walked back into
Uninstalling and the review of installations that no longer exist.

When Activity Details is the end of an uninstall started on Installed (Uninstalling and Installed
both in the session history, no action pending), Enter and Esc navigate to Installed. Navigation
rewinds to a screen already in the history (`ConsumerSession.navigate`, QA-072), so the finished
run leaves the stack and the list is reloaded without the removed rows. The legend reads
`[Enter] Back to Installed`. This holds for an uninstall from the list or from Installed Artifact
Details. Update and Repair have the same ending and are B-184.

Evidence: two cases in `tests/installed_multi_uninstall_e2e_test.py`, for Enter and Esc and from
details. Disabling the rule turned all three red.

## D-401 - the harness choice says only what is still wrong

The operator, on Review Selection (05): *"nie potrzebna jest informacja installing into: <harness>
/ Configuration for these harnesses is asked next. / - 1 selected / to wszystko mozna wywalic"*.
The ticked boxes already are the choice, so in Fast the screen's status now keeps only the
problems (no harness chosen, a harness the artifact does not support). "Installing into" and
"Configuration ... asked next" stay in Verbose. `selects_rows` no longer counts 05 or 23a: Space
ticks harnesses there, so "N selected" was counting the Marketplace ticks behind the screen.
The review identity on 05 moves into Verbose with the other identities, as on Ready (D-398).

Evidence: `tests/installation_harness_choice_test.py`, `tests/fast_shows_less_test.py` and
`tests/consumer_install_flow_shell_test.py`. Restoring 05 to `selects_rows` turned the count test
red.

## D-402 - blank lines part statements; recent activity is marked like AART

The operator asked for blank lines in several places. On Remediation, after the opening sentence
and before the first change. On Installing (and Updating or Repairing), after the heading. On the
MCP test, between the offer's heading, its calls and each closing statement, and between the
results heading, each installation's result and the last sentence. The offer's heading carries its
own marker. Over an indented block `bulleted` would leave it bare, and the operator reads it as the
first statement.

On the Dashboard, "recent activity" is now a marked statement like "AART" above it, with its
entries as unmarked lines under it rather than a nested list.

Merging Remediation into Ready is not done here. Both are numbered screens of the catalog (08, 09),
so the merge is a specification change, offered to the operator.

Evidence: `tests/statements_breathe_test.py`. Removing the Remediation blank and restoring the
old activity heading each turned their tests red.

## D-403 - Remediation folds into Ready

The operator: *"czy daloby sie scalic Remediation i Ready widoki w jeden"*. Remediation (08) was a
stop whose only row, Continue, opened Ready (09), where the same plan was confirmed. Two Enters
agreed to one plan.

`ConsumerScreen.REMEDIATION` is removed, along with every route to it (05, 06, 07, the prepared
action's first screen) and its Continue row and description. Ready lists the plan's material
changes in every mode, under "AART will make this change / these changes when you confirm:". Each
change is an outcome naming its subject (`remediation_change`), parted by blank lines (D-402).
`material_remediations` replaces `remediation_needs_decision`. Routine harness configuration stays
More info's (D-398). The material-risk sentence (INV-151) is no longer said for a credential or
network risk that a listed change already names. A risk nothing names is still said.

Specification: §161.5's flow, 08 and 09, the screen tree, INV-197 and the Remediation polish bullet
are amended. No compatibility for the old screen id is kept (no-backward-compat, CP-26 rules).

Evidence: `tests/remediation_changes_test.py`, rewritten with a property over every remediation
mix. The flow goes to Ready, and Ready lists exactly the non-routine changes. Emptying the list,
and dropping the network clause, each turned their tests red.

## D-404 - tach declares the import graph; the gate refuses an undeclared edge

#32, step 1 of CP-29.
- `tach==0.35.3` is pinned exactly in the dev group, for the same reason `ruff` is.
- `tach.toml` has one module per top-level `aart_cli` module, and the package root is a module of
  its own. Its `depends_on` lists are what `tach sync` wrote, so the file describes the graph as it
  is, and no code changed to produce it.
- `exact = true`, so an edge that is declared but no longer used is also a failure, and the file
  cannot accumulate dead permissions.
- `domain` is the one declared target. It may depend on `aart_cli.redaction` only, which is
  `DOMAIN_ALLOWED_LEAVES`.

`forbid_circular_dependencies` stays false. With it on, tach reports 11 modules in cycles, and
breaking them is code change outside this step (B-186).

The hand-written boundary tests stay, as #32 requires. Some of them hold module shape (frozen
dataclasses, a leaf that imports nothing), which tach cannot express. None is removed until a
commit shows the rule that replaces it.

Evidence: a planted `aart_cli.io` import in `domain` made `tach check` fail on exactly that line.
`tests/tach_config_test.py` ties `tach.toml` to the package and to the domain rule. Removing a
module entry turned it red.

## D-405 - a payload glob that reaches a directory selects the files under it

CP-29 step 2, found while packaging an enterprise fork of superpowers as Skills.
- `payload.include: ["**"]` was refused with "declared payload selects forbidden directory entry
  'scripts'". The cause: `**` matched the directory's own snapshot entry, and the selector treated
  every non-file entry as forbidden content. So a skill with `scripts/` or `references/` could only
  be declared by naming every file.
- `_selected_payload` now passes over a matched DIRECTORY entry. Its files are still matched one by
  one against `include`/`exclude`, so the selection is the same set of files, just reachable by a
  recursive glob.
- Symbolic links and special files stay refused. The local snapshot reader refuses them before the
  compiler sees the tree, and the compiler's own refusal remains behind that.

Evidence: `tests/skill_payload_tree_test.py`, which includes a Hypothesis property over nested
trees. Removing the DIRECTORY skip turned both tree tests red, and the symlink test stayed green.

## D-406 - an OpenCode plugin is a vendored tree registered by relative path, reviewed as high-risk

CP-29 step 3. This adds Product Specification §171 and INV-255 to INV-257. It is grounded in
opencode 1.18.29 as measured on 2026-10-15:
- **The `plugin` key accepts several forms.** It accepts npm specs, `file://` URLs, absolute
  paths, relative paths and directories. A relative path resolves against the directory of the
  `opencode.json` that names it: a project run from a subdirectory still loaded it. This holds at
  user scope too, under an isolated `XDG_CONFIG_HOME`.
- **The private tree is not discovered.** A tree under `.opencode/aart-cli/` is not
  auto-discovered: with no registration, `opencode debug skill` found none of the plugin's skills.
  So the private installation tree of §169.3 is a safe home, and registration is what turns the
  plugin on.
- **Unknown top-level keys are refused.** The `plugin` list is the one place a plugin can be named.

Choices:
- **Kind name.** The kind is `plugin` (`aart-cli.dev/plugin/v1`), not `opencode-plugin`. The
  measured target table, not the kind name, decides which harness hosts it, the same way a hook is
  one kind with per-harness targets.
- **Entry, not npm.** The manifest names one entry module. An npm or git spec is never written,
  because what it resolves to is not what was reviewed (INV-255).
- **Dependencies are refused.** A root `package.json` with runtime `dependencies` or
  `optionalDependencies` is refused at compile time, because AART fetches nothing and the plugin
  would fail inside the harness. superpowers declares none.
- **One list entry.** The registration is an `ArtifactSettingsEntry`, one entry of one list in a
  settings file, generalized from a hook's object entry to a plugin's path string. The interpreter,
  receipt, uninstall, repair and verification paths a hook uses therefore hold for a plugin too, and
  no second mechanism for owning a list member exists.
- **Risk.** Merging a plugin entry is `HIGH_RISK_EXECUTION`, not `CONFIGURATION_MUTATION`. It is the
  step that makes the harness run the code (INV-256).
- **OpenCode 2.x is out.** Its `plugins` key with the directory form is not measured here, so it is
  not targeted.

## D-407 - a plugin takes no inputs, and its installation is found by its settings entry

CP-29 step 4. Choices made while implementing §171:
- **Inputs are refused on a plugin.** OpenCode imports the module into its own process, and AART
  starts nothing it could pass an environment variable, argument or file to. A declared input would
  be collected at setup and handed to nothing, and setup would then fail for want of an effect to
  attach it to. `parse_author_manifest` refuses `inputs` on a plugin. The skeleton names the input
  surface as `#?` alternatives, emitted from the same value the other kinds enable, so the
  anti-drift oracle still holds.
- **No delivery.** A plugin placement has settings and nothing else: the payload is copied into the
  private tree as for every kind, and `_plugin_settings` writes the one `plugin` list member,
  spelled relative to the settings file. An entry that would climb out of that file's directory is
  refused by `PluginEntry` rather than written.
- **Found by its entry.** The installed-in-this-scope view read deliveries and merges only, so a
  plugin installed and then vanished from `status` and `uninstall`. A plugin is now matched by its
  settings entry's file against the measured `PluginTarget`. The harness eligibility projection
  counts settings entries for the same reason.
- **Settings-only receipts need no new verification.** The hook's settings observation, drift and
  repair path already handles a list member, so a plugin uses it unchanged.
- **One test refined, not weakened.** The skeleton's "a sequence item is quoted when it must be"
  test now reads a `- key: value` item through its value, because a mapping item is not a scalar.

## D-408 - a plugin is its own author tree; Registry ignores are root-anchored; settings entries are setup evidence

CP-29 step 5. These came out of installing the superpowers fork live:
- **A plugin is its own author tree.** A file belongs to the manifest nearest it, so a root plugin
  manifest above per-skill manifests selects none of the skills. The plugin fork is therefore a
  separate tree in the upstream layout. That is also the right shape: the skills are installed
  either as Skills or through the plugin, not both.
- **Registry ignore entries are root-anchored.** Every `REGISTRY_GITIGNORE` entry begins with `/`.
  A payload is vendored as reviewed and can carry `.opencode/`, `.claude/`, `build/` and the like,
  so an unanchored entry silently removed reviewed bytes from `artifacts/`. Registries made with
  the old file are not migrated (CP-26: no compatibility).
- **Settings entries are setup evidence.** `_effect_proofs` emits a settings entry as a
  `merge-json` proof (`merge_mode: list`, digest of the entry). Without it, a plugin's receipt
  proved no effect, and setup completion was unavailable.


## D-409 - the import graph is acyclic by moving modules to the layer they act in

CP-29 step 6, B-186. tach reported 21 top-level modules in two cycles. Every cycle came from a
module living in the package of its subject rather than of its layer, so the fix moves files and
changes no behaviour:
- **Legacy loop.** `build_parser` moved to `cli_parser`; `setup_verify_probes` reads it from there,
  and `tui._dispatch` resolves `commands.<name>.run` itself instead of importing `cli`.
- **Registry services.** `application.registry_commands` and `application.registry_publication`
  only composed `registry_commands` planning. They are `registry_commands.workspace` and
  `registry_commands.publication_state`, and `application` no longer re-exports them.
- **Adapters into `io`.** `sources.git` → `io.git_acquisition`, `sources.runtime` →
  `io.source_runtime`, `curation.runtime` → `io.curation_runtime`, `installation.io` →
  `io.installation_apply`.
- **Validation into `registry_maintenance`.** `sources.validation` →
  `registry_maintenance.source_validation`; it compiles candidates through registry maintenance.
- **Composition out of `io`.** `io.configured_setup` → `consumer.configured_setup`;
  `io.consumer_actions`, which composes the whole consumer and maintainer surface, becomes the
  top-level `consumer_actions`, its own tach module. A top-level file tach does not name joins the
  root module `aart_cli`, which every module depends on, so an unlisted one recreates a cycle.

`forbid_circular_dependencies = true`. `tests/tach_config_test.py` checks the declared graph is
acyclic and the flag is set, without tach, in the unit gate. No compatibility imports are left for
the old paths (CP-26).

## D-410 - Success explains a withheld Undo only under Verbose

**Owner request, 2026-10-16. Refines D-256; no Product Specification change.** The Success
rule asks only that Undo be offered when a reviewed reversal exists, and none does. Fast ended every
Success screen with the reason, e.g. "Undo unavailable: a credential change cannot be undone: no
previous value is retained anywhere, deliberately". That is detail, not the outcome, so
`render_transaction_success` prints it only under Verbose. Receipt Details keeps its `Undo:` line
under both profiles, so the reason is still one row away, on the exact record. Verbose is unchanged.
## D-411 - Artifact Details states each fact in its own block, and Fast names only eligible harnesses

**Owner request, 2026-10-16. No Product Specification change.** Fast Artifact Details drew the
coordinate, approval, installed state and harness lists as one block. It also listed harnesses
"Detected but not eligible" and "What it needs: nothing else before choosing an eligible harness".
Each statement is now its own block (`separate`). Fast names only the eligible harnesses, or why
there are none. The detected-but-ineligible ones, with their reasons, are in Verbose's
`installation harnesses` section, which is unchanged. "What it needs" is drawn only when the
artifact has inputs to name.
## D-412 — Presentation profile members are named by what they show

`PresentationProfile.FAST` / `VERBOSE` become `LESS_INFO` / `MORE_INFO`, with stored values
`less-info` / `more-info`, so the code uses the words the `[v] More info / Less info` control and the
Detail level setting already show (D-398). The rename changes no behaviour. A
`consumer-settings.json` still holding `fast` or `verbose` is refused like any other unknown value
and has to be chosen again in Settings. Nothing reads the old values (CP-26, no compatibility).
Prose that names the Fast and Verbose presentations from the Product Specification stays as it is.
## D-413 — Per-artifact installation flow with optional inputs (CP-30)

The owner asked for the install flow to be organised around the artifacts that were selected
(2026-10-16), then for inputs to be optional during installation. Product Specification §172
records it:
- **05** chooses harnesses per artifact.
- **07** asks each ordinary input once per artifact.
- **07a** chooses the scope per artifact and harness pair, starting on the Settings default.
- **07b** settles secrets before Ready.

Every screen handles several artifacts at once.

**Optional inputs, and nothing blocks.** Every input may be skipped, and `Set later` skips
everything still open on a screen. A skipped input is stored as the literal placeholder `AART_NOT_SET` in
each installation it belongs to, both ordinary values and secrets. The owner was explicit that
nothing blocks: the install completes and the launcher starts with whatever is stored. Doctor,
Installed and Credentials and variables only warn.

**Detecting the placeholder.** A secret is compared inside a child-process pipeline,
`security find-generic-password -w … | grep -cx AART_NOT_SET`, over the existing counted-pipeline seam, so
this process never holds the value. That is an exact match, where a stored-length rule would only
be a guess, and it was preferred for that reason.

**What it supersedes.** The CP-26 rule "no copy-answers or cross-target prefill" (D-332–D-335,
§169.4, INV-246) is narrowed for one operation only. The answer is copied once into every new
installation of the same artifact, and after that the copies are independent. Storage ownership,
naming and Keychain addressing are unchanged.

**Secrets.** An entered secret is captured by a hidden prompt into a single-use `TransientSecret`
held by the consumer composition, never by UI state. The transaction writes it, or the
placeholder, into each owner's item through `security -i` on stdin with `-X <hex>`. The value
therefore never appears on argv, and quoting cannot corrupt it. This was checked against a
temporary keychain. The transaction never prompts, so a person who cannot find a credential skips
it instead of abandoning the install.

**Mixed scopes.** One operation may write both scopes. `McpTarget` already carries its scope, so a
registry that resolves each target against its own scope's root and a lock that holds both scope
leases in sorted order keep this one transaction with one review digest. It is not split into two
transactions that could half-commit.

## D-414 — The install transaction lends no terminal; repair keeps the briefed prompt (CP-30 step 4)

Under D-413 an install prompts for nothing. `LocalConsumerActions` therefore stops passing
`interactive_credentials`/`credential_handover` to `complete_configured_installation`. It passes
the carriers entered before Ready and turns on `skipped_secrets_as_placeholders`. This supersedes
the install-time half of D-263 (the briefing on the lent terminal before the provider's prompt).
Install guidance is shown on screen 07, and on 07b once step 8 lands. The briefed prompt and the
terminal loan remain for repairs from Credentials and variables, which still run the provider's
own prompt. With nothing entered, a `ReplaceCredential` leaves the item as it is and the run
continues; a placeholder never displaces a value somebody gave.

`security -i` answered 0 for a failed command in a probe (a missing keychain). A carried write
therefore counts only when `inspect` finds the item afterwards, and any echo of the hex in a
refusal is redacted.

## D-415 — The placeholder is `AART_NOT_SET`, not `SKIP` or one character (CP-30)

The owner chose this after the mockup review on 2026-10-16. A one-character placeholder such as
`0` was considered and rejected:
- `0` is a real configuration value (`DEBUG=0`, `RETRIES=0`). It would raise false warnings and
  bypass validation for legitimate settings.
- The launcher passes the placeholder through unchanged, and a server could accept `0` as a valid
  number and misbehave silently.

`AART_NOT_SET` is not a plausible real value. It names its origin wherever it surfaces (Keychain,
a server log), and detection stays an exact whole-value match, so `AART_NOT_SET_LATER` is not a
placeholder. It replaces `SKIP` everywhere D-413 and §172 named it.

The same review accepted the matrix screens with their "All artifacts"/"All installations" rows
(shown only when there is more than one row), the order Harnesses → Configuration → Scope →
Credentials, and Set later at the top of the form.

## D-416 — Screen 05's matrix: a column cursor and a tri-state All row (CP-30 step 5)

The matrix needs a second axis of movement. ↑/↓ keep moving between rows, and ←/→ choose the
harness column, drawn as `>` before the cell Space would change. A second cursor convention, or a
per-cell row list, would have doubled the rows a Collection draws.

The "All artifacts" cell acts on its column, and only over the artifacts that can go into that
harness. It ticks every one of them unless all are already ticked, in which case it clears them,
so one key always makes the column uniform. It draws `[~]` while only some are ticked. Cells an
artifact cannot go into are `–` and do nothing, so a choice can never hold a pair the plan did not
offer. Each row string carries what that artifact can go into, so the reducer decides this without
the plan.

## D-417 — 07's Set later fills the placeholder into the draft (CP-30 step 6)

Set later is one row at the top of 07. Pressing it accepts every value that is present and valid
and replaces every other value with `AART_NOT_SET`. The form then submits as usual.
- **What counts as an answer.** A declared default left in the field is an answer (§172.4). An
  empty field is unanswered. So is a field whose value has a problem, because it was never a
  value the form would accept.
- **Why the draft holds the placeholder.** The placeholder then travels through every later
  re-preparation as an ordinary answer, and `copy_artifact_answers` copies it like one. No command
  carries a "set later" flag that a later re-prepare from 05 could drop.
- **Where the cursor starts.** The form opens on its first field, not on Set later, so a person
  who starts typing is in a field. Enter on Set later is labelled "Set later" in the legend.
- **What is grouped.** A field is keyed by Registry alias and artifact (`artifact_answer_key`),
  so a local and a remote alias are two groups. Secret rows stay per installation until 07b.

## D-418 — 07a puts each pair on one scope, and the setup report reads each receipt's own (CP-30 step 7)

07a, titled "Scope", is a radio matrix: one row per artifact×harness pair, one column per scope.
- **When it appears.** Only when some pair may go to two scopes: what its artifact declares, less
  project when the session has no project. A pair offered one scope has a fact, not a choice.
- **Where it sits.** After 07, or after 05 when nothing is asked. A plan with a Python-backend
  choice still returns to 05 for that after the form (D-380), then goes on to 07a. 05 no longer
  draws the "Install into" radio; the scope rows and `scope_row`/`scope_from_row` are gone.
- **The starting scope.** Each pair starts on the Settings scope when it is offered, otherwise on
  its only scope. A choice is kept across re-preparations while the pair and that scope are still
  offered, and dropped when they are not (`default_pair_scopes`).
- **The All installations row.** Shown only with more than one pair. Space on it moves every pair
  that may go to that scope; a pair that may not stays where it is. Its cell reads `(*)` when every
  eligible pair is there and `(~)` when only some are.
- **Review integrity.** Choosing a scope re-prepares the plan. Enter goes on to Ready only once
  the plan's `chosen_pair_scopes` equal the screen's, and execution refuses a confirmation whose
  pair scopes differ from the reviewed ones.
- **Rows.** `scopes:<pair>\t<project,user>`, sorted by pair key, so the order does not depend on
  the order of the ticks on 05.
- **Setup report.** The post-install setup projection used the session's single scope for every
  receipt. A user-scope receipt was then measured against the project root and raised. It now
  reads each receipt's owner scope (`_receipt_scope`). A setup request matches only a receipt at
  its own scope, and each review item carries its installation's scope.


## D-419 — 07b reads each secret with a hidden prompt, once per artifact, before Ready (CP-30 step 8)

07b, titled "Credentials", asks the secrets that some new installation does not hold yet.
- **Rows.** Set later first, then one row per artifact×secret input (`<artifact>\t<input>`, the
  key 07 uses), then Continue. With more than one artifact the rows are grouped under it. The cursor
  opens on the first secret, as 07 opens on its first field.
- **Configured securely.** A secret every installation already holds, as its provider reports, is
  no question. It is not a row: the status says "Configured securely" for it. When nothing is left
  to ask, 07b is not shown.
- **Entering.** Enter on a row asks the adapter (`ENTER_SECRET`). The adapter lends the terminal
  with a briefing (`credential_entry_briefing`: what the credential is, who needs it, where it is
  stored and for how many installations, and that nothing is echoed). It reads with `getpass`,
  which is injectable as `secret_reader`. One `TransientSecret` is created per credential
  reference, so the artifact's value goes into each of its installations and no other (INV-259).
- **What the UI knows.** The answer is `SECRET_ENTERED` with the row and whether a value was
  entered. The state keeps only row keys (`entered_secrets`); a row reads "entered, hidden" or
  "not set". No value reaches a view, a plan, a frame or the state (§172.6).
- **An empty answer** withdraws an earlier entry for that row; the row stays "not set".
- **Set later and Continue** both go to Ready. Anything not entered is stored as `AART_NOT_SET`
  by the transaction (D-414).
- **Discarding.** Leaving 07b, Ready and Installing for any other screen, or quitting, emits
  `DISCARD_SECRETS`, and the adapter forgets every carrier. A new review also starts empty.
- **Order.** 07a, when shown, comes before 07b. Choosing a scope re-prepares the plan, which would
  otherwise discard what was entered.

## D-420 — Tabnine at user scope reads `~/.tabnine/agent`, for every kind it documents (CP-30)

The owner asked, during step 8, whether artifacts can be installed for Tabnine at user scope, and
asked for it to be added if not. Before this change, Tabnine at user scope had:
- a Guideline target;
- an MCP target at `agent/settings.json`. The user root is the home directory, so this wrote
  `~/agent/settings.json`, which Tabnine never reads.

Its Skill, memory and hook rows were missing on purpose: the build measured then documented none.
Tabnine CLI's published documentation now names all three:
- Agent Skills in `~/.tabnine/agent/skills/<name>/SKILL.md`, beside the project's
  `.tabnine/agent/skills/`;
- the global context file `~/.tabnine/agent/TABNINE.md`;
- hooks merged from `~/.tabnine/agent/settings.json` as well as the project's.

The tables now carry:
- MCP `.tabnine/agent/settings.json`;
- Skill `.tabnine/agent/skills/<name>`;
- memory `.tabnine/agent/TABNINE.md`;
- hook scripts `.tabnine/agent/hooks/<name>` with the same settings file, events and flat entry
  shape as project scope.

Every path is relative to the home. The legacy `profiles/builtin.py` user targets say the same.

Tabnine's `.agents/skills` aliases are not targets. They are the cross-vendor interop directory,
which another harness could claim, as with Codex.

Evidence:
- The tables follow published documentation; they were not measured against a live build. Tabnine
  is not installed on the development machine.
- The product specification's own example is `~/.tabnine/agent/skills/github-company-user/SKILL.md`
  (§169), and it asks for Tabnine CLI user scope to be characterised rather than taken from an old
  capability table.
- A live walk against the company build is still owed (B-191).

## D-421 — Where a placeholder is said, and how it is known (CP-30 step 9)

§172.3 and §172.6 ask Ready to list what will be stored as `AART_NOT_SET`, and Doctor, Installed
and Credentials and variables to warn about every value that still is, without reading a secret.

- **Ready** lists, in Fast and Verbose, every `artifact: input` left as the placeholder. The
  ordinary ones come from the narrowed plan's `config_placeholders`: the bound non-secret inputs
  whose value is exactly `AART_NOT_SET`. The secrets are the 07b rows not entered in this visit,
  which the UI state already knows by row key (D-419). `placeholders_left` joins the two.
- **Installed** carries the answer as `InstalledArtifactView.placeholders`, filled where the
  machine is assembled, because that is the one place both the configuration files and the
  credential observations are known. Ordinary values are compared as text
  (`ConfigurationFileView.placeholders`). Secrets use `CredentialObservation.placeholder`, which
  the provider answers by counting matches in its own processes (step 3); it is now kept on
  `CredentialRecordView.placeholder`.
- **Doctor** marks an installation with a placeholder `⚠` and lists the warning under it, and its
  status adds "N still hold AART_NOT_SET". The placeholder is not counted as needing attention
  and offers no repair: nothing is broken, and Credentials and variables is where it is set.
- **Credentials and variables**: screen 22 lists the warning per installation; 22a puts it under
  the value and in place of "Configured securely" for the credential.
- Success does not repeat the list. The specification does not ask for it, Ready has just said it,
  and Installed says it from then on.

## D-422 — A Collection installs whole into a harness, or not into it (CP-31, owner decision)

The owner decided on 2026-10-16, while CP-31 was being planned:
- A Collection is offered for a harness only when that harness can take **every** member. In 05,
  a Collection×harness cell is tickable only then. At 07a, the scopes offered are the ones where
  every member has a target. A harness that cannot take one member is not offered for the
  Collection, and the reason names that member.
- There is no partial install of a Collection. Somebody who wants only some members installs those
  artifacts on their own. A Registry may approve a Collection's members as individual artifacts,
  and the Marketplace offers them beside it.
- This keeps a Collection's meaning exact (INV-213): installed means all of it, and its health is
  its members' health (INV-186).

## D-423 — The Registry assigns versions by counting changes, with fixed rollover limits (CP-31, owner decision)

The owner decided on 2026-10-16 how the Registry picks the next version once versions are its job
(#74):
- Every approved change raises the **patch**.
- Patch runs up to **5**. The change after `x.y.5` raises the **minor** and resets patch:
  `x.(y+1).0`.
- Minor runs up to **3**. The change after `x.3.5` raises the **major** and resets both:
  `(x+1).0.0`.
- Nobody picks major, minor or patch by hand; the version is a count of approved changes.
- Example: `1.0.0`, `1.0.1` … `1.0.5`, `1.1.0` … `1.3.5`, `2.0.0`.
- The first approved version of an artifact is `1.0.0` (an implementation choice, recorded here so
  step 1 can confirm it). A version therefore says how much an artifact changed, not whether a
  change is breaking. Specification work in CP-31 step 1 states this in §1 terms, and
  `requires_aart` and Collection member constraints are read against these numbers.

## D-424 — How CP-31 makes versions the Registry's (CP-31 step 1)

Implementation choices for §173.1–§173.2, recorded so the next agent need not re-derive them:
- **The first version is `1.0.0`**, confirming D-423's proposal. §173.2 states it.
- **The compiler is told the version; it never reads one.** `compile_author_*` take a pure
  `RegistryVersions` port (identity and input digest in, SemVer out; D-425 adds dependency resolution). Every caller builds it from the
  approved versions it already loads: Sync, `registry adopt`, `check-upstream`, `registry scan` and
  `registry promote`. `author check` has no Registry, so it compiles with `1.0.0` and says nothing
  about versions.
- **"Unchanged" means the same input digest** (manifest plus selected payload). It was already
  what provenance records, it excludes acquisition metadata, and it covers dependency descriptors
  because they must be in the payload. An unchanged artifact compiles to the version it already
  has, so it reconciles as promoted, exactly as today.
- **The number is chosen at Sync, and checked at approval.** A Candidate needs a coordinate for
  review, so Sync gives it the next number. Promotion already refuses a coordinate that holds
  different content (`registry-version-immutable`), so two Candidates racing for one number cannot
  both publish; the loser is offered the next number on the next Sync.
- **Constraints keep SemVer meaning.** `^1` is `>=1.0.0 <2.0.0`. Nothing in the resolver changes.
- **No compatibility.** A manifest with `artifact.version` (or a Collection `version`) is refused
  with a message to delete it. Test fixtures drop the field; their expected versions become what
  the Registry assigns.

## D-425 — A Collection's members are its dependencies, so it versions by the same rule (CP-31 step 2)

The product owner's rule: a Collection is an artifact, its members are its dependencies, and one
versioning rule covers both. So the input digest that decides "changed" (D-424) is **the manifest,
the selected payload and the exact resolved versions of the artifact's artifact dependencies**:
- **A Collection's digest records each member request with the version it resolves to** in the
  target Registry, as a canonical `dependencies.json` record. A member's new approved version inside
  the Collection's constraint changes the digest, so the Collection gets the next Registry version.
  A version outside the constraint resolves to the same exact version and changes nothing.
- **Recursive by construction.** A member that is itself a Collection has a version that already
  follows its members, so a change propagates one approved level at a time, at each Sync.
- **Resolution is the Registry's, not the Source's.** `RegistryVersions.resolve` answers the
  highest *published* version the constraint allows in the target Registry (revoked and other
  registries do not count). A member not approved yet resolves to nothing, and that is recorded.
- **Python dependency descriptors** (`requirements.txt` and similar) are payload, so they are
  already in the digest. Nothing extra is needed for them.
- **`author check` uses `NO_REGISTRY`**: every artifact is `1.0.0`, every member unresolved, and the
  check prints the identity without a version.
- **Tests.** The product paths (Sync, `registry scan`/`adopt`/`check-upstream`, `registry promote`)
  are tested with real `ApprovedRegistryVersions` and assert real numbering (`1.0.0` → `1.0.1`).
  Tests about something else that were written around particular numbers keep them through a
  test-only manifest key, `x-fixture-version`, read by `tests/fixture_versions.py`
  (`with_fixture_versions`). The parser ignores unknown keys, so the key never reaches the product.

## D-426 — `author init --kind collection` (CP-31 step 3)

- **The vocabulary is the protocol's.** `protocol/authoring.py` names `COLLECTION_KIND` and
  `AUTHORED_KINDS` (every `AuthorKind` plus `collection`); the CLI offers `AUTHORED_KINDS`, and
  the generator's `INIT_KINDS` is tested equal to it. A Collection is not an `AuthorKind`, because
  it names artifacts rather than carrying one, so `GENERATED_KINDS` stays the artifact kinds.
- **Its own generator, verified by the Collection parser.** That parser compiles as it parses, so
  the check gives it a well-formed placeholder provenance; nothing is published from it.
- **The example member names an artifact no Registry has** (`skill/example-skill@^1`), so a Sync
  shows the Collection unsatisfied until the author replaces it, instead of installing an artifact
  the author never chose. The `#?` lines show a Source-qualified member and one with no constraint.
- No version and no payload, as §173.1 and §173.3 require.

## D-427 — How a Collection is published and read back (CP-31 step 5)

- **The same three records as an artifact**: a package, a version record of kind `collection`
  (`registry/versions/collection/<name>/<version>.json`) and an audit record, planned by
  `plan_bulk_promotion(..., collections=...)` in the same transaction as any artifacts.
- **The package is one file**, `artifacts/collection/<name>/<version>/collection.json`: the
  canonical Collection document (`protocol.authoring.collection_document`). Its sha256 is the
  Candidate's `canonical_digest`, which also stands for the payload digest; members are written in
  canonical order, so reordering a manifest's list is not a change of the Collection.
- **Always vendored**, whatever the transaction's mode: the Registry is a Collection's only home,
  and there is no payload elsewhere to refer to. The plan invariant allows exactly this exception.
- **Approval resolves members with `RegistryVersions.resolve`**, the resolver the version number
  uses (D-425): highest published version the constraint allows in the target Registry. A member
  with no such version makes the Candidate INVALID with `collection-member-unresolved`, naming it.
  Members from another Registry do not resolve. Harness compatibility across members is the
  install's concern (D-422, step 7), not approval's.
- **Read back by `read_registry_collection`**, which refuses bytes that do not match the version
  record. `validate_promoted_registry` checks the package too, so a Registry whose metadata was
  rewritten over an unreviewed Collection is unreadable.
- **Evidence**: the validation digest is each member with the exact version it resolved to.

## D-428 — How the configured Marketplace offers a Collection (CP-31 step 6)

- **One row per approved Collection: its highest approved version.** Artifacts use the same rule
  (`_current_versions`). The row's coordinate carries that version
  (`company/collection/<name>@<version>`). The graph's `CollectionCoordinate` and the native
  `CollectionManifest` gained an optional `version`, which a native Source's Collection leaves
  absent.
- **Members are the exact versions their own rows offer.** A Marketplace graph holds one version
  per artifact, so the Collection offers its members at those versions. If a member's constraint
  excludes the version its row offers, as when a member moved to `2.0.0` past a Collection's `^1`,
  the Collection is **declined**: the reason is added to `ConfiguredMarketplace.declined` and the
  row is not offered. Offering it would install something the Collection never named. A new
  Collection version is approved through Sync, as for any changed dependency (D-425).
- **A member another Registry would provide also declines it.** The protocol v1 graph keeps
  Collections single-source, and approval never resolved such a member anyway (D-427).
- **Both consumer readers load Collections.** `io/configured_offers.py` (the graph behind
  `marketplace list` and the TUI) and `io/configured_selection.py` (the approved resolver) both read
  them with `read_registry_collection`, so each one refuses the same tampered package.

## D-429 — How 05 and 07a carry a Collection as one artifact (CP-31 step 7)

- **The install names the Collection.** `marketplace install <src>/collection/<name>[@x.y.z]`
  builds `ArtifactSelection(collections=(coordinate,))` on the configured seam. A stated version
  must be exact; without one, the highest approved version is used, the one its Marketplace row
  offers (D-428). An unapproved version answers `collection-not-found`. In the TUI, a preview with
  every member ticked installs the Collection; unticking one makes it a custom selection of
  artifacts (§161.4). A re-preparation from a later screen recognizes the Collection by the 05
  pairs that name it, because the focus has moved to that screen's row.
- **05 groups members after placement measures them.** `_grouped_targets` replaces a
  Collection's members with the Collection on each harness that hosts every member. Every other
  harness is listed as "not offered", and the line names the first member it cannot host. The
  pairs, defaults, problems and plan all stay at the Collection level, and `_member_pairs`
  expands them only into the transaction's assignments. All or nothing therefore follows from
  the transaction (INV-213).
- **07a offers a Collection and harness the scopes every member declares.** The chosen scope is
  given to every member there (`_member_pair_scopes`). As for single artifacts, this uses the
  declaration rather than measured targets (B-192).
- **The Collection rows the TUI offers come from the graph path.** `ConfiguredMarketplace`
  carries the approved Collections behind its rows. Each member is shown as the exact version its
  row offers.

## D-430 — The Registry owns Collections, and a member bump bumps them (CP-31, owner decision)

The owner decided on 2026-10-16, after steps 1–7, that a Collection is the Registry maintainer's
curation, not a Source author's manifest. Product Specification §173.1, §173.3, §173.4 and §173.9
are amended, and INV-266 is added.

The reasons are recorded because they settle what source-authored Collections got wrong. A source
Collection was valid only once the Registry had approved its members, so promotion had a forced
order, and a Source declared something it could not check. A Collection could also not span the
sources of one Registry.

What changes:
- **No Source Collection.** `author init --kind collection`, Sync's Collection Candidates and the
  Collection approval screens 51/52 are removed. `author check` and Sync refuse a Collection
  manifest and point at `registry collection`. This supersedes D-426 and D-427's Candidate half.
  D-427's publication half stays: the vendored package, the version record and
  `read_registry_collection`.
- **Created in the Registry.** A new Maintainer TUI view creates or changes a Collection. The CLI
  is `registry collection NAME --summary TEXT --include KIND/NAME …`, the shape the legacy command
  had, now writing the approved representation. Both go through one reviewed Registry transaction.
- **Members are identities, and versions pin them.** D-423 counts changes rather than signalling
  breakage, so a constraint such as `^1` would only stop the bump at the 25th change. Members are
  therefore `kind/name`, and each Collection version pins each member's exact approved version.
  This supersedes D-425, under which members were dependencies with constraints.
- **Automatic bump.** A promotion that approves a member's new version publishes, in the same
  transaction, each containing Collection's next version (by D-423) with that pin moved. It is
  shown in the Registry diff and the `registry promote` review.
- **D-428's decline rule goes away.** A current Collection version always pins its members'
  current versions (INV-266), so the Marketplace row's members are always the members' own rows.
- Revoking or deprecating a member does not bump anything yet (B-196).

## D-431 — What a Registry-defined Collection version's approval record says (CP-31 steps 18–19)

A Collection version has no Candidate and no Source, so its promotion audit could not be read from
one. Each version still needs the same `PromotionAudit` every approved version carries, or registry
validity would report a published version nobody approved.

- **Provenance is the Registry itself.** `PromotionSourceProvenance(LOCAL_SNAPSHOT,
  local_snapshot_digest=<registry state before the transaction>)`. The Collection was made from
  that state, and nothing else is its source.
- **Evidence names what was checked.** The validation digest is `collection_validation_digest`:
  the coordinate and every exact member it pins (schema `aart-cli.dev/collection-validation/v2`).
  The policy digest is the transaction's own policy for a definition, and the causing member's
  effective policy digest for an automatic bump.
- **The Candidate id is the canonical digest** of the Collection document, so the audit set of a
  transaction is its promoted Candidates plus its Collection versions, and both are checked equal.
- **A Collection defined in the transaction is not bumped by it.** When one transaction both
  defines a Collection and promotes one of its members, the definition already pins the newest
  approved member, so no second version is made (`defined` in `collection_bumps`).

## D-432 — The Collections view is screens 51 and 52, reviewed on 44 and 45 (CP-31 step 18)

D-430 asked for a new Maintainer TUI view. The numbers the source-authored Collection screens had
are reused, because those screens are gone.

- **51 Collections** is reached from screen 46 with `o` (`c` is already Candidates there). Its rows
  are `<registry>/<name>` for each Collection at its highest version, then `<registry>/+` for a new
  one, offered only once the Registry approved something. A cursor on 46's own workspace row opens
  51 for the only configured registry.
- **52 Collection editor** has a Name row (new only), a Summary row, one row per approved artifact
  `kind/name` with its highest published version, and Continue. Members are the session selection,
  so Space ticks them as on every selectable screen; the text rows take every printable key
  (D-269). An existing Collection opens with its members ticked and its summary drafted.
- **Continue prepares `COLLECTION_DEFINE`** through `prepare_configured_collection`, which reads
  the approved state and the checkout, pins each member with `plan_collection_definition`, and
  builds the same transaction a promotion does (`prepare_collection_transaction`). 44 reviews it and
  45 commits it locally; the commit origin is `define-collection`, so 46j suggests
  `aart/define-collection`. An unchanged definition is refused on 52 rather than committed.
- **Like a promotion, the checkout must be the approved baseline.** A second Collection after an
  unpublished local commit is refused until the commit is published and synchronized.

## D-433 — "Only manifests adopt" is INV-267 (CP-31 step 9)

Step 1 added INV-266 "Only manifests adopt". D-430 later added "A Collection follows its members"
under the same number, so §173.10 had two INV-266. All code, tests and plan entries that cite INV-266
mean the Collection invariant, so that one keeps the number, and "Only manifests adopt" becomes
INV-267. No other text cited the adoption invariant by number.

## D-434 — An installed Collection is its members' ownership, given up as one removal (CP-31 step 9)

§173.6 says Installed, Doctor and uninstall show an installed Collection as one row with its members
under it, and uninstalling it keeps a member something else owns (INV-186, INV-215). The
implementation choices:

- **An install adds ownership, it does not replace it.** `propose_installation` takes `held`, the
  recorded owners of each installation, and an install's intent adds its reasons to them. Before
  this, a Collection installed over an artifact installed directly overwrote `direct` with
  `collection`. A later Collection uninstall would then have removed the direct installation.
- **A removal is keyed by installation** (`RemovalKey`: coordinate and `InstallationOwner`), as an
  install is (§169.3). B-183 is promoted and fixed: one artifact ticked in two harnesses, or a
  Collection installed into two, is one reviewed removal. D-393's "one harness at a time" refusal
  is gone, and so is the unused `RemovalProposal.plan_for`.
- **Uninstalling a Collection releases only its claim.** TUI `u` on the Collection row or its
  details, and `marketplace uninstall <collection coordinate>`, select every installation the
  Collection owns and pass `release` with that Collection's reason. Each record gives up the
  released reasons it has. A record that keeps an owner converges on its installed state, so it
  is measured against that state and is recorded again with the narrowed ownership. A Collection
  is never uninstalled together with artifacts: the TUI and the CLI both refuse the mix.
- **One order for Installed and Doctor** (`under_collections`): each Collection, then its member
  installations indented under it, then the rest. A member of two Collections is drawn once,
  under the first, because a row is an installation. Doctor's Collection line names the members
  needing attention. CLI `doctor` now names installations as the TUI does (`…#harness`), so a
  Collection's members are its rows.

## D-435 — The install path is screen 05p, and Default falls back to 05 rather than guess (CP-31 step 10)

§173.7 has a person choose Default or Custom after Install. The implementation choices:

- **A screen of its own, 05p Install Path**, between Install and 05, with Default first. Install
  on Marketplace, details, a Collection preview or its customization opens 05p and prepares
  nothing; the choice is what starts the preparation. 05p's state says what Default will use
  (Settings harnesses, scope, installer). Custom is the existing flow from 05, unchanged.
- **Default prepares from Settings and stays on 05p until the answer says where to go**: 07 when
  configuration is needed, then 07b or Ready. 05 and 07a are never drawn: the harnesses come from
  `settings_pairs` (Settings harnesses that are detected and can host each artifact, or every one
  that can when Settings names none), the scope from the Settings default where offered, and the
  installer from Settings. A submitted 07 on Default rewinds to 05p rather than 05.
- **When the Settings harnesses leave an artifact unhosted, 05 asks.** The conservative reading of
  "the Settings harnesses that are detected and can host the artifact": an artifact none of them
  can host gets no harness, and choosing one for the person would be the frontend deciding. The
  install then goes on as Custom.
- **Settings keeps `default_harnesses`**, stored strictly (distinct harness names; anything else is
  refused, like every other stored preference). Screen 28 draws one on/off row per measured
  harness under Installation.
- **The CLI has no path choice.** `marketplace install` already names its harnesses with
  `--profile`, so Default/Custom is a TUI journey only.

## D-436 — Marketplace and Installed columns share one grid, and the harness facts share a cell (CP-31 step 11)

§173.8 names the columns a Marketplace and an Installed row carry. The implementation choices:

- **One grid per list**, laid out by `tui_layout.columns` over the content measure less the
  `> [x] ` prefix, so every row's cells start at the same place. The cells are pure projections in
  `consumer_views`: `marketplace_cells` and `installed_cells`.
- **Marketplace cells**: the key (alias, kind, name, version); `not installed`, `installed` or
  `update available` (any installation of any version whose health is `update`); the scope, as
  `user`, `N projects` or `user + N projects`, where N counts distinct project roots; the
  harnesses; the inputs still `AART_NOT_SET`, summed over installations because each keeps its own
  (§169.4).
- **Installed harnesses and eligible harnesses share one cell**: every detected harness the offer
  is compatible with, plus every harness that holds it, with `✓` on each that holds it. Two
  separate lists did not fit the 100-column measure beside a coordinate. Eligible means detected
  (host profiles) and compatible with the offer.
- **A Collection offer** draws its key and `installed` / `not installed` only; its members carry
  the rest on their own rows.
- **An installation's scope and root come from its owner** (§169.3) when the receipt has one,
  rather than only from MCP registrations. Installed draws health, scope, the project's directory
  name and the unset count; More info adds `Project: <root>` and `Harness: <label>`.
- **D-394's `installed:` note is gone**: the columns say it, and its two tests went with it.
- Listing other projects' installations, and keying a user-scope and a project-scope installation
  in the same harness apart, are B-198.

## D-437 — Adoption by manifest is the only way in; the vendor family goes whole (CP-31 step 14)

§173 makes adopting an author's manifest the only route by which content enters a Registry, in the
TUI and the CLI alike. The implementation choices:

- **Removed commands**: `registry discover`, `vendor`, `vendor-batch`, `revendor` and
  `audit --check-upstream`. argparse refuses each as an unknown choice or argument, with no alias.
  `CurationAction` loses `VENDOR`, `VENDOR_BATCH` and `REVENDOR`, and `CurationRequest` keeps only
  the fields `init` and `collection` read. The wizard offers `init` and `collection`.
- **Removed with them**, because nothing else read them: the vendoring and discovery modules, the
  subtree acquirer, `scripts/vendor_scan.py`, the vendored-origin records and their integrity and
  upstream-drift checks, and the vendor plans and their request fields.
- **Kept**: the MCP delivery check, now in `registry_maintenance/delivery.py`, because `registry
  audit` applies it to every `mcp` package however it entered; `default_native_acquirer`, which
  adoption uses; `registry check-upstream`, which compares an adopted version with its repository.
- **Docs**: the vendoring tutorials and the MCP porting tutorial, which was the vendor procedure
  around hand-written `artifact.json` and `provenance.json`, are deleted. The MCP manifest example
  replaces the porting tutorial's link. The Tabnine tutorial adopts manifests and keeps a copy
  current with `check-upstream`.
- **Coverage lost**: the audit-level MCP delivery test built its package with `vendor`. The pure
  check is still held by `tests/registry_mcp_delivery_test.py`; the audit wiring is B-199.

## D-438 — A local author checkout is read as Git would commit it (§174)

Found in enterprise use of 0.10.0: an author repository read as `source-local` stopped on
`local source symlinks are forbidden: .venv/bin/python`. The reader walks the whole directory and
refuses symlinks; every Python project keeps an ignored `.venv/` whose interpreter is one. The owner
asked that AART work on local repositories out of the box, with no conditions on the author.

- **The path set comes from Git**: `git ls-files -z --cached --others --exclude-standard`, run from
  the checkout through `run_git_process` (allowlisted environment, no hooks). Untracked files that
  are not ignored stay in, so a manifest the author has not yet `git add`ed is still seen; a tracked
  file deleted from the working tree is gone. Contents always come from the working tree, which is
  what `source-local` has always meant.
- **The reader is unchanged otherwise.** `LocalSnapshotRequest.include` narrows the walk to those
  paths and the directories leading to them; every included file is still opened non-following
  and bounded, so a committed symlink is still refused. A gitlink (submodule) is skipped.
- **Only author directories narrow**: the `source-local` Sync port, `author check`, and `registry
  scan` / `promote --checkout`. AART's managed snapshots, which are not Git work trees, keep the
  whole-tree read. Outside Git, or when Git is unavailable or the listing is not UTF-8, the
  directory is read whole, as before.
- `.gitignore` alone was not parsed by AART: Git's own rules (nested files, `info/exclude`,
  `core.excludesFile`) are the author's rules, and reimplementing them would diverge.

## D-439 — Three roles, three command families; "Source" becomes Upstream repository (§175, CP-32)

Found while helping the owner in enterprise use of 0.10.0: `aart-cli source` configures both
Registries and author repositories, `source list` shows them together, and a consumer could add an
author repository although nothing it offers is installable (`configured_offers.py` skips every
non-Registry). The owner chose the names and the shape:

- **Upstream repository / `upstream`** for an author repository. "Upstream" says which way artifacts
  flow and is already the spec's word (`check-upstream`); the author is in the definition, not the
  name, so the TUI heading and the command stay short.
- **`consume`, `maintain`, `author`** as role verbs, each with nouns: `consume registry`,
  `maintain upstream|candidate|registry`. `registry` appears in two families and means the
  consumer's subscription in one and the maintainer's checkout in the other; the verb settles it.
- **`sync` vs `update`**: `consume registry sync` fetches a Registry's state and reports available
  updates; `consume update` changes installed artifacts. A `registry update` would read as changing
  the Registry.
- `scan` stays beside `upstream sync` (one explicit checkout, report-only); `adopt` and
  `check-upstream` move under `upstream` rather than going, because adoption by manifest is the only
  way in (D-437). Candidate rejection on the CLI is not added here (B-200).
- No aliases or migrators (§169 rules): a CP-26-style break, released pre-1.0.

## D-440 — Reset backs up and starts clean (§175.4, CP-32)

The owner, after the 0.10.0 upgrade needed three migration scripts for local state: one command
should give a fresh, empty aart-cli with the old state kept. `reset` already planned the right
targets (`plan_factory_reset`) but deleted them after two confirmations.

- **Rename into a sibling directory**, `<home>-backups/<UTC timestamp>/`: outside the home, so the
  reset leaves it alone, and normally on the same filesystem, so a move is a rename and nothing is
  copied. A target on another filesystem is refused rather than copied and deleted.
- **`--restore DIR`** backs the current state up first, so restoring is itself reversible.
- **Startup errors name `reset`.** The settings, history and configuration loaders' refusals end
  with the hint; no reader learns to accept old shapes (no compatibility, §169).

## D-441 — Author Mode: the author family in the TUI (§175.5, CP-32)

The owner: author actions are first-class and need a TUI view like the maintainer's, so checking
manifests and producing templates is not CLI-only. Choices:

- **Opt-in, like Registry Maintainer Mode** (INV-193's pattern): a Settings toggle, off by default,
  so a consumer's navigation does not grow.
- **Three screens**: Workspace (choose the upstream checkout), Check (the `author check` result per
  manifest) and New artifact (`author init` by kind and name). Nothing beyond what `author` does
  today; more author actions join both surfaces together.
- **One implementation**: the screens call the application functions behind `aart-cli author`,
  which INV-272 holds by comparing their results.

## D-442 — The configuration split keeps one alias space and one domain value (CP-32 step 2)

- `config.json` holds `registries` and `upstreams`, each entry `{alias, enabled, kind: git|local,
  url|path, ref}`. A local Registry has `path` and its branch as `ref`; a local upstream has `path`
  and no `ref`. A combined kind such as `registry-git`, or a `sources` key, is refused.
- **One alias space across both lists**: an alias names one store entry and one command target.
- **The domain keeps `ConfiguredSource` and `SourceKind`** for now, with `registries` and
  `upstreams` views on `UserConfiguration`; only the file and the policy change in this step, and
  later steps rename what users see. Internal names are not a user surface (INV-270 is about
  commands).
- **Policy**: `recommended_registries`, `required_registries`, `company_reviewed_registries`;
  `allow_direct_sources` is gone. A required alias is satisfied only by an enabled Registry. The
  host and repository allowlists still apply to every Git entry, upstreams included: they are the
  organization's network boundary, not a consumer rule.

## D-443 — The role families route to the existing handlers (CP-32 steps 3, 4 and 6)

- **Parser and routing.** The top level is `consume`, `maintain`, `author`, `doctor`, `upgrade`,
  `reset`, `security`. `cli._route` is the only code that knows both the public family and the
  handler behind it: `consume registry` and `maintain upstream` add|list|sync|remove|resubscribe|health
  reach the connection handler with `Request.source_family`; the other `consume` actions reach the
  install handler, `consume mcp test` the MCP one, and `maintain upstream scan|adopt|check`,
  `maintain candidate promote` and `maintain registry …` the Registry handler (`check` is the old
  `check-upstream`). Handler and `DISPATCH` names stay internal.
- **`--kind git|local`.** The family supplies the other half; a combined kind is refused by
  argparse. In JSON a connection's `kind` is `git` or `local`, the entries are `registries` or
  `upstreams`, and operations are `registry.*` or `upstream.*`. A family never lists, syncs,
  checks, removes or resubscribes the other family's alias: it refuses it and names the command
  that owns it. An internal caller (the TUI, first run) passes the family explicitly; the TUI's one
  removal port derives it from the connection being removed.
- **Hints.** `SourceKind.command` gives the family prefix for a connection's kind, and every hint
  about a known connection is built on it. `tests/source_remediation_test.py` parses each hint
  built on the prefix, since the package scan cannot see an interpolated prefix.
- **`consume registry sync` and updates.** It ends by pointing at `consume update`, whose review
  already lists what a newer approved version would replace. §175.2 is worded that way; naming the
  updatable artifacts in `sync` itself is B-201, because the consumer path computes no installed
  versus offered comparison today.
- **`maintain candidate list`** has its own read-only handler over `read_maintainer_views`, not a
  Registry action: it is no Registry transaction (step 5).
- **Not yet**: INV-269's second half — the consumer catalog
  still reads upstream snapshots and many e2e fixtures install from one. Step 7 removes that, with
  the fixtures.

## D-444 — A consumer installs only from Registries (CP-32 step 7)

- **Lifecycle.** `consume install|update|uninstall|status|setup` run the configured Registry seam
  only. When it declines, `_outside_registries` names why, each with its own code:
  `registry-unavailable` (no Registry connected, or the alias names none),
  `upstream-not-installable` (the alias is an Upstream repository; the Maintainer promotes its
  Candidates), `consumer-invalid` (an unqualified name and no default Registry) and
  `installation-not-found` (nothing installed matches). Uninstall plans from the installation
  records, so it never answers with a Registry refusal.
- **`registry-not-synchronized`.** Installing reads the last synchronized snapshot and never
  fetches. When no Registry in a Selection's scope has a snapshot, `resolve_configured_selection`
  says so and names `consume registry sync --alias <alias>`, rather than `artifact-not-found`.
  `--offline` changes nothing here, so there is one message, not two. A name no Registry approves
  stays `artifact-not-found` and now points at `aart-cli consume list`.
- **An unqualified name** takes the default Registry when one is set. Without a default it is left
  for the resolver, which installs from the one Registry that offers it, or names every coordinate
  when more than one does. Before INV-269 the seam declined such a name for the legacy catalog to
  choose; nothing else is left to choose now. A Collection still names its Registry.
- **`--mode` and `--memory-mode` are removed.** A Registry installs a copy, and a memory is always
  a managed block in the harness instruction file, so neither flag had anything left to choose.
- **Local Registry setup evidence.** A `registry-local` installation records its checkout path, which
  is normalized and absolute, at a commit of its branch. It is not refused as a Git URL.
- **A refused Registry revision** keeps the last synchronized snapshot. Its remediation says so, and
  names `maintain registry validate` and `consume registry sync`.
- **The consumer runtime** projects nothing from an Upstream repository, and the native
  materialization helpers are deleted.
- **Tests.** The e2e fixtures connect a real Git-backed `registry-local` (`tests/reference_registry.py`)
  holding the former reference content, promoted through the real pipeline. Tests whose subject
  exists only on the retired native consumer path are deleted rather than ported:
  - symlink placement, runtime health, setup review duplicates and the manifest-backed
    `policy_drift_e2e_test`;
  - in `consumer_runtime_test`, native materialization;
  - in `identity_change_reconciliation_test`, the record rebinding. A Registry record binds the
    alias, not the declared identity, so an identity change strands nothing.

  Status gaps that this exposed go to B-205, and leftover files to B-204.


## D-445 — TUI role names change at presentation boundaries (CP-32 step 8)

§175.3's Maintainer areas are **Upstream repositories**, **Candidates** and **Registry**.
Screen 31 always explains “Author repositories this Registry takes artifacts from”; its add,
remove, detail and sync screens use upstream names. Candidates identify an Upstream, while
Marketplace descriptions identify a Registry. Connection kinds shown to a person are `git` or
`local`; the four internal `SourceKind` values and existing screen ids remain internal (D-443).

The shared connection review renderers choose Registry or Upstream from the reviewed connection's
family. The first-use consumer wizard names its connection stage Registries. Screen 21 already
filters out both upstream kinds; its composed-shell acceptance tests remain the evidence for that
boundary. No configuration, navigation graph, subscription identity or stored Candidate schema
changes in this step.


## D-446 — Marketplace owns artifact details and never truncates its columns (CP-32, owner decision)

The owner requested on 2026-10-17, during step 12, that Marketplace's separate Artifact Details
view be removed and all of its information be available through Verbose / More info in
Marketplace. Marketplace columns must be labeled and must not be cut off when space is tight.
§175.6 and INV-273/274 record the accepted change; CP-32 steps 13 and 14 implement it before
documentation and final verification. The existing disclosure control remains the one place
for details; narrow rows wrap or stack labeled fields. Collection previews and Installed details
are outside this removal.


## D-447 — Unset MCP inputs cannot pass installation-configuration smoke (CP-32 step 15)

The owner's report (2026-10-17) exposed a false PASS: the Keychain adapter correctly reports
`CredentialObservation.placeholder`, but `_configuration_values` only checked `PRESENT`.
Ordinary `AART_NOT_SET` values were likewise passed through as configured.

§170.1 already requires missing local bindings to be NOT CONFIGURED. §170.2 now states the
placeholder case explicitly. A missing credential or either kind of placeholder yields
`NOT CONFIGURED` and protocol `NOT RUN`, never starting the server; unavailable providers and
invalid/unknown credential observations remain BLOCKED. Secret values are never read: the
provider's existing placeholder flag is sufficient. The typed configuration failure carries its
stage outcome rather than classifying diagnostic text.

The test still makes no claim of authenticated service access (§170.2). A configured server
whose declared tool returns a valid non-error result may pass protocol regardless of what its
other tools or an external service would do. Installation and launcher behavior under §172 are
unchanged. This defect is CP-32 step 15 on the critical path because without it the existing
§170 missing-binding result is false; no additional authentication stage is introduced.


## D-448 — Author Mode uses the existing author operations through an IO adapter (CP-32 step 12)

Author Mode is an independent, persisted opt-in, off by default. It adds screens 60–64: Author,
Workspace, Check, manifest diagnostics and New artifact. The existing consumer screen catalog
contains these additive routes, but both navigation and UI state reject them with Author Mode off;
Registry Maintainer Mode grants no author authority. Settings stores only the normalized external
workspace path and mode, not artifact configuration.

`io/author_operations.py` calls the CLI's `read_author_workspace`, `check_author_manifests`,
`author_skeleton` and `write_author_skeleton`. No rule is reimplemented. Workspace and creation
destinations are normalized at that IO boundary; a destination stays inside its workspace and
outside the application home, including symlink resolution and a workspace that contains the home.
The pure reducer and projections retain no filesystem, terminal or subprocess effects.

Check reads only on request and holds an immutable report for drawing; rerun is one key. A failed
rerun clears an older report. New artifact creates only absent files through the shared writer,
checks the workspace, and focuses the newly written manifest even when an earlier one exists.
If writing succeeded and checking then refuses, the UI says the template was written and gives
the check refusal; it never says that nothing changed. No subscription or Registry operation runs.

Manifest details keep every error code and message. Recovery uses `Diagnostic.interactive`, or
command-free remediation with an author-area fallback, honoring the existing no-CLI-in-frames
contract without changing CLI/JSON diagnostics. Multiline errors become valid terminal lines.


## D-449 — Marketplace's focused offer owns its complete disclosure (CP-32 step 13)

Remove the standalone Artifact Details route. More info combines the existing complete evidence
renderer with declared configuration and credential guidance; it never projects current answers,
provider references or provider state into a public offer. Identity names the complete coordinate.
Collection preview and Installed details retain their separate navigation.

Enter on an artifact leaves Marketplace unchanged. More info keeps cursor, search and selection.
Install uses the marked offers, or explicitly selects the focused offer if no offer is marked,
preserving the former single-artifact route without an extra tick. An empty list requests nothing.


## D-450 — Marketplace wraps complete cells and pages its viewport (CP-32 step 14)

The Marketplace alone replaces the truncating column helper. Artifact, Status, Scope, Harnesses
and Unset share a grid with wrapped cells when it fits; below 67 usable columns each logical row
has the same labeled fields stacked. No ellipsis substitutes for content. Collections share the
headings, with absent facts left empty or explicitly marked in stacked mode.

The shell samples usable terminal width and height outside projections. These transient dimensions
never become preferences. Resizing chooses the grid or stacked layout again without changing row
identity, selection or search. Existing `wrap_lines` already reserves curses's last column; no
terminal clipping fix is needed, as a last-character regression test confirms.

Wrapping increases height. Marketplace therefore pages its actions and More info with PgUp/PgDn,
keeping headings, frame context, status and the footer. Each press scrolls one physical line so
small windows never skip lines. Moving/filtering/toggling detail follows the focused logical row;
a requested offset is clamped before the next key, so PageUp works immediately after the end.
This is transient presentation state and causes no operation or persistent write.


## D-451 — The distribution smoke installs from a local Registry, by copy (CP-32 step 10)

`scripts/distribution_smoke.py` connected `native-source-v1` as a `source-local` and installed it
through `load_local_consumer_service`, with a managed symlink as the evidence that state outlives the
Python environment. D-444 removed that native consumer path (INV-269), and the promotion pipeline
compiles every authored artifact as `("copy",)` (`protocol/authoring.py`); `consume install` has no
mode flag. No Registry artifact can be installed by symlink, and the specification promises none.

The smoke keeps its claims: editable and wheel origins, zero runtime dependencies, offline upgrade
dry-run, and an installation that survives deleting the environment that made it. The orchestrator
publishes the shared reference content through `tests.reference_registry` into a Git-backed
`registry-local`; the phases sync it and run the installed `aart-cli consume install|status|
uninstall` as subprocesses of the environment under test. Survival is a Tabnine delivery whose tree
still matches the digest its installation record attests, outside both environments. Making the
survival comparison always fail turns `distribution_e2e_test` red.

`scripts/manual_test.py` uses `maintain registry init`. The lab test connects the Registry with
`consume registry add` and the skill repository with `maintain upstream add`. Human add/remove
output and catalog headers name a connection "Registry" or "Upstream repository" (§175), never
"source"; only a Registry reports `default=`.

## D-452 — Default checks Settings against the measured preparation and stays on 05p (CP-33, #82)

The owner asked on 2026-10-19 that a Default install whose Settings cannot install some selected
artifact say so, list the values, and send the person to Custom. §176 and INV-275 state it. The
implementation choices:

- **The check runs when Default is chosen, not when 05p opens.** D-435 keeps 05p free of
  preparation, and which harness can host which artifact is known only from the measured draft
  (`_installation_targets`). Choosing Default already prepares while 05p stays on screen, so the
  answer arrives there. A mismatch is never computed from Marketplace rows, which could disagree
  with the plan.
- **A partial fit blocks too.** An artifact that some Settings harnesses can host and others
  cannot used to install into the subset. The owner wants "Default" to mean Settings, so every
  Settings harness that cannot host a selected artifact is a mismatch (the recommendation in #82).
- **One pure function, `default_path_mismatches`,** in `application/consumer_views.py` takes the
  measured targets, the detected harnesses, the per-pair scope offers and the Python installer
  offer, and returns `DefaultPathMismatch(artifact, setting, value, reason)` values. The adapter
  calls it twice: harness and scope before anything is asked or narrowed, and the installer once
  the plan is ready, because `python_installers` is empty until then.
- **Whole-selection facts carry no artifact.** A Settings harness that is not detected, and the
  Python installer offer, hold for the whole selection (`python_installers` is not keyed by
  artifact), so they are one line each rather than one per artifact.
- **A Collection is one artifact**, as on 05 (§173.5): its line names the Collection.
- **The reducer stores the mismatches on the state** (`default_path_mismatches`), clears the
  action, moves the cursor to Custom and stays on 05p. Install from the Marketplace starts with no
  mismatches, and choosing Default again prepares and checks again, so a Settings change made in
  between is seen.

## D-453 — A variable that names a secret ends in `_SECRET_NAME` (CP-33 step 6, #46)

`AART_CLI_PIP_INDEX_CREDENTIALS_SECRET`, `AART_CLI_IMAGE_USERNAME_SECRET`,
`AART_CLI_IMAGE_PASSWORD_SECRET`, `AART_CLI_INDEX_PUBLISH_CREDENTIALS_SECRET` and
`AART_CLI_GIT_CREDENTIALS_SECRET` hold the name of a secret, which the workflow looks up with
`secrets[vars.NAME]`. The suffix said the opposite, and invited a credential into a readable
variable. They are now `…_SECRET_NAME`, in this repository's workflows, the Registry CI that
`maintain registry init` writes, the docs and the specification.
- `_SECRET_NAME` rather than `_SECRET_REF`: *name* is what the value literally is, and the word the
  documentation already used for every one of these rows.
- No alias and no fallback (§169): an old name is read by nothing, which `vars.NAME || default`
  already makes silent. The rollout docs (#80) list the old names among those to delete.
- An existing Registry keeps its older generated workflow, which reads the old names. That is the
  CP-26 break policy (no migrator), and the rollout docs (#80) state the replacement.
- **Corrected in CP-33 step 5:** this entry first said the maintainer deletes the workflow and runs
  `init` again. Run against a real checkout, `init` refuses any checkout that is already a
  registry (`planning.py`, "registry init refuses an existing registry workspace"), whatever its
  workflow holds. The workflow is the same bytes for every `--source-id`, and `validate` does not
  read it, so the working replacement is `init` in a scratch `git init` directory and a copy of
  `.github/workflows/aart-cli-registry.yml`. The rollout docs give that sequence.

## D-454 — The command reference is read from the parser when the CLI runs (CP-33 steps 7–9, #47)

The owner asked for docs agents can read, with as little upkeep as possible, that carry into an
Enterprise fork unchanged. §177 and INV-276 state it. The choices:

- **`aart-cli docs` walks `build_parser()` at run time** (`aart_cli/cli_docs.py`), rather than a
  generated file committed to the repository: nothing goes stale, nothing churns in a diff, and the
  reference matches the installed version offline. It reads argparse's own structures
  (`_SubParsersAction`, `_choices_actions`), which the repository already did in tests.
- **It is a top-level command, not under a role family.** INV-270 places commands *specific* to
  consuming, maintaining or authoring; the reference serves all three, like `doctor` and `reset`.
- **`main()` answers it before `_to_request`.** It reaches no command handler and needs no
  `Request` field.
- **A quoted path is the same path.** `docs "consume install"` splits on whitespace, because a
  script or an agent naturally passes the path as one argument.
- **Every command, group, argument and option carries text.** 19 leaves, one group and six
  positionals had none; the test walks the parser, so a new one without text fails.
- **`llms.txt` names only `aart-cli docs`** and relative links, so a rename never makes it stale
  and the links resolve in a fork. A test holds both.
- **DOC003 in `make docs-check`** hands every fenced `aart-cli …` or `python -m aart_cli …` line in
  the README and user-facing documents to the parser, with placeholders replaced, shell pipes,
  lists and redirections cut, and `\` continuations joined. `docs/refactor/` and the specification
  are exempt: they record history and the target. It found `validate --strict --frozen` (never an
  option) in two tutorials and a CLI walkthrough still on pre-CP-32 command names.
- **Not done (backlog, as #47 said):** GitHub Pages, a committed generated reference and
  `llms-full.txt`.

## D-455 — Pruning and the Enterprise docs refresh (CP-33 steps 10–11, #47, #80)

- **Four documents deleted or merged**, listed in the PR: the maintainer command table (now
  `aart-cli docs maintain registry`) and maintenance planning merged into
  `maintaining-a-registry-v1.md`; the nine-line "running inside a company" pointer; the local
  Registry tutorial, which existed only to keep an old URL, merged into `company-registry-v1.md`.
  `docs/testing/` stays: the walkthroughs are test procedures the `manual-test-*` targets use.
- **One remote convention, made by a command.** Part 1 of the rollout clones the public repository
  and renames its remote to `upstream`, then adds the Enterprise copy as `origin`. The bare-clone
  route is gone: a normal clone fetches no `refs/pull/*`, which is what `--bare` existed to avoid,
  so one clone serves seeding, later syncs and the CI smoke run.
- **Old variable names are found by pattern, not listed.** `enterprise_ci_template_test` refuses a
  backticked `AART_CLI_*` name no workflow reads, so the page detects leftovers with `grep` (not
  `AART_CLI_`, or ending in `_SECRET`) instead of naming each one.
- **The release sequence runs `gh` from the clone**, without `--repo`, so it is right in a fork.
- **#24 (Enterprise distribution name) is not implemented.** It was planned as CP-33 step 12, and
  GitHub answers HTTP 410 "This issue was deleted" for it. A deleted issue is the owner's answer;
  B-213 records where its text is if it comes back.


## D-456 — Marketplace pages ten offers, sizes columns to content, and drops row gaps (CP-34 step 1)

The owner reported that with many artifacts More info was unreachable: `marketplace_viewport`
pages actions and the described block as one stream, so the focused offer's details came after
every offer, below the screen. They also asked for one line per offer and no blank lines between
offers, since the fixed nine-column Harnesses cell wrapped most rows into two or three lines.

`render_marketplace_rows` now draws only the page of `MARKETPLACE_WINDOW = 10` offers holding the
cursor. Pages are fixed (the cursor's index rounded down to a multiple of ten) rather than a
sliding window, because that needs no remembered offset and every position is predictable; a
counter `Offers a–b of n; ↑/↓ for more.` follows the list when there are more than ten. Column
widths are each column's widest value over all offers (stable while paging), narrowed one column
at a time, widest first, down to the old minima only when the sum exceeds the usable width. The
Marketplace grid uses the whole terminal width instead of `CONTENT_MEASURE`, so a wide terminal
holds a whole row. The grid has no blank line between offers; the stacked layout keeps one.
PgUp/PgDn paging (D-450) is unchanged and now pages ten offers plus More info. The window count is
a constant, not a setting: nothing asked for it to vary.


## D-457 — Read-only kinds are delivered from the canonical object (CP-34 step 3)

The owner saw each Skill installed twice in a Tabnine project: `.tabnine/agent/skills/<name>` and
`.tabnine/agent/aart-cli/skill/<registry>/<name>/payload`. The second came from §169.3's private
tree, which `placements_for` built for every kind, and from which deliveries copied. The stated
reason was that a store object "may be pruned"; but installs record an `INSTALLED` object
reference (`io/installation_apply.py`), and collection deletes only unreferenced digests.

`ArtifactPlacement.shared_payload` is true for every delivered kind except a plugin. Its deliveries
and merges then name the canonical object's `payload/` as source, the plan carries it as
`PlannedPlacement.payload` with no `payload_source` (so no copy component), and
`PlacedArtifactReceipt.payload` records it. Containment checks hold sources inside that payload
instead of `root`. Observation measures it, so doctor still compares the approved payload digest.
Removal omits the payload component, because the object is the store's to keep. Setup effect proofs
spell sources relative to the object, which yields the same `payload/…` paths as before. `root` is
still recorded and still keys nothing new. An MCP server and a plugin are unchanged.

Under the CP-26 rule there is no migration. A tree left by 0.12.0 stays until its installation is
reinstalled or the directory is deleted by hand. An uninstall of such an older receipt still removes
it, because that receipt has no `payload` and keeps the old removal component.


## D-458 — Adoption refuses a taken name and adopts under another (CP-34 steps 4 and 5)

The owner adopted `skill/brainstorming` from two repositories; the second became `1.0.1` of the
first (reproduced with `scan_repository`/`prepare_adoption`/`apply_adoption`). Versions are keyed by
identity and input digest only (`protocol/registry_versions.py`), so nothing compared upstreams.

`application/promotion.py` gains `recorded_upstreams` (the URLs each approved identity's versions
record: `provenance.json` origin for self-contained, the reference record's `source` for pinned)
and `upstream_conflicts`. `prepare_adoption` refuses on a conflict with a CLI remediation
(`--rename`) and an interactive one (the Registry name row). `ScannedArtifact.held_by` carries the
holders to the scan output.

The check is in adoption, not in `plan_bulk_promotion`. Putting it in the planner failed three
`local_registry_promotion_e2e_test` cases: the same Source records `--source-url` from the CLI and
its configured local path from the TUI, so its URL is not an identity. Source promotion is B-219.

Renaming is `compile_author_manifests(..., names=((manifest_path, name),))`, which replaces the
parsed manifest's name before compiling. The input digest is computed from the author's bytes, so
it does not change. `prepare_adoption(..., renames=((kind/name, new),))` compiles the scan's pinned
acquisition again (`RepositoryScan.acquisition`) with those names and prepares that selection.
`check_adopted_upstream` always compiles the adopted manifest under its Registry name. This is a
no-op for an unrenamed artifact and keeps a renamed one comparable. The rename is not stored
separately: the Registry coordinate and the provenance manifest path are the record.

TUI: screen 46d adds a `name:<coordinate>` row under a held artifact. `_form_text_rows` returns that
row only while the cursor is on it, so letters type there and stay commands elsewhere. Single-letter
screen bindings are hidden while typing, so the legend does not offer `a` while `a` types an `a`.
`ConsumerUiState.adoption_names` and `ConsumerUiCommand.adoption_names` are keyed by scanned
coordinate. `consumer_actions` maps them to `kind/name` for the port.

## D-459 — Marketplace columns name the Registry and the upstream (CP-34 step 6)

After §180 the owner could hold two copies of one Skill from two upstreams, and Marketplace showed
both as `alias/kind/name@version` with nothing about their source. §181 splits the coordinate:
Artifact is `kind/name@version` and Registry is the alias. It also adds Upstream.

Upstream comes from `MarketplaceArtifactRow.upstream`, the provenance `origin_url` the row already
had. The row shows `short_upstream(url)`: the last two path segments, because `owner/repository`
is what a reader recognizes on GitHub, GitLab and local checkouts alike. Dropping the host also
drops any userinfo, so the row needs no redaction and cannot leak. More info shows the whole URL
through `redact_text`, because a reader comparing two upstreams on one host needs the host.

Drawn rows no longer start with their key, so `render_marketplace_rows` takes `keys=` (the full
offer coordinates, in row order). Without `keys` it still keys by the first cell, and a count that
differs from the rows is an error. The Installed screen draws its own rows and still shows the full
coordinate. The two extra columns raise the grid minimum to 74. A narrower terminal
stacks as before, and none of it truncates (INV-274).

## D-460 — The Unset column becomes Configuration (CP-34 step 7)

The owner found `Unset` / `3 not set` unclear. §182 names the column `Configuration` and says
`configured` or `not configured (N missing)`. `consumer_views.configuration_cell(missing,
installed=)` is the one place that words it, and both `marketplace_cells` and `installed_cells`
use it. A Marketplace offer with no installation stays empty: "configured" there would claim
something about inputs nobody has entered.

`configured`, not `ready`, because Installed's health column already says `ready` about files, and
one word should not mean two things on one row.

`_MINIMUM` for Configuration is 13, its heading. Every minimum was already at least its heading
except this one would not have been, and a narrower one cuts the header word. To keep the grid
inside an 80-column terminal, Artifact's minimum drops from 12 to 8, its heading. No decision
recorded the 12. The grid minimum is 78.

## D-461 — The Collection Editor filters like Marketplace (CP-34 step 8)

`MaintainerScreen.COLLECTION_EDITOR` joins `_SEARCHABLE`, and `CanonicalScreenSource.rows` filters
the approved artifacts with `_matches`, the Marketplace matcher. The reducer and `_set_rows` were
already "a filter hides rows, never unticks", so hidden ticks survive and reach
`COLLECTION_DEFINE` unchanged.

The editor has text rows, so `/` opens the search only off them (`key_event`'s editor branch). The
`/` legend entry is hidden while typing, because there it is a character. Esc clears an applied
filter before it means Back, so a stray Esc does not throw away a draft. `_set_rows` moves the
cursor to the first matching artifact when the filter hides the cursor's row. Otherwise it fell to
index 0, the Name row, where Space types a space instead of ticking.

## D-462 — The editor keeps its Collection; refusals say where; no screen numbers (CP-34 step 9)

Root cause of the owner's empty editor: `_navigate` sets the next screen's focus to the cursor's
row unless `keeps_focus`. Continue sits on the `save` row, so Registry Validation's focus became
`save`. A refusal or Back then returned the editor to focus `save`, which `parse_collection_row`
cannot read, and the editor drew nothing. The fix is the `_KEEPS_FOCUS` pair (Collection Editor →
Registry Validation). That set's annotation widens to `ApplicationScreen`, the one type both screen
enums share.

`io/maintainer_promotion._workspace_refusal` turns a `WRONG_WORKSPACE` classification into a refusal
naming the launch directory, the Registry alias and its configured location. All three preparation
paths (Candidate, bulk, Collection) return it before planning. Planning in another repository
compared versions that are not the Registry's. The application-level fallback wording no longer
says "promotion". `registry_baseline_diagnosis_test` now pins the new wording.

Seven user-visible strings named screens 39, 40, 43, 46, 47, 51 and 52. They now name the screen
by its heading, or say what to do. `collection_editor_recovery_test` parses every module and
fails on any non-docstring string literal matching `screen N`, so this cannot regress silently.

## D-463 — Collections name their Registry, and `o` needs a Registry row (CP-34 step 10)

`o` on the Registry screen already opened the Collections of the cursor's Registry. Nothing said
so, and on the workspace row it fell back to "the only Registry" or to nothing. `_binding_enabled`
now offers `o` only on a subscribed Registry row. `maintainer_collections_status` says
"Collections of Registry ALIAS". The editor's status adds where saving writes: the Registry
checkout `aart-cli` was started in, which is what `registry_root=host.project_root` means. Each is
its own statement.

Automatically writing into a configured local Registry checkout, regardless of the launch
directory, would remove the need to start `aart-cli` there. It changes where a reviewed
transaction writes, so it is B-220, not part of this step.

## D-464 — Marketplace and Installed rule their headings off from the rows (CP-34 step 11)

The owner could not tell Marketplace's heading line from the first offer, and Installed had no
headings. A rule of `─` per column, rather than a blank line, separates the headings: it costs the
same one line, and it shows each column's width where a cell wraps. Installed uses a new
`tui_layout.headed_columns`, which puts the headings into the grid so a heading starts where its
cells start. Marketplace's grid already sized columns against its headings and only adds the rule.
The narrow stacked Marketplace labels every field and is unchanged.


## D-466 — The suite runs once per interpreter, in parallel processes (CP-35 step 1)

A pull request waited 37–40 minutes. Per interpreter, `unit` ran all ~5,000 tests in one process
(10–17 minutes), then `coverage` ran the same tests again under measurement (13–21 minutes), on a
four-core runner. Setup and every other gate took about two minutes together.

`scripts/parallel_tests.py` keeps unittest and its discovery semantics: every module is imported by
its top-level name with `tests/` on `sys.path`. It only splits the modules into chunks of similar
size, heaviest first, about four per worker, which a pool of processes takes as each finishes, so
one slow module does not hold back a fixed shard. Under `--coverage` each worker runs
`coverage run --branch --parallel-mode` and the data is combined before `coverage report`. A
failing chunk fails the run and its output is printed. `AART_CLI_TEST_WORKERS` overrides the
process count. A local eight-process run of the whole suite took under three minutes.

`redundant_gates` now also skips `unit` when `coverage` is selected, because both discover
`*_test.py`. That was already the rule for `integration` under `unit`, and the skip stays
pattern-checked, never assumed. Coverage still runs on each interpreter: a matrix job has to run
the suite once anyway, and running it under coverage costs little more than running it bare. No
pytest-xdist was added. The runner is standard library plus `coverage`, the dev group gains
nothing, and the tests are unittest tests run by unittest.

## D-467 — CI refuses versions promoted from a local checkout (CP-35 step 2)

The owner promoted trial artifacts from checkouts on their machine into a Registry that was
pushed, and asked for a mechanism that makes merging such content into the default branch
impossible, not merely discouraged.

Three places were considered:
- A declaration in `aart-cli-registry.json` (local origins allowed or not). Any maintainer could
  flip it on a branch, and it needed a marker schema change.
- A new publication gate. `publish` checks its gate names against the same list as CI, so a hard
  gate there would stop trial Registries, which legitimately hold local checkouts, from
  committing at all.
- The audit, in two modes. This was chosen.

The plain `registry audit` that `publish` runs warns. `--for-default-branch`, which only the
generated workflow passes, refuses. The rule therefore lives in aart-cli and in the managed
workflow, not in a value inside the Registry. Turning it off means editing a managed file, which is
refused, or removing CI, which branch protection prevents.

A version is local when its `provenance.json` origin kind is `local`, or its
`references/KIND/NAME/VERSION.json` revision is a `local:` pin. Both are already recorded, so the
check reads committed bytes and needs no network.

Existing Registries get the check by bumping `.aart-cli-version` and replacing the generated
workflow (`docs/ci/github-enterprise-rollout.md`). Because the audit reads the whole snapshot, the
pull request that brings the check must already remove any local versions.

## D-468 — `consume install` answers inputs on the command line (CP-35 step 3)

An Enterprise agent could not install an MCP server with a required input without a terminal. The
owner asked for command-line answers.

- **The flag names the artifact, not the installation.** §169.4 forbids a generic input id, and
  §172.4 (D-413) already lets one operation copy one answer into every installation of one
  artifact. `ALIAS/KIND/NAME:INPUT` is the key 07 asks by. Naming each harness and scope would
  make an agent repeat the same value per target for no gain, and each installation still gets
  its own file and its own credential item.
- **A credential is an environment variable's name.** An argument is visible in `ps` and shell
  history. A file path was considered, but a variable is what CI secret stores provide. The
  variable is checked before the review and read only after confirmation, straight into a
  `TransientSecret`.
- **A declared default stands.** 07 pre-fills defaults and Continue submits them, so an input left
  at its default is an answer (§172.4). Without that, every artifact with a defaulted input would
  need a flag the TUI never asks for.
- **`--set-later` mirrors Set later.** It stores `AART_NOT_SET` for every unanswered required
  input, ordinary or credential, and still needs a credential store for the placeholder item.
- **Refusals come before preparation completes and never show a value.** A misplaced `:` can put a
  credential into the wrong flag.
- **Only macOS has a store.** `--secret-env` and `--set-later` with a credential refuse elsewhere,
  by name. A Linux provider is B-222, not this step.

## D-469 — Optional inputs are asked and never become the placeholder (CP-35 step 4)

- **When 07 shows them.** Optional inputs are added to the form only for an artifact the form
  already asks about. An artifact whose inputs are all optional or answered still goes straight to
  review. Showing a form for nothing but optional values would put a stop in the Default path
  (§173.7) for answers the server does not need. Credentials and variables edits them later.
- **Empty means absent, not empty text.** The launcher refuses an empty value, and the server's
  own default is the right one for an input nobody chose. So an empty optional field is skipped,
  not written.
- **Defaults stay as before.** 07 pre-fills an optional input's default, and leaving it is an answer
  (§172.4). The command line applies the same default (D-468), so both paths bind the same
  values.
- **Optional credentials stay out of scope.** 07b asks only required credentials, and the CLI
  binds an optional one only through `--secret-env`. Asking optional credentials in 07b is B-223.

## D-470 — CI takes only versions from an upstream's default branch (CP-35 step 5)

The owner asked that a version adopted from an upstream's non-default branch also be refused when
it reaches the Registry's default branch, while adoption from any branch stays possible elsewhere.

- **Decided at adoption, checked offline.** Registry CI in Enterprise cannot read private
  upstreams. The acquisition already fetches the upstream's `HEAD` into the mirror, so
  `commit_on_default_branch` runs `git merge-base COMMIT refs/remotes/origin/HEAD` without another
  network call. The answer is written into the adoption record, which the audit reads from the
  committed snapshot.
- **The default branch is the upstream's own `HEAD`.** It is not a name in aart-cli or a setting in
  the Registry. A Registry setting would let a maintainer turn the check off on a branch, the same
  reason D-467 kept local origins out of the marker. An upstream that releases from another branch
  needs an explicit allowance (B-224).
- **Reachability, not ref name.** A tag on the default branch is accepted, which is the
  recommended adoption ref. A ref named `main` whose commit later left it is judged by the commit,
  at adoption time.
- **Unproven is refused only by the CI.** Versions promoted from a Git Source, pinned references and
  versions adopted before 0.14.0 carry no record. The plain audit says nothing about them, because
  a trial Registry is allowed to hold them. `--for-default-branch` refuses them, and the remediation
  is to adopt from the default branch.
- **One flag.** `--require-remote-origins` (D-467, unreleased) is renamed `--for-default-branch`.
  It now means "audit this snapshot as the default branch others install from" and covers both
  checks.

## D-471 — A uv-locked project is installed with `uv sync --frozen` (CP-35 step 6)

- **`uv sync`, not an exported requirements file.** `uv export` followed by `uv pip install` would
  also honour the lock, but it writes a temporary file and installs the project in a second step.
  `uv sync --frozen` reads the lock as written in one call and fails rather than re-resolve.
- **The environment is set through `UV_PROJECT_ENVIRONMENT`.** `uv sync` has no flag for the target
  environment; without the variable it makes `.venv` inside the payload. `--python` names the
  installation's interpreter too, so uv never picks another. The process runner takes an optional
  environment mapping, added after the allowlist, for this one variable.
- **`--no-editable` and `--no-dev`.** An installation must not depend on the payload staying put,
  and development dependencies are not the server's. A project with `package = false` installs only
  its dependencies, which `uv sync` handles the same way.
- **The lock's place is checked when the manifest is read.** `uv sync` ignores a lock anywhere but
  beside `pyproject.toml`, so declaring one elsewhere would be a lock nobody reads. Refusing early
  says so to the author rather than at install.
- **No fallback.** A host whose installer is pip refuses the install (§109). Poetry locks remain
  unsupported (`LOCK_FORMATS` is `uv` only).

## D-472 — Recent promotions are listed by name (CP-36 step 1)

- **The name comes from the approved versions, not the promotion record.** A promotion record
  holds the candidate id and digests only. Changing its format would leave older Registries
  unreadable, while the synchronized approved state already maps each candidate id to its
  coordinate. A candidate no approved version carries is shown as no longer in this Registry, so
  the count still matches what the promotion published.
- **Numbered, newest first, without the mode.** "Self-contained" and "pinned reference" decide
  ownership but do not say what was published. They move to Verbose with the digests, so `v`
  shows everything the old line had.
- **The view keeps `candidate_ids`** as a property, so code reading a transaction's candidates
  does not change.

## D-473 — A Collection's version is not compiled as a package (CP-36 step 2)

- **Skip it where packages are compiled, not where versions are read.** The maintainer checks build
  `IndexArtifact` values from every self-contained version through `promoted_registry_artifacts`.
  A Collection's version holds `collection.json` only, so `compile_native_package` refused it for
  having no `artifact.json`. The function now skips kind `collection`, which is how the consumer
  readers already tell Collections apart. `validate_promoted_registry` still holds the
  Collection's bytes to its approval, and the audit's per-package checks key on `artifact.json`,
  so they never saw it.
- **The test runs the checks the Registry CI runs.** The Collection CLI test read the Collection
  back but never ran `validate`, which is how 0.14.0 shipped the defect. The new test runs
  `validate`, `audit`, `build --check` and `format --check` after `--yes`.

## D-474 — The index upload is its own retryable workflow (CP-37 step 1)

- **Called from `release.yml`, not triggered by the Release event.** A second workflow listening
  for `release: published` would race the release job that attaches the wheel it downloads. An
  `index` job with `needs` on both container shapes and `always()` runs after whichever shape ran,
  and only when the run attached the wheel. On github.com Release Please calls `release.yml`, so the
  call is nested two deep; on an Enterprise fork a person creates the Release and it is one deep.
- **The wheel comes from the Release.** Rebuilding the tag would publish a second build, and a
  workflow artifact is refused by GHES. The asset download redirects to storage that rejects a
  second credential, so `github_api.request` now sends the token as an unredirected header.
- **Idempotent by asking the install index.** No new variable: `AART_CLI_PIP_INDEX_URL` is the
  group a Registry installs from, so it must list what was published anyway. Same sha256 is
  success; a different one is refused, because an index keeps one file per name and choosing is a
  person's call. A listing without a sha256 is refused rather than guessed.
- **`AART_CLI_INDEX_PUBLISH_URL` may gate a job.** It is the only variable besides the image switch
  allowed in a condition, and only in `publish-index.yml`, which checks nothing (INV-072 test).
- **No version bump, commit or push from CI.** The company's own release template bumps, commits
  and tags from the Enterprise repository. An aart-cli fork must stay a fast-forward of the public
  `main`, where Release Please owns versions, so only the upload is taken over.
- **A dev channel is backlog (B-225).** Publishing `X.Y.Z.devN` builds of branches to a dev
  repository is useful only once someone installs unreleased versions with pip; `AART_CLI_REF`
  already lets a Registry run a branch.

## D-475 — A first `consume` command connects the baked Registry too (CP-38, B-168)

- **`consume`, not every command.** The owner's first run was a flag-form command, and it refused
  with `no-source-configured` although the build named a Registry. Seeding every command was
  weighed and rejected: the generated Registry CI runs `maintain registry …` on a fresh runner each
  time, so it would clone the baked Registry on every pull request, needing Git credentials it
  does not have. `author` and `reset` do not read a Registry either. `consume` is the family that
  does, so a person's first command there is the one that seeds.
- **Two `consume` commands do not seed.** `consume registry add` is the person choosing a Registry;
  seeding first would connect another one and make it the default. `--offline` forbids the fetch a
  connection needs.
- **The report goes to stderr.** Stdout belongs to the command, and a `--json` reader must get only
  the document. The terminal route keeps printing before curses starts.
- **One entry for both routes.** `commands/first_run.seed_first_run` never raises and
  `announce_first_run_seed` writes through the channel a route gives, so the terminal and the CLI
  cannot drift. `load_runtime_configuration` still makes no implicit mutation (D-373).

## D-476 — A fork's wheel carries a PEP 440 local label (CP-39)

- **Why a label and not a check against the hosted repository.** The owner will publish the public
  release to PyPI under `aart-cli`, a name the owner holds. A fork's wheel carries its default
  Registry, so it differs from the public one under the same filename. Reading the hosted repository
  instead of the group would stop `publish-index` refusing, but an install from the group could
  still receive the public wheel. A label gives the fork's wheel its own filename, and pip prefers
  it under the same `==` pin.
- **A distribution name of its own was weighed and rejected.** It changes every install command and
  `pyproject.toml`, which would make the fork diverge from the public `main`. The label is injected
  at build time, like the default Registry, so the fork stays a fast-forward.
- **The label is not in `__version__`.** The Registry CI compares `aart-cli --version` with
  `.aart-cli-version`. A label there would turn every Registry red that pins through an index and
  would make every Registry refresh its workflow. Only the filename and the metadata carry it, and
  nothing in the package reads its own distribution version.
- **The grammar avoids normalisation.** PEP 440 rewrites `-` and `_` to `.`, and `00` to `0`. A
  normalised label would give a filename that differs from the variable and fail the release check
  for a reason nobody typed. These labels are refused instead. Hypothesis found the leading-zero case.
- **The injector stamps a project file.** Injectors used to stamp only modules under `aart_cli/`.
  `wheel_digest` now stamps each injector's target at its path relative to the root, so a third
  kind of target needs no special case.
- **PyPI needs no new workflow.** `publish-index.yml` already speaks the upload protocol PyPI uses.
  The public repository sets `AART_CLI_INDEX_PUBLISH_URL=https://upload.pypi.org/legacy/` and a
  `__token__` secret. Publishing to PyPI starts with the first release a fork has labelled, so no
  unlabelled fork version ever meets a PyPI file of the same name.

## D-477 — A Release's wheel is published under the name its metadata gives (CP-40)

- **What broke.** The owner's Enterprise fork released 0.16.0 with a label. The build and the release
  check were right: `aart_cli-0.16.0+<label>-py3-none-any.whl`. GitHub stores `+` in an asset name
  as `.`, and `publish-index` uploaded the download under the asset's name. pip refuses
  `0.16.0.<label>` as a wheel version, so `aart-cli==0.16.0` found nothing on the index. CP-39 was
  checked up to the Release, not through it.
- **The name comes from the file.** `wheel_filename` reads the distribution and version from the
  wheel's METADATA and keeps the asset's last three fields, the tags, which hold no `+`. Both the
  check against the index and the upload use that name.
- **The Release keeps GitHub's name.** No asset name can carry `+`, so attaching under another name
  would gain nothing. Only the index has to be installable from. A person downloading straight from
  the Release gets the right bytes under a name pip refuses; Registries fetch through the index or
  by `AART_CLI_WHEEL_URL`, which unzips and ignores the name.
- **Repair needs no new tag.** `publish-index` runs from the default branch, so a fork that takes
  this fix into `main` runs it again for `v0.16.0`. The index check looks for the right name, does
  not find it, and uploads. The wrongly named file pip ignores stays until a person removes it.


## D-478 — The TUI observes its Registries on launch and shows what is newer (CP-41)

- **What broke.** The owner approved a Collection, opened the TUI, and saw nothing until `s` on
  Registries; the row said `connected` throughout, and Updates was empty. Three causes. Nothing in
  the application computed update availability: `InstalledInspection.update_available` was only
  ever set by tests. The TUI read only local snapshots, while every CLI read observes the origin
  under `sync.mode` (default `auto`). `render_registry` drew `connected` for every health.
- **Joined where the screens are composed.** `with_offered_versions` marks a ready installation an
  update when the Marketplace offers a strictly newer SemVer version of the same `alias/kind/name`.
  It runs in `screens_from`, which holds both the machine and the offers, so a sync's updates show
  without measuring the machine again. The dead `update_available` plumbing is removed rather than
  wired, so one mechanism answers.
- **Strictly newer.** `consume update` replaces whenever the offered package differs. The Updates
  screen promises "newer approved versions", so an equal or older offer is not an update there.
- **Updates rows are installations.** `_prepare_update` looks installations up by row
  (`coordinate#harness`); the Updates list returned coordinates, which would have drawn `Unknown`
  health and addressed nothing.
- **Observed on launch, announced first.** `tui.run` composes with `observe=print`;
  `observe_configured_registries` applies `observe_configured_source` per enabled Registry. The
  observation is kept for the session; a Registry that is synced, added or removed afterwards is
  read from its own snapshot again. Composition without `observe` stays local, so the 19 tests that
  compose the application touch no origin.
- **Connected while behind or unreachable.** `not-synchronized`, and `could-not-check` with a
  snapshot, are `connected`: the snapshot still offers what it approved (§165.11).
- **The announcement follows screen 28.** *Show available updates* existed and governed nothing. It
  now governs the Updates mark and Dashboard line; a Registry to sync is always marked, because it
  is the precondition for seeing anything new.
- **The lab can publish.** `scripts/manual_test.py publish version|collection` (and
  `make manual-test-publish-version|collection`) act as author and maintainer against the lab's
  remotes, so the manual walkthrough and an end-to-end test exercise the owner's scenario.

## D-479 — The installation key carries scope and root; another project's installation is read there and changed only there (CP-42)

Supersedes D-361's key shape.

- **What broke.**
  - The owner installed one MCP in opencode for the user and in two projects. Entering Installed
    or Doctor ended in `ValueError` from `ConsumerUiEvent` (`tui-stage-internal`).
  - User Variables And Credentials drew the three installations as one entry holding all three
    configuration files and credentials.
  - The Enterprise agent's diagnosis matched: three rows `…#opencode`.
  - Doctor also said `harness:opencode: missing` for every project installation, and Repair changed
    nothing.
- **Cause.**
  - D-361 composed the key as `coordinate#harness[+profile]`. Its property test pinned that an
    owner differing only in scope or root is "deliberately not a second row", although §169.3 makes
    both part of installation identity.
  - `read_installed_inspections` resolved project registrations against `project_root`, the
    directory the session was opened in.
- **The key.**
  - `compose_installation_key(coordinate, label, scope, root)` gives
    `coordinate#label#scope#root`. `installation_key` and `InstalledArtifactView.row` both use it.
  - The root comes last and nothing before it may hold `#`, so a key always splits back into its
    parts (property-tested).
  - Keys are never persisted. Credential addresses already separate scope and root and are
    unchanged.
- **Read by people as `artifact · harness · user|project <dir>`.**
  - `describe_installation` turns a key into that text. The TUI uses it wherever it names an
    installation, and so does the `doctor` text output. JSON keeps the key.
  - The project is named by its directory's last segment, as the Installed list's Project column
    does. Verbose already shows full paths.
- **Measured under its own root.** Each owned installation is observed with
  `ScopedHarnessRegistry({owner.scope: owner.root})`. Records without an owner keep the session's
  roots.
- **Changed only from its own root.**
  - Repair, uninstall and configuration build their harness registry from the host's roots.
    Update re-installs through the host.
  - Acting from another project would write that project's entries here. So `_inspections`, which
    all four go through, refuses an installation whose owner root is not
    `host.root_for(owner.scope)`. The code is `consumer-action-elsewhere`, and the message names the
    installation and the directory to open.
  - This is the smallest safe choice. Acting in place under the owner's root is B-227.
- **Found walking the manual lab (same day, same PR).** The setup was a Skill in claude for this
  project, for the user and in a second project, then a newer version published. Three more
  defects were found:
  - Updating this project's row installed the new version into claude, opencode and tabnine. An
    update re-installs through `_offer_installation`, which places into every profile the host
    detected.
  - The user's row, and the second project's Skill row, answered "nothing canonical is installed
    here" with a raw key. `_inspections` read only the scope Settings prefer, and a placed
    artifact is filtered by its path under this session's root.
  - Reaching a user installation from a project still planned its removal at project scope.
    The user's opencode entry would have been left behind (`harness:opencode` missing from the
    plan).
- **Choices.**
  - `_inspections` reads every installation on the machine with the host's `scope_roots`. The key
    alone picks the installation out. Missing keys are described.
  - `_host_of` gives repair, configuration and uninstall the host at the installation's own scope.
    Rows of both scopes ticked together are refused (`consumer-action-mixed-scopes`), because one
    plan is prepared for one host.
  - An update first resolves the versions with no `previous`. It then places the new version with
    `InstallationAssignment`s taken from the replaced receipts' owners (harness, scope), and
    narrows the host's profiles to those harnesses. A receipt naming no owner records no harness to
    keep, so the update is refused.

## D-480 — Marketplace draws Artifact and Type; `d` shows the other columns (CP-43)

Refines D-456, D-458 (§181) and D-460 (§182). Product Specification §196, INV-297.

- **What was reported.** A colleague of the owner found Marketplace's seven columns overwhelming,
  to read and to move through. The owner asked for the offer's `name@version` and a new Type column
  by default, with the rest behind a key of its own, separate from Verbose.
- **Choices.**
  - Type words: `Skill`, `MCP`, `Guideline`, `Hook`, `Memory`, `Plugin`, `Collection`
    (`OFFER_TYPES` in `consumer_views.py`). The Artifact column drops the kind, which Type now
    carries.
  - `d` is free on Marketplace. It is offered as two bindings, `Details` and `Hide details`, of
    which only the one that changes something is enabled, so the footer names what `d` does next.
    `_SCREEN_BINDINGS` stays the one authority for the key and its label (QA-026).
  - The choice is session state (`ConsumerUiState.marketplace_details`), not a Settings value.
    The owner wanted the details available but not the default, so every start begins without
    them. Persisting the choice is not asked for.
  - The cells are always computed in full, and the renderer draws the first two or all of them. The
    renderer's default draws all, as it always has. The product default, without details, lives in
    the state.
  - One line per offer (the owner, after seeing the lab, where `team-glossary@1.0.` wrapped onto
    a second line): there is no wrapping and no stacked form. When the window is too narrow:
    - details narrow widest-first down to their heading;
    - values are cut with `…`;
    - columns that still do not fit are left off from the right and named under the list ("Widen
      the window to see: …");
    - Type is left off before Artifact narrows.
    A drawn heading is never cut. The narrowing range is one rule,
    `range(min(_BRIEF, len(sizes) - 1), len(sizes))`, so whichever columns are past Artifact and
    Type (or Type, or Artifact alone) give up width. Leaving a column off is preferred to narrowing
    Artifact, because the owner named an unreadable offer name as the worst case. §182's "fits 80
    columns" no longer applies.
  - The headings and rule are drawn even with no offers, so "Nothing here yet." stays a message
    under them rather than becoming the screen's bulleted status.
  - The toggle resets Marketplace paging to follow the cursor, as `v` does, because the line
    count changes.
  - Two Registries' copies of one `name@version` look alike without the details. That is the
    owner's trade: Registry is one `d` away, and `v` names the source of the offer under the cursor.

## D-481 — An artifact points to its own documentation (CP-44)

Refines §154, §161 and §175. Product Specification §197, INV-298.

- **What was asked.** The owner wants an artifact to name a page with its longer manual, how to get
  its credentials and how to configure it. The page is declared in the manifest, not hardcoded, and
  shown wherever a credential or configuration value is asked or explained, when installing from the
  CLI, and in Marketplace, where it can be copied while browsing.
- **Choices.**
  - A new optional `artifact.documentation`, kept apart from the existing informational
    `homepage`. A homepage is where a project lives, and `documentation` is where the steps to
    install and configure it live. B-232 asks whether to merge or drop `homepage`.
  - The canonical `artifact.json` writes `documentation` only when it is set. Every existing
    package keeps its bytes and digest, and nothing needs migrating.
  - The rule is `help.obtain_from.url`'s rule (D-263) plus one more condition: nothing
    `redact_text` would change. The link is printed whole, so a link that redaction would change
    could never be shown as approved. `obtain_from.url` does not check this yet (B-233).
  - The link reaches inputs through `InputGuidance.documentation`. When a package is read
    (`read_package_description`, `describe_installation`), `documented()` copies it onto each of
    the artifact's inputs, creating guidance for an input that declares none. Every place that
    already explains an input gets the link without being given the manifest separately. The
    domain stays free of I/O, and an input of one artifact can never carry another's link.
  - Credentials and variables (screen 22) reads the link from the Marketplace entry for the
    installation's exact `name@version`. When no connected Registry still offers that version,
    it shows no link rather than one borrowed from another version.
  - The link is never cut. Marketplace's More info names it with `field_block(..., whole=)`, so it
    is one line outside the content measure. Only a terminal narrower than the link wraps it.
  - The configuration form prints the link once per installation rather than under every field,
    so a long form is not repeated noise. Screen 07 prints it under each input, as it does for
    the input's own help.
  - The credential fallback "ask the maintainer" becomes "see the documentation" when the
    artifact names one.
  - The CLI install result JSON gains `documentation: [{artifact, url}]`, and the review gains
    the same list. The refusal for unanswered inputs gains a `documentation` key on each input
    (`null` when there is none), because an agent filling the inputs reads that JSON.

## D-482 — A published release tag is never moved

Refines `docs/release/releasing-v1.md`. The owner does not want force pushes.

- **Before.** When `release.yml` at a tag was broken, the page said to move the tag to `main` with
  `git tag -f` and `git push -f`.
- **Now.** A published tag is never moved. Registries pin it and forks copy it, so moving it
  rewrites a ref other people already read. Instead:
  - a failure outside the tagged files (runner, image, variable, secret, index) is fixed and the
    failed jobs are re-run, with `gh run rerun --failed`;
  - publishing to an internal index is re-run with `publish-index.yml`, which runs as it is on
    `main`;
  - a defect in the tagged tree ships as the next patch release through an ordinary `fix:` pull
    request. The broken Release stays, and its notes name the version that replaces it.
  - Deleting a tag or a Release needs the owner's request.
- `tests/adoption_first_contact_test.py` holds that the page says so and names no forced push.

## D-483 — Credentials and variables from the command line (CP-45)

Refines §161.8, §169.4 and §186. Product Specification §198, INV-299.

- **What was asked.** The owner wants an agent to configure an installed artifact without the TUI,
  with code shared with the TUI. Their rule: an agent may at most run, or give a person, the command
  that passes a credential safely to the store, as the TUI does. The process never reads the value.
  Configuration values may be pasted to an agent, because they are not credentials.
- **Choices.**
  - `consume inputs list|set|set-credential` lives in `aart_cli/cli_inputs.py`. It is a top-level
    module, not under `commands/`, because it composes the TUI's consumer actions
    (`tui._canonical_consumer_actions`), and `tests/tui_dispatch_test.py` keeps `commands` free of
    `tui`. `cli.main` routes `inputs` before `DISPATCH`.
  - `_canonical_consumer_actions` accepts `credential_providers` and `handover`. The CLI injects
    `marketplace._credential_providers()`, which tests replace, and a `BriefingHandover` on stderr
    (D-486; it was a `_CursesHandover`, which is now that class plus lending the drawn screen).
    The CLI therefore gets the TUI's credential flow exactly, with the briefing kept off stdout.
  - What an installation's inputs are moves to `application/credentials_and_variables.py`, read by
    the TUI and the CLI:
    - `installation_parts`, `select_installations` and `installation_inputs`;
    - `credential_state`, and `credential_setting`, which decides set or replace from the actions
      offered.

    `tui_consumer` drops its private copy of `_configuration_identifiers`.
  - `set` reuses CONFIGURE with one answer and one target harness. `set-credential` reuses
    CREDENTIAL_SET or CREDENTIAL_REPLACE on the credential reference. Both prepare first and print
    the review digest. `--yes --expect` executes only the reviewed change.
  - Without a TTY on stdin, `set-credential --yes` refuses before the store is touched. Keychain
    replace deletes before it prompts, so a run with no terminal would lose the old item and store
    nothing.
  - Deleting a retained credential is not offered here, because a CLI address for a reference that
    no installation names yet is open (B-235).
- **Settled with the owner.** `consume install --secret-env` (§186, D-468) read a credential from
  an environment variable inside the process, which is weaker than the owner's CP-45 rule. The owner
  chose to have install hand the terminal to the store as well (D-486, B-236 done).

## D-484 — Installed reads like Marketplace (CP-45)

Refines §173.6, §173.8 and §184. Product Specification §199, INV-300.

- `tui_marketplace_rows.render_columns(layout, rows, ..., indents=)` is the grid behind both lists,
  and `ColumnLayout` names the headings, how many are brief, and the noun in the counter.
  `render_marketplace_rows` is now that grid with Marketplace's layout. The fitting rules are
  §196's, now parameterized by layout instead of reading Marketplace's headings.
- Installed and Updates use `_INSTALLED_COLUMNS`:
  - brief: Artifact, Type, Harness, Health;
  - details: Registry, Scope, Project, Configuration.

  The cells come from `consumer_views.installed_row_cells` and `installed_collection_cells`, which
  are built from `offer_cells`. A Collection's members are indented by 2 inside the Artifact cell,
  and the indent counts toward the column's width.
- The details choice is a separate state field, `installed_details`, so Marketplace and Installed
  each keep their own. The event is renamed `TOGGLE_DETAILS` and acts on the list being shown.
  `consumer_ui.details_shown(state)` answers for the footer.
- More info on Installed and Updates is `installed_description` or
  `installed_collection_description`. These read the installation's inputs through the shared
  `installation_inputs`, the same projection `consume inputs list` prints.
- The old `headed_columns` Installed rendering and `_installed_name` (`coordinate · harness`) are
  removed. Tests now assert `name@version` and the column a value is under.

## D-485 — The footer names the aart-cli version (CP-45)

Product Specification §200, INV-301. The caption becomes `working at DIR · aart-cli X.Y.Z`, with
`runtime_contract.EXECUTABLE_VERSION` as the only source. It joins the existing caption rather than
taking a new line, so the footer keeps its layout (QA-086). A session without a launch directory
still draws no caption: the skeleton tests that hold the footer for such a session are unchanged,
and production always has one (`tui.launch_workspace`).

## D-486 — `consume install` hands the terminal to the credential store (CP-45 step 5)

Amends §186 and D-468. Product Specification §201, INV-302. Closes B-236.

- **What was asked.** The owner's CP-45 rule is that aart-cli never reads a credential, and
  `--secret-env` read one from the environment. Of the three options in B-236, the owner chose:
  "zrobić tak, żeby install też oddawał terminal promptowi Keychaina".
- **Choices.**
  - `--secret-env` is removed from the parser, `Request` (`install_secret_envs`) and
    `application/command_line_inputs.py` (`secret_variables`, the `--secret-env` shape and the
    secrets argument of `resolve_command_line_inputs`). No alias is kept (CP-26 rule).
  - `secret_references(unanswered, provider=)` points every credential still unanswered at its own
    provider item, one per installation. The existing `CredentialEffectInterpreter` path stores
    each with `provider.store(reference)` and no carrier, so the store's own prompt takes it. That
    is the path `set-credential` and Credentials and variables already use, and no new effect was
    needed. `complete_configured_installation` gets `interactive_credentials=True` and a
    `BriefingHandover(stream=sys.stderr)` only when the store will ask.
  - `aart_cli/io/terminal_briefing.py` (new) holds `BriefingHandover`, which writes the D-263
    briefing wrapped to the terminal, and `terminal_present()`. `tui._CursesHandover` now subclasses
    it and adds lending the drawn screen. `cli_inputs` and `commands/marketplace` use it directly,
    so `commands` still does not import `tui`.
  - The review lists `asked_by_credential_store` as `{input, guidance}` per `ALIAS/KIND/NAME:INPUT`,
    and the text review explains each with `credential_guidance_lines`. An agent can tell the person
    what to have ready before handing them the command.
  - `--yes` with no TTY on stdin refuses before `complete_configured_installation`, so no lock is
    taken and nothing is written. The check is `marketplace._terminal_present`, looked up when
    called so tests can say whether a person is there.
  - `missing_input_flags` gives no flag for a credential, and the unanswered refusal's JSON `flag` is
    `null` for one. With a store available, a credential is never left unanswered there anyway; it
    is asked for or refused for lack of a terminal.
  - With no store available, the refusal now names each credential it could not store.
- **Consequences.**
  - A credential can no longer be given to an unattended `consume install`. An agent runs it with
    `--set-later`, and a person runs `consume inputs set-credential` afterwards, or the person runs
    the install itself in a terminal.
  - An optional credential can no longer be given at install from the command line (B-223 updated).
  - The TUI's 07b still held a credential in the process before Ready (§172.6). The owner chose
    to change it too (D-487, B-237 done).

## D-487 — 07b marks what the credential store asks while installing (CP-45 step 6)

Amends §172.6 and D-419. Product Specification §172.6, §201, INV-302. Closes B-237.

- **What was asked.** 07b read a credential with its own hidden prompt and held it in the process
  until Ready. That broke the owner's CP-45 rule. Of B-237's options, the owner chose the store's
  prompt during the transaction ("wariant 2"), the same path `consume install` now takes (D-486).
- **Choices.**
  - Enter on a 07b row marks or unmarks it (`ASK_SECRET` and `SECRET_ASKED`, renamed from
    `ENTER_SECRET` and `SECRET_ENTERED`). The state field is `asked_secrets`, and the adapter keeps
    `_asked_rows`. Nothing is read, so the `secret_reader` and `getpass` hook is gone, and so is
    `credential_entry_briefing`, which spoke only for aart-cli's own prompt.
  - Unmarked is the default, so an untouched 07b still stores placeholders and nothing blocks, as
    before. Set later unmarks every row. It used to keep a mark, which would have prompted after
    the person chose "later".
  - `complete_configured_installation(..., prompted_credentials=)` replaces `credential_secrets`.
    `CredentialEffectInterpreter(prompted=)` asks the store, on the lent terminal, for each prompted
    reference. Every other store is the placeholder. No parameter left in the install path can carry
    a credential's value: the carrier path is removed, not merely unused.
  - The TUI lends its screen through the existing `_CursesHandover`, which reaches the interpreter
    as `credential_handover`, the same handover a repair uses.
  - Ready lists what the store will ask for before the placeholders, so the prompt is no surprise.
- **Consequences.** A cancelled prompt leaves the install partial, with the credential missing and
  repairable. §172.6 had kept the transaction from waiting for a person. It now waits only for
  credentials the person chose to be asked.

## D-488 — A Registry's history opens with the Registry (CP-46)

Product Specification §202, INV-303. Refines §164.8 and §190 (D-472).

- **What was reported.** With a large terminal font, one Registry's Recent promotions on screen 46
  pushed the next Registry off the screen. The owner asked for the promotions to be shown once a
  Registry is entered, with its commands available there.
- **Choices.**
  - Screen 46k (`46k-registry-details`) is a lettered sub-screen of 46, as 46a–46j are, so the
    catalog keeps its 24 numbers. Its row is the Registry's alias, named by the focus, and its
    title is that alias: `AART / Registry / company`.
  - The list row (`render_maintainer_registry(..., brief=True)`) keeps validity, diagnostics,
    approved versions by kind, the working tree's state and `Promotions recorded: N`. Revision,
    snapshot, the observed digest and the promotions move to 46k. The row's Verbose description
    keeps its digests and drops the promotions (`maintainer_registry_detail(..., promotions=False)`).
  - Enter on a Registry row now opens 46k. Bulk Promotion moves one key deeper: Enter on 46k opens it
    when Ready Candidates wait, as Enter on the row did. `c` Candidates still reaches it from the
    list in one key.
  - 46k binds `c`, `n`, `b`, `s`, `u` and `o`, the row's keys. Push is not offered there: it acts on
    the local workspace row, which opens nothing.
  - Back to 46k keeps its Registry: `_back_focus` reduces the child's focus to the alias, including a
    Collection's row. Back to 46 needs no rule: the cursor stays on the row it stood on.
- **Consequences.** A finished promotion still lands on screen 46. One more Enter separates the list
  from Bulk Promotion.

## D-489 — Only the Registry here opens, and its commands are there (CP-46)

Product Specification §202, INV-304. Refines D-488, §164.7 and B-042.

- **What was reported.** Testing D-488 in the lab, the owner asked for every command on screen 46
  to be possible only inside a Registry. The commands on a subscribed Registry's row and on its 46k
  acted on the Registry in the directory aart-cli runs in, whichever row was chosen. The owner then
  set the rule: only the Registry whose checkout aart-cli runs in can be entered, any other says to
  run aart-cli there, and the Registry here is marked.
- **Choices.**
  - The Registry here is the workspace row (`QA-098`), marked `● you are here`
    (`tui_maintainer.HERE`). Its contents are read from its checkout by
    `io/maintainer_views._registry_here` into `MaintainerViews.registry_here`, with the checkout as
    its own approved state, so promotions not pushed yet are in its history. A subscription and
    the checkout are not matched to each other (B-042): a subscription with the checkout's name
    stays a row of its own, and its status points to the marked row.
  - Screen 46 binds only `n` Initialize, offered while no row is the workspace. The navigation graph
    from 46 is reduced to Initialize and 46k, so no binding can reach the rest from the list.
  - 46k is the workspace: its rows are the workspace row, so Push's readiness reads as on the list.
    It binds `c`, `b`, `s`, `u`, `p` and `o`. Its title is `This Registry`, and no focus is needed:
    `_back_focus`'s 46k rule is removed. Collections (51, 52) are the Registry here's.
  - The workflow routes for Bulk Promotion, Collections, Rebuild and Scan start at 46k.
  - The list's status says to open the Registry here instead of pointing to Rebuild.
- **Consequences.** A finished promotion, rebuild, push or adoption still lands on screen 46, and
  the next command is one Enter away. A subscribed Registry's history is seen from its own checkout.

## D-490 — A running action beats, and `mcp test` reads generated schemas (CP-46)

Product Specification §203, INV-305, INV-306. Refines `QA-082`, §170.3 and B-174.

- **What was reported.**
  - The owner asked for a sign that an install is still working. The running-installation frame
    (`QA-082`) is redrawn only when the action reports a step, so a long step looked hung.
  - An enterprise agent ran `consume mcp test local-sooperset/mcp/sooperset-mcp-atlassian@1.0.0`
    and got `unsupported JSON Schema keyword 'minimum' at $.limit` from a working fastmcp server.
    Every fastmcp output schema also carries `x-fastmcp-wrap-result`.
- **Choices.**
  - `tui_consumer.Heartbeat` is a context manager around `action_handler.handle` for
    PREPARE_ACTION and EXECUTE_ACTION. Its own thread calls `terminal.tick` every 0.2 s with
    `heartbeat_frame`, which appends `<mark> working <s>s` to the heading. `_progress_redraw` hands
    it each reported frame (`show`), so it beats over the step reached. A terminal without `tick`
    (the text terminal, test doubles) is left alone.
  - `tui._CursesTerminal` and `tui._CursesHandover` share one lock. Every draw takes it. The
    handover holds it for the whole loan, and `tick` draws only on a non-blocking acquire, so a beat
    during a credential prompt is skipped, never queued.
  - `application/mcp_smoke` applies the numeric, length, item and property bounds. It applies
    `anyOf`, `oneOf` (exactly one) and `allOf`, and a list of types. A non-integer count limit is
    reported as unsupported. `format`, `contentEncoding`, `contentMediaType` and any `x-` keyword
    are annotations. `pattern` and `$ref` stay unsupported: a regular-expression dialect and
    reference resolution are not in a zero-dependency validator. An unsupported keyword inside a
    branch is reported as unsupported, not as a failed branch.
- **Not addressed.** The same report showed opencode failing with ENOENT on `posix_spawn` of
  `…/.opencode/aart-cli/mcp/…/launch.sh` for other MCPs (B-239).

## D-491 — Test MCP finds a user installation from a project, and says why it failed (CP-46)

Product Specification §203 addendum, INV-307. Refines §170.4 and D-395.

- **What was reported.** In the TUI, started in a project, `t` on an MCP installed for the user said
  `local-sooperset/mcp/sooperset-mcp-atlassian@1.0.0#opencode#user#/Users/… has no recorded MCP
  installation to test`. A test whose preparation or run raised said only that it could not run.
- **Choices.**
  - `LocalConsumerActions._prepare_installed_mcp_test` groups the chosen keys by the scope and root
    each key names and asks `McpTestPort.installations` once per group. It no longer uses the
    session host's scope and harness root.
  - `consumer_actions._why(error)` renders an exception as `Type: message` on one line of at most
    200 characters. It is appended to the three MCP test notices that caught an exception. The
    messages come from aart-cli's own readers and the launcher's spawn; no value is in them.
- **Not addressed.** Nothing new: B-239 still covers opencode's ENOENT on spawning `launch.sh`.

## D-492 — A credential may declare its length; a cut value is entered another way (CP-46)

Product Specification §204, INV-308, INV-309. Refines §91, §172, §201 and B-015.

- **What was reported.** An enterprise agent found `jira-api-token` stored as 128 characters, where
  Atlassian tokens start `ATATT` and have about 190. `confluence-api-token` held 1 character.
- **What was measured.** `/usr/bin/security add-generic-password -w` imports `_getpass`. In a pty,
  values of 129 and 190 characters were stored as 128. The rest of the line is discarded, not
  carried into the next prompt, so the 1-character value has another cause (B-241).
- **Choices.**
  - The check is a length, not a pattern. A length is measured by the provider in child processes
    (`stored_length`), and a pattern would need the value. `domain.credentials.CredentialLength`
    holds `min_length`, `max_length` and `message`. `checked_observation` turns a PRESENT, measured,
    non-placeholder observation outside the bounds into INVALID with the reason as its detail.
  - `SecretInput.validation` holds it, and `input_to_data` writes it only when declared, so no
    published digest moves. `protocol/authoring._parse_credential_length` refuses an empty object,
    a bound below 1 or not an integer, `min_length` above `max_length`, and unknown fields.
  - `InstallationReceipt.credential_checks` records it per credential reference, written only when
    non-empty and refused when it names a credential the receipt does not record.
    `PlannedInstallation.credential_checks` fills it from the declared and bound secret inputs.
  - `CredentialObservation` gains `length` and `clipped`. `MacOsKeychainProvider.inspect` sets them
    from `stored_length`, with `clipped` meaning exactly `PROMPT_CEILING_BYTES`.
    `read_installed_inspections` applies each receipt's checks, so the installation is DIVERGENT and
    the credential invalid everywhere the machine is read. `credential_state` says
    `Not configured: …`, and doctor says `… is not configured: …`.
  - `io/credential_entry` is the port: `CredentialEntryFallback.enter(reference, reason=) ->
    EntryOutcome` (ENTERED, CANCELLED, UNAVAILABLE). `enter_another_way` tries each until one is not
    UNAVAILABLE.
    - `MacOsDialogEntry` runs `osascript -l JavaScript -` with the script on stdin. The script shows
      a hidden-answer dialog, hex encodes the UTF-8 answer, and writes `delete-generic-password …`
      then `add-generic-password … -X <hex>` to `/usr/bin/security -i` through an `NSPipe`.
      Everything aart-cli puts in the script is a JSON literal. `-U` is not used (it raises an
      authorization dialog). The item is made by `security`, like the prompt path's. A real run
      against a temporary keychain stored 190 ASCII characters and one two-byte character whole.
    - `KeychainAccessInstructions` writes the steps, opens Keychain Access, and waits for Enter or
      `s`.
  - `CredentialEffectInterpreter` takes `lengths` and `fallbacks`. After `provider.store`, inside
    the terminal loan, it runs the chain when the value fails its declared length or, with none
    declared, is clipped. Then it inspects again. A value still unfit is returned as
    `… is invalid: <why>`, so an install goes on. `_execute_credential_action` fails by name instead.
  - The real chain is composed where the real Keychain is: `tui._canonical_consumer_actions` when no
    providers were injected, and `commands.marketplace._credential_entry` (stderr) for the CLI.
    Injected providers get no chain unless one is passed, so no test can open a dialog. Doctor now
    reads stores through `marketplace._credential_providers`, as the other commands do.

## D-493 — `mcp test` reads every schema FastMCP generates (CP-46)

Product Specification §205, INV-310. Refines §170.3, §203 and D-490.

- **What was reported.** After D-490 the enterprise run still refused `jira_get_issue`:
  `unsupported JSON Schema keyword 'pattern' at $.issue_key`. The owner asked for FastMCP
  compatibility, and for sooperset's mcp-atlassian exactly.
- **What was measured.** `tools/list` was read over stdio from mcp-atlassian 0.23.1 (FastMCP 3.4.11,
  98 tools) and 0.21.1 (FastMCP 2.14.7, 73 tools), installed in a scratch venv. Their schemas use
  `type`, `description`, `properties`, `required`, `default`, `additionalProperties`,
  `x-fastmcp-wrap-result`, `minimum`, `maximum`, `items` and `pattern` (two patterns, 36 places).
  A FastMCP server written for the test, taking the Pydantic shapes real servers use, added
  `$ref`/`$defs`, `discriminator`, `prefixItems`, `propertyNames`, `patternProperties`,
  `additionalProperties` as a schema, and numbers with a fraction (`minimum: 0.0`). FastMCP 2.14
  itself fails on a recursive model (`Circular reference detected`), so that tool is 3.4 only.
- **Choices.**
  - `pattern` uses Python `re` with `re.ASCII`, searched, not anchored. `_ecma_ends` makes each `$`
    outside a class `\Z`, because Python's `$` also matches before a final newline. What Python
    cannot compile (`\p{L}`, `(?<name>…)`) is refused as unsupported rather than read differently.
    Other ECMA-262 differences (`.` and `\r`, a Unicode `\s`) are left: no generated schema uses
    them.
  - `$ref` reads only `#` and `#/…` JSON Pointers into the tool's own schema. `_Reading` carries the
    root and the references followed since the value last moved; a reference met again before the
    value moves is refused, so a self-reference cannot loop, and a recursive model is checked at
    every depth of the value.
  - `_members` applies `properties`, `patternProperties`, `additionalProperties` (bool or schema) and
    `propertyNames`; `_items` applies `prefixItems`, then `items` to the rest.
  - `McpNumber(Fraction)` holds a server's number with a fraction, or a whole one beyond the
    protocol's 64-bit integers. `io/mcp_smoke._freeze` no longer round-trips through `parse_json`,
    which forbids every float: it reads `json.loads` output itself, with the same depth and string
    bounds, `Fraction(repr(value))` for the decimal written, a whole fitting number as `int`, and a
    non-finite one refused. The trees carry it with one `cast`; only the validator and
    `installed_smoke._plain` (as `float`) read it. Protocol JSON is unchanged.
  - A refusal before invocation is returned without `_annotate`: FastMCP's banner on stderr buried
    the line naming the keyword. Every process failure still carries stderr.
  - No dependency is added: `re`, `fractions` and `functools` are standard library.
- **Fixtures.** `tests/fixtures/mcp/` keeps the four `tools/list` answers (name and schemas only).
  A test builds, for every tool, arguments that fill every property and an answer for every output
  schema; a pattern without an example in its table fails, so a refreshed fixture cannot add one
  nothing exercises.
- **Live evidence (2026-10-28, local).** aart-cli's own `execute_stdio_smoke` against the real
  servers, with a stand-in Jira Server on 127.0.0.1: `jira_search`, `jira_get_issue` and
  `jira_get_project_issues` PASS on both versions; `jira_get_issue` with `proj-1` is refused with
  `value at $.issue_key does not match pattern`. The FastMCP shapes server PASSes a call through
  `$ref`, a tagged union and a tuple, and its answer's `0.25` is read exactly.

## D-494 — Every screen taller than the terminal scrolls (CP-46)

Product Specification §206, INV-311. Extends §175 (Marketplace paging) to every screen.

- **What was reported.** The owner asked for PgUp/PgDn scrolling on screen 07 with many settings,
  07b with many credentials, the Ready summary and every screen with many items. On a 20-row
  terminal, 07 with fifteen settings was cut after the third.
- **Choices.**
  - `tui_layout.screen_viewport(view, columns, height, offset, follow) -> Viewport(frame, offset,
    paged)` is pure. It returns the frame untouched when it fits or `height` is 0. Otherwise the body
    (`actions`, `described`, `status`, `notice` and `help`, rendered and wrapped as curses wraps
    them) becomes the page, between `↑ N more lines above; PgUp` and `↓ N more lines below; PgDn`.
    The room for those two lines is measured at their longest, so the frame never passes `height`.
  - `tui_layout.scroll_window(lines, budget, offset, follow, margin)` is shared with
    `marketplace_viewport`. It clamps to the last full page, and when following it moves the page
    only if the `>` line is out of view, placing it `margin` lines from the top. Marketplace uses
    margin 0, the focused offer at the top so More info stands under it, as before. Other screens
    use 1.
  - The state is `scroll` (≥ 0), `scroll_follows` and `scrollable`. They replace
    `marketplace_scroll` and its -1 sentinel, with no compatibility kept. `ConsumerUiEventKind.SCROLL`
    replaces `SCROLL_MARKETPLACE`. Page keys map to it on every screen, and searching still
    swallows them. The step is `max(viewport_rows // 2, 1)`.
  - `reduce_consumer_ui` resets `scroll` to 0 and follows again when the screen changes. Any other
    event that changes the state turns following back on, except `SCROLL`, `SET_ROWS` and
    `SET_SELECTION` (`_KEEPS_THE_PAGE`).
  - The shell loop measures the page first without the legend's scroll key. If that already
    overflows, it measures again with the key, because offering it makes the legend longer. It
    stores the clamped offset and whether the frame paged. `frame()` draws `viewport()`, which picks
    Marketplace's paging or the shared one.
- **Evidence.** `tests/screen_scrolling_test.py` holds:
  - a Hypothesis property: the frame fits, keeps its trail and footer, and its pages are runs of
    the body that together cover all of it;
  - the reducer, key and legend tests;
  - an end-to-end run through the shared loop at 20 rows that pages screen 07's fifteen settings to
    the last, clamps, and moves at once on PgUp.
  - the same at screen 22a, User Variables and Credentials, after a real install; the owner reported
    it did not scroll.

  The Marketplace paging tests were moved to the new signature, and the short curses test now uses
  22 rows: at 26, its content fits once the legend no longer always offers scrolling.


## D-495 — A credential is entered on 07b (CP-46)

Product Specification §207, INV-312. Amends §172.6 and D-487.

- **What was asked.** The owner wanted the store's prompt to open on 07b when a row is chosen, with
  the macOS dialog only for a value the prompt cut, rather than marking rows for the install to ask.
- **Choices.**
  - `LocalConsumerActions._ask_secret` builds the install's interpreters with `interpreters_for`
    (interactive, the lent terminal, the row's references as `prompted_credentials`, the dialog
    fallbacks) and applies `StoreCredential`, or `ReplaceCredential` for a row entered before in
    this review, through each `CredentialEffectInterpreter`. It then inspects the item and asks the
    now-public `CredentialEffectInterpreter.unfit` whether it is the credential. The same code path
    the install would have used is reused, so the briefing, the length check and the dialog are
    unchanged.
  - An item `PRESENT` before this review is skipped, so 07b never overwrites or deletes somebody
    else's value. `_entered` (raw reference → `CredentialReference`) holds only what this review
    stored. References only: no value is held.
  - A cancelled prompt, a value still unfit, or a refused prepare deletes every item the row stored
    (`_forget_entered`), and `SECRET_ASKED` carries `accepted=False`.
  - After a stored row the install is prepared again from `_install_command`, the command the held
    review was prepared from. `SECRET_ASKED` carries the new `semantic_identity`,
    `selection_identity` and `review_digest`, and the reducer moves the session to them. The
    alternative, excluding 07b's items from the preflight comparison, would weaken the stale-review
    check for every other credential.
  - `_install_secrets` keeps an entered reference as not configured, so its row stays on 07b and can
    be entered again.
  - The install passes no prompted references and no handover. Every secret not entered is stored
    as `AART_NOT_SET` (`skipped_secrets_as_placeholders=True`). On `Err` the entered items are
    deleted; on `Ok` they are released to the installation (§208 removes them with it).
  - `discard_secrets` (called when the session leaves the review's screens or exits) deletes the
    entered items. Set later no longer discards anything: what was entered is kept, and the rest is
    stored as the placeholder.
  - Legend: `Enter value` / `Enter again`. Row state: `stored` / `not set`. Ready says the values
    were stored on the previous screen.
  - The CLI's `consume install` keeps §201: the store asks during the transaction.
- **Evidence.** `tests/install_credentials_test.py` (`EnteredOn07bE2ETest`, 10 end-to-end runs on
  both backends, and the reducer tests) and `tests/credential_terminal_handover_test.py` (the
  install lends the terminal to nobody; a failed install deletes what 07b entered).

## D-496 — Uninstall deletes the credentials of the installations it removes (CP-46)

Product Specification §208, INV-313. Amends INV-185.

- **What was asked.** The owner wanted an uninstall to take its credentials with it, rather than
  leave items in the Keychain that no installation owns.
- **Choices.**
  - The machinery existed: `plan_removal(..., delete_credentials=True)` adds a `DeleteCredential`
    component per receipt reference, and `configured_uninstall_action` already builds a
    `CredentialEffectInterpreter` for deletions. `prepare_configured_uninstall` loses its
    `delete_credentials` keyword and passes `not retained` per record. A record a Collection
    removal narrows converges on its installed state and plans no deletion.
  - Both callers (TUI `_prepare_uninstall`, CLI `consume uninstall`) therefore delete.
    No flag to keep them was added: each item belongs to that installation only (D-334), so there
    is nobody to keep it for. A machine with no adapter for the receipt's provider refuses the
    uninstall by name, as any credential mutation does; any receipt with credentials was written
    where that provider existed.
  - The CLI review replaces `"credentials": "retained"` with `"credentials": {"deleted": [...]}`
    (`ARTIFACT: INPUT`, from the `DeleteCredential` effects matched to the receipts), with no
    compatibility kept. The TUI review already lists `credential:INPUT` among the components.
  - The lower-level `removal_state_from_receipt` keeps its `False` default; its other callers are
    reconciliation tests.
- **Evidence.** `tests/install_credentials_test.py` (`UninstallDeletesTheInstallationsCredentialsE2ETest`:
  uninstalling opencode's installation deletes its item and keeps tabnine's; placeholders leave too)
  and `tests/credential_contract_migration_e2e_test.py` (`RemovalDeletesCredentialsTest`: the
  review JSON and text, `consume uninstall --yes` empties the store, every receipt reference planned,
  a narrowed record plans none).

## D-497 — Scope is chosen before configuration and credentials (CP-46)

Product Specification §209. Amends the order of §172.1.

- **What was asked.** The owner asked for scope before configuration and credentials during an
  install.
- **Choices.**
  - `install_flow_screens` and `_NAVIGATION` put 07a before 07: 05 → 07a → 07 → 07b → Ready.
    `REQUIRED_INPUTS` no longer leads to `INSTALL_SCOPE`; `INSTALL_SCOPE` may lead to it.
  - 07a needs no plan. `LocalConsumerActions._prepare_install` returns the form with
    `install_scope_offers` (the pairs' scope-matrix rows, already computed by `_pair_scope_offers`
    before preparation) and the event carries `pair_scopes`, so 07a marks each pair's starting
    scope. `ConsumerScreens.install_scope_offers` is drawn when no plan exists.
  - A scope chosen on 07a before the form sends the usual `PREPARE_ACTION`; the reducer now takes a
    form event on 07a, keeping what was typed into fields that are asked again (by row).
  - Entering 07 from 07a opens the form (`config_form_active`), as from 05.
  - `tui_consumer._after_harnesses` replaces `_after_configuration`: 07a while a scope choice
    exists, then 07 while inputs are unanswered, then 07b or Ready; once 07 was submitted, straight
    to 07b or Ready. `_after_inputs` in the adapter no longer leads to 07a.
  - `harness_column` resets to 0 when 07a is entered. It used to carry 05's harness column into
    07a's scope columns, which the new order made visible on every install.
- **Evidence.** `tests/install_credentials_test.py` `ScopeComesBeforeConfigurationE2ETest` (both
  backends): the screens come in the order 05, 07a, 07, 07b with each pair marked on 07a; a scope
  chosen before the form is where the credentials are entered; what was typed survives going back
  to 07a and choosing another scope.

## D-498 — Installed shows what an agent here reaches, and `a` shows every project (CP-46)

Product Specification §210, INV-315.

- **What was asked.** The owner asked for Installed, by default, to show the artifacts an agent
  can use in the current context (the user's and this project's), with a toggle to show every
  project's. The message was cut off after that; this is the reading reported to them.
- **Choices.**
  - `consumer_views.reached_from(view, project_root)` is the rule: anything but a project
    installation is reached, and a project installation only from its own root. An empty project
    root or an unnamed scope hides nothing, so nothing that cannot be placed disappears.
  - `ConsumerScreens.project_root` carries `host.project_root` from `LocalConsumerActions.source`.
    `reached` and `collections_reached` give Installed's and Updates' rows. The machine is still
    read whole; only what is listed narrows, so `a` needs no new read.
  - `ConsumerUiState.installed_everywhere` and `TOGGLE_EVERYWHERE` follow `d`'s pattern: two
    bindings on `a`, `All projects` and `This project`, only the one that changes something on.
    The shell re-reads rows after the toggle.
  - The view status says how many are left out, and on Updates only updates are counted.
  - `screens_from` recounts Home's installed/ready/update/attention from the reached
    installations, so Home and the default Installed agree.
  - Marketplace is unchanged: it lists offers. Doctor and Credentials and variables are left for
    B-243 so this step stays the list the owner named.
- **Evidence.** `tests/installed_reach_test.py`: Hypothesis over scope, root and project for
  `reached_from`; rows, status and legend before and after `a` on Installed and Updates; a
  Collection whose members are all elsewhere; a real install with one installation to the user and
  one to the project, then Installed opened from another project lists the user's only, `a` lists
  both, and Home counts one.

## D-499 — A newer aart-cli that a Registry runs is announced, with the route its `.aart-cli-source` names (CP-47)

Product Specification §211, INV-316, INV-317.

- **What was asked.** The owner asked for the person to be told when the Registry runs a newer
  aart-cli, and how to upgrade it. Asked which route, they chose a file committed in the Registry
  that says how its organisation supplies aart-cli, in the names of the CI's own variables, so the
  commands follow the default Registry's way (Nexus gives pip, pipx or uv; a clone gives an
  editable checkout) and not `gh release download`, which does not work in every Enterprise.
- **Choices.**
  - The pin stays `.aart-cli-version`, one line, because the CI reads it with `tr -d`. The route
    is a second file, `.aart-cli-source`, `NAME=value` lines with the CI variable names. The CI
    and its variables are unchanged; a Registry whose maintainers keep both in step says the same
    thing twice, and B-244/B-245 track generating and reading the file.
  - The governing pin is the baked default Registry's when it is connected and readable, else the
    highest, ties by alias. The default Registry is the deployment's own statement of which
    aart-cli it runs, so a side Registry's newer pin does not override it.
  - The route order is the CI step's: package (index defaults to pypi.org/simple) → wheel → runner
    path → Git (`AART_CLI_TOOL_URL`, else `AART_CLI_REPOSITORY` on the Registry's own host) at
    `v<pin>`. An SCP-style origin gives `git+ssh://` for pip, pipx and uv.
  - The whole file is refused on one bad line, a quoted value, a control character, an address
    with a password, or an `http(s)` address with a user name. The reason never repeats the value.
  - The installer is read from the file pipx (`pipx_metadata.json`) or uv (`uv-receipt.toml`)
    leaves at the root of `sys.prefix`, then from the default paths (`/pipx/venvs/aart-cli`,
    `/uv/tools/aart-cli`), else pip with `sys.executable`. The lab found the path alone wrong:
    `PIPX_HOME` put pipx's environment at `…/home/venvs/aart-cli`, which read as pip. A Git checkout two levels above the package (`.git` and
    `pyproject.toml`) is an editable install and is moved with `git -C … fetch --tags` and
    `checkout v<pin>`, whatever the file says. uv gets `--default-index`, its current name.
  - Reading: `io/aart_cli_pins.py` reads only the two files from each enabled Registry's current
    snapshot through its pointer, without reading and hashing the whole tree, since every `consume`
    command asks. Any defect is `None`.
  - Saying: the TUI reads it with the offers (`ConsumerOffers.aart_cli_update`), so a sync re-reads
    it; Home's line, the entry's badge and the footer come from `DashboardView.aart_cli_available`.
    The new screen `30-aart-cli-update` is Home's last entry, after Maintainer and Author, so every
    entry above keeps its place. Its guidance is the screen's status; it has no rows.
  - The CLI says it after a `consume` command, on stderr. `aart-cli upgrade --how` joins
    `--wheel`/`--source-checkout` in the required group and runs nothing; `UpgradePlan` stays
    index-free. `aart-cli --version` is unchanged.
- **Evidence.** `tests/aart_cli_update_test.py` (Hypothesis for the governing pin against an
  oracle, for every accepted file and for one bad line refusing it; each route per installer),
  `tests/aart_cli_pins_e2e_test.py` (a real published snapshot; stderr on `consume list --json`
  with stdout still JSON; `upgrade --how` runs no subprocess), `tests/aart_cli_update_screen_test.py`
  (Home line, badge, footer, screen).

## D-500 — Activity in SQLite, and which artifacts are used, per harness (CP-48)

Product Specification §212, INV-318–INV-321.

- **What was asked.** During CP-47 the owner asked, in the same PR, for Activity to record artifact
  use (skills and MCPs) per harness with a ranking, beside install, update and uninstall, kept in
  SQLite instead of JSON files, in preparation for a telemetry server. Asked, they chose: consent
  per harness, hooks at user level; every event its own row; the hook belongs to the Settings
  toggle, not to the Marketplace; recorded data can be deleted. Then: on by default only in the
  default harness, opencode; Claude Code opt-in; Tabnine has no hooks. Later: with many agents and
  subagents it must be robust.
- **Choices.**
  - `sqlite3` is in the standard library, so the runtime still has no dependency. One file,
    `state/activity.sqlite3`, two tables (`action`, `artifact_use`), `PRAGMA user_version` 1. It is
    pre-created 0600 with `os.open` because SQLite would honour the umask. Old JSON action files are
    not read or migrated (§169, no-backcompat).
  - Concurrency. CP-48's first form ran `PRAGMA journal_mode=WAL` before taking the lock, and
    under four racing writers it failed with "database is locked" at once: SQLite does not apply the
    busy timeout to a journal-mode change. Now the schema is created under `BEGIN IMMEDIATE`, which
    waits (5 s), and WAL is switched on afterwards only when the journal is not WAL yet, ignoring a
    busy answer, since the rollback journal is just as correct and a later writer switches it.
    Measured: 64 processes × 100 writes and 3 × 100 concurrent real hook processes on a new home lost
    nothing; the slowest write was 0.25 s.
  - The hook is `python -I <site-packages>/aart_cli/io/usage_hook.py <harness> <home>`, with the
    running `sys.executable`, so a project's modules cannot shadow anything and no `PATH` lookup is
    made. It imports only the domain and the store. It always exits 0 and prints nothing.
  - Claude Code: a `PreToolUse` entry, matcher `Skill|mcp__.*`, `async: true`, `timeout: 30`,
    appended after the person's own entries and recognised by its script path, so a moved aart-cli
    replaces it. opencode: a plugin file marked by its first line, spawning the hook detached with
    `{tool, skill, directory}` only.
  - Only the TUI puts the default harness's hook in place at start (superseded by D-516), and only when
    `~/.config/opencode` exists; the CLI does not, so scripts never change a harness's configuration
    unasked (B-249).
  - Activity reads the newest `ACTIVITY_WINDOW = 500` actions.
  - Tabnine is refused although `profiles/builtin.py` (D-420) models `hooks.BeforeTool` for it: the
    owner says it has no hook mechanism, and no live Tabnine is available here to show otherwise
    (B-246).
- **Evidence.** `tests/artifact_usage_test.py`, `tests/activity_store_test.py`,
  `tests/usage_hooks_e2e_test.py`, `tests/artifact_usage_screens_test.py`; live opencode 1.18.29 and
  Claude Code 2.1.312 runs recorded in `docs/refactor/slices/CP-48-activity-and-artifact-usage.md`.

## D-501 — `consume mcp test` reads `ALIAS/KIND/NAME[@VERSION]` as `consume inputs` does (CP-49)

Product Specification §170.1 ("exact selector syntax follows the repository's existing
origin/installation selection conventions").

- **What was reported.** `consume mcp test company/mcp/azure-data --harness opencode --scope user`
  failed with `names no installed MCP target`, while `consume inputs list` took the same selector
  and `@1.0.0` or the full installation key worked. `select_installed_mcps` compared the selector
  only with `ALIAS/KIND/NAME@VERSION` and the installation key.
- **Choices.**
  - A selector names an installation when it is its coordinate, its coordinate without the
    version, or its installation key: `select_installations` in `consume inputs` reads the same two
    coordinate forms. The artifact is named whole, never by prefix, and the alias stays required,
    because local and remote aliases are separate installations (§169).
  - A version, when given, must be the installed one (§170.1: an older or changed installation
    cannot supply the evidence for a named version). That miss names the installed versions of the
    same artifact in the requested scope and harnesses: `did you mean …@1.0.0?`.
  - The report asked for a clear error when several versions match. One installation identity
    holds one version, so within one harness nothing is ambiguous; across requested harnesses the
    bare form selects the artifact in each, as `--all` and the versioned form already did.
- **Evidence.** `tests/mcp_smoke_selection_test.py` (Hypothesis: every form selects what the
  installation key selects; the artifact named whole; another version refused with the hint);
  mutations in `docs/refactor/slices/CP-49-mcp-test-selector.md`.

## D-502 — Which harnesses record artifact usage without asking is baked from a release variable (CP-48)

Product Specification §212, INV-319. Supersedes the part of D-500 that made opencode the built-in
default.

- **What was asked.** Before the PR, the owner asked that the harnesses whose usage hook is put in
  place without asking be set by a GitHub repository variable, a list of harness names matching
  aart-cli's built-in list, and, asked what unset means, chose: unset records nowhere without
  asking; `none` the same.
- **Choices.**
  - `AART_CLI_DEFAULT_USAGE_HARNESSES`, stamped by `scripts/inject_default_usage.py` into
    `aart_cli/_default_usage.py` exactly as the default Registry is (D-309, D-373): the source tree
    holds an empty value, the release action runs the injector, `release.py` discovers it for the
    digest build, and the receipt records `default_usage_harnesses`.
  - The names must be harnesses that can record (`USAGE_HARNESSES`: claude, opencode), not every
    built-in harness: Tabnine is built in but has no hooks, so naming it would promise what no
    hook can do. An unknown, empty or repeated name fails the release. Spaces around a name are the
    shell's; `none` is any case. Empty is `none`, because Actions cannot tell unset from empty.
  - `domain.artifact_usage.parse_usage_harnesses` is the one reader, used by the injector and at
    run time by `configuration.seed.baked_usage_harnesses`, which reads the module when asked so
    the stamp counts. A baked value it cannot read records nowhere: recording without asking is
    never the fallback.
  - `ConsumerSettings.recorded_usage` is the person's choice once made, else the baked list. The
    constant `USAGE_DEFAULT_HARNESSES` is gone.
  - This repository publishes the public build and leaves the variable unset, so the public wheel
    records nowhere until a harness is turned on; an organisation's fork that wants D-500's
    behaviour sets `opencode`.
- **Evidence.** `tests/release_default_usage_injection_test.py` (Hypothesis: every list of
  recording harnesses reads back, any other name anywhere is refused; unset and `none` render the
  committed module byte for byte; a refused value writes nothing; the workflow passes the variable
  to both release jobs; the receipt), `tests/artifact_usage_screens_test.py` (unbaked: every row
  off and nothing hooked at start; baked `opencode`: hooked at start, Claude not). Mutations N1–N7
  in the CP-48 slice.

## D-503 — Telemetry: an outbox in SQLite, one sender on activity, off until a person turns it on (CP-50)

Product Specification §213, INV-322–INV-328. Supersedes §212's "Local only" where telemetry is on,
and resolves B-251.

- **What was asked.** After 0.21.0 the owner asked for a new CP and a telemetry server "as the
  spec says", with an implementation brief: stdlib only in the client, local SQLite as the outbox,
  one HTTP sender inside aart-cli, no LaunchAgent, daemon or event-count threshold; on each event
  check whether 600 s have passed since the last success (or there never was one) and whether
  `next_retry_at` has passed, then start a detached sync; under a `flock`, send batches over HTTPS,
  mark only acknowledged ids; back off 1/2/5/10/30 minutes with jitter; 401/403 is no retry loop;
  400/422 isolates the bad events; `maybe-sync`, `sync`, `status`, enable/disable; never prompts,
  arguments, paths or secrets; acceptance tests 1–10; measure the hook's cost.
- **Choices.**
  - **Off by default, and a baked address only offers.** The brief names no consent model. Sending
    what a person does to a server is a new disclosure beyond §212's local recording, so the
    conservative choice is an explicit `consume telemetry enable`. `AART_CLI_TELEMETRY_ENDPOINT`
    (a release variable, stamped by `scripts/inject_default_telemetry.py` as D-309 and D-502 stamp
    theirs) only supplies the default address. Whether an organisation's build should start on is
    the owner's question, recorded as B-256.
  - **The outbox is its own database**, `state/telemetry.sqlite3`, not a table in the Activity
    database: turning telemetry off with `--forget` deletes one file, and the Activity schema
    (INV-321) is untouched. Events are inserted with `INSERT … SELECT … WHERE enabled`, so a row
    recorded while off cannot exist (INV-322). Uses are kept raw (harness, kind, name) and resolved
    against the installations only when sent, so a use is sent as the artifact aart-cli installed
    (kind, name, version) and a use nothing installed answers to is marked `skipped`, never sent.
  - **Lifecycle events come from the receipt** an action records: each member that completed (or
    completed with attention) in an install, update/downgrade or uninstall. A repair is no event.
  - **Due is a pure function** (`sync_due`): something waits, not paused, the backoff passed, and
    never a success or 600 s since it; `consume telemetry sync` drops only the interval, and
    `--force` also the backoff and pause. No count threshold anywhere.
  - **The sender** is `python -I -c <bootstrap> <package root> <home>` with the running
    interpreter, `start_new_session=True`, stdio to `/dev/null`: the current directory (a project)
    is never on the import path, and the hook does not wait. A non-blocking `flock` on
    `state/telemetry.lock` admits one; it re-checks under the lock. No transaction is open during a
    request. Limits: 100 events a request, 20 requests or 60 s a run, 10 s timeout, 1 MiB answer.
  - **Answers.** `200` marks only the acknowledged ids that were sent (an acknowledgement naming
    none is treated as no answer); `422` naming events marks those rejected; `400`/`413`/`422`
    naming none halves the batch down to one event, which is then rejected; `401`/`403` pauses for
    an hour; anything else backs off 1, 2, 5, 10, 30 minutes plus up to 20% jitter.
  - **The address** is parsed once (`parse_telemetry_endpoint`): `https://`, or `http://` to
    loopback only; no user, password, query or fragment, so no credential can ride in it; the
    error never repeats the address. Loopback is never sent through an environment proxy.
  - **Measured hook cost** (macOS, 15 runs each, median): 55 ms with telemetry never turned on (one
    `stat` more than CP-48), 77 ms with it on and not due. The hook stays `async` in Claude Code
    and detached in opencode, so the harness does not wait for either.
- **Evidence.** `tests/telemetry_domain_test.py`, `tests/telemetry_sync_test.py` (the brief's
  scenarios 1–9 on a fixed clock and a fake server, the real hook and the detached process against
  a loopback HTTP server), `tests/telemetry_cli_test.py`,
  `tests/release_default_telemetry_injection_test.py`; targeted mutations in
  `docs/refactor/slices/CP-50-telemetry.md`.

## D-504 — The telemetry server is its own repository, sharing only a copied contract (CP-50)

Product Specification §213.

- **Its name.** `aart-cli-telemetry-server`, Python package `aart_cli_telemetry_server`, variables
  `AART_CLI_TELEMETRY_*`: the owner's choice ("w sumie to możesz je nazwać
  aart-cli-telemetry-server", 2026-10-29), matching `aart-cli` / `aart_cli`.

- **What was asked.** "stworzysz nowe [repo] z serwerem do telemetrii tak jak mówi specka"; the
  brief: a separate repository, FastAPI, SQLite in WAL, a Chart.js dashboard, `/healthz`,
  `/dashboard`, `/api/v1/stats/*`; local end to end first, AKS later. During the work the owner
  added: the same quality gates as aart-cli (tach, mypy, ruff, unit tests, Hypothesis), written
  functionally with `returns`, ORMs and pydantic allowed since the server may have dependencies,
  and the database abstracted as a functional core with an imperative shell, because it may move
  to PostgreSQL.
- **Choices.**
  - `M1F1/aart-cli-telemetry-server`. aart-cli's zero-runtime-dependency invariant does not reach it.
  - **One contract, two byte-identical copies**: `docs/telemetry-api-v1.md` and
    `contract/telemetry-api-v1.examples.json`. Each repository pins both files' SHA-256 in a test,
    so changing the contract is a change to both in step. Neither repository imports the other.
  - **Layers**: `domain` (the contract as strict pydantic models, events, and the dashboard's
    counts as pure functions), `application` (use cases against an `EventRepository` port and a
    clock, answering with `returns` `Result`/`IOResult`), `adapters` (`SqlEventRepository` on
    SQLAlchemy Core; `InMemoryEventRepository`), `web` (FastAPI), `effects` (the one module that
    imports `returns.unsafe`), and `cli`/`asgi` as composition roots. `tach` holds the edges;
    a test holds which third-party libraries each core layer imports.
  - **SQLAlchemy Core, not the ORM**: rows are values, the domain owns its dataclasses, and the
    same statements run on SQLite and PostgreSQL (`ON CONFLICT DO NOTHING` from the dialect, naive
    UTC moments, a stored UTC day instead of a dialect's date function, `CASE` sums instead of
    boolean sums). The pure definitions in `domain/stats.py` are the oracle: a property test holds
    every repository's aggregates equal to them over generated histories; CI runs it on
    PostgreSQL 16 as well.
  - **Schema version** is a `schema_info` row (portable), not `PRAGMA user_version`; a database
    not created by the server, or at another version, is refused and left byte for byte. Alembic
    can come with the first schema change (B-257).
- **Evidence.** The server repository's `make quality` (ruff, mypy strict with the pydantic and
  returns plugins, tach, tests under 95% branch coverage) and `tests/test_e2e_aart_cli.py`, run here
  against this branch's aart-cli.

## D-505 — A build that names a telemetry server starts with it on, and turning it on sends Activity's history (CP-50)

Product Specification §213, INV-322. Supersedes D-503's "off until a person turns it on" for a build
that bakes `AART_CLI_TELEMETRY_ENDPOINT`.

- **What was asked.** Reviewing CP-50 the owner said the address is a repository variable so that an
  enterprise fork chooses its server, unset sends nothing, and setting it at a release sends what has
  accumulated locally. Asked, they chose: a build with an address starts with telemetry on (as
  `AART_CLI_DEFAULT_USAGE_HARNESSES` records without asking, D-502), and turning it on sends the whole
  Activity history.
- **When the build turns it on.** At the first `aart-cli` terminal session or `consume` command of a
  home where nobody decided yet -- the outbox does not exist. Not for `consume telemetry …`, so a
  person whose first command is `disable` is never sent anything, and not under `--offline`. The
  outbox is created inside one `BEGIN IMMEDIATE` that also checks nobody decided, so two first
  commands at once turn it on once. It is said once, on stderr or before the TUI's screen.
- **The decision is kept.** `disable` on a home where nobody decided creates the outbox turned off,
  and `--forget` deletes the events, the sync state and the installation id but keeps the row that
  says off. Deleting the file, as D-503 did, would let the next start turn telemetry on again.
- **One event id per Activity record.** `uuid5` of a random history key (kept in the outbox, never
  sent, kept by `--forget`) and the record's row (`action-12` with the artifact's index, `use-7`).
  The live path and the history compute the same id, the outbox inserts `OR IGNORE`, and the server
  keeps the first copy of an id, so nothing is counted twice however often the history is queued.
  The project is not part of the id: a hash of a path is a path to anyone who can guess it.
- **History is read from Activity, not kept twice.** Turning on reads every action and use row and
  queues them in one transaction. An action Activity cannot decode is skipped rather than failing
  the command that turned telemetry on: telemetry never fails what triggered it.
- **Backfill drains at the ordinary pace.** 2000 events a run, a run when due; a large history takes
  several runs. Not raised for history: the limits protect the server, and a backlog is not urgent.

## D-506 — A plugin's skills are installed with it, and their uses are the plugin's (CP-51)

Product Specification §214, INV-329, INV-331, INV-332. Amends §171.5 and the attribution of §212 and §213.

- **What was asked.** After 0.22.0 the owner tried superpowers in opencode. Activity recorded its
  skills as "not installed by aart-cli", and telemetry skipped them. They asked that installing a
  plugin work like a Collection, so what it carries is installed by aart-cli and visible in
  telemetry.
- **Why the members stay in the plugin's tree.** Splitting a plugin into a module and separate skill
  artifacts was rejected:
  - superpowers' module adds its own `skills/` directory to opencode's configuration, so a second
    copy in `.opencode/skills/` loads every skill twice (opencode warns "duplicate skill name");
  - an installed skill takes §169.7's installed name, which the plugin's own text does not know;
  - the module reads `using-superpowers/SKILL.md` from its tree, so the skills cannot be left out of
    it either.

  The members are therefore recorded, not placed. They have no lifecycle of their own and share
  the plugin's health.
- **What a member is.** It is a directory below the payload root holding a `SKILL.md`, named by the
  directory, because skill discovery requires a name matching the parent directory (§169.7, the
  `skill_projection` note). Frontmatter is not parsed. A `SKILL.md` at the payload root is no member,
  since it has no directory name. A name two directories share is left out rather than refusing the
  plugin: refusing would turn an attribution question into a failed install, and the harness picks
  one of the two anyway.
- **Read from the package at install.** `package_plugin` reads the members off the package, which
  is the digest-pinned payload the Registry approved, so no Registry or Marketplace record changes.
  A plugin installed before this has no members recorded until it is updated or reinstalled. No
  migration is written, as allowed under CP-26.
- **Telemetry stays on contract version 1.** The contract accepts no other field, and an optional
  `plugin` field would be version 2. `artifact_id` allows `:`, so a member is sent as
  `<plugin>:<member>` with `artifact_type` `skill`, the way Claude Code names a plugin's skills.
  Neither the contract, its digests nor the server change. Installs, updates and removals stay one
  event per plugin: the action's receipt names artifacts, not the payload's contents, and replaying
  Activity's history (D-505) must give the same events as the live path.
- **Counted on the plugin's row, not given rows.** A Collection's members are rows under it in
  Installed, and each is an installation with its own actions. A plugin's member has none, so a
  row for it would carry update, repair and uninstall that could only act on the plugin. The row
  says `(N skills)`, and Details and `consume status` name them.
- **Attribution by name, as for every skill.** opencode's hook gives the skill's name, not its
  directory. A skill of the person's own with a member's name is therefore attributed to the plugin.
  Telling them apart from `tool.execute.after`'s `metadata.dir` is backlog (B-260).

## D-507 — An update keeps the configuration its installation holds, and screen 16 asks what is new (CP-52)

Product Specification §38, §161, INV-196. Found by the owner: an update of an installed MCP
refused with "required installation inputs are unanswered" though its configuration file held
every value; `--set-later` wrote `AART_NOT_SET` over them; the TUI's `i` on 15 returned to 15.

- **Where a held value comes from.** The configuration file the installation's own receipt records
  for its own harness, read only while its digest is the one recorded. A file edited outside
  aart-cli is no longer the one aart-cli wrote, so it gives nothing and the update asks. Nothing is
  read from another installation, harness, scope, root or Registry alias (§169.3, D-334).
- **What is kept.** A config input the new version still declares, whose value the new version's
  validation accepts. `AART_NOT_SET` is no value. A credential is never read here: the store keeps
  it under the same owner and nothing asks for it again.
- **Precedence.** A flag (or a value typed on 16), then the held value, then the declared default,
  then, with `--set-later`, the placeholder. Neither a default nor the placeholder replaces a held
  value.
- **Screen 16 reuses 07's form.** When something is still needed, 16 opens the Required Inputs form
  (Set later, one field per value, Continue); Continue prepares the same update with the answers and
  16 shows its review. Optional fields start from the held value. A held optional value cannot be
  cleared through this form; `consume inputs set` (or Credentials and variables) changes it.
- **Repair** asks nothing: its receipt is its whole input (`configured_repair_action`), so it has no
  values to lose.

## D-508 — Telemetry sends uses of tools aart-cli did not install, unless the build or the person says not (CP-52)

Product Specification §213, INV-323, INV-330. Supersedes D-503's "a use nothing installed answers
to is marked `skipped`, never sent" for a build and a person who have not said otherwise. The
owner's request (B-263), 2026-10-30: such uses are sent by default while telemetry is on; a
repository variable decides that before a release; a person can change it in Settings at any time.

- **The event.** `unmanaged.used`, from `claude_hook` or `opencode_plugin`, with no
  `artifact_version`. `artifact_id` is the name the harness used: a skill's name, a Claude Code MCP
  server's name, or opencode's whole tool name (opencode does not say where its server name ends).
  `artifact_type` is `skill` or `mcp`. A name the contract's pattern cannot carry is not sent. A use
  an installed artifact answers to is always `artifact.used`, never this.
- **Contract v1, amended in place.** A new event type is added to v1 rather than a v2: a server
  without it answers 422 naming those events; the client marks them `rejected` and the rest of the
  batch is stored. Both repositories carry the same document and examples (new digests).
- **The build's default.** `AART_CLI_TELEMETRY_UNMANAGED_USES`, a repository variable read by the
  release: unset, empty, `on` or `true` sends them; `off` or `false` does not; anything else fails
  the release before a wheel exists. Stamped into `aart_cli/_default_telemetry.py` beside the
  address and recorded in the release receipt (`default_telemetry_unmanaged_uses`). A value the
  installed module carries that aart-cli would refuse sends none: sending what nobody chose is
  never the fallback.
- **The person's choice.** `ConsumerSettings.telemetry_unmanaged`, absent until chosen (`None`
  means the build decides). Settings shows it under "Telemetry" as "Uses of tools aart-cli did not
  install: sent/not sent"; Enter flips what is in effect. `aart-cli consume telemetry unmanaged
  on|off` keeps the same choice; `status` says whether they are sent and whose choice that is.
- **Read when sending.** The sender reads Settings on each run, so turning it off marks every such
  use still waiting `skipped`; Settings aart-cli cannot read send none. Uses Activity already held
  when telemetry was turned on are sent too, under the same rule.
- **Disclosure.** Turning telemetry on says, when they are sent, that each use of a skill or MCP it
  did not install is sent by name, and how to stop it. Telemetry itself still starts off unless the
  build carries an address (D-505).
- **The server** counts them apart: `Summary.unmanaged_uses` is never part of `uses`;
  `GET /api/v1/stats/top-unmanaged` ranks them; the dashboard shows them in their own table
  (aart-cli-telemetry-server, branch `feat/unmanaged-uses`).

## D-509 — Failures aart-cli meets are journaled, reportable, and sent unless the build or the person says not (CP-53)

Product Specification §215, INV-333–INV-336; amends §213's "What is sent". The owner's request,
2026-11-02, after 0.23.0: error states, errors and terminations are to be known before a GitHub
issue, precisely enough to write the patch. Approved with the defaults below ("dawaj podoba mi sie
plan").

- **Kinds and places.** `crash` (an exception no handler took), `error` (a nonzero exit, or a
  terminal action that stopped), `interrupted` (Ctrl+C). The place is the command's own words: the
  command and the values of its subparser destinations joined by `.` (`consume.update`,
  `maintain.candidate.list`), `tui`, `tui.<action>`, `usage-hook`, `telemetry-sync`. Never an
  argument. argparse's own usage errors (exit 2 before a command runs) are not recorded: they are
  the person's typing, not aart-cli's defect.
- **Only fields of a fixed shape, never free text.** The type name (qualified by its module unless
  it is builtins; a type whose name the pattern cannot carry, such as a local class, is
  `Exception`), the frames inside the `aart_cli` package as `module:function:line` (innermost last,
  at most 30; the package is found by path, so any other frame is dropped), at most 10 distinct
  diagnostic codes, the exit code, Python's version and `darwin`/`linux`/`other`. Each field is
  matched whole against its contract pattern and dropped, never cut, when it does not match. No
  message is ever read: a redaction of free text is never complete. Chained exceptions
  (`__cause__`/`__context__`) are not followed (B-267).
- **Fingerprint.** The first 16 hex digits of the SHA-256 of the compact JSON
  `[kind, place, exception or "", frames without :line, diagnostics]`. Line numbers, the exit code
  and the versions are left out so the same defect groups across releases; the server checks it.
- **Diagnostic codes.** Commands report codes through their `_emit_error` (marketplace, registry,
  source, candidate, doctor); each calls `failure_journal.note_diagnostics`, which appends to a
  `ContextVar` list that `cli.main` opens with `noting()`. Outside `noting()` it does nothing, so
  the TUI and tests that call commands directly are unaffected. Commands with their own `_failure`
  (telemetry, usage, report) report no codes: their failure is the message they print.
- **A journal of its own, not the outbox.** `state/failures.sqlite3`, schema version 1, created
  0600 like the outbox (`telemetry_store.open_versioned`, extracted for both), keeps every failure
  whether telemetry is on or not, the newest 500, each with a random uuid4 event id, its contract
  moment, the aart-cli version that recorded it and waiting/sent/rejected/skipped. Keeping it apart
  leaves the outbox's schema and its "recorded only while on" rule unchanged, and gives
  `consume report` something to read on a machine where telemetry never ran.
- **Recording never changes what failed (INV-335).** `record_failure` never raises and never
  writes to a stream; `cli.main` records after the command returned or while re-raising its
  exception unchanged; the TUI records after drawing its internal-failure report; the hook and the
  sender record inside their existing `except`, each wrapped again so even an import failure stays
  silent. After recording, the CLI, TUI and hook start a due synchronisation (`maybe_sync`); the
  sender's own crash is recorded with `sync=False` and waits for the next one. The home is the one
  every command resolves (`resolve_config_paths(...).data_root`), so `AART_CLI_HOME` applies.
- **Sending.** The sender, after the outbox, reads waiting journal rows oldest first and sends them
  as `aart_cli.failed` from `aart_cli`, `artifact_type` the kind, `artifact_id` the place, no
  version, and the `failure` object. Each batch holds rows of one aart-cli version and has it as
  `client_version`, so the server attributes a failure to the release that had it even when it is
  sent by a later one. A row that no longer reads back as a failure is skipped. The outbox's and the
  journal's waiting rows together decide whether a synchronisation is due. Budget, splitting,
  backoff and acknowledgement are the outbox's (`_Run`).
- **Choice.** `AART_CLI_TELEMETRY_ERRORS` (unset/empty/on/true sends; off/false does not; anything
  else fails the release), stamped as `_default_telemetry.ERRORS` and recorded in the release
  receipt (`default_telemetry_errors`); `ConsumerSettings.telemetry_errors` (`None` until chosen,
  stored as `telemetry_failures`), Settings row `telemetry-errors` under Telemetry, "Failures
  aart-cli met: sent/not sent"; `consume telemetry errors on|off`. Read at send time: off marks
  what waits skipped. While telemetry is off nothing is skipped; it waits, and is sent when
  telemetry is turned on, like Activity's history (D-505).
- **Status.** `consume telemetry status` says whether failures are sent and whose choice; `--json`
  adds `errors: {sent, chosen}` and `journal: {waiting, sent, rejected, skipped}`. (`failures`
  was already the count of failed synchronisations and keeps that meaning.)
- **Forget.** `consume telemetry disable --forget` deletes the journal's rows too: forgetting is
  "what waits and what was sent", and a failure journaled here is both.
- **Tests never write the real home.** `tests/conftest.py` replaces
  `commands.report.record_in_application_home` with a no-op unless the module sets
  `RECORDS_FAILURES = True`; such a module gives every command a temporary `HOME` and
  `AART_CLI_HOME`.
- **The server** (`aart-cli-telemetry-server`, branch `feat/error-reports`) stores failures in their
  own table, checks the fingerprint and serves `GET /api/v1/stats/failures`; the dashboard shows
  them grouped by fingerprint.

## D-510 — A key that ends in a credential word, assigned a value, is a credential's shape

- **Evidence.** An organisation's push protection refused a copy of aart-cli-telemetry-server for
  `API_TOKEN=` followed by a made-up value in a test's environment file. Its secret shape check,
  ported from this repository's, had passed it: `\bTOKEN` does not match after `_`, which is a word
  character, so no key that *ends* in a credential word (`API_TOKEN`, `api_token`,
  `client_secret`) was seen. The same scanner let through a quoted constant,
  `PASSWORD = "…"`, in that repository's history.
- **Choice.** `scripts/secret_shape_check.py`'s unquoted rule (a key word assigned a value inside a
  string) also matches a key word that follows an underscore. A key word that goes on, as in
  `…_PASSWORD_SECRET_NAME`, still names where a secret is kept and passes; placeholders still pass.
  The quoted rule is unchanged: widening it would flag product constants such as
  `ConsumerUiEventKind.REQUEST_SECRET = "request-secret"` for a shape the scanner was seen to
  accept.
- **Fixtures.** The five literals the wider rule found (`tests/setup_review_test.py`,
  `tests/setup_render_test.py`) are assembled through `tests/credential_fixtures.py`.
- **Tests.** `tests/secret_shape_check_test.py`; the scan of one line is `_scan_text`, so the rule is
  tested without files. Mutation: back to `\b` only fails four cases.

## D-511 — Automation says so, and the server counts it apart from people (CP-54)

- **Evidence.** The owner asked to tell automata from real users. A CI job runs aart-cli in a fresh
  environment, draws a new installation id each time, and so read as a new person on the dashboard.
- **Choice.** The request gains an optional envelope field in contract version 1, `automated`,
  `true` or `false`. aart-cli sends `"automated": true` only when it runs as automation and omits
  the field otherwise, so a person's request is byte-for-byte what an older server accepts; an older
  server refuses only automation's requests (`422`, split down to single events, marked rejected).
  That is why it is version 1 and not version 2. The server is deployed first all the same
  (aart-cli-telemetry-server #14).
- **What says automation.** `AART_CLI_AUTOMATED` `on`/`true` or `off`/`false`, case and spaces
  ignored, overrules; otherwise `CI` holding anything but nothing, `false` or `0`. `CI` is the
  convention most CI services set; no service's own variable is read, so nothing in this repository
  names one. It is read by the sender at send time from the environment it inherited, like the
  unmanaged-uses and failures choices: events a person recorded and a CI job then sent count as
  automation's, which on one machine is rare and harmless.
- **The server.** It keeps the events sent as automation in a table of their own, `automation`,
  created in a version-1 database that lacks it, as `failure` was; an id kept before keeps what its
  first request said (`INSERT … RETURNING`). `active_clients` and `using_clients` count people's
  installations; `automated_clients` counts automated ones, in the summary and per day. An
  installation that sent both is counted in each. Usage, installs and the top lists still count
  every event.
- **Status.** `consume telemetry status` says which this machine is, and `--json` adds `automated`.

## D-512 — A crash keeps what its exception was raised from (CP-55)

- **Evidence.** B-267: only the traceback of the exception that reached the boundary was kept, so
  when a handler wrapped one exception in another the original's frames, often where the defect
  is, were lost. The owner chose to work it on 2026-11-03.
- **Choice.** Contract v1's `failure` object gains an optional `causes`: 1–5 objects, each an
  exception's type name and its frames of aart-cli's own package, the nearest first, only with
  `exception`. The client sends it only when there are causes. An older server refuses just those
  failures (`422`, marked rejected), and the rest of a request is stored. So it is version 1, and
  the server is deployed first.
- **Which exceptions.** The ones Python's own traceback prints before the exception: its
  `__cause__`, else its `__context__` unless `__suppress_context__`. An exception met again ends the
  chain. `failure_of` keeps the nearest five. A failure without an exception type has none.
- **The fingerprint.** The causes' types and frames without line numbers join the hashed array as
  a sixth element, only when there are causes. A failure without causes therefore keeps the
  fingerprint it had in 0.24 and 0.25. A different cause is a different defect, as the person
  fixing it would count it.
- **The server.** A table `failure_cause` (event id, causes as JSON), created in a version-1
  database that lacks it, as `failure` and `automation` were. `top_failures` says the latest
  occurrence's causes. The failures endpoint adds `causes`, and the dashboard shows them in the
  place's tooltip and as "from <type>" beside the exception.

## D-513 — An end by SIGTERM or SIGHUP is journaled, and is still that end (CP-56)

- **Evidence.** B-265: SIGTERM (something stopping aart-cli) and SIGHUP (its terminal closed) end
  the process at their default without an exception, so unlike Ctrl+C nothing was journaled. The
  owner chose to work it on 2026-11-03.
- **Choice.** While a command or the terminal application runs, `io/termination.TerminationGuard`
  takes each of the two signals that still has its default handling, in the main thread only. On
  the signal it records an `interrupted` failure at the place running, with no exception type and
  the shell's exit code, 128 plus the signal's number, then gives the signal back its default and
  sends it again. The process therefore ends by the same signal, with the same status its parent
  sees, as it did before (INV-335, INV-339). Whatever recording raises is dropped.
- **Left as it was.** A signal ignored or handled by whoever started aart-cli: that was their
  choice, and taking it would change how the process ends. Other threads, where Python allows no
  handler.
- **Where.** A command's place is its own (`consume.list`). The terminal's is `tui`, or
  `tui.<action>` while the shell says that action runs (`on_action_running`, told the action before
  the handler and None after).
- **Not chosen.** The marker B-265 first suggested, written when an action starts and found at the
  next start, would also catch SIGKILL and a lost machine. It journals late, writes on every action,
  and cannot say where in a command the end came. Nobody asked for those ends, so they stay
  unjournaled.

## D-514 — Settings turns telemetry on and off (CP-57)

- **Evidence.** B-253: telemetry was turned on and off only with `consume telemetry`, and Settings
  showed only its two sub-choices. The owner chose to work it on 2026-11-03.
- **Choice.** Screen 28 gains a row *Telemetry: on|off*, first under the Telemetry heading. It is no
  preference: the outbox keeps the decision, as it does for the command, so Enter runs an action
  (`TELEMETRY`, command `RUN_TELEMETRY`) rather than toggling a consumer setting, and Settings stays
  on screen. On, Enter turns it off without forgetting. Off, it turns it on with the address kept
  from before, else the build's, and queues Activity's history, as `enable` without `--endpoint`
  does. With neither address it stays off and says `consume telemetry enable --endpoint URL`.
- **Consent.** As on an artifact-usage row, what Enter agrees to stands under the row before it is
  pressed, in Fast too: where it sends, what it sends and never sends, what waits (events and
  failures), the last success, and how this machine is counted. What it sends is
  `application/telemetry_settings.what_is_sent`, which `consume telemetry enable` now prints too,
  and how it is counted is `sent_as`, which `status` prints, so the two surfaces never disagree.
- **Not chosen.** Typing an address in the TUI: an address is set once per organisation by its
  build, and `--endpoint` remains for anyone else.

## D-515 — A default Registry the first run could not connect is named, with how to sign Git in (CP-58)

- **Evidence.** B-268: a person's first run, with a build that bakes a Registry on a host Git held
  no credential for, warned only that the Registry "could not be connected", quoting Git's
  `fetch … origin: fatal: unable to get password from user`. The mirror's remote is `origin`, so
  the warning never said which Registry, and nothing said that the fix is a Git sign-in: Git runs
  with `credential.interactive=never` and so fails the same way on every run until one exists.
- **Choice.** The warning names the alias and URL. The build already refuses a URL that carries a
  credential, because a connected Registry is printed too. It always offers two options:
  `git -c credential.interactive=never ls-remote <URL> HEAD`, which checks what aart-cli needs,
  and the `consume registry add … --location <URL> --default` command that connects it by hand.
  When Git's error says it has no credential, or the host refused it (`unable to get password`,
  `could not read Username/Password`, `Authentication failed`, HTTP 401/403), and the URL is
  HTTPS, it adds `gh auth login --hostname <host>` and `gh auth setup-git --hostname <host>`,
  host taken from the URL. A refused SSH key gets its own line. Any other refusal gets no sign-in
  advice, since signing in would not change it.
- **Shape.** `application/first_run_seed.unconnected_seed` is pure. `Diagnostic` keeps
  remediation sorted, so each option is one complete entry with its commands indented under it.
- **Not chosen.** Letting Git prompt on a first run: the run may be unattended, and a prompt is how
  it would hang. Reading or storing a credential in aart-cli: Git's own helper owns it.

## D-516 — A `consume` command puts the usage hook in place too (CP-59)

§212 amended. Supersedes D-500's "only the TUI puts the default harness's hook in place".

- **Evidence.** An organisation's build bakes `AART_CLI_DEFAULT_USAGE_HARNESSES=opencode`, so
  opencode records without asking (D-502). But only the TUI's start put the hook in place, so a
  person who installed superpowers with `consume install` recorded none of its skills' uses until
  they opened the TUI (B-249). D-500 had kept the command line out so that scripts would never
  change a harness's configuration unasked. The owner had not asked for that. The owner said on
  2026-11-03 that installing should put the hook in place at once, and asked why it is not done when
  the package itself is installed.
- **Choice.** After every `consume` command but `consume usage`, aart-cli does what the TUI does at
  its start: `reconcile_usage_hooks` with the harnesses the person chose, else the build's, in each
  harness on this machine. It says each newly hooked harness once on stderr, so a `--json` document
  is unchanged, and it never fails the command. It runs after the command, so an install into a
  harness has made that harness's configuration first. `consume usage` is the person deciding,
  which this must not undo.
- **Why not when the package is installed.** A wheel runs no code when pip, pipx or uv installs it,
  and the hook names the interpreter of the environment aart-cli runs from, which only a running
  aart-cli knows. The first run is the first moment.
- **Not chosen.** Hooking only after a finished install: a person whose first command is
  `consume list` or `consume update` records nothing either, and the decision was the build's
  already. A script's `consume` command does change a harness's configuration now, but only where
  the organisation's build or the person said usage is recorded, and only in a harness present
  there.
- **Tests.** The `pytest` autouse fixture that keeps failures out of the real home gains a second
  one: a module hooks only with `RECORDS_USAGE = True`.

## D-517 — A plugin's skills are sent as installed, updated and removed with it (CP-60)

§214 amended. Supersedes §214's "Installs, updates and removals are still sent once per plugin".

- **Evidence.** The owner installed superpowers for opencode, and the telemetry server showed one
  plugin installed and fourteen skills used but never installed. Its list of artifacts could not
  say how many installations hold `superpowers:brainstorming`. On 2026-11-03 the owner asked that
  installing a Collection or a plugin like superpowers raises the installs of each artifact it
  brings.
- **Choice.** `lifecycle_events` sends, after each plugin's event, one for each member the
  installation's receipt names: kind `skill`, name `<plugin>:<member>`, the plugin's version, the
  same intent. That is the name its uses already carry (INV-332), so the server counts both in one
  row with no change to the contract. The receipt view of an action gains `members`, written only
  when there are some, filled from the `PlacedArtifactReceipt` each plugin's installation was given;
  the flow's outcome is the recorded one, so what Activity holds and what the action returns agree.
- **A Collection is already per artifact.** A Collection's install is recorded as one action naming
  each member's coordinate, and `lifecycle_events` already sends one event per completed member.
- **Not chosen.** Deriving members on the server from the plugin's name: the server does not know
  what a plugin carries, and a later version may carry other skills. Back-filling older Activity
  records: a receipt written before this does not say which skills it installed, so it stays one
  event.


## D-518 — Each event says where and how it happened, to a server that holds revision 7 (CP-61)

§213 amended; INV-340.

- **Evidence.** The owner asked on 2026-11-03 for events as broad as they can be, stored on the
  server and queryable for analysis: the harness, the scope, the Registry, the interface, whether
  automation sent it, the client version and a pseudonymous installation. The owner also ruled out
  any field about the project: "Nie dodawaj żadnych dodatkowych pultów projektu." The server's
  contract revision 7 (aart-cli-telemetry-server) defines the optional fields and the request's
  `environment`, and it keeps them in `event_context` and the view `event_wide`.
- **Choice.** This slice sends what aart-cli already knows without new plumbing. Every event names
  the alias of its artifact's Registry. That is the coordinate's first part, so a Registry's address
  is never sent. An install, update or removal names the harness and scope from its installation's
  owner, which the receipt now keeps. An opencode use of an MCP names the tool past the server's
  name. A Claude Code use names no tool, because the hook sees only the server's name. Each request
  says the operating system, architecture and Python version from `platform`.
- **Negotiation.** Before its first send each run, the sender asks `GET /api/v1/contract`, once.
  Revision 7 or later receives the new fields. Any other revision, a `404`, or an answer that is not
  the contract's document receives the request as before revision 7, so an older server neither
  refuses nor loses the event. `401`/`403`, `429`, a `5xx` or no answer ends the run as a send's
  answer would. The question is asked per run, not cached, so a server upgraded between runs is
  sent the fields at once.
- **Kept, not resent.** An event keeps its context in the outbox (a `context` column, added in
  place where an older outbox lacks it, without a schema version change). An event sent as before
  revision 7 is sent once and not again after the server is upgraded. Resending would count it
  twice; a cursor for that is backlog.
- **A value the contract cannot carry is dropped, not refused.** `EventContext.fitting` leaves out
  a harness, alias or tool the contract's patterns reject, so an unusual alias never costs the
  event.
- **Not chosen.** A project name or a hash of one, which the owner excluded. Sending every field
  now: the interface, duration, the version replaced, the collection, the package digest, input
  counts, a Claude Code MCP's tool, a session pseudonym and a use's scope each need plumbing of
  their own (B-269). Caching the revision in the outbox: one GET per run is cheap and never stale.


## D-519 — The rest of revision 7: how an action ran, how it came, and a use's session and scope (CP-62)

§213 amended ("The rest of revision 7"); INV-340 unchanged. Resolves B-269 except the held-events
cursor, which stays open as B-270.

- **Evidence.** The owner asked on 2026-11-03 for the rest of revision 7 in one PR, with the focus
  on opencode, the enterprise harness, and whatever is possible for Tabnine. The server already
  stores every field (aart-cli-telemetry-server #19).
- **Lifecycle.** The receipt is the source, so an event queued from the history says the same as
  one queued as it happened. `ReceiptDetailView` gains `interface` and `duration_ms`;
  `ReceiptArtifactView` gains `previous_version`, `package_digest`, `configuration_inputs` and
  `credential_inputs`, each an optional key, absent from older receipts. The TUI passes `tui` and
  the `consume` commands pass `cli`. The io layer measures with a monotonic clock from the start of
  `complete_configured_installation`/`_uninstall` and hands the application a callable read just
  before the action is recorded, because the application has no clock. A command-line install that
  prompts for a credential during the run counts that prompt in its duration. Input counts are the
  plan's bound inputs: configuration values and credential references, counts only. A placement
  asks for none (0/0). The digest is the receipt's `object_digest`.
- **How it came.** `collection` only when a Collection owning the artifact is one the reviewed
  Selection named, with that Collection's name and version parsed from
  `source/collection/name@version`; `direct` when its ownership is direct; nothing for a dependency
  only or for a removal, which reviews no Selection. An artifact picked by hand that a Collection
  also owns is `direct`. A plugin's skill is `via` `plugin` and drops the plugin's package, inputs
  and Collection; it keeps interface, duration, harness, scope, Registry and the version replaced.
- **The Registry is the coordinate's.** Hypothesis found that a `registry` passed beside the
  coordinate overrode its alias; the coordinate's alias now always wins.
- **Session.** The opencode plugin hands over `input.sessionID` as `session`; Claude Code's hook
  payload has `session_id`. The hook turns it into `session_pseudonym(key, harness, id)`: a v4-shaped
  UUID from the first 16 bytes of HMAC-SHA256 over `harness\0id`, under a 32-byte random key in the
  Activity database's new `meta` table, made on first use (`INSERT OR IGNORE`, so concurrent hooks
  agree). The raw id is never stored or sent; `ArtifactUse.session` accepts only a UUID. Without a
  key the use is still recorded, without a session.
- **Scope of a use.** Installed names now carry the installation's scope and, for a project
  installation, its root. A use is `project` when the artifact it resolved to (same harness, kind,
  artifact and member) has a project installation whose root is the use's directory or contains
  it; else `user` when it has a user installation; else no scope. The directory stays on the
  machine: the outbox keeps it in a new local `project` column, added in place like `context`, and
  `use_event` never puts it in the event.
- **Claude Code's tool.** `mcp__server__tool` keeps the tool part as `ArtifactUse.tool`, stored in
  Activity and sent as `tool`, for installed and unmanaged MCPs alike.
- **Schemas.** Activity's `artifact_use` gains nullable `tool` and `session`, and the database gains
  `meta`, all added in place when an older database is opened, without a schema version change, as
  the outbox's `context` was (D-518). A use waiting in the outbox keeps its tool and session in the
  `context` column, as contract fields.
- **Reaching installed hooks.** `reconcile_usage_hooks` rewrites opencode's plugin whenever usage is
  on, so the new template reaches a machine on aart-cli's next run.
- **Tabnine.** Its installs, updates and removals say everything above. Its uses cannot be
  recorded: it has no hook told which tool is about to run, and the contract's sources are only
  `claude_hook` and `opencode_plugin` (B-271).
- **Not chosen.** Sending the session id hashed without a key, which anyone holding the id could
  reverse by hashing it again. Resolving a use's scope in the hook, which would read every receipt
  on every tool call. Counting input names or sending which inputs were skipped.

## D-520 — One opencode usage plugin both opencode runtimes load (OPENCODE-2-USAGE)

§212 amended ("The hook", "What a use is"). A build of opencode on the OpenCode 2 runtime refused
aart-cli's usage plugin: "Plugin must export a default definition with an id and an effect or setup
function". The plugin had only a named, 1.x-style export.

- **One file, one export.** `~/.config/opencode/plugins/aart-cli-usage.js` default-exports
  `{ id: "aart-cli-usage", server, setup }`. OpenCode 1.x (from 1.18.29) loads an object entrypoint
  through `server`, whose hooks are `tool.execute.before` as before. OpenCode 2 validates the
  default export as `{ id, setup }` and calls `setup(ctx)`, which registers
  `ctx.tool.hook("execute.before", event)`; the event carries `tool`, `input` and `sessionID`, and
  the directory is `ctx.location.directory`. There is no named export: a 1.x loader that reads
  every export would load a second one twice.
- **OpenCode 2's own rules.** A hook that throws fails the tool call there, so the hook body never
  throws; whatever `setup` returns is taken as its cleanup, so it returns nothing; a `setup` called
  without `ctx.tool.hook` registers nothing.
- **The skill's name.** OpenCode 2's `skill` tool takes `id`, 1.x's `name`; the plugin hands over
  whichever is there. Both are the skill's directory name, which is the name aart-cli installs.
- **OpenCode 2's own tools.** It names them `opencode_<tool>` (`opencode_list_mcp_resources`,
  `opencode_schedule_create`, ...), a shape an MCP tool's `<server>_<tool>` fits; `use_from_hook`
  records none of them. MCP tools keep `<server>_<tool>` in OpenCode 2, CodeMode's inner calls
  included.
- **No migration.** Every aart-cli start rewrites the plugin from the current template, so an
  upgraded aart-cli replaces the old file the next time it runs.
- **Measured.** Live, in a temporary home, with the real usage hook: on opencode 1.19.4 the old and
  the new plugin both record a skill and an MCP tool call once; on opencode2 2.1.3 the old plugin
  fails to load and records nothing, the new one records both, with the session pseudonym. The
  types and source of `@opencode/plugin` and `@opencode/core` 2.2.5 give the event's shape.
- **Not chosen.** Keeping the named export beside the default one (1.x loads both). Detecting the
  runtime's version when writing the file (one machine runs both builds).

## D-521 — A plugin is registered by its tree, which both opencode runtimes load (OPENCODE-2-USAGE)

§171.3 and §171.5 amended; B-272 done. OpenCode 2 skipped every plugin aart-cli installed, because
the entry was the module's path and OpenCode 2 loads only a directory entry.

- **One entry, the tree.** The entry in `opencode.json`'s `plugin` list is the installation's tree,
  `./.opencode/aart-cli/plugin/<registry>/<name>` (relative to the file, as before), and the tree
  holds an `index.js` aart-cli writes beside `payload/`. Measured on 1.19.4 and 2.1.3: OpenCode 1.x
  resolves the directory to `index.js`; OpenCode 2.1.3 tries the directory's `server` and then its
  `index` file, reading no `package.json`. Later OpenCode 2 builds were not measured.
  INV-257's one entry and one tree hold.
- **What `index.js` is.** `export *` from the entry module, and as the default the module's own
  default, or its first function when it has none. A plugin written for both runtimes
  (`export default { id, server, setup }`) loads once on each. A plugin written only for 1.x
  (named function exports) loads once on 1.19.4, which does not load one function twice under two
  names, and OpenCode 2 refuses it with its own error: there is no 1.x API to adapt it to.
- **Owned like the entry.** It is written by the settings-entry interpreter before the entry, only
  into the existing, unlinked tree. A missing or edited `index.js` is drift of the settings
  component, and a repair writes it again. Uninstall removes it with the tree.
- **Older receipts.** `PluginEntry` keeps its module-path form, with no `module`; a receipt from
  before this reads as it was, so one installed plugin does not make every receipt unreadable. An
  update writes the tree form.
- **One harness.** `opencode` stays one harness for both runtimes. They read the same
  `opencode.json`, `.opencode/skills`, `mcp` key and `AGENTS.md`, so an `opencode2` harness would
  put two installations into one key or one directory; and writing OpenCode 2's own spellings
  (`mcp.servers`, `plugins`) would break 1.x on the same machine. To be revisited if OpenCode 2
  stops reading the 1.x keys.
- **Not chosen.** Two entries, the module for 1.x and the directory for 2: 2.1.3 logs a warning for
  the module entry on every start. A directory with `server.js`: 1.19.4 does not load it. A
  `package.json` with `exports`: 2.1.3 does not read it. Detecting the runtime's version: one
  machine runs both builds, under names that differ between distributions.

## D-522 — 05 says nothing of a harness a Collection cannot use, and draws only its own rows (REVIEW-05-PREPARING)

§173.5 amended (owner decision, 2026-11-05).

- **No "not offered" lines.** 05 named every detected harness that could not host a Collection
  ("codex is not offered for …: it cannot host …"). Where a Registry's artifacts run on only some
  harnesses, every install listed the rest, though none of them was ever a choice. A harness that
  cannot host the Collection is now simply not a column, as a harness that hosts no artifact never
  was. `_grouped_targets` returns the grouped harnesses alone, and `install_unhosted` is gone.
- **05 draws its own rows.** While an install is prepared -- after Custom on 05p, a tick, or 07's
  Continue or Set later -- the shell beats over a frame drawn before it reloads the rows, so
  `state.rows` still held the previous screen's: 07's form rows were drawn on 05 as `[ ] None`
  for as long as a Collection took to prepare. 05's matrix and its other rows now come from the
  screen's own `rows(state)`, and a row 05 cannot name is not drawn.
- **Preparing says so.** On 05 with no plan and no rows yet while an install is prepared, the body
  is "Preparing the installation." instead of "Nothing has been planned yet.".
- **Not chosen.** Drawing `render_running` while preparing: there is no running view before the
  plan exists, and the steps it lists are the plan's.

## D-523 — A stored `AART_NOT_SET` is asked for again on 07b (REVIEW-05-PREPARING)

§172.6 amended (owner decision, 2026-11-05). 07b called a credential `Configured securely` and asked
nothing when every installation's item was present, and the item a Set later leaves holds
`AART_NOT_SET`: an artifact installed once with Set later was never asked for its credential again
by a later install into the same harness and scope. The provider already says an item is the
placeholder (`CredentialObservation.placeholder`, compared outside this process); 07b now reads it:
- a row is configured only when every item is present and none is the placeholder;
- Enter on such a row lets the store's prompt replace the placeholder item, and leaves alone only an
  item holding a value somebody stored;
- abandoning the review, or a failed install, stores the placeholder back into an item that held it,
  instead of deleting an item an installation still names.

## D-524 — Installing a Collection names every member while it runs (COLLECTION-PROGRESS)

§203 amended (owner report, 2026-11-05). Installing a Collection of MCP servers drew only
"Installing (6 of 7 done)", with no member's name. `project_running_installation` folded the step
reports by step number, and every member of a transaction numbers its own plan from one, so each
member's reports overwrote the last one's. With more than one artifact the heading lost its name too.
- Steps are told apart by artifact and number. `RunningInstallationView.members` holds one
  `RunningMemberView` per member, in the order the reviewed transaction runs them. The members come
  from `flow.artifacts`, so a member not reached yet is listed as waiting.
- With more than one member, screen 10 reads `Installing N artifacts (k of N done)`. It lists each
  member by coordinate. The running member carries its step count and its steps. A member that
  applied is one line (its steps under More info). One that failed or was not attempted keeps its
  steps.
- One artifact is drawn as before.
- **Not chosen.** Seeding every member's steps from the review: the steps a member runs are
  planned again under the lease, so the count is known only once it starts.

## D-525 — Ready's Less info is the summary; the changes and placeholders are More info's (READY-LESS-INFO)

§161.5 (08, 09) and §172.3 amended (owner decision, 2026-11-05). For a Collection, Ready in Less
info listed, under its counts:
- every material change once per artifact: "Install its Python dependencies with uv" seven times;
- "Store the credential it needs securely in macOS Keychain" once per credential;
- every input left as `AART_NOT_SET`.

The owner asked for the credential line to go entirely and for the rest to go to verbose.

- **Less info** keeps:
  - the counts and the harnesses;
  - the INV-151 sentence for a material risk no count names, so `This install changes network
    access.` now appears where a listed change used to say it;
  - one line saying `[v]` shows the changes it makes, what is set later, and the plan.
- **More info** opens with the readable list of changes. Each change is said once, followed by
  `(×n)` when the plan needs it more than once. Then come what 07b stored, what is left as
  `AART_NOT_SET`, and the Verbose plan.
- **`configure-credential` is never listed in words.** The count `credential(s) stored securely`
  says it. The Verbose plan's own Remediations and Effects still name it (INV-152).
- **Not chosen.** A count of placeholders in Less info: the owner asked for everything else to be
  in verbose.

## D-526 — 07 goes on to 07b or Ready, and the Python installer is Settings' (INSTALL-ONE-PASS)

§172 bullet "After 07, 07a is not asked again" amended (owner decision, 2026-11-05). The owner
reported that during an MCP install "one window repeats and then switches automatically". Two
causes, both in the step after 07:
- **The preparing frame was 05.** Submitting 07 rewinds the session to 05 (REVIEW_SELECTION) while
  the plan is prepared again (D-380), and the heartbeat drew the current state, so 05 flashed
  between 07 and 07b/Ready. The heartbeat now draws the state before the key when that key left 07
  (`_preparing_frame`), so 07 stays until the next screen is ready.
- **05 came back for the pip/uv choice.** On a machine with both backends the plan left a choice
  open, and `_after_inputs` sent the person back to 05 to answer it: the same screen twice. Asked
  how pip or uv should be chosen, the owner chose "Use Settings, no question".
  - 05 draws no installer rows, and `_after_inputs` never returns 05. The reducer's installer
    toggle and the row helpers are gone; `state.python_installer` stays, always empty, so the
    Settings preference reaches the plan unchanged (D-296).
  - **The listed change names the backend that runs.** The remediation offer narrowed each
    dependency contract with `chosen_installer` and no preference, so Ready said "with pip" while
    the effect ran uv. `allowed_remediations`, `prepare_install_plan` and
    `installation_remediations` take `preferred_installer`, read off the planned installations'
    dependency effect (`planned_installer`), so the offer and the acceptance agree.
  - **07b opens on the credential again.** 07 and 07b both end on Continue; with no 05 between
    them the cursor stayed on Continue. Moving past the form clears 07's rows.
- **Not chosen.** Keeping the 05 choice but asking it before 07: it is still a question the
  Settings default answers, and the owner chose no question.

## D-527 — `consume search` prints each artifact's documentation link (SEARCH-DOCUMENTATION)

§197 amended (owner request, 2026-11-05). `consume list` and the install review already printed an
artifact's approved `documentation`, but `consume search`, the command a person runs to find one
artifact, did not. The owner asked for it, so that the page with the install commands is one copy
away from the answer.

- **Text:** under an artifact's row, `    Documentation: <url>` on its own line, whole and uncut,
  as §197 requires. An artifact that declares none gets no line.
- **JSON:** every artifact match carries `documentation`, the approved link or `null`, the same
  key and value `consume list --json` uses. A Collection declares no documentation, so its match
  has no key.
- **Not chosen.** Printing a ready-made install command under each row: the owner asked for the
  link, and the documentation is where an author says how their artifact is installed and set up.

## D-528 — Doctor shows pip and uv as an install runs them (PYTHON-INSTALLERS-DOCTOR)

§216 added (owner request, 2026-11-16). A person's install stopped at pip in the
`runtime-dependencies` step of one MCP, the rest of the Collection was `not-attempted`, and the
ordinary view showed no cause. The likeliest cause was configuration held in shell variables
(`PIP_INDEX_URL`, a proxy, a CA bundle), which an install never passes to pip. Asked whether to
pass more variables or to give the person a check, the owner chose the check: help when pip or uv
fails, without changing what an install does.

- **Doctor, not a new command.** §161.11 already makes doctor the environment-wide inspection; a
  section and one flag (`--check-index`) add no command to learn.
- **The probes are an install's.** `read_python_installers` (`io/python_installers.py`) runs
  through `run_python_process`, so it gets `installer_environment` and nothing else, and
  `--check-index` builds its throwaway venv from `sys.executable`, the base interpreter an install
  uses. A probe run with the whole shell would pass exactly where the install fails.
- **The pip new environments get.** `ensurepip.version()`, not the base interpreter's pip:
  `python -m venv` installs the bundled wheel. On this machine that is pip 22.3, older than pip's
  use of the system trust store, which is why a corporate CA can work in the person's pip and not
  in an artifact's.
- **Names only.** Ignored settings are compared by name (`is_installer_setting`); pip's
  configuration lines and failure lines go through `redact_text`. No value of a shell variable is
  read.
- **The cause line.** `installer_failure` replaces "last line of stderr" in
  `LocalPythonRuntime._execute` too, because pip ends on "No matching distribution" after a
  certificate failure. Status codes match as whole tokens (`1.403.0` is not a 403).
- **`XDG_CONFIG_HOME` is passed.** uv, and pip on Linux, read their configuration there; without
  it the file doctor tells people to write could be the one an install does not read. Measured:
  pip on macOS reads `~/.config/pip` whatever `XDG_CONFIG_HOME` says.
- **Not chosen.** Passing `PIP_*`/`UV_*`/proxy/CA variables to installs (B-273): it changes every
  install and needs a list that keeps out `PIP_TARGET`, `PIP_PREFIX`, `PIP_USER` and `PIP_SRC`.
  Continuing a transaction past a failed member (B-274): D-064 and INV-213 make the stop
  deliberate.
- **Evidence.** `tests/python_installers_test.py` (properties for ignored settings, the reduced
  environment and the cause line; recorded probes; the install's failure reason; the hint) and
  `tests/doctor_python_installers_e2e_test.py` (the public command). Targeted mutations, each
  turning its test red: not preferring the cause line (6 tests), dropping `XDG_CONFIG_HOME` (the
  environment property), keying the hint on `applied` (the hint test).

## D-529 — An MCP's Python packages are checked, not assumed (RUNTIME-DEPENDENCIES-VERIFIED)

§217 added, B-029 closed (owner request, 2026-11-16). A second report followed D-528's: after an
install stopped at pip, the servers still lacked `mcp`, doctor said nothing, and the reporter
warned a repair could leave them broken again. Three tests through the public command reproduced
all of it before any change: an install after a failed pip ran no pip; doctor reported a removed
package as ready; a repair of a deleted environment rebuilt it empty.

- **Why it happened.** `current_state_from_observation` judged `runtime-dependencies` matched
  whenever the interpreter existed (B-029), and `compare_states` plans nothing for a matched
  component. Doctor and repair built their desired state from the receipt, which recorded no
  descriptor, so they did not want the dependencies at all.
- **Recorded on the receipt.** `InstallationReceipt.dependencies` is the plan's own
  `(descriptor, kind, installer)`, written by `intended_receipt` and serialized only when present.
  The descriptor must lie inside the root. Older receipts have none and read as before; no
  migration (no backward compatibility in this product, and nothing is lost by not checking).
- **Read from files, not run.** `observe_installation` reads `site-packages` with
  `importlib.metadata.distributions(path=...)`: no subprocess, nothing imported from the
  environment, quick enough for Installed and doctor. A missing `site-packages` reports every
  declared package missing.
- **Parse conservatively.** `requirements_distributions` (domain, pure) reads past index/link/
  constraint options and per-requirement `--hash`, skips marker-guarded requirements (no marker
  evaluator in a zero-dependency runtime), and returns `None` -- not checked -- for `-r`, `-e`, a
  bare URL or path. `pyproject.toml` uses `tomllib` and is not checked on Python 3.10.
- **Absent, not divergent.** A missing package is `ABSENT` with the names in the detail, whether
  one or all are missing: the remedy is the same pip or uv run.
- **Not chosen.** Running `pip check` or the environment's interpreter: slower, and a broken
  environment would fail the check instead of being reported. A marker file written after a
  successful install: it misses a package removed later, which is the case doctor exists for.
- **Evidence.** `tests/runtime_dependencies_verified_e2e_test.py` (real venv, real pip, offline
  hand-built wheel, public commands) and `tests/runtime_dependencies_test.py` (parser properties,
  receipt round-trip, judging).

## D-530 — OpenCode's user settings go in the file it reads, edited as JSON with comments (OPENCODE-USER-SETTINGS-FILE)

§218 added, §171.3 amended (owner request, 2026-11-27, deadline 2026-11-30). A report measured
OpenCode 2.3.2 under a launcher that sets `OPENCODE_CONFIG`: it reads `opencode.jsonc` when it
exists and `opencode.json` only when it does not, and OpenCode 1.x leaves an empty
`opencode.jsonc` behind. Every user MCP server and plugin aart-cli wrote was therefore invisible.

- **Choice of file.** `SETTINGS_FILES` lists a harness's user files in the order it reads them;
  `chosen_settings_file` takes the first that exists, else the first. With neither file present it
  creates `opencode.jsonc` (owner-approved): the file every OpenCode reads first, so a later
  OpenCode 1.x run cannot shadow it.
- **A JSONC editor, not a refusal.** The owner chose the full fix over refusing commented files
  ("najważniejszy jest user experience"). `aart_cli/domain/jsonc.py` is pure and dependency-free:
  it parses comments, trailing commas and duplicates, diffs the old document against the new and
  edits only changed members and items, laying new ones out as `json.dumps(indent=...)` would with
  the file's own indent. It refuses rather than drops: a replaced span holding a comment raises
  `JsoncError`, and every result is reparsed and must equal the intended document. Properties:
  rewrite equals the document or refuses only where comments are; added members keep every
  comment; unchanged documents are byte-identical; add then remove is identity.
- **Marker comments.** `// managed by aart-cli: <artifact>` above each entry in `.jsonc` files,
  removed with the entry. For people only; the receipt is still the ownership record, so nothing
  parses the comment to decide what is ours. `.json` files get none, as some tools reading
  `opencode.json` may be strict.
- **Sibling clean-up in the writers.** `LocalHarnessRegistry.register` and
  `SettingsEntryInterpreter.apply` remove the same entry from the sibling file after writing the
  chosen one; MCP removal requires the registered command to match, plugin entries are identified
  by their `./aart-cli/...` reference. This makes install, update, repair and uninstall move
  entries without a new component kind. A sibling that cannot be parsed is skipped, as the
  observation skips it: opencode does not read it while the chosen file exists, and failing an
  install over it would be worse. A symlinked sibling is read through the link and refused only
  when it holds the entry, so a dotfiles-managed `opencode.json` does not block installs.
- **Relocation on read.** `relocated_receipt` (application, pure) rebases a receipt's settings
  files onto the file read now, so an old receipt naming `opencode.json` is judged against
  `opencode.jsonc`. Observation reports an entry also or only in the sibling as divergent. Doctor
  lists the moves under *Settings files* (and `settings_files` in JSON) with the repair command;
  the repair records the relocated receipt. No migration of stored receipts (no backward
  compatibility owed).
- **Not chosen.** Writing both files: two copies drift, and an OpenCode that reads one would still
  disagree with doctor. Converting `opencode.json` into `opencode.jsonc`: it moves the person's own
  settings without being asked. A third-party JSONC library: zero runtime dependencies.
- **Evidence.** `tests/jsonc_test.py` (examples and Hypothesis properties),
  `tests/opencode_user_settings_file_test.py` (choice, registry, relocation),
  `tests/opencode_user_settings_file_e2e_test.py` (public commands on an isolated home: create,
  OpenCode's own file, comments through install and uninstall, json-only, reviewed repair moving
  an entry, both-files drift, doctor's section, uninstall of a recorded json entry). Targeted
  mutations: choosing the last candidate, dropping the command match on removal and skipping
  relocation each turn their named tests red.
- **Review follow-up (2026-11-27).** (1) Removing an entry also prunes the list or object it
  emptied and every parent left empty (`hooks._pruned`, and the MCP map in
  `LocalHarnessRegistry._remove`), for every harness, since "byte for byte" was the promise and a
  stray `"plugin": []` broke it. Not recorded per key: an empty list the person typed is lost
  with ours, which every harness reads the same way, and a receipt field for it would be state
  with no reader. Where the emptied container holds a person's comment, `render_settings_text`
  keeps it empty instead (the rewriter refuses the removal, the fallback restores the dropped
  containers and retries). The rewriter now also refuses to remove an entry whose own text holds
  a comment that is not an aart-cli marker; it dropped it silently before. (2) `doctor --repair`
  takes several coordinates under one review digest, `sha256` over the per-installation digests
  in the given order; doctor prints one command per scope. Kept explicit naming rather than a
  `--all`: the boundary that nothing is repaired unnamed stands. (3) The live opencode tests read
  stdout from a file, not a pipe, because a Bun process may exit before a pipe past 64 KB is
  drained (`opencode debug config` on 1.18.30), and drop every `OPENCODE_*` variable.

## D-531 — The opencode usage plugin names the server, outlives opencode and keeps its secrets (B-277)

Owner request ("telemetria też normalnie działała dla opencode", 2026-11-27) on a report measured on
OpenCode 2.3.2 and 1.19.5.

- **A tool is an MCP's only when opencode has the server.** Any tool with `_` counted: the built-in
  `experimental_image_generate` and plugin tools named `<file>_<export>` were sent as unmanaged MCP
  uses. The plugin asks the runtime for its servers -- `client.mcp.status()` (1.x, keys) and
  `ctx.mcp.list()` (2, `data[].name`, from the published `@opencode-ai/plugin` types) -- once, and
  again when a tool fits none known, and hands over `server`, the longest whose name, with what
  opencode replaces made `_`, prefixes the tool. Python records a use only with a server the tool
  fits, as the server with the tool beside it, as Claude Code's is; `unmanaged.used` now names the
  server, not the whole tool. Without the API (an older runtime) nothing is taken for an MCP's:
  fewer uses, never false ones. Not chosen: reading opencode's config files from Python, because a
  launcher passes part of it in `OPENCODE_CONFIG_CONTENT`, which only the process sees.
- **Detached.** `spawn(..., { detached: true, windowsHide: true })` and `unref()`: `opencode run`
  ending right after a tool call took its non-detached children, so the last uses (in automation,
  all of them) were lost.
- **Environment.** Not just `PATH`, `HOME`, `LANG` as the report proposed: the recorder starts
  telemetry's sender, which reaches the server through `HTTPS_PROXY`/`NO_PROXY` and trusts
  `SSL_CERT_FILE`/`SSL_CERT_DIR`, and tells automation by `CI`/`AART_CLI_AUTOMATED` (D-511).
  Without those, telemetry behind a company proxy or CA would stop. `RECORDER_ENVIRONMENT` lists
  them (matched in any case, plus `LC_*`, `TMPDIR`, `SYSTEMROOT`); nothing else, so neither
  `OPENCODE_PASSWORD`, a launcher's tokens nor a provider's key reach it. A proxy URL holding
  credentials is passed, as it is needed to send at all.
- **Which runtime.** OpenCode 1.19.5 calls `setup` too (without `ctx.tool`), so being called through
  `setup` does not say OpenCode 2; the hook that delivered the call does. The plugin hands over
  `runtime: 1|2` from each hook. Nothing reads it yet: labelling the use `opencode2` before the
  `opencode2` harness exists (P0-2) would match no installation, and both the client's and the
  telemetry server's rule "a use's harness is its source's" (`HARNESS_OF[opencode_plugin] ==
  "opencode"`) refuse `harness: opencode2` from `opencode_plugin` -- the free-form SQL column is
  not the check. B-279 carries the label with P0-2 and that server change.
- **Evidence.** `tests/opencode_plugin_runtimes_test.py` drives the written plugin in node as both
  runtimes: servers asked and the longest chosen, false MCP tools not handed over, the recorder in
  a session of its own given no secret but the proxy, and the last uses recorded after the driver
  kills its whole process group; `tests/artifact_usage_test.py` (examples and a property) for the
  parser. Targeted mutations -- no `detached`, the whole environment, the first server instead of
  the longest, handing over without a server, no server needed in Python, the raw server name as
  the prefix -- each turn their named test red.

## D-533 — One doctor command moves every misplaced OpenCode entry (REPAIR-SETTINGS)

§218 amended (owner request, 2026-11-27). The owner hands users a short instruction to make
aart-cli work with OpenCode 2 again, and asked for commands that are concrete and few. The move of
D-530 needed every coordinate typed out, then the digest copied into `--yes --expect`: correct,
and too much to put in an instruction for many people whose installations differ.

- `doctor --repair-settings` reviews the move of every User-scope installation with an entry in a
  settings file its harness does not read (`misplaced_user_installations`, pure over receipts and
  which files exist), as the one multi-repair plan of D-530's review. `--repair-settings --yes`
  applies it without `--expect`. That is the one exception to "confirm with the reviewed digest",
  and it is safe for the reason the digest exists: the plan is recomputed and reviewed at the
  moment it is applied, it can only move entries aart-cli wrote and recorded, and a review already
  printed nothing it then does differently. `--expect`, when passed, still has to match.
  `--repair-settings` with `--repair` is refused.
- Every `consume` command, after the newer-version notice, says on stderr how many are not loaded
  and names the command; silent when none are, and a defect in finding out says nothing (advice
  never fails a command). `--json` stdout is unchanged.
- The TUI's Doctor counts them and binds `m` (Move settings) to the same review on screen 30
  (Verify repair); Enter confirms, as with any reviewed lifecycle action. It needs no focused row.
- A `doctor --repair` review now ends with the exact command that applies it, shell-quoted, digest
  included, instead of "re-run with --yes and --expect".
- Rejected: moving automatically on install or upgrade (the brief: files change only after a
  confirmation); a `--repair-all` across every kind of drift (out of this request, and a broader
  claim than settings moves).

## D-534 — Doctor's findings are no failure; the settings move is said plainly (REPAIR-SETTINGS review)

§215 and §218 amended (review of D-533, 2026-11-27).

- **Findings.** `doctor` exiting 1 because an installation needs attention was journaled as an
  `error` and sent as `aart_cli.failed`: during a migration every person who runs it would show
  on the failure dashboard as a failure. Its exit code stays 1 -- scripts read it -- but its type
  is `command_outcome.Findings`, an `int` whose value is the exit code, and `cli.main` does not
  journal one. Only doctor's report returns it; a doctor that cannot read its state and every
  failed repair still return a plain code and are journaled. Rejected: a new exit code (breaks
  every `doctor || ...`), and inferring from "no diagnostics noted" (silent when a later change
  notes one).
- **Plain review.** A `--repair-settings` review of plans whose every step is a `settings` or
  `harness` component renders through one `render_settings_move` shared by the CLI and the TUI:
  from, to, which installations, "nothing is installed or removed"; no "Risks: high risk
  execution" (a plugin's own risk, reviewed at install, not this change's) and no digests.
  `[v]` in the TUI still shows the full plan beneath.
- **Only the move goes without a digest.** A misplaced installation whose plan is wider (its
  payload is also gone, say) is shown in full, and its confirmation needs `--expect`: D-533's
  "no digest" rests on the plan being only the move, so it is now checked rather than assumed.
- **TUI start.** The Dashboard says `● opencode does not load N installations — open Doctor and
  press m`, and Doctor's entry carries `● N to move`, as Registries carries `● N to sync`.

## D-535 — The opencode usage plugin waits for its recorder and is written only when it changes (B-277 follow-up)

§212 amended (owner request, 2026-11-27, on a report measured live on OpenCode 1.19.5 and 2.3.2,
also under a launcher). The report confirmed D-531's runtime calls live (`ctx.mcp.list()` is empty
in `setup` and full at the first tool call; 1.x's `client.mcp.status()` answers in a hook, not
during `server()`), and found two faults left:

- **The first MCP call of a run could be lost.** The hooks recorded with `void record(...)` and
  returned at once, while `record` first asked the runtime for its servers and only then started
  the recorder. A run that ends right after its first MCP call -- automation, a one-shot `opencode
  run` -- could exit between the two. Both runtimes await a hook (OpenCode 2's adapter wraps it in
  `Promise.resolve(callback(event))`), so each hook now returns once the recorder is started, or
  after `WAIT_MS` (1 s) when the runtime does not answer, through a timer that does not keep
  opencode running. Only a call that has the runtime asked waits at all; once a server is known its
  calls start the recorder at once. Calls made while the runtime is asked share that one request,
  since each now waits for it. Rejected: caching the list from `setup` (empty on OpenCode 2), and
  waiting without a limit (a runtime that never answers would hold every tool call).
- **The plugin was rewritten on every `consume` command and TUI start.** OpenCode 2 watches
  `plugins/` (`watcher subscribe ... aart-cli-usage.js` in its log), so each write could reload the
  plugin in open sessions. It is now written only when its bytes differ, as Claude Code's settings
  already were; an upgrade still replaces an older plugin at the next start.
- **Kept as they are.** `REQUESTS_CA_BUNDLE` is not passed: the sender uses `urllib`, which reads
  `SSL_CERT_FILE`/`SSL_CERT_DIR`, already passed. The `opencode2` label stays with B-279: the
  telemetry contract says a use's harness is its source's (`opencode` for `opencode_plugin`), so
  the server changes first. Skills from a plugin on OpenCode 2 and server names opencode rewrites
  are unmeasured live (B-282).
- **Evidence.** `OpenCodeExitingRightAfterTheFirstCallTest` (node, per runtime): a runtime that
  names its servers after 150 ms and a driver that kills its process group as soon as the awaited
  hook returns -- the use is recorded; a runtime that never answers holds the call under 1.5 s and
  hands nothing over. `test_calls_made_together_ask_the_runtime_for_its_servers_once`;
  `test_a_hook_never_throws_into_opencode_2_s_tool_call` now awaits each hook and sees no
  rejection. `test_opencode_s_plugin_is_written_only_when_its_bytes_change` (same inode and mtime;
  a changed file is replaced). Targeted mutations -- either runtime's hook not awaited, no limit, no
  shared request, writing unconditionally -- each turn their named test red.

## D-536 — OpenCode 2's uses carry the version it reported, from contract revision 8 (B-279)

§212 and §213 amended (owner request, 2026-11-28, on a brief from the enterprise deployment: which
OpenCode delivered a use, safely and failing softly). OpenCode 1.x and 2 both send `source`
`opencode_plugin` and `harness` `opencode`, so the dashboard could not tell them apart.

- **Read, never run.** The plugin reads `ctx.app.version` in OpenCode 2's `setup`, inside a
  `try`, and keeps it only when it is a string of at most 64 characters matching
  `^[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,6}(?:[-+][0-9A-Za-z.\-]{1,32})?$`. It never calls anything,
  never reads the environment, `process.execPath` or `--version`: a launcher's binary path or a
  build string is no version, and running a command in a hook is a cost and a risk the version is
  not worth. OpenCode 1.x's path sends none: its `server()` context has no such field. The one
  pattern is `HARNESS_VERSION_PATTERN` in `aart_cli/domain/artifact_usage.py`, rendered into the
  plugin and tested to equal the contract's and the server's.
- **Failing softly.** A version that cannot be read, is not a string or does not match is left
  out, never `unknown`, `2` or `2.x`; the hook checks it again and the use is recorded without it.
  The Activity database gains a nullable `harness_version` column on open; when it cannot (a
  read-only or locked file), uses are recorded and read without the column rather than not at all.
- **Revision 8.** `harness_version` is a use's context field from revision 8. `EventContext`
  leaves out a field above the revision the server named, so a revision-7 server keeps receiving
  exactly what it accepts; the outbox keeps the version either way. The server takes it only in
  `artifact.used`/`unmanaged.used`, refuses one that is not a version by name (`harness_version
  must be a version such as 2.3.2`), stores it in `event_context`, adds the column to an older
  database at start-up, and breaks down by it with a use that said none listed as not said.
  Rejected: the brief's "accept the event and store `NULL`" for a bad value on the server. Every
  other context field is refused by name, the shared invalid examples hold both repositories to
  that, and this client never sends a value it did not test against the same pattern; a bad value
  is a client bug worth a refusal, not a silent `NULL`.
- **B-279 resolved without `opencode2`.** `harness_version` says which OpenCode delivered a use, so
  no `opencode2` harness, no change to the server's `HARNESS_OF` and no second local harness are
  needed. `runtime` (1 or 2) stays local to the plugin and is not sent: the version already says
  it, and a field that only repeats another is one more for every reader to reconcile.
- **Out of scope.** OpenCode 1.x's version, Claude Code's version and a launcher's own version.


## D-537 — An artifact's own sign-in is declared as three commands with fixed exit codes (§219)

Owner request, 2026-12-09, on the m365-mcp brief (`account` contract in m365-mcp's SPEC.md, "The
account commands as a contract"). An MCP whose server keeps its own sign-in (device-code OAuth,
tokens in the Keychain) has no credential input to hold; aart-cli drives the life cycle instead.

- **Shape.** Top-level `account: {summary, commands: {status, login, logout}}`, each command a
  list of one to eight literal, unpadded, single-line arguments of at most 128 characters. Only
  `mcp`, and only with `launch.entrypoint`. Kept, normalized, in the `aart-cli.authoring`
  extension and read back by the same parser; an installed intent this version cannot read
  declares no account, so the installation behaves as before.
- **Exit codes are the contract, not declared.** 0 signed in, 3 not signed in, 2 configuration
  error, anything else unknown; `logout` succeeds only with 0. Rejected: an `exit:` map and a
  `login_needs_terminal` flag. One contract is one thing to implement and to review; a device-code
  login always needs a person, so it always needs a terminal.
- **Exit codes only.** `status --json` output is not parsed even though m365-mcp offers it: it may
  name a person (personal data) and a careless server's may hold a token. Output of `status` and
  `logout` goes to `/dev/null`; `login`'s stdout goes to stderr (the person's terminal) with stdin
  and stderr inherited. No account name is shown.
- **Through the installed launcher.** Commands run as `[launch.sh, <harness>, *arguments]` after
  the launcher's SHA-256 is checked against the receipt, with stdin closed, a 30 s limit for
  `status`/`logout`, in a new session, from the installation root. The launcher carries the same
  configuration (the tenant) the harness starts the server with, so the sign-in asked about is
  the one the server uses.
- **`"$@"` only where declared.** The launcher of an account-declaring artifact always takes the
  harness as `$1`, shifts it and passes `"$@"` to the entrypoint (`LaunchContract.forwards_arguments`,
  written to the contract data only when true); its registration always passes the harness. Every
  other launcher is byte-identical, so no receipt digest changes and nothing is re-planned.
  Forwarding for every launcher is B-284.
- **Evidence.** `tests/artifact_account_test.py` (contract table, Hypothesis properties for the
  unknown codes, logout, argument vectors, round trip of the intent, a forwarding launcher run
  for real), `tests/artifact_account_e2e_test.py` (`test_the_launcher_a_harness_runs_also_runs_the_account_commands`,
  `WithoutAnAccountTest`), `tests/fake_account_artifact.py`.

## D-538 — `mcp test` asks the sign-in inside the installation stage

§170.2 amended. The sign-in is checked inside *installation configuration*, after the ordinary
inputs and before the server is started, so the report keeps its two stages (INV-250) and its JSON
shape `targets[].stages[].{stage,outcome,reason}`. Not signed in and a configuration error are
`NOT CONFIGURED` (a person owes a step, and the reason names `aart-cli consume setup <artifact>
--profile <harness> --scope <scope> [--project <root>] --yes`); the protocol stage is `NOT RUN`
and the server is never started. Status exit 1 or any other code, or none, is `BLOCKED`: the server
and the sign-in may both be fine, so it is neither a pass nor a broken server (`FAIL`). Exit codes
follow the existing rule (0 all pass, 1 otherwise).

## D-539 — Setup signs in on a terminal; doctor, status and inputs show the state

- **Setup.** `consume setup` of an account-declaring installation with no setup recipe reviews the
  sign-in instead of refusing (`declare no setup`); with a recipe the sign-in follows it. With
  `--yes` on a terminal (stdin and stderr) it runs `login` and asks `status` again; without one it
  runs nothing and says `not run: no terminal`, with the command. Payload key `sign_in`, one entry
  per installation: state, `before`, the command when a person owes one, `login{ran, exit,
  result}` and an outcome (`PASS`, `NOT CONFIGURED`, `BLOCKED`); `ok` is false when any is not
  signed in after `--yes`. The setup record and receipt do not record the sign-in run: their schema
  is strict and the run is reported in the command's own payload; recording it is B-285.
- **Shown.** `doctor` (section *Sign-in*, key `sign_in`), `consume status` (`items[].sign_in`) and
  `consume inputs list` (`installations[].sign_in`, a `Sign-in:` line) add the state only for
  account-declaring installations; every other output is unchanged. Doctor's `ok` is false for not
  signed in and configuration error, not for unknown (a status that timed out is no fault of the
  machine).
- **TUI.** The TUI's MCP test uses the same smoke path and shows the same stages. Its other views
  do not show the sign-in yet (B-286).

## D-540 — Uninstall signs out first, unless another installation shares the sign-in

- **When.** A removed (not narrowed) account-declaring installation is signed out of only when no
  remaining installation on this machine, in any scope or Registry, is the same artifact
  (`kind/name`): m365-mcp keeps one sign-in per tenant and client, so signing out for one harness
  would sign the other out too. Then the review says the sign-in is kept and names who keeps it.
- **Reviewed.** The review gains `sign_out{planned, kept}` and the lines that say it; its digest is
  the SHA-256 of the removal's digest and each signed-out installation key, so `--expect` confirms
  exactly the sign-outs shown. With none, the digest is the removal's own.
- **Run first, never blocking.** `logout` runs before any file is removed (the launcher is still
  there). A failure (exit not 0, timeout, not startable) does not stop the uninstall: the result
  says `failed`, the reason and the exact command, and that the sign-in may remain where the
  artifact keeps it. The CLI runs it; the TUI's uninstall prepares the same plan and does not run
  `logout` yet (B-286).

## D-541 — Uninstall removes the empty directories it leaves in AART's own namespace

§169.3 amended. Found by the m365-mcp enterprise test of ARTIFACT-ACCOUNT and reproduced on 0.33
(origin/main) with an MCP that declares no account: installing for opencode at project and user
scope and uninstalling both left `.opencode/aart-cli/mcp/<alias>/` and
`~/.config/opencode/aart-cli/mcp/<alias>/` empty (and `opencode.json`/`opencode.jsonc` holding
`{}`). A pre-existing defect, fixed in its own commit.

- **What goes.** After the recursive removal of an installation's tree
  (`<harness>/aart-cli/<kind>/<alias>/<name>`, the interpreter's own artifact root), the file
  interpreter `rmdir`s `<alias>`, `<kind>` and `aart-cli` in that order and stops at the first that
  is not empty or cannot go. `managed_parents` (pure, `domain/installation_tree.py`) names them and
  returns none for a root of any other shape, so an older layout prunes nothing.
- **Why only those.** `aart-cli/` is the one directory name AART owns inside a harness
  (`MANAGED_TREE_DIRECTORY`); everything under it is AART's by that rule, and `rmdir` cannot take a
  directory that holds anything, so a file or directory somebody put there keeps its directory and
  every one above it. Recording which directories an install created was rejected: a receipt field
  and a migration for what the namespace rule already settles.
- **Not changed (B-287).** The harness's own directories (`.opencode/`, `~/.config/opencode/`)
  and a settings file left as `{}`: aart-cli cannot tell whether a person had them, and deleting a
  harness's configuration file is a decision of its own.
- **Not reviewed separately.** Pruning is part of removing the tree, not an effect of its own, so
  plans and review digests are unchanged.
- **Evidence.** `tests/managed_tree_pruning_test.py`: a property over generated harness roots and
  coordinates (exactly the three directories, never at or above the harness root), refusals of
  other shapes, and public install/uninstall at both scopes for opencode (nothing of `aart-cli/`
  left; harness directories kept; a person's file keeps `aart-cli/`; a directory made beforehand
  stays).

## D-542 — Install and setup say which installation shares the sign-in

§219 amended. Found by the m365-mcp enterprise test of ARTIFACT-ACCOUNT: uninstall said "Sign-in
kept for ...", but installing or setting up a second installation of the same artifact said
nothing about sharing a sign-in with the first, so a person learned of it only when removing one.

- **What is said.** When an install (or update) creates, or a setup acts on, an installation whose
  artifact keeps its own sign-in, and another installation of the same artifact (`kind/name`, from
  any Registry, as INV-345 counts them) is on the machine, the review and the result add
  `Sign-in shared with <installation>: <state>` per other installation, and the JSON payload
  `shared_sign_in` with each one's sign-in view (§219's fields). The state is that installation's
  own `status`, read by exit code only (INV-344).
- **Which installation is "another".** `shared_sign_ins` (pure, `application/artifact_account.py`)
  compares installation keys without their version, so updating an installation in place is not
  sharing with itself, and a second harness, scope or project is.
- **Which installs it applies to.** An installation being created keeps its own sign-in exactly when
  its launch contract forwards its arguments, which §219 gives only to account-declaring
  artifacts; the other installations are found through their receipts' content, as `status` finds
  them. With no subject or no other installation nothing is said and no `status` runs.
- **Not part of the plan.** The line reports the machine now, like documentation links; the review
  digest does not cover it, so a sign-in that changes between review and `--yes` refuses nothing.
- **Setup.** One helper (`setup_sign_in_report`) gives every setup path its `sign_in` and
  `shared_sign_in` fields, so a setup with a recipe and one with only a sign-in say the same.
- **Also recorded (no code).** An open OpenCode session picks up a user-scope installation at once
  and loses it at uninstall; §219 and the authoring guide say so as expected harness behaviour.
- **Evidence.** `tests/artifact_account_test.py::SharedSignInTest` (examples and a property: only
  installed keys of a subject's artifact, never a subject at any version, and all of those);
  `tests/artifact_account_e2e_test.py` (install review, text and `--yes`; setup review, text and
  `--yes`; a first install and a reinstall say nothing and run no `status`; an artifact without an
  account never gets the field). Targeted mutations S1 to S7 killed.

## D-543 — A view of one root holds only the installations installed at that root

- **Defect.** `_targets_scope_and_profile` compared only scope and harness for an
  `InstallationReceipt`, so `read_installed_inspections(..., harness_root=B, scope=PROJECT)` held
  every project's installation. `consume uninstall --project B` removed, planned a sign-out for and
  reported project A as well; `status`, `update` and `doctor --repair` read the same set.
- **Decision.** For an `InstallationReceipt` the receipt's owner decides: the installation is in the
  view only when `owner.scope` is the requested scope and `owner.root` the requested root (the
  project directory, or the home for user scope). The rule is the pure `owner_in_view` in
  `domain/installation_owner.py`; a receipt with no owner is in no root-scoped view. Older
  `deliveries`/`merges` receipts already compared destinations under the root and are unchanged.
- **Sign-in (§219 / D-540).** Uninstall of B now sees A as another installation of the artifact, so
  the sign-in is kept and the review says "Sign-in kept for ... project B: ... project A may use it
  and stays installed". A sole installation is still signed out.
- **Review.** Each removal line names the installation (harness, scope, project) through
  `describe_installation`; the JSON items gain an `installation` key beside `key`.
- **Doctor.** The report read no scope and measured every installation under the project root. It
  now reads the requested scope and root as `status` does, so user-scope installations are listed
  by `doctor --scope user`, as `doctor --repair` already behaved.
- **Evidence.** `tests/installation_scope_isolation_test.py`; disabling the owner check turns six of
  its eight tests red.

## D-544 — A symlinked spelling of a project is the same project

- **Defect.** D-543's `owner_in_view` compared `owner.root == root` as strings, and `--project`
  was made absolute with `os.path.abspath`, which keeps symlinks, so `/tmp/x/A` and
  `/private/tmp/x/A` were two projects.
- **Decision.** `owner_in_view` stays pure and string-comparing. The edge resolves: the view reader
  (`_targets_scope_and_profile`) applies `os.path.realpath` to both the requested root and the
  receipt's owner root before comparing, and the session-ownership check in `consumer_actions`
  does the same.
- **Stored root.** New installations store the resolved root. The exception is a directory that
  already has receipts under another spelling: it keeps that one. `project_root_for`
  (`io/project_root.py`, over the pure `recorded_spelling`) is how `resolved_paths`, the consumer
  runtime and the TUI read the project root. A root is part of installation identity and of every
  recorded destination, so acting on an old receipt under the resolved root made `update` fail
  with "a previous version was named for ..., which is not being installed". Where both spellings
  are recorded, the resolved one wins (B-290). The home for user scope is unchanged.
- **Existing receipts are not rewritten.**
- **Evidence.** `tests/installation_scope_isolation_test.py`: install through the link or the
  real path, then status, doctor and uninstall through the other, with a second project kept
  apart; and a receipt that kept the link spelling, with status, update, doctor and uninstall
  through either path.
