# aart-cli Refactor Migration Status

This file is a chronological evidence log, newest first. Earlier VERIFIED states apply to the
contract tested then. Current obligations are in `NEXT.md`, `plan.json` and
`INVARIANT_TRACEABILITY.md`; earlier sharing/path allowances are superseded by §169/D-332–D-335.

**2026-12-11, D-558: screen 22c edits a value with the install form's field.**
Options are ticked, the value is marked default or changed, an empty one says what it means, `[d]`
resets it, an optional one can be cleared and Esc asks before dropping a change. Evidence:
`tests/config_value_edit_tui_test.py`.

**2026-12-11, D-556: a usage hook belongs to one aart-cli installation.**
Another live installation's hook is neither overwritten nor removed and is reported; a stale one is
taken over or removed, and said. Evidence: `tests/usage_hooks_e2e_test.py`,
`tests/cli_install_usage_hook_test.py`.

**2026-12-11, D-555: Ready never shows `AART_NOT_SET` as a configuration value.** A value set later
is left out of the non-default list, whose heading is now a bullet. Evidence:
`tests/ready_values_test.py`.

**2026-12-11, D-554: what a person types or ticks at install is their answer.**
Continue takes every value without a problem and names the one it cannot take; Esc on the `[e]` form
asks keep, discard or stay; Ready lists values that are not the default. Evidence:
`tests/config_form_answers_test.py`.

**2026-12-11, B-299 (D-553, D-552 amended): an install over a 0.34 installation is enough.**
Registration arguments are observed and compared, so a stale harness entry is rewritten;
`consume inputs set` and `list` name `consume install` over the installation instead of uninstall
then install. Evidence: `tests/config_values_test.py`, `tests/reconciliation_test.py`,
`tests/installation_verification_test.py`.

**2026-12-11, B-298 (D-552): an installation without a configuration file says so and how to fix it.**
`consume inputs set` gives that reason and `list` shows the declared inputs; both name uninstall
then install, because an update leaves a server that does not start (B-299, open). Evidence:
`tests/config_values_test.py`.

**2026-12-10, CONFIG-VALUES part 3 (§172.4, D-547): config values can be changed from every screen that shows them before installing.**
`[e] Edit values` on 07 as a summary, Ready, the Default path and 16 opens the form on the plan's
values; Continue prepares the plan again with the new answers, Esc leaves it unchanged. Evidence:
`tests/config_values_tui_test.py`; the real-install e2e modules fail here on `ensurepip` (B-297).

**2026-12-11, B-291 (D-550): every declared config input can be set after install.**
`consume inputs set` and 22/22a accept an input left empty; the launcher reads every declared
input and does not pass an empty optional one; a configuration edit rewrites an older launcher.
Evidence: `tests/config_values_test.py`, `tests/config_values_tui_test.py`.

**2026-12-10, CONFIG-VALUES part 2 (§172.4, D-546): screen 07 says what each value is and draws choices as options.**
Form and summary mark default, changed and empty values; `choices` are option rows; `[d]` resets;
Continue accepts untouched defaults. An input that stored nothing is said `(default)`, and
`consume inputs list` lists every declared input (B-291 narrowed to setting one). Evidence:
`tests/config_values_tui_test.py`.

**2026-12-10, CONFIG-VALUES part 1 (§220, D-545, INV-346): configuration values may be chosen from options, and the CLI says what each is.**
Manifests may declare `choices` and `help.empty_means` (needs 0.35; the unknown-field refusal now
says so). One check refuses an outside value in install answers, `consume inputs set` and the TUI
draft; multiple choices are stored in manifest order. `consume install`/`update` and `consume
inputs list` mark defaults, changes and empty values, in text and JSON. TUI display and editing are
parts 2 and 3. Evidence: `tests/config_values_test.py`; making normalization a no-op turns five of
its tests red.

**2026-12-10, ARTIFACT-ACCOUNT findings (D-541, D-542, B-287): no empty folders after uninstall; a shared sign-in is said.**
From the m365-mcp enterprise test. Uninstall now removes the `aart-cli/<kind>/<alias>/` and
`aart-cli/` directories it leaves empty (a defect present on 0.33 for every artifact, D-541); the
harness directory and a `{}` settings file stay (B-287). Install and setup of an artifact that
keeps its own sign-in name every other installation of it whose sign-in they share, with its
`status` (D-542). §219 and the authoring guide say that open OpenCode sessions follow user-scope
installs at once. Evidence: the slice's findings section.

**2026-12-09, ARTIFACT-ACCOUNT (§219, D-537 to D-540): an MCP that keeps its own sign-in is driven through its own commands.**
An `mcp` manifest may declare `account: {summary, commands: {status, login, logout}}`; aart-cli
runs those through the installed launcher (which forwards `"$@"` only for such artifacts) and
reads only their exit codes (0 signed in, 3 not, 2 configuration error, else unknown), never their
output. `mcp test` says `NOT CONFIGURED` (or `BLOCKED` for unknown) in the installation stage
without starting the server; `consume setup --yes` runs `login` on a terminal and otherwise names
the command; doctor, `consume status` and `consume inputs list` show the state; `consume uninstall`
runs `logout` first unless another installation of the artifact remains, and reports a failed one
without stopping. The `consume update` defect reported with the brief is B-283. Evidence:
`docs/refactor/slices/ARTIFACT-ACCOUNT-sign-in-through-its-own-commands.md`.

**2026-11-28, OPENCODE-HARNESS-VERSION (D-536, B-279): OpenCode 2's uses carry the version it reported.**
The usage plugin reads `ctx.app.version` (never a command, the environment or a path) and hands it
over only when it is a version; the hook checks it again, Activity keeps it, and telemetry sends it
as `harness_version` to a server naming contract revision 8. Anything wrong loses the version only,
never the use. B-279 is resolved without an `opencode2` harness. Evidence:
`docs/refactor/slices/OPENCODE-HARNESS-VERSION-revision-8.md`.

**2026-11-27, OPENCODE-USAGE-PLUGIN (B-277, D-531): opencode usage counts real MCP servers only.**
The usage plugin asks opencode for its MCP servers and counts a tool only when one of them has it,
starts the recorder detached so the last uses survive opencode exiting, and passes it no secret
from opencode's environment. D-535: each hook waits for its recorder to start (a second at most),
so the first MCP call of a run that ends at once is kept, and the plugin is written only when it
changes. Evidence:
`docs/refactor/slices/OPENCODE-USAGE-PLUGIN-real-servers-detached-no-secrets.md`.

**2026-11-27, OPENCODE-USER-SETTINGS-FILE (§218, D-530): user OpenCode settings go where OpenCode reads them.**
A launcher-started OpenCode 2 reads `opencode.jsonc` before `opencode.json`, so every user MCP server
and plugin aart-cli wrote was invisible. Installs now write the file OpenCode reads, edit it as JSON
with comments without losing any, mark their entries, and take their own entry out of the other file;
doctor names misplaced entries and one reviewed repair moves them all; `doctor --repair-settings`
then `--yes`, or `m` on the TUI's Doctor, moves every one without naming any (D-533); doctor's findings are no failure, and the
move is said plainly, also on the TUI Dashboard (D-534). Removing an entry leaves no
list or object it emptied, in any harness's settings. Evidence:
`docs/refactor/slices/OPENCODE-USER-SETTINGS-FILE-the-file-opencode-reads.md`.

**2026-11-16, RUNTIME-DEPENDENCIES-VERIFIED (§217, D-529): an MCP's packages are checked.**
The receipt records the dependency descriptor; installs, Installed, doctor and repair compare the
environment's `site-packages` with it, so an install after a failed pip runs pip again, doctor sees
a missing package and a repair puts it back. Closes B-029. Evidence:
`docs/refactor/slices/RUNTIME-DEPENDENCIES-VERIFIED-packages-checked.md`.

**2026-11-16, PYTHON-INSTALLERS-DOCTOR (§216, D-528): doctor shows pip and uv as an install runs them.**
Doctor reports the interpreter, the pip new environments get, pip's configuration, uv, and the shell
variables pip and uv are not given; `--check-index` asks the index from a throwaway venv built the
way an install builds one. Failures name the cause line, `XDG_CONFIG_HOME` is passed, and a failed
pip step points at doctor. Evidence:
`docs/refactor/slices/PYTHON-INSTALLERS-DOCTOR-pip-and-uv-as-installs-run-them.md`.

**2026-11-05, SEARCH-DOCUMENTATION (§197, D-527): search names the documentation.**
`consume search` prints an artifact's approved documentation link whole under its row and as
`documentation` in JSON. Evidence: `docs/refactor/slices/SEARCH-DOCUMENTATION-link-in-search.md`.

**2026-11-05, INSTALL-ONE-PASS (§172, D-526): no install screen is drawn twice.**
After 07 the heartbeat drew 05 while the plan was prepared again, and 05 then came back to ask pip
or uv. 07 now stays until 07b or Ready, 05 asks no Python installer (Settings' is used), the listed
dependency change names the backend the effect runs, and 07b opens on the credential. Evidence:
`docs/refactor/slices/INSTALL-ONE-PASS-no-screen-twice.md`.

**2026-11-05, READY-LESS-INFO (§161.5, §172.3, D-525): Ready's Less info is the summary.**
For a Collection, Ready listed under its counts every change once per artifact, a line per stored
credential, and every `AART_NOT_SET`. It now keeps only the counts, the harnesses, an INV-151 risk
and a `[v]` line. The changes (each once, `(×n)`), what 07b stored and the placeholders are in More
info. Storing a credential is never listed. Evidence: `docs/refactor/slices/READY-LESS-INFO-summary-only.md`.

**2026-11-05, COLLECTION-PROGRESS (§203, D-524): installing a Collection names every member.**
Screen 10 drew only `Installing (6 of 7 done)` for a Collection. Every member numbers its steps
from one, so their reports overwrote each other. Screen 10 now lists each member by coordinate and
counts artifacts done. The running member shows its steps. REVIEW-05-PREPARING was released in
0.30.2. Evidence: `docs/refactor/slices/COLLECTION-PROGRESS-name-every-member.md`.

**2026-11-05, REVIEW-05-PREPARING (§173.5, D-522): 05 draws its own rows, and names no harness nobody could choose.**
While an install was prepared, 05 drew the previous screen's rows: after Set later, 07's form rows
as `[ ] None`. It now draws its own, and says it is preparing before it has any. A harness that
cannot host a Collection is no longer listed as not offered. 07b asks again for a credential whose
item holds a Set later's placeholder (D-523). OPENCODE-2-USAGE was released in
0.30.1. Evidence: `docs/refactor/slices/REVIEW-05-PREPARING-own-rows-and-no-unoffered-harnesses.md`.

**2026-11-04, OPENCODE-2-USAGE (§212, D-520): one usage plugin both opencode runtimes load.**
OpenCode 2 refused the usage plugin, which had only a named 1.x export. It now default-exports
`{ id, server, setup }`: 1.x loads `server` and `tool.execute.before`, OpenCode 2 `setup` and
`ctx.tool.hook("execute.before")`. OpenCode 2's own `opencode_<tool>` tools are no use. Measured
live on opencode 1.19.4 and opencode2 2.1.3. An installed plugin's entry is now its tree, holding an
`index.js` aart-cli writes that both runtimes load (§171.3, §171.5, D-521); a missing or edited one
is drift. Live end to end on both builds at project and user scope with a fake model and a fake MCP:
plugin, MCP, skill and Activity. CP-62 was released in 0.30.0. B-272 is done.
Evidence: `docs/refactor/slices/OPENCODE-2-USAGE-one-plugin-both-runtimes.md`.

**2026-11-03, CP-62 (§213, D-519, INV-340): the rest of contract revision 7.**
An install, update or removal says the TUI or the command line, its duration, the version an update
replaced, the package's digest, how many configuration values and credentials it asked for, and
whether it came directly or with the Collection the Selection named; a plugin's skill says `via`
`plugin` without the plugin's package or inputs. A use says a keyed pseudonym of its harness
session, the scope of the installation its directory reached, and Claude Code's MCP tool. Activity
and the outbox gain their columns in place. B-269 is resolved; B-270 and B-271 are open. Evidence:
`docs/refactor/slices/CP-62-the-rest-of-revision-7.md`.

**2026-11-03, CP-61 (§213, D-518, INV-340): each event says where and how it happened.**
`EventContext` carries contract revision 7's fields; lifecycle events name the Registry alias and
the installation's harness and scope, and an opencode MCP use names its tool. The outbox keeps the
context, and the sender asks the server's revision once a run, sending the context and the
environment only from revision 7. Evidence: `docs/refactor/slices/CP-61-where-and-how.md`.

**2026-11-03, CP-60 (§214, D-517): a plugin's skills are sent as installed, updated and removed with it.**
`lifecycle_events` sends one event per member the receipt names after each plugin's, as the skill
`<plugin>:<member>` at the plugin's version. `ReceiptArtifactView.members` carries the names from
each plugin's `PlacedArtifactReceipt`. Evidence:
`docs/refactor/slices/CP-60-plugin-members-installed.md`.

**2026-11-03, CP-59 (§212, D-516): a `consume` command puts the usage hook in place too.**
`commands/usage.record_usage_for_this_build` runs after every `consume` command but `consume usage`.
It reconciles the hooks with the person's harnesses, else the build's, in each harness present, and
says each new one once on stderr. B-249 is resolved; D-500's TUI-only rule is superseded. Evidence:
`docs/refactor/slices/CP-59-cli-records-usage.md`.

**2026-11-03, CP-58 (D-515): a default Registry the first run could not connect is named, with how to sign Git in.**
`application/first_run_seed.unconnected_seed` names the alias and URL, and offers the `ls-remote`
check and the `consume registry add … --default` command. For an HTTPS host whose Git error says
no credential or a refused one, it adds `gh auth login`/`gh auth setup-git` for that host. A refused
SSH key gets its own line, and any other refusal no sign-in. B-268 is resolved. Evidence:
`docs/refactor/slices/CP-58-first-run-registry-sign-in.md`.

**2026-11-03, CP-57 (§213, D-514): Settings turns telemetry on and off.**
Screen 28's row *Telemetry: on|off* runs `RUN_TELEMETRY`: off, keeping what waits, or on with the
address kept from before, else the build's, queueing Activity's history; with neither it stays off
and names `--endpoint`. On the row, before Enter, the status says where it sends, what it sends
(`what_is_sent`, now what `consume telemetry enable` prints too), what waits, the last success and
`sent_as` (person or automation). B-253 is resolved. Evidence:
`docs/refactor/slices/CP-57-telemetry-in-settings.md`.

**2026-11-03, CP-56 (§215, INV-335, INV-339, D-513): an end by SIGTERM or SIGHUP is journaled, and is still that end.**
`io/termination.TerminationGuard` takes SIGTERM and SIGHUP while a command or the terminal
application runs, only those at their default and only in the main thread. The signal records an
`interrupted` failure at the place running, with exit code 128 plus its number, then is sent again
at its default, so the process ends by it. `cli.main` holds it at the command's place. Both terminals
hold it at `tui`, and `tui.<action>` while the shell says an action runs. B-265 is resolved and
INV-339 is EVIDENCED. Evidence: `docs/refactor/slices/CP-56-signal-terminations.md`.

**2026-11-03, CP-55 (§215, INV-333, INV-334, INV-338, D-512): a crash keeps what its exception was raised from.**
A failure's `causes` are the exceptions Python's traceback names before its own: the explicit
cause, else the one being handled unless `from None` hid it, the nearest five. Each cause keeps its
type and aart-cli's own frames, never a message. They join the fingerprint only when there are any,
so every earlier fingerprint is unchanged. `consume report` prints them as "raised from". Contract
v1's `failure` object gains the optional field in both repositories, with new digests. The server
keeps causes in a `failure_cause` table and shows them in `/api/v1/stats/failures` and on the
dashboard. B-267 is resolved and INV-338 is EVIDENCED. Evidence:
`docs/refactor/slices/CP-55-failure-causes.md`.

**2026-11-02, CP-54 (§213, INV-337, D-511): automation says so, and the telemetry server counts it apart from people.**
`automated(environment)` reads `AART_CLI_AUTOMATED` (on/true, off/false), then `CI`, and no other
variable. The sender decides once a run from the environment it inherited. Each request carries
`"automated": true` only then, so a person's request is unchanged for an older server. `consume
telemetry status [--json]` says which this machine is. Contract v1 gains the optional field in both
repositories, with new digests. The server (#14) stores it per event and counts people's
installations apart from automated ones. INV-337 is EVIDENCED. Evidence:
`docs/refactor/slices/CP-54-automated-installations.md`.

**2026-11-02, CP-53 (§213, §215, INV-333–INV-336, D-509): the failures aart-cli meets are journaled, reportable and sent.**
A command's crash, nonzero exit or Ctrl+C, the terminal application's crash or stopped action, and a
crash in the usage hook or the telemetry sender are journaled in `state/failures.sqlite3` (0600,
newest 500) without changing how they end: kind, place in aart-cli's words, type, aart-cli's own
frames, diagnostic codes, exit code, versions, platform and a fingerprint that ignores line
numbers; never a message, argument, path or value. `consume report` prints them grouped by
fingerprint. While telemetry is on and failures are sent (the person's choice, else
`AART_CLI_TELEMETRY_ERRORS`, unset sends), each is sent once as `aart_cli.failed` in contract v1 with
the version that had it; turned off, what waits is skipped. INV-333–INV-336 are EVIDENCED. Evidence:
`docs/refactor/slices/CP-53-failure-reports.md`.

**2026-10-30, CP-51 (§214, INV-329, INV-331, INV-332, D-506): a plugin's skills are installed with it, and their uses are the plugin's.**
`package_plugin` reads a plugin's members off its package: the skill directories below the payload
root, less any shared name. The installation's receipt records them, and nothing is copied or
renamed. Installed counts them on the plugin's row, and Details and `consume status [--json]` name
them. Activity ranks a member's use as `<plugin coordinate>:<member>`, installed, and telemetry sends
it as `skill` `<plugin>:<member>` with the plugin's version, within contract version 1. A lab with
the real superpowers 6.2.0 in opencode delivered `artifact.used skill superpowers:brainstorming
6.2.0` to the server. Turning usage on now says, while telemetry is on, where uses are sent and
how to stop it, instead of "Nothing is sent anywhere" (B-259). Evidence:
`docs/refactor/slices/CP-51-plugin-members.md`.

**2026-10-30, CP-52 (§213, INV-323, INV-330, D-508, B-263): telemetry sends uses of tools aart-cli did not install, unless the build or the person says not.**
While telemetry is on, a use no installed artifact answers to was marked skipped; now it is sent as
`unmanaged.used` (contract v1 amended in place, both repositories) by the name the harness used,
without a version, when the person's choice in Settings, or without one the build's
`AART_CLI_TELEMETRY_UNMANAGED_USES` (unset sends), says so at the moment of sending. `consume
telemetry unmanaged on|off` and the Settings row keep the same choice. The server counts them apart
from artifact uses. INV-330 is EVIDENCED. Evidence: the CP-52 slice, section D-508.

**2026-10-30, CP-52 (§38, §161, INV-196, D-507): an update keeps the configuration its installation holds, and screen 16 asks what is new.**
`consume update` refused with unanswered inputs and `--set-later` wrote `AART_NOT_SET` over held
values; the TUI's update returned to 15. Now each value in the configuration file the
installation's own receipt records (digest unchanged) is bound again for that installation only,
if the new version declares and accepts it: flag, then held, then default, then placeholder. Screen
16 opens 07's form for what is still needed. INV-196 is EVIDENCED. Evidence:
`docs/refactor/slices/CP-52-update-keeps-inputs.md`.

**2026-10-29, CP-50 (§213, INV-322–INV-328, D-503–D-505): installs, updates, removals and uses are sent to a telemetry server once telemetry is on: from the first start in a build that names a server, else once a person turns it on.**
A completed action and a use that resolves to an installed artifact become events in
`state/telemetry.sqlite3` (0600, schema version 1) while telemetry is on; a detached sender, at most
one under a `fcntl` lock and at most every ten minutes on activity, posts batches of 100 to
`/api/v1/events/batch` and marks only acknowledged ids sent, with split, backoff and a pause after
401/403. `consume telemetry status|enable|disable|sync`. A build whose `AART_CLI_TELEMETRY_ENDPOINT` names a
server turns telemetry on at a home's first `aart-cli` or `consume` command where nobody decided
(D-505), and turning it on, either way, queues Activity's history; each Activity record has one
event id (`uuid5` of a history key and its row), so nothing is counted twice. `disable` is kept for
good, `--forget` included. The server is the new repository `aart-cli-telemetry-server`. The hook costs 77 ms
median with telemetry on and nothing due, 55 ms off. Evidence:
`docs/refactor/slices/CP-50-telemetry.md`.

**2026-10-28, CP-49 (§170.1, D-501): `consume mcp test` accepts `ALIAS/KIND/NAME` without a version.**
The selector is read as `consume inputs` reads it; a version, when given, must be the installed
one, and a miss names the installed version. Evidence: `docs/refactor/slices/CP-49-mcp-test-selector.md`.

**2026-10-28, CP-48 (§212, INV-318–INV-321, D-500): Activity is kept in SQLite and records which skills and MCPs are used, per harness.**
Actions and artifact uses are rows in `state/activity.sqlite3` (0600, schema version 1); the
`state/activity/` JSON files are gone and not migrated. A user-level hook in Claude Code
(`PreToolUse`, async) and opencode (a plugin) runs `python -I aart_cli/io/usage_hook.py` and records
names only. Recording without asking happens only where the release variable
`AART_CLI_DEFAULT_USAGE_HARNESSES` says (D-502); Settings has a row per harness, Activity
ranks `most used:`, and `consume usage` shows, enables, disables and forgets. Concurrent writers lose
nothing (a defect found under four racing writers was fixed). Evidence:
`docs/refactor/slices/CP-48-activity-and-artifact-usage.md`.

**2026-10-28, CP-47 (§211, INV-316, INV-317, D-499): a newer aart-cli that a Registry runs is announced, with how to install it.**
The governing pin (the default Registry's, else the highest) is compared with the running version.
A Registry's `.aart-cli-source` names its route in the CI variables' names, and the commands follow
how this aart-cli was installed (pipx, uv, pip, or a Git checkout). The TUI's Home, its last entry
`AART CLI Update`, and the footer say it; `consume` commands say it on stderr; `aart-cli upgrade
--how` prints the commands. Evidence: `docs/refactor/slices/CP-47-aart-cli-update.md`.

**2026-10-28, CP-46 (§202–§210, INV-303–INV-315, D-488–D-498): only the Registry here opens, `mcp test` reads FastMCP, long screens scroll, credentials are entered on 07b and leave with their installation.**
Screen 46 keeps each Registry to a few lines, counts its promotions and offers no command. The
Registry in this directory is marked and opens as 46k, with its checkout's promotions and every
command acting on it. A subscribed Registry says to run aart-cli in its checkout. A running action
beats with a turning mark and its seconds, never over a credential prompt. `consume mcp test`
applies generated schemas' bounds and branches and reads past annotations and `x-` extensions.
Test MCP in the TUI finds a user installation from a project, and a failed test names the error.
A secret may declare `min_length`/`max_length`. A stored value of another length is not
configured in Credentials and variables, `inputs list` and doctor. A value the Keychain prompt cut
at 128 is entered through a macOS dialog, else Keychain Access instructions. `mcp test` reads every
schema FastMCP writes (`pattern`, `$ref`, `prefixItems`, `patternProperties`, `propertyNames`,
exact fractions), checked on every mcp-atlassian 0.23.1 and 0.21.1 tool. Every screen taller than
the terminal pages with PgUp/PgDn, keeping the trail and keys. Enter on a 07b credential lends the
terminal to the store's prompt there, the install is prepared again and asks nothing, and what was
entered is deleted if the review is left or its install fails. An uninstall deletes the removed
installations' own credentials, and its review says which. An install asks the scope (07a) before
configuration (07) and credentials (07b). Installed, Updates and Home show by default what an agent
here reaches (the user's and this project's installations), and `a` shows every project's.
Evidence: `docs/refactor/slices/CP-46-registry-opens-its-history.md`.

**2026-10-26, CP-45 step 6 (§172.6, INV-302, D-487): 07b marks what the store asks.** 07b no
longer reads a credential. Enter marks it `asked when installing`, Set later unmarks everything,
and the transaction lends the terminal to the store's own prompt for each marked credential. Every
unmarked one is stored as `AART_NOT_SET`. B-237 is done. Evidence:
`docs/refactor/slices/CP-45-credentials-and-variables-cli.md`.

**2026-10-26, CP-45 step 5 (§201, INV-302, D-486): `consume install` asks the credential
store.** `--secret-env` is removed: it read a credential inside aart-cli. The review names each
credential the store will ask for, with its guidance. `--yes` in a terminal hands the terminal to
the store's own prompt during the transaction. Without a terminal it refuses before anything is
written, and points to `--set-later` and `consume inputs set-credential`. B-236 is done, and B-237
(07b) is left to the owner. Evidence:
`docs/refactor/slices/CP-45-credentials-and-variables-cli.md`.

**2026-10-26, CP-45 steps 1–4 (§198–§200, INV-299–INV-301, D-483–D-485): Credentials and
variables from the command line; Installed reads like Marketplace.** `consume inputs list`, `set`
and `set-credential` configure an installed artifact without the TUI, through the TUI's own consumer
actions and one shared inputs module. A configuration value may be an argument. A credential is
never one: the command lends the terminal to the store's prompt, or refuses without a terminal and
prints the command. Installed and Updates now draw on Marketplace's grid (Artifact, Type, Harness,
Health, with `d` for the details), and More info describes the installation under the cursor. The
footer names the aart-cli version. Evidence:
`docs/refactor/slices/CP-45-credentials-and-variables-cli.md`.

**2026-10-26, CP-44 steps 1–3 (§197, INV-298, D-481): an artifact points to its own
documentation.** A summary and an input's `help` have no room for a manual or the steps to get a
credential. `artifact.documentation` is now an optional manifest field. It is checked like
`obtain_from.url` and also refused when redaction would change it. It is written into the approved
`artifact.json` only when set, and every place that explains the artifact or its inputs prints it
whole. Evidence: `docs/refactor/slices/CP-44-artifact-documentation.md`.

**2026-10-23, CP-43 steps 1–2 (§196, INV-297, D-480): Marketplace leads with Artifact and Type.**
A colleague found seven columns overwhelming. By default a row is now `name@version` and its Type;
`d` adds the other six columns for the session and `d` again removes them, without moving the
selection, the search or the cursor. Each offer is one line at any width: a value is cut with `…`,
and a column with no room is left off and named under the list. Evidence:
`docs/refactor/slices/CP-43-marketplace-details-columns.md`.

**2026-10-23, CP-42 step 5 (§195, INV-296, D-479): the manual lab walk.** The walk drove the real
application in its text terminal, and most of the scenario held. It found three defects:
- updating one claude Skill installed it into opencode and tabnine too;
- user rows answered "nothing canonical is installed here" from a project;
- a user MCP's removal from a project was planned at project scope.
Actions now read the whole machine. They act at the installation's own scope, and refuse mixed
scopes. An update places into exactly the installations it replaces. Evidence: the slice's "Manual
lab walk" and `tests/installation_changed_where_made_lab_e2e_test.py`.

**2026-10-23, CP-42 steps 1–3 (§195, INV-296, D-479): one installation is one row.** One MCP
installed in opencode for the user and in two projects drew three identical rows `…#opencode`. That
crashed Installed and Doctor, and merged User Variables And Credentials into one entry. Doctor also
measured each project installation against the session's directory. The key now carries scope and
root, and every entry names its installation. Each installation is measured under its own root, and
changing another project's installation is refused. Evidence:
`docs/refactor/slices/CP-42-installation-identity.md`.

**2026-10-23, CP-41 steps 1–5 (§194, INV-295, D-478): the TUI says what is new.** Updates was
always empty: nothing in production set `update_available`. The TUI also read only local
snapshots, so a newly approved Collection appeared only after `s`. Now the application checks each
Registry under `sync.mode` before it opens. Updates lists the installations that a connected
Registry's snapshot offers a higher SemVer of, and its rows are installations. A Registry row says
when its snapshot is behind, old or unreachable. The Dashboard and the menu count both. Evidence:
`docs/refactor/slices/CP-41-tui-updates-and-freshness.md`.

**2026-10-23, CP-40 step 1 (§193, INV-294, D-477): the index gets the name pip installs.** GitHub
stores `+` in an asset name as `.`, and `publish-index` uploaded the fork's labelled wheel under that
name, which pip refuses. It now names the wheel from its METADATA. Evidence:
`docs/refactor/slices/CP-40-released-wheel-name.md`.

**2026-10-23, CP-39 step 1 (§193, INV-294, D-476): a fork's wheel carries a local version label.**
`AART_CLI_LOCAL_VERSION_LABEL` makes the fork's wheel `X.Y.Z+<label>`, so it never shares a filename
with the public wheel on PyPI. `aart-cli==X.Y.Z` still matches it and prefers it, and `--version`
stays `X.Y.Z`. A labelled wheel built with poetry-core passed the release check. Evidence:
`docs/refactor/slices/CP-39-local-version-label.md`.

**2026-10-23, CP-38 step 1 (D-475, B-168): a first `consume` command connects the baked
Registry.** Only the terminal seeded, so a first flag-form command refused with
`no-source-configured`. Every `consume` command now seeds too, except `consume registry add` and
`--offline`; the report goes to stderr. Evidence: `docs/refactor/slices/CP-38-first-consume-seeds.md`.

**2026-10-22, CP-37 step 1 (§192, INV-293, D-474): publishing to an internal index can be
retried.** The upload left the release job for `publish-index.yml`, which `release.yml` calls after
attaching the wheel and anyone can run by tag. It downloads the Release's wheel and skips a file the
install index already lists. Evidence: `docs/refactor/slices/CP-37-retryable-index-publish.md`.

**2026-10-22, CP-36 step 2 (§191, INV-292, D-473): a published Collection passes the Registry's
own checks.** In 0.14.0, `registry collection --yes` left the Registry failing `validate`, `audit`,
`build` and `format` ("required file is missing: artifact.json"). Collection versions are no longer
compiled as native packages. Evidence: `docs/refactor/slices/CP-36-owner-reported-registry-view.md`.

**2026-10-22, CP-36 step 1 (§190, INV-291, D-472): Recent promotions are listed by name.** The
Maintainer Registry view numbers each promotion newest first and lists the versions it published as
`kind/name@version`. Digests moved to Verbose. Evidence:
`docs/refactor/slices/CP-36-owner-reported-registry-view.md`.

**2026-10-22, CP-35 step 6 (§189, INV-290, D-471): a uv-locked project installs its lock.** A
`type: uv` artifact was refused at install. aart-cli now runs `uv sync --frozen --no-dev
--no-editable` with the installation's environment as uv's project environment, so the pinned
versions land there and the payload keeps no `.venv`. A lock not beside its `pyproject.toml` is
refused when the manifest is read. Evidence: `docs/refactor/slices/CP-35-headless-inputs-and-fast-ci.md`.

**2026-10-22, CP-35 step 5 (§188, INV-289, D-470): CI takes only an upstream's default branch.**
`upstream adopt` records whether the adopted commit is reachable from the upstream's own `HEAD`.
The plain audit warns about one that is not; `registry audit --for-default-branch`, which the
generated workflow runs, refuses it and every remote version without that record. Evidence:
`docs/refactor/slices/CP-35-headless-inputs-and-fast-ci.md`.

**2026-10-22, CP-35 step 4 (§187, INV-288, D-469): optional inputs.** 07 shows an artifact's
optional inputs, marked and pre-filled with their default. An empty one stays unbound, and neither
Set later nor `--set-later` puts `AART_NOT_SET` into it. Evidence:
`docs/refactor/slices/CP-35-headless-inputs-and-fast-ci.md`.

**2026-10-22, CP-35 step 3 (§186, INV-287, D-468): headless install inputs.** `consume install`
and `update` take `--input ALIAS/KIND/NAME:INPUT=VALUE`, `--secret-env ALIAS/KIND/NAME:INPUT=VARIABLE`
and `--set-later`. One answer covers every installation of its artifact, a declared default stands,
the credential is read after confirmation and reaches only the store, and every mistake is refused
before anything is written. Evidence: `docs/refactor/slices/CP-35-headless-inputs-and-fast-ci.md`.

**2026-10-22, CP-35 step 2 (§185, INV-286, D-467): Registry CI refuses local origins.** `registry
audit` warns about every approved version promoted from a local checkout, self-contained or pinned
reference, and `--for-default-branch` refuses them. The generated Registry workflow passes it;
`publish` does not, so trial Registries still commit. Evidence:
`docs/refactor/slices/CP-35-headless-inputs-and-fast-ci.md`.

**2026-10-22, CP-35 step 1 (D-466): the suite runs once per interpreter, in parallel.** The test
gates run `scripts/parallel_tests.py`, which keeps unittest discovery and splits modules across
processes, under coverage when `coverage` runs. `unit` is skipped when `coverage` runs the same
tests. Each worker turns Hypothesis's deadline off. Locally, 5,041 tests under coverage took 210 s
on 10 processes. No dependency was added. Evidence:
`docs/refactor/slices/CP-35-headless-inputs-and-fast-ci.md`.

**2026-10-22, CP-34 step 11 (§184, INV-285, D-464): headings named and ruled off.** Marketplace's
grid rules its headings off from the offers, and Installed names its columns (Artifact, Health,
Scope, Project, Configuration) over the same grid with the same rule. Evidence:
`marketplace_heading_rule_test.py` (Hypothesis), `installed_column_headings_test.py`, 1573 tests
over the touched modules, two targeted mutations red.

**2026-10-22, CP-34 step 2: focused verification and the PR.** ruff, format, mypy, docs-check
and secret-shape-check pass; every test module CP-34 added or changed passes (149 tests). CP-34 is
done and opened as a PR; CI runs the full suite.

**2026-10-21, CP-34 steps 8–10 (§183, INV-282–284, D-461–463): Collections are found, kept and
placed plainly.** The Collection Editor filters its artifacts with `/`, keeping hidden ticks. A
refused Continue or Back returns to the same Collection (the review kept `save` as its focus). A
launch directory that is another repository is refused naming it, the Registry and its location.
No message names a screen number (AST-scanned). Collections say which Registry they belong to,
and `o` needs a Registry row. Evidence: three new test modules, the updated real-Git diagnosis
test, ten targeted mutations red.

**2026-10-21, CP-34 step 7 (§182, INV-281, D-460): Configuration, not Unset.** Marketplace and
Installed name the last column `Configuration` and say `configured` or `not configured (N
missing)`; an offer nothing installs leaves it empty. Column minimums never cut a heading, and the
grid still fits 80 columns. Evidence: `marketplace_configuration_column_test.py` (with a Hypothesis
property), five targeted mutations red.

**2026-10-21, CP-34 step 6 (§181, INV-280, D-459): Marketplace names Registry and Upstream.**
Marketplace columns are Artifact (`kind/name@version`), Registry, Upstream (`owner/repository`
from the provenance origin, never a credential), Status, Scope, Harnesses, Unset. More info shows
the whole upstream URL, redacted. Rows stay keyed by the full offer coordinate. Evidence:
`marketplace_upstream_columns_test.py` (with a Hypothesis property), five targeted mutations red.

**2026-10-21, CP-34 steps 4–5 (§180, INV-279, D-458): an adopted name belongs to its upstream.**
Adopting a `kind/name` whose versions record another upstream URL is refused before anything is
written, naming both URLs; the scan reports the holder (`held_by`). The Maintainer adopts it under
another Registry name with `maintain upstream adopt --rename KIND/NAME=NEW-NAME` or the Registry
name row on screen 46d. Upstream checks compile the manifest under that name. Source promotion is
not covered (B-219). Evidence: `registry_upstream_name_test.py`, five targeted mutations red.

**2026-10-21, CP-34 step 3 (§179, INV-278, D-457): one copy where the harness reads.** A Skill,
guideline, hook or memory is delivered and repaired from the canonical object, and no
`aart-cli/<kind>/…` tree is written beside the harness. MCP servers and plugins keep theirs. The
real-CLI install, doctor repair and uninstall pass; three targeted mutations went red. Four tests
that held the old tree were updated, and the irreversible undo case moves to B-218.

**2026-10-21, CP-34 step 1 (§178, INV-277, D-456): Marketplace lists a page of ten.** The list
draws the cursor's page of ten offers, so More info for the focused offer is on the first screen.
Columns are sized to their content over the whole terminal width, so an offer is one line, with
no blank lines between offers. The Marketplace/TUI/consumer modules pass except two
`screen_skeleton_test` properties that fail on a clean `main` too (B-217); three targeted
mutations went red. CP-33 is done (0.12.0). Next: further owner-reported fixes, then the PR.

**2026-10-19, CP-33 steps 6–11 (§177, INV-276, D-453–D-455): the remaining issues.** Secret-name
variables end in `_SECRET_NAME` (#46). `aart-cli docs` prints the command reference read from the
parser, every command and argument carries text, `llms.txt` points agents at it, and `docs-check`
refuses a fenced command the parser rejects (#47). Four documents were deleted or merged, and the
Enterprise rollout, release and walkthrough docs describe 0.11 (#80); D-453's workflow-replacement
claim is corrected. #24 was deleted on GitHub and is not implemented (B-213). Lint, format-check,
typecheck, docs-check and the docs/CLI test modules pass; four targeted mutations went red. Next:
step 5, CI on PR #83.

**2026-10-19, CP-33 steps 1–4 (§176, INV-275, D-452): Default says which Settings values do not
fit.** Choosing Default checks each Settings harness, the scope and the Python installer against
the measured preparation. A mismatch installs nothing and keeps 05p, which lists the values with
their reasons and moves the cursor to Custom; a partial harness fit no longer installs into the
subset. Lint, format-check, typecheck and the consumer/install/TUI test modules pass; two targeted
mutations went red. Next: step 5, the PR.

**2026-10-17, CP-32 step 10: full CI green, CP-32 done.** After the tooling repair, the full suite
exposed a `pathlib` import in `application/author_views.py`, an Author-blind layout sweep and four
tests holding pre-§175 wording; all are fixed. Run 39051724417 passes on 3.10, 3.11 and 3.14.
Next: merge PR #78.

**2026-10-17, CP-32 step 10 (D-451): CI tooling repaired.** The manual lab uses the role
commands; the distribution smoke installs from a local Registry through the installed `consume`
CLI and proves a copied delivery survives environment removal. Human add/remove output and catalog
headers say Registry or Upstream repository. Lab, distribution and label tests were red, now green;
182 related tests pass. Next: push PR #78 and verify its full CI matrix.

**2026-10-17, CP-32 step 9: documentation.** README, authoring/consumer/Registry guides
and tutorials use the role commands and Registry-only consumer boundary, with Author Mode,
reset/restore, inline details and complete columns. Forty-one role help routes, eight README/
traceability contracts and docs-check pass. Broken-link mutation is detected. Next: step 10,
CI tooling repairs and final PR verification; the full suite remains in CI.

**2026-10-17, CP-32 step 14 (D-450): complete labeled Marketplace columns.** Grid
cells wrap, narrow rows stack labeled fields, and bounded viewports scroll actions/More info
with PgUp/PgDn while preserving headings and the footer. Resize and paging do not alter offers,
search or selection. Twelve new focused contracts and targeted truncation evidence hold the
layout; scoped advisory mutation kills 190/233. Next: documentation (9) and CI repairs/PR (10).

**2026-10-17, CP-32 step 13 (D-449): Marketplace owns artifact details.** More info
preserves complete approved evidence and declared input guidance, without current answers or
provider state. The standalone route is gone; search, cursor, selection and single/bulk install
remain. Targeted evidence-removal mutation turns two tests red; restored focused tests pass.
Next: complete labeled Marketplace columns (14), documentation (9), CI/PR (10).

**2026-10-17, CP-32 step 12 (D-448): Author Mode.** Its independent Settings opt-in adds
Workspace, Check, full manifest diagnostics and New artifact, through the CLI's reader, checker
and skeleton writer. Paths stay external/contained, files are never overwritten, and failed
checks do not retain old green results. 1379 related tests and focused gates pass; projection
mutation adequacy is 47/47. B-209 records a scoped mutmut cache pitfall and its verified workaround.
Next: steps 13 and 14, Marketplace details under More info and complete labeled columns.

**2026-10-17, CP-32 step 15 (D-447): unset inputs cannot pass MCP smoke.** A missing
credential, secret placeholder or ordinary `AART_NOT_SET` yields NOT CONFIGURED and protocol
NOT RUN. CLI JSON reports `ok: false` and returns nonzero; no server starts. Provider-side
placeholder evidence is used without reading a secret. Two targeted mutations killed; 20
directly affected tests and the related MCP E2E modules pass. Scoped mutation findings beyond
this classification are B-208. Author Mode (step 12) is in progress; steps 13/14 remain planned.

**2026-10-17, CP-32 scope extended (D-446): Marketplace details and readable columns.**
The owner removed Marketplace's separate Artifact Details view in favor of More info, and
requires labeled columns whose complete values remain visible at narrow widths. §175.6 and
INV-273/274 are accepted; steps 13 and 14 are planned after Author Mode and before the docs
and final verification. Implementation remains open.

**2026-10-17, CP-32 step 8 (D-445): TUI role names.** Maintainer areas are Upstream
repositories, Candidates and Registry; upstream forms, sync, Candidate columns and connection
reviews use the role vocabulary. Consumer empty states and the wizard name Registries, and
screen 21's existing Registry-only boundary remains held. 124 related modules / 1229 tests and
focused gates pass; two targeted mutations killed. Wizard mutation findings outside this slice
are B-207. Next: step 12, Author Mode.

**2026-10-17, CP-32 step 7 (D-444): a consumer installs only from Registries.** The lifecycle
runs only the Registry seam and names each way it declines. An unsynchronized Registry is
`registry-not-synchronized`, an unqualified name resolves across Registries, and `--mode` and
`--memory-mode` are gone. The e2e fixtures install from a real Git-backed `registry-local`
(`tests/reference_registry.py`). B-203–B-206 record the gaps the retired native path covered.

**2026-10-17, CP-32 specified (§175, D-439): consume, maintain, author.** The owner replaced the
single `source` family with role families and named author repositories Upstream repositories.
INV-269–INV-272 are accepted (with §175.4 reset with backup and §175.5 Author Mode). Step 2 split
`config.json` into `registries` and `upstreams` (D-442); step 11 made `reset` back up instead of
delete, with `--restore` (D-440). Steps 3, 4 and 6 replaced the parser with the role families and
`--kind git|local`, family-filtered connection commands and new hints throughout (D-443); step 5 added
`maintain candidate list`.

**2026-10-17, §174 (D-438): a local author checkout is read as Git would commit it.**
`source-local`, `author check` and `registry scan` / `promote --checkout` read only the paths
`git ls-files --cached --others --exclude-standard` lists, so an ignored `.venv/` no longer stops
a Source on its `bin/python` symlink. Outside Git the directory is read whole; managed snapshots
are unchanged. Held by `tests/working_tree_snapshot_test.py` (with a Hypothesis property) and
`tests/working_tree_source_e2e_test.py`.

**2026-10-17, CP-31 step 15: verified.** PR #76 (plan and steps 1–14) passes the full quality
suite on Python 3.10, 3.11 and 3.14. CI found one host-dependent test (uv absent), fixed by pinning
the dependency managers; B-194 did not reproduce there. Merging PR #76 closes CP-31.

**2026-10-17, CP-31 step 14 (D-437): the vendor family is pruned.** `registry discover`,
`vendor`, `vendor-batch`, `revendor` and `audit --check-upstream` are removed from the CLI, wizard
and curation model, with their modules, records, script, tests and tutorials. Adoption by manifest
is the only way in; the MCP delivery audit stays. The audit-level delivery test is B-199.

**2026-10-17, CP-31 step 13 (D-376): the content mode is renamed.** `RegistryContentMode =
SelfContained | PinnedReference`, valued `self-contained` / `pinned-reference`; `promotion_mode`
became `content_mode` everywhere; spec §80 matches. Remaining `vendored` is the vendor family.

**2026-10-17, CP-31 steps 11–12 (D-436): Marketplace and Installed columns, and the docs.**
Marketplace rows show status, scope with a project count, the harnesses (eligible, with `✓` where
installed) and unset inputs on one grid; Installed rows add scope and project, and More info the
project directory and harness. An installation's scope and root come from its owner. The Registry
docs cover adoption, Registry-owned versions and Collections; the consumer docs cover the columns
and the Default/Custom path. Cross-project Installed and the user/project key collision are B-198.

**2026-10-17, CP-31 step 10 (D-435): the Default and Custom install paths.**
- Install opens screen 05p, where Default comes first. Default takes the harnesses, scope and
  Python installer from Settings and goes to 07, 07b or Ready, never drawing 05 or 07a. When no
  Settings harness can host some artifact, Default falls back to 05. Custom is the §172 flow.
  Settings stores `default_harnesses`, with one row per measured harness on screen 28. Evidence in
  the slice, Step 10.

**2026-10-17, CP-31 step 9 (D-433, D-434): installed Collections.**
- Installed and Doctor draw a Collection with its member installations under it. Doctor names the
  members needing attention. `u` and `marketplace uninstall <collection>` remove the Collection's
  member installations in one review, and keep a member also owned directly (INV-215). An install
  now adds ownership instead of replacing it. A removal is keyed by installation (B-183 fixed).
  "Only manifests adopt" is renumbered INV-267. Evidence in the slice, Step 9.

**2026-10-17, CP-31 step 8: a Collection's members are configured once each.**
- 07 lists each member's configuration under its name. 07b asks each member's credential once for
  all its installations. Set later stores `AART_NOT_SET` for what is empty, member by member, and
  Ready lists it. Nothing blocks. This was characterization only, with no production change.
  Evidence in the slice, Step 8.

**2026-10-16, CP-31 steps 17–19 (D-430–D-432): the Registry owns Collections.**
- Source-authored Collections are gone: `author init --kind collection`, Sync's Collection
  Candidates and the old screens 51/52 are removed, and a Collection manifest is refused with the
  command that replaces it. `registry collection` and the TUI screens 51 (Collections) and 52
  (editor) define a version from approved artifacts, reviewed on 44 and committed on 45. A promotion
  that approves a member's new version publishes each containing Collection's next version in the
  same transaction. Evidence in the slice, Steps 17–19.

**2026-10-16, CP-31 step 7 (D-429): a Collection installs as one artifact.**
- CLI and TUI install the Collection itself. 05 offers a harness only when it hosts every member
  and names the first member it cannot host; 07a's scope applies to every member. Evidence in the
  slice, Step 7.

**2026-10-16, CP-31 step 6 (D-428): the Marketplace offers approved Collections.**
- One row per approved Collection at its highest version, with members at the exact versions their
  rows offer. Declined when a member moved past its constraint. Evidence in the slice, Step 6.

**2026-10-16, CP-31 step 5 (D-427): promotion publishes Collections.**
- A Collection Candidate is approved in the TUI (51 → 52 → 43–45) or with `registry promote`. It
  is written as a vendored package with a version record and an audit, refused while a member is
  unapproved, and read back by the Registry. Evidence in the slice, Step 5.

**2026-10-16, CP-31 step 4: `author check` judges Collections.**
- The Collection parser Sync uses gives the verdict; nothing is reported as skipped.

**2026-10-16, CP-31 step 3 (D-426): `author init --kind collection`.**
- Writes a versionless Collection manifest the Collection parser accepts. Evidence in the slice.

**2026-10-16, CP-31 step 2 (D-424, D-425): the Registry owns versions.**
- Source manifests carry no version; a written one is refused. Sync, `registry scan`/`adopt`/
  `check-upstream` and `registry promote` number each change from approved state (patch to 5,
  minor to 3, then major; first `1.0.0`). A Collection's digest includes its members' resolved
  versions, so it versions like any artifact with dependencies.
- Evidence and targeted mutations: `slices/CP-31-collections-end-to-end.md`, Step 2.

**2026-10-16, CP-30 step 10: CP-30 is complete.**
- PR #69 carries CP-30 plus #66, #67 and #68, merged in so one release holds all four. The
  conflicts were appended decisions and #68's `LESS_INFO`/`MORE_INFO` rename, applied to the
  CP-30 code.
- CI found two defects, both fixed: a credential-shaped comment, and e2e drives that depended on
  `uv` being on PATH (B-193). The full `pr-check` passed on #69 before the integration; the
  integrated head runs it again.

**2026-10-16, D-410: Success leaves the Undo explanation to Verbose and the receipt.** Fast no
longer ends on why Undo is unavailable; Verbose and Receipt Details still say it
(`tests/installation_success_actions_test.py`).
**2026-10-16, CP-30 step 9 (D-421): placeholders are said before and after they are stored.**
- Ready lists every input being left as `AART_NOT_SET`, in Fast and Verbose.
- Doctor, Installed and Credentials and variables warn "Still the AART_NOT_SET placeholder — set
  it in Credentials and variables". Ordinary values are compared as text; a secret's answer comes
  from the provider's own comparison, and no value is read.
- 1768 related tests pass, with ruff, ruff format, mypy and tach.
- Next: step 10, full verification and the PR.

**2026-10-16, CP-30 (D-420): Tabnine installs at user scope.**
- This was the owner's request. The tables gain Tabnine's user Skill, memory and hook rows, all
  under `~/.tabnine/agent`, as Tabnine CLI documents.
- The user MCP target was `~/agent/settings.json`, which Tabnine never reads. It is now
  `~/.tabnine/agent/settings.json`.
- In the e2e test, a Skill and an MCP installed with `--scope user` land in Tabnine's directories.
- 1265 related tests pass, with ruff, ruff format, mypy and tach.
- Not yet walked against the company build (B-191). 07a's scope offer ignores harness capability
  (B-192).

**2026-10-16, CP-30 step 8 (D-419): 07b asks each secret once per artifact, before Ready.**
- Enter on a secret lends the terminal and reads with a hidden prompt. The value goes into one
  single-use carrier per installation; the screen and the state only know "entered, hidden".
- A secret every installation already holds is "Configured securely" and asks nothing. Set later
  and Continue go to Ready; anything not entered is stored as `AART_NOT_SET`.
- Leaving 07b, Ready or Installing discards every entry.
- 1540 related tests pass, with ruff, ruff format, mypy and tach.
- Next: step 9, the placeholder warnings.

**2026-10-16, CP-30 step 7 (D-418): 07a puts each artifact×harness pair on its own scope.**
- 05 no longer asks the scope. 07a appears when some pair may go to two scopes, with an All
  installations row when there is more than one pair.
- In the e2e test, one install puts the MCP into the user home and the Skill into the project. The
  setup report reads each receipt at its own scope.
- Execution refuses pair scopes that differ from the review's.
- 2334 related tests pass, with ruff, ruff format, mypy and tach.
- Next: step 8, 07b credentials.

**2026-10-16, CP-30 step 6 (D-417): 07 asks each input once per artifact, with Set later.**
- One answer is copied into each new installation of its artifact.
- Set later stores `AART_NOT_SET` and the install completes (e2e test).
- 2342 related tests pass, with ruff, ruff format, mypy and tach.
- Next: step 7, the 07a scope per pair.

**2026-10-16, CP-30 step 5 (D-416): screen 05 is the artifact×harness matrix.**
- Each ticked pair becomes one installation. The two-artifact e2e test installs the MCP only into
  claude and the Skill only into opencode.
- ←/→ choose the harness column. Before this, an arrow key raised in `key_event`.
- An artifact only one harness can host starts ticked (§172.2), and the narrowed plan keeps its
  scope offer. 1827 related tests pass, with ruff, ruff format and mypy.
- Next: step 6's 07 form.

**2026-10-16, CP-30 steps 2–4 (D-413, D-414).**
- One transaction now installs across pairs and scopes.
- A skipped input is stored as `AART_NOT_SET`, and the Keychain recognises it without reading it.
- Install secrets are written through `security -i` stdin and never prompted for.
- Next: the TUI steps 5–9, waiting on the owner's mockup decisions.

**2026-10-16, CP-30 step 1 (D-413): the per-artifact install flow is specified.**
- Product Specification §172 defines: harnesses per artifact; configuration once per artifact,
  copied into each new installation; scope per artifact and harness pair; secrets settled before
  Ready.
- Every input is optional during installation. A skipped one is stored as `AART_NOT_SET`, nothing blocks
  on it, and Doctor, Installed and Credentials and variables warn about it.
- §169.4 and INV-246 are narrowed for one operation. INV-258–INV-261 are added.
- Implementation starts at step 2.

**2026-10-15, CP-29 step 7: CP-29 is complete.** The full `pr-check` passed on #64 (run
38796746723). What remains is the owner's merge, and the release Release Please makes from it.

**2026-10-15, CP-29 step 6 (D-409): the import graph is acyclic and tach forbids cycles.**
- B-186's 21 modules in two cycles are untangled by moving each misplaced module to the layer it
  acts in. Behaviour is unchanged.
- `forbid_circular_dependencies = true`, and the unit gate checks the declared graph for cycles.
- Evidence is in the CP-29 slice, step 6.

**2026-10-15, CP-29 step 5 (D-408): superpowers runs as an OpenCode plugin installed by aart-cli.**
- The upstream 7.0.0 plugin was vendored into a plugin artifact, published to a local Registry and
  installed into opencode.
- opencode loaded its 15 skills from the private tree, under their upstream names.
- A live session used `brainstorming` before feature work. The control did not.
- Uninstall left no superpowers skill.
- Two defects fixed on the way: root-anchored Registry ignores, and settings entries as setup
  evidence.

**2026-10-15, CP-29 steps 1–4 (D-404–D-407): tach is a gate, and OpenCode plugins are an artifact kind.**
- tach checks the import graph (D-404).
- superpowers' skills and bootstrap were installed into opencode as Skills and Memory, and checked
  live.
- §171 specifies plugins, and the `plugin` kind is implemented through authoring, placement,
  receipt, status and uninstall. Its registration is one `./` path in opencode.json's `plugin` list,
  reviewed as high-risk.
- Evidence is in the CP-29 slice, steps 2 and 4, and INV-255–257 in `INVARIANT_TRACEABILITY.md`.

**2026-10-15, D-401–D-403: the install flow is quieter and has one final review.** Review
Selection (05) in Fast keeps only what is wrong with the harness choice, without the count of
Marketplace ticks. Statements on Installing, the MCP test and the Dashboard's recent activity are
parted by blank lines (D-402). Screen 08 Remediation is gone: Ready lists the material changes it
agrees to (D-403, §161.5 08/09 and INV-197 amended). Evidence: `tests/remediation_changes_test.py`,
`tests/statements_breathe_test.py`, `tests/fast_shows_less_test.py`; scoped suites and gates green.

**2026-10-15, D-381: a running screen's defect is no longer hidden by the text fallback.** Opening
Doctor restarted the TUI in the line terminal. `run_consumer` now degrades only when curses fails
to start. The underlying Doctor defect still needs the owner's `AART_CLI_DEBUG=1` traceback.
Evidence: `RunConsumerBoundaryTests`, red before the change; the fallback boundary suites are
green.

**2026-10-14, D-380: Required Inputs goes forward, and the form is spaced and quiet.** These are
fixes from the owner's first use of 0.6.0.

- After the 07 form, the install no longer returns to 05 to ask for the harness, or to a 07
  summary. It goes to Remediation only when a decision is needed, then Ready.
- Fields are separated by blank lines, and the credential and storage prose under the form is gone.
- A `NOT CONFIGURED` protocol stage now says whether the artifact declares no `smoke_test` or one
  with a refused key.

Evidence:

- New `tests/inputs_go_forward_test.py`. Its end-to-end case runs from Marketplace to Success with
  no 05 frame after the form.
- Rewritten form tests in `install_time_config_form_test.py`, and `TheReasonNamesWhatIsMissingTest`.
- Three targeted mutations, each red: following the named screen, hiding the harness rows, and the
  blank line.
- 1,025 focused tests and the frame matrix are green. Typecheck, lint and docs-check are clean.

Not yet observed live.

**2026-10-14, CP-28 step 6 — full verification: VERIFIED on CI.** **`pr-check` passed on PR #58 at `fb8a1d6`, which contains every CP-28 step.** Run 38571928092, 2026-10-14.

- Python 3.10, 3.11 and 3.14 all passed.
- The canonical full run was format-check, lint, typecheck, unit, validate, coverage, packaging-check, docs-check and secret-shape-check. Integration runs inside unit (`scripts/quality.py:247`).
- 4,828 tests ran.
- The private-image job was skipped, which is normal for a pull request. CP-28 is complete. The draft stack still awaits review and merge.

**2026-10-14, CP-28 step 3: two smoke stages and an optional test after installation (#31,
D-378, D-379).**

- §170 now verifies two stages, `installation-configuration` and `mcp-startup-and-protocol`.
- The `smoke_test` block has exactly four fields.
- The harness route is gone: `--prompt`, `--report`, `mcp report`, `harness_report.py` and its
  tests.
- `io/installed_smoke.py` is the one boundary for both the `mcp test` command and the new screen
  11a. An install that made MCP installations offers 11a from Success. It runs only when Enter
  confirms it, and its outcome never changes the committed transaction.

Evidence is in the CP-28 slice: end-to-end TUI tests, five targeted mutations each red, and 1,196
focused tests green. Not yet observed live.

**2026-10-14, CP-28 step 5 — a local Registry checkout is a Registry on the maintainer screens
(#49).** The maintainer views recognised only `REGISTRY_GIT`, so a `registry-local` connection was
drawn as an authoring Source and left off the Registry screen. They ask `is_registry` now, and the
Sources list separates its entries. B-176 records the other Git-only sites for audit.

**2026-10-14, CP-28 step 4 — one row per installation in User Variables and Credentials (#48).**
Two harness installations of one artifact drew a third, empty row named by the bare coordinate,
because configuration was keyed by coordinate and every lookup by installation. Keyed by
installation now; evidence in the CP-28 slice.

**2026-10-14, CP-28 step 2 — the harness is chosen before anything is asked (#50, D-377).** An
install whose artifact declares configuration used to open the 07 form straight from Marketplace
with one field per *eligible* harness, and offered the harness choice only afterwards. Screen 05
now offers the harnesses first; the adapter answers an unchosen request with the eligible
harnesses and an empty draft, and a valid choice with a draft narrowed to exactly those profiles,
so the form, the credential rows and the plan name only chosen installations. This is §161.5's own
order; no specification change. Evidence in the CP-28 slice: new and rewritten tests in
`tests/install_time_config_form_test.py`, two targeted mutations each red, 1,555 related tests
green, mypy and ruff clean. Not yet observed in a live terminal on the owner's machine. Stacked on
PR #52's branch. B-175 (scope still follows the form) is backlog.

**2026-10-14, D-376 — the vendoring vocabulary is split in three, and the rename precedes the
deletion.** `vendor` named two unrelated things: the command family D-375 removes, and the source
mode §80 defines. That is why no occurrence of the identifier could be judged safe to delete. The
accepted vocabulary gives each question one word -- **adoption** for where a declaration came from
(after D-375, always an external manifest, with no variants left), **content mode** for what the
Registry holds for an approved version, **upstream ref** for what `check-upstream` reads -- and
renames `ArtifactSourceMode = Vendored | Referenced` to `RegistryContentMode = SelfContained |
PinnedReference`. Those two values are the specification's own language (INV-019 "self-contained",
§80 "pinned source reference"), so the rename changes wording and not one invariant's meaning.
`Adopted` was considered for the mode and rejected: `registry adopt` is a command, so adoption
names the route, and a mode of that name would reproduce today's collision in a new word. Scoped as
#54, which needs an accepted §80 change before any code, and **sequenced before #53**: a grep for
`vendor` currently reaches 21 source files, 39 test files and 33 documents, mostly the mode, so the
deletion cannot be driven from it without risking INV-019, INV-020, INV-204 and INV-207. After the
rename that grep is exactly the removal list. NOT STARTED; no code has moved.

**2026-10-14, CP-28 opened — the consumer install-and-verify journey.**
CP-27 is complete and released as 0.5.0. Active work is CP-28, slice document
`docs/refactor/slices/CP-28-consumer-install-and-verify.md`, tracked as the epic #51 and labelled
`critical-path` on GitHub, with members #41, #50, #31, #48 and #49: one consumer installing artifacts into opencode
and learning whether they work. Step zero is the pushed, unmerged branch
`fix/mcp-smoke-harness-argument` carrying **B-173** (the direct smoke route started a generated
launcher with no arguments, so every installation carrying configuration refused before its first
byte of protocol, and the refusal went to a discarded stderr) and **B-174** (the tool-schema
validator refused a schema's annotations, so a real server's declared call was rejected before
invocation). Both VERIFIED end to end on the owner's machine against a live Airflow MCP under
tabnine: `installation-configuration` and `mcp-startup-and-protocol` both PASS where the first
previously reported a process that closed mid-exchange. Both fixes carry mutation evidence -- each
change reverted turns exactly its own test red. Verification scope is settled at those two stages
plus a built-in connectivity heuristic; the `expect`-based stages are replaced by it and the three
harness-run stages are dropped, because invoking a harness headless and supplying its variables
costs more than the answer is worth. `NEXT.md` carries the two open owner questions.

**2026-09-21, CP-27 complete — all five tasks VERIFIED.** `pr-check` run `35568282527` on
`b56ddb5` is green: Python 3.10, 3.11 and 3.14 each passed the ten gates, the aggregate `pr-check`
passed, and the conditional private-image job was skipped by design. The release-facing third of
task 5 ran here instead, and needs no release: `wheel-digest` builds in a throwaway copy and applies
every injector from the real environment, so a wheel built with
`AART_CLI_DEFAULT_REGISTRY_ALIAS_AND_URL` set carries the stamped alias and URL while the tracked
`_default_registry.py` stays empty. That wheel was installed into a clean venv and driven against a
fresh `AART_CLI_HOME` with an unreachable Registry: a warning naming what the build named, the
remediation, the run not failed, no `config.json` -- rule 3 observed on the artefact a person
receives rather than on a double. A hand-typed `source add` to the same URL leaves state that cannot
be told apart, which is the filesystem-level evidence that the seed runs `source add`'s transaction
rather than a copy. The empty mirror directory both leave is the acquisition transaction's and is
B-171. PR #40 is ready for owner review and the release-version decision.

**2026-09-21, CP-27 task 5 — the matrix found an interpreter-dependent test (D-374).** The first
`pr-check` for PR #40 (run `35566617453`) failed `unit` on Python 3.10, 3.11 and 3.14 with exactly
one failure: a seed test pinning `" https://example.invalid/team/registry.git"` as invalid. It is,
on the maintainer's 3.11.0, and it is not on CI's interpreters -- `urllib.parse` began stripping
leading C0 control characters and spaces in 3.10.12, 3.11.4 and 3.12, so whether a padded location
is a relative path or a clean URL was a patch-level property of the machine. `git_location_parts`
now refuses any location that is not exactly its own `strip()` before `urlsplit` sees it; refusing
rather than trimming, because these locations are identity-bearing (INV-253, `git_origin_key`) and
quietly repairing an identity makes two different things look the same.
`test_surrounding_whitespace_is_refused_on_every_interpreter` pins all five paddings and the clean
control, and deleting the guard turns it red here on the tab and newline cases -- the space cases
stay green locally, which is the disagreement being removed. The nine modules reaching
`git_location_parts` re-run green (79 tests), and `lint`, `format-check`, `typecheck` and
`docs-check` are clean. Task 5 remains open until `pr-check` is green on the fix.

**2026-09-21, CP-27 tasks 1-4 — one baked default Registry, implemented (D-373).** A release may
now bake one Registry into the wheel from `AART_CLI_DEFAULT_REGISTRY_ALIAS_AND_URL`, and a first run
with nothing configured connects it, makes it the default and says so. Unset bakes nothing and the
public wheel is unchanged, which `render_from` proves by rendering the committed module byte for
byte. Sixteen targeted mutations, each red then restored, are listed with their tests in
`docs/refactor/slices/CP-27-default-registry-seed.md`; mutation 3 survived its first run and the
finding was real -- `_SLUG_RE` is already anchored, so the only behaviour `match` adds is accepting
the trailing newline a release variable arrives with from `echo`. Scoped `make mutants` over
`configuration/seed.py`: 37/37 killed; over `scripts/inject_default_registry.py` it could not
collect, which is B-166 a second time. The strongest evidence is not a mutation:
`ARegistryThatCannotBeReachedLeavesNothingBehind` drives the real transaction against a real home and
a loopback port that refuses, and leaves no `config.json`. The release receipt records the effective
value, closing the last of issue #39's acceptance notes. Task 5 is the full suite, which runs on
`pr-check`. Six gates and the release, packaging, configuration, TUI, source and consumer suites pass
locally.


**2026-09-21, CP-27 planned — one baked default Registry (D-373).** Planning only; no product
code changed. The owner asked that a fork be able to carry its own Registry address so a first run
starts connected, and steered the design away from policy-as-validation to a plain default. Both
halves of the mechanism already exist and were confirmed by reading them: `aart_cli/_commit.py` is a
generated module overwritten by `scripts/inject_commit.py` in a copy of the tree before Poetry
builds (`scripts/release.py:169-179`), and `AART_CLI_REFERENCE_REGISTRY_URL`
(`.github/workflows/release.yml:75`) is a per-fork repository variable that deliberately has no
default (D-309). The collision with the existing `config.json` `default_registry` field
(`configuration/schema.py:483`) was found while reading the serializer and is recorded rather than
left to be discovered in implementation. CP-27 is five tasks, all `todo`; issue #39 carries the
specification; step 4 (README) depends on step 3, since the README's first run is pinned by
`tests/readme_tui_screen_test.py` and landing it first would document a build that does not exist.


**2026-09-20, README — authenticated install first, TUI first (D-372).** The owner asked for the
adoption page to lead with the Enterprise route rather than the public one, and for connecting a
Registry to be shown in the TUI before the CLI. The second half is a divergence from §168, which
already names the TUI the primary human route while the page ended with `Or do all five in the
TUI`. The page now opens with `gh release download` and the Releases page by hand, then `pip`,
`pipx`, `uv tool` and `uvx` from the downloaded file; public-repository installs live only in
`docs/install/installing-aart-v1.md`. The Add Registry frame is generated from `compose_frame` and
held by `tests/readme_tui_screen_test.py`, which a label-level mutation fails. Section order,
bounded orientation and licence-last are unchanged: `adoption_first_contact_test` 31 tests,
`install_routes_e2e_test` and `source_remediation_test` 23 tests, ruff, mypy and `docs-check` pass.


**2026-09-20, install guide — the documented download named no repository (D-371).** The owner
read the page and asked how a reader is supposed to know which project the wheel comes from. They
could not: `gh release download` with no `--repo` resolves the repository from the current
directory's git remotes, and that section is the one for a reader with no clone. Verified by
running the documented line outside a checkout, which fails with `not a git repository`. The line
now carries `--repo "<repository>"`, the placeholder the rest of the page already uses. The `gh`
stand-in requires the flag, so the omission is a red -- it refused the documented line before the
page was edited -- and `classify_command` tests the download before the placeholder, or the fix
would have silently made the one executed download route unrunnable. `install_routes_e2e_test`
red then green; ruff, mypy, `docs-check` and `source_remediation_test` pass.


**2026-09-20, post-release — the v0.4.0 wheel was never attached (D-370).** The `artifact /
release` job of run 35516056590 failed after the tag was cut: the release smoke installed the wheel
into a clean environment and ran `aart`, the pre-§169 executable, so it died with `[Errno 2] No
such file or directory: .../env/bin/aart`. `tests/release_artifact_test.py` asserted those exact
broken argument tuples, which is why no gate caught it. The executed name now comes from the
`PROJECT` constant the version assertion already used, and the same stale default was corrected in
`collection_new.py`, `registry_publish.py` and `vendor_scan.py`. Verified by building the 0.4.0
wheel and running the failing check locally: `release artifact passed:
aart_cli-0.4.0-py3-none-any.whl`. The composite action's `aart` shim is untouched and recorded as
B-167. The v0.4.0 release keeps no assets by decision: the release job checks out the tag it
builds, so re-running it would rebuild the same broken tree, and the owner chose to leave the
published tag alone rather than move it. The wheel arrives with the next release.


**2026-09-20, CP-26 complete — PR #29 matrix green, step 21 closed.** GitHub Actions run
`35505543309` passed the full canonical quality, integration/E2E and release-facing gates on all
required interpreters: Python 3.10 in 20m54s, Python 3.11 in 26m02s and Python 3.14 in 20m51s. The
aggregate `pr-check` job passed; the conditional private-image job was skipped by design. This is
the required broad evidence assigned to CP-26.21 by D-317. No local full-suite run duplicated it.
Together with the closed traceability rows and B-151 documentation correction below, all 23 CP-26
tasks are done. PR #29 remains open for owner review and the 0.4.0-versus-1.0.0 release decision.


**2026-09-20, CP-26.21 — CI install-route failure fixed (D-369), matrix rerun pending.**
Runs 35504777445 and 35504840836 failed the documented-install route case on all three interpreters:
only clipboard installation executed without optional host tools. Added the pip disk-install block
and allowed the driver to use its own gh stand-in without requiring a host gh. The existing E2E
case now simulates missing optional executables. It reproduced the original failure, passed with
the fix, failed after deliberately restoring the gh prerequisite, and passed after restoration.
Scoped Ruff/format, docs and diff checks passed. File-scoped mutmut was attempted but failed stats
collection because its isolated copy lacked the install document (B-166); no mutant score is claimed.
The full suite remains on CI, and CP-26.21 remains in progress pending the fixed branch's result.

**2026-09-20, CP-26.21 — B-151 closed, CI verification pending.** Updated public Registry
protocol and maintenance planning to approved records under `registry/versions/`, versioned
packages/references and the two derived catalogs. Fixed lock/build/publish/workflow descriptions
and the security scan example (`--registry`); marked QA-032's retired representation story as
historical. README already contained no obsolete layout prose. Corrected the same retired-entry
trust claim found in the vendoring tutorial. No runtime behavior or migration path was added.

Regenerated `docs/release/schema-freeze.json` because the protocol document is a normative input.
The exact freeze guard passed; appending an unrecorded normative change made it fail, and restoring
the document made it pass. `make docs-check` and `git diff --check` passed. Full quality, integration
and release-facing checks remain on PR #29 CI per owner instruction; no local full suite ran.
Step 21 is not complete until the required matrix succeeds on the updated branch.

**2026-09-20, CP-26.21 — the traceability closeout, and what the matrix was still claiming.**
Eleven rows had been carrying pending CP-26 proof. INV-243 and INV-246 read `PARTIAL`; INV-244,
INV-247 and INV-248 through INV-253 read `CONFLICT`, six of them with the words "No
implementation evidence yet" in their evidence column; INV-245 read `EVIDENCED` but still owed
CP-26.20 the local-alias half. All eleven were implemented by steps 18a, 19, 20 and 20a. A matrix that
says a shipped behaviour has no evidence is the same defect as one that cites a deleted test, in the
other direction: it is wrong about the repository, and a reader cannot tell which rows to trust.

Each row now names the module that owns the clause and the test cases that hold it, and reads
`EVIDENCED`. Two of them record that the contract itself moved rather than only that it was built.
INV-250 grades the external-service stage from a declared `reaches_service` plus a declared
expectation that holds (D-366) -- output shape alone never proved a fresh request, so the product
stopped implying it did. INV-251 is operator-attested because AART launches no harness at all
(D-368), which makes "current execution evidence" a thing a person produces, not a thing the tool
takes.

`traceability_matrix_test.py` holds the citations rather than the prose: cited files, package
modules and `file::Class::method` cases must all resolve. **Targeted mutation:** renaming one cited
case (`test_no_harness_is_started_and_coverage_says_so` → `…_said_so`) turned
`test_every_cited_test_case_exists_under_the_name_it_is_cited_by` red and nothing else; reverted, it
is green. The guard cannot check that a row's *claim* matches its evidence -- that stays a reading
job, and is why each row's characterization column says what the cited tests actually establish.

Not run here: the full quality suite. CP-26.21 owns it (D-317), and by the owner's standing
instruction it runs on CI across three interpreters through the pull request rather than locally.

**2026-09-20, CP-26.20a — the harness can check its own report (`aart-cli mcp report <path>`).**
Between composing the prompt and grading the file there was a gap: the session writing the report
had no way to learn its JSON was malformed, so a shape mistake surfaced only after that session was
gone. The new action runs every shape check the full route runs -- marker, version, entry shapes,
duplicates -- and skips only the correlation check, which needs a selection it does not have. It
says so in its own output instead of implying a completeness it lacks. `parse_smoke_report` takes
`requested=None` for exactly this; `test_the_shape_checks_do_not_ride_on_correlation` pins that
dropping correlation drops nothing else. `unit` 4762 OK, `integration` 424 OK.


**2026-09-20, CP-26.20a — the harness leg stops being something AART drives (D-368).**
Owner-directed. AART no longer launches a harness, submits a prompt to one, or reads its session.
`aart-cli mcp test --prompt` composes a prompt naming every selected installation, its MCP server
name as that harness sees it, the declared tool with resolved arguments, and the JSON report shape;
a person runs it in their own session; `aart-cli mcp test --report <path>` grades what comes back.

`aart_cli/io/harness_smoke.py` is deleted: `run_harness_smoke` (101 lines), `_claude_result` (35),
`HarnessRunner` (28), `_opencode_result` (24), `_events` (17), `_version` (10) and
`HarnessProcessResult` (5) -- **220 lines** -- had no reason to exist once nothing is driven. The
verified pre-invocation allowed-tools boundary, the 120-second whole-run deadline and owned-process
cleanup went with them, along with the capability gate that made Tabnine a special case. The
remaining 140 lines (prompt composition, assessment parsing, result conversion) have no effects and
now live in `aart_cli/application/harness_report.py`. Adding a harness costs no code at all.

*Corrected while measuring:* an earlier claim in this session that `_thaw`/`_freeze`/
`_as_call_result` were also deleted was wrong. A report still carries an MCP result that must become
an `McpCallResult`, so that conversion survives and merely moves. 220 removed, not 258.

**What is given up, and it is real.** Report evidence is operator-attested: AART cannot establish
that a report came from a real session, that the session was current, or that a tool result was
copied faithfully. It carries a distinct coverage value, `direct-and-attested`, is never conflated
with direct evidence, and INV-251 was replaced rather than quietly reinterpreted. §170.2, §170.3,
§170.4 and §170.5 were amended with it, including the enforcement paragraph -- the harness route can
no longer claim "unexpected operations are blocked", so it now says plainly that the direct client
blocks and the operator observes.

What keeps it honest is D-366, committed an hour earlier: a service claim needs `reaches_service`
plus a declared `expect`, and `expect` must carry a value only the configured service returns. An
invented or unfaithfully copied result fails rather than passes. The runner also keeps the verdict,
grading every carried result with the same evaluator the direct route uses.

Evidence: 12 tests on the new pure module and 12 on the command route, all green, plus 94 across the
MCP and authoring modules. Six targeted mutations, each restored. **Three of them first survived,
and each exposed a test that did not hold its own name:** taking the first JSON object rather than
the last passed because the fixture had only one object (fixed with a decoy the model would
plausibly emit); dropping `entry.called` passed because no fixture carried the self-contradictory
`called: false` with a result. Both tests were corrected and the mutations then died in exactly the
test that names the claim.

**2026-09-20, CP-26.20a — the service stage can now be reached, and the specification chose how.**
B-164 was blocking: `McpCallResult.service_observed` was the only thing that could turn
`mcp-to-external-service` into a `PASS`, nothing in the product ever set it, and the stage sat
unconditionally in the required set -- so `aart-cli mcp test` returned non-zero for every
installation that worked perfectly. Measured against a real stdio server, not reasoned.

The backlog offered two readings and **§170 rules out both**: (a) "any declared expectation upgrades
the stage" contradicts §170.3's "output shape alone does not prove a fresh network request", and
(b) "`NOT VERIFIED` does not block a zero exit" contradicts §170.5's "unverified required stages
cannot pass". The specification supplies the third reading itself -- the stage is graded from "the
selected tool's reviewed behavior **and** the observed result" -- so D-366 takes both: a new optional
`smoke_test.reaches_service` (the reviewed behaviour, `true` only) **and** a declared `expect` that
holds (the observed result). An absent claim is `NOT CONFIGURED` and outside the required set, which
is what lets a working installation exit zero. `service_observed` is deleted, not deprecated.

Evidence: `tests/mcp_smoke_stdio_test.py` now reaches `PASS` against a real launcher with the
declaration present, and the same run without the expectation does not. Targeted mutation --
relaxing `expectation.outcome is not PASS` to `is FAIL` in `_service`, which would let the author's
word alone carry the stage -- turns exactly two tests red, the evaluation test that names the claim
and the CLI test that keeps the capability exclusion narrow, and nothing else. The skeleton's
anti-drift oracle forced the new field into all five kinds' documents, live and disabled.

**2026-09-20, CP-26.20a — D-365's evidence is in, and what remains is not writable here.** The
entry below said the revision's implementation was pending and that existing tests did not
establish its claims. The first half is stale: the capability route, the 120-second whole-run
deadline, argument confinement, the English assessment contract and the default-off
`--show-response` are implemented. Tabnine returns `NOT RUN` with the capability reason and
coverage `direct` -- not `UNSUPPORTED`, as the entry below still describes it. The second half was
accurate, and is now addressed: five claims D-365 names had no test, and have one each.

- **Capability-based aggregation.** A capability-excluded harness does not fail an otherwise
  successful direct run, and its three stages are present as `NOT RUN` rather than absent or
  quietly green. Its companion holds the exclusion *narrow*: an unverified service stage still
  fails a direct run, so the first test cannot pass merely because `ok` ignored everything.
- **Argument enforcement.** A completed call to the declared tool with *different* arguments is
  not the declared operation, and the model's `ok` assessment about it does not rescue it -- which
  is the case that shows why the assessment is separate evidence (INV-251).
- **Deadline and process cleanup.** The deadline handed to the harness is the whole-run 120
  seconds rather than the declaration's call timeout, a timeout cannot pass, and the runner signals
  the *process group* it owns and reaps it, because an MCP server started by the harness is its
  child and killing the harness alone would leave a stdio server holding the installation's
  credentials.
- **Default non-disclosure.** No response reaches the report unless `--show-response` asked for it.

Five targeted mutations, each red in exactly the test that names its claim and each restored:
dropping OpenCode's argument comparison; killing the harness instead of its process group;
`coverage == "direct"` no longer excluding the harness stages; disclosing the response without the
flag; and collapsing the whole-run deadline to the call deadline. Lint and typecheck are clean and
the focused set is 37 tests.

**Still open, and still critical: B-162.** Live OpenCode and Tabnine runs and protected-service
evidence need real harness CLIs and a real protected service on the machine that runs them. That is
not something a test double can stand in for -- a substitute MCP configuration proves the adapter
fixture and not the user's installation (§170.4) -- so it is owner/manual evidence, not work a
further agent run can close. **CP-26.20a stays in flight; do not mark it done.**

### Current owner revision — capability-dependent smoke coverage (2026-09-20, D-365)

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

**2026-09-20, CP-26.20a in flight — installed MCP smoke verification (D-363/D-364).** The author
manifest now has one parser-owned optional `smoke_test` block, carried through canonical content;
`aart-cli mcp test` selects only concrete installed owners, validates the exact installed launcher
and configuration, executes one declared stdio tool call after schema preflight, and reports each
claim separately without raw values or transcripts. OpenCode and Claude adapters use their real
project discovery and one-operation permission ceilings. The focused set is 58 tests, including
Hypothesis properties; four recorded semantic mutations went red. Ruff and mypy are green.

The task is not done: Tabnine has no verified documented pre-invocation tool allowlist, so its
adapter reports its harness stages `NOT RUN` under coverage `direct` before sending a prompt (this
said `UNSUPPORTED` when written; the entry above corrects it), and required live OpenCode/Tabnine
plus protected-service evidence remains. This critical acceptance gap is B-162. Step 20's
disproportionate partial mutmut result is recorded as B-163.

**2026-09-20, CP-26.20 — a Registry repository on this disk is a Registry (D-350, D-362).**
`registry-local` is a fourth `SourceKind` carrying an absolute repository path and a *required*
branch, and it runs the same acquisition, validation, source store, Marketplace projection,
resolver, policy evaluation and installation as a remote Registry. What differs is two flags on one
snapshot request: `allow_local_transport`, which lets the bare managed mirror fetch from a
filesystem path, and `ref_is_branch`, which stops a tag of the branch's name answering for a branch
that was deleted. Because a bare mirror fetch reads only committed refs, "never switch branches,
never read the worktree, never fall back to HEAD" is a property of the acquisition already there.

Three questions had been spelled `kind is REGISTRY_GIT` while there was only one transport. They
are now `is_registry`, `is_git` and `is_local_checkout` on `ConfiguredSource`, and the two
`allow_direct_sources` checks and `configuration/policy.py` deliberately keep asking `REGISTRY_GIT`,
because they mean *reviewed remote*. Screen 21a gains a Transport row that Space cycles and relabels
itself for a local checkout.

Two rules that treated a Registry's own identity as this machine's name for it are gone (D-362):
`_approved_snapshot` required a version record's `registry` field to equal the configured alias, and
`compile_marketplace_graph` refused two sources declaring one `source_id`. Both made D-350's two
coexisting aliases impossible. Re-addressing now happens in exactly one function,
`load_configured_registry_versions`, which all four readers go through.

**Evidence, and what is still owed.** `tests/local_registry_checkout_e2e_test.py` (14 tests) drives
the CLI against a real repository holding three answers at once -- `main`'s 1.2.0, the selected
branch's 1.3.0 and an uncommitted worktree edit -- and asserts only the second is ever installed and
that the repository's HEAD, status, worktree and refs are unchanged afterwards.
`tests/configured_registry_alias_test.py` holds the re-addressing against a Registry whose content
calls it `company` while this machine calls it `local-registry`. Three targeted mutations are
recorded in the slice, each red in exactly the test that names its claim. The broad `unit` gate
(4702) caught two things the focused suites could not: a Hypothesis case in `compiler_graph_test`
that held the duplicate-source-ID rule, now the positive claim, and
`docs/release/schema-freeze.json`, regenerated for the one input that moved. After both fixes the
gates are green: `unit` 4705 OK, `integration` 424 OK, and
lint/format-check/typecheck/docs-check/validate/secret-shape-check clean. A scoped `make mutants`
over the changed modules has not been run and is the one outstanding piece; it is advisory under
D-134, and CP-26.21 owns the full release-facing verification.

**Found, not fixed:** an authored artifact cannot declare a dependency at all -- the author manifest
has no `requires` field -- so the dependency machinery below it is reachable only from hand-built
native packages. Recorded as **B-161** rather than papered over with a fixture that writes content
promotion never writes; it is why step 20's closure evidence is the re-addressing itself.

**2026-09-20, stale CP-26.18 handoff reconciled; focused verification only.** The supplied
handoff described `4fe1fe4`, steps 1–17 done and a 17/22 plan. The clean checkout was actually
`64db5c0` on `refactor/cp-26-legacy-removal`, with 18/18a done and 19 in progress (19/23 done).
Read the execution contracts, §164.7, D-312 and the current slice/NEXT; D-347 completed the old
step-18 branch-suggestion carry-over in 18a. No reopening or duplicate implementation is needed.

Focused verification passed all 76 tests in `registry_publication_readiness_test` (5),
`registry_publication_io_test` (11), `registry_publication_branch_test` (14),
`registry_push_cli_test` (12), `registry_publish_command_test` (3) and
`registry_workspace_lifecycle_test` (31), run through Poetry with `aart_cli.application`
imported first. The old `agent_artifacts` command is superseded by the completed namespace change.
These tests use controlled local fixtures; no external Registry was pushed. No runtime code,
task status, new product decision or backlog item changed. No full quality gate or new mutation
claim applies to this audit. Step 19's red-suite obligations below remain unresolved.

**2026-09-20, CP-26.19 — the Installed view addresses installations, and step 19 is verified
(D-361).** `unit` 4671 tests OK, `integration` 410 OK, lint/format-check/typecheck clean.

One function composes the key that addresses one installation:
`installation_key(coordinate, owner)` in `domain/installation_owner.py`, spelled
`<coordinate>#<harness>` with `+<profile>` where the harness has profiles and the bare coordinate
where a record names no owner. `InstalledInspection.installation`, `InstalledArtifactView.row`,
`ConfigurationFileView.row`, the TUI row list, `screens.artifact()`, `_inspections`,
`credential_dependants` and the health map read it, so three harnesses are three reachable rows
and an action is aimed at the one it names instead of at whichever a dictionary kept. This is the
"where this stops" of the entry below, repaid.

`configured_configuration_action_e2e_test` was rewritten rather than renumbered: an installation
owns one configuration file, so editing three harnesses is three reviewed edits, and the
harnesses nobody edited keep their file, their digest and the answer their server reports.

Two defects were found by running it. `marketplace update` on an artifact installed into two
harnesses was refused outright -- "an artifact was superseded twice" -- because
`propose_installation` matched previous states by unversioned coordinate; B-160 was reclassified
critical and closed, and supersession is keyed by the owner the previous state already carries.
And a Hypothesis property showed `skill_projection` reading a lone `\r` in a body as the
document's line ending, writing frontmatter no parser reads; detection is `\r\n` or `\n` now.

Five targeted mutations are recorded in the slice document with the test each one turned red,
covering `path_for`, `placements_for`, `configured_installation_action.inspect`,
`InstalledArtifactView.row` and `_supersession_key`. Scoped `mutmut` over
`domain/installation_owner.py` leaves `installation_key` with message-text survivors only.

**2026-09-20, CP-26.19 in progress — one installation per harness, and the record is keyed by it.
Superseded by the entry above; its "NOT VERIFIED" no longer holds.**

`io/artifact_placement.placements_for` replaces `placement_for` and answers with one placement per
harness, each carrying its own `InstallationOwner`, its own tree composed through
`installation_tree_root` against that harness's `MANAGED_TREE_TARGETS` directory, and its own
configuration file. Both receipt shapes carry the owner, through serialization and through
`DesiredState`, and `LocalReceiptStore` digests the owner into the record path -- so an artifact
installed into two harnesses is two records rather than one written twice. `records_for(coordinate)`
is the reader for the questions that are genuinely about the artifact and not about one of its
installations.

Two coordinate-keyed dicts were found shadowing one installation with another rather than
theorized: `planned` in `io/configured_installation_action.inspect`, which made both members of a
two-harness install fail preflight as "installed state changed after Review", and `available` in
`record_installation_transaction`. Both are keyed by `(coordinate, owner)` now. The first was
caught by an existing E2E test rather than by a new one, which is the argument for having kept it.

D-354's cross-target refusal and D-355's `HARNESS_PLACEHOLDER` launcher composition were deleted
rather than disabled, along with `domain/placement.py`: once a placement belongs to one harness the
address is concrete and there is nothing left to compose at run time. The five tests that described
that workaround were replaced by tests of what replaced it.

**This entry claimed no verification when it was written**, and the entry above pays that debt:
the red modules it listed were all waiting on the Installed view and the TUI focus key, which is
what `installation_key` fixed. The three targeted mutations it owed are among the five recorded in
the slice document.

**2026-09-19, CP-26.19 in progress — the managed tree has a measured base (D-359).**
`MANAGED_TREE_TARGETS` in `domain/harness.py` records which directory of each harness's own AART
may keep an installation's payload, launcher, runtime and configuration in: `.claude`, `.tabnine`,
`.codex`, `.opencode` and `.config/opencode`, one row for every (harness, scope) pair any other
measured table in that module names. `domain/installation_tree.py` has held the §169.3 policy
against a `harness_root` argument since 18a precisely so the rule could be written without
inventing a harness fact (D-346); this is the fact, and it is the prerequisite for wiring the
module.

Two claims are held by tests rather than by prose. No row names a directory nobody measured --
each managed root is checked, over the tables themselves, to be a directory some existing measured
target for the *same* harness and scope already sits in. And every harness this build can place
into has a row, because a pair another table names and this one does not would be an installation
with nowhere to keep half of itself. Tabnine's row is `.tabnine` at both scopes rather than
`.tabnine/agent`, which is that build's agent-settings directory and is evidenced at project scope
only.

Evidence: `make unit` passes; lint, format-check, typecheck, docs-check and secret-shape-check pass.
Three targeted semantic mutations were red on their named tests and restored -- narrowing Tabnine's
row to a directory nothing evidences at user scope, dropping the Codex project row, and pointing
OpenCode's user row at `.opencode`. A fourth survived and was read as the finding it is: the
validator's trailing-separator guard was already covered by its empty-path-part check, so the dead
branch was removed rather than given a test. Scoped mutmut over `domain/harness.py` killed every
mutant of the new code; the survivors elsewhere in that module are outside this slice and are
pre-existing. Nothing calls `installation_tree_root` yet, so it stays in
`DELIBERATE_NON_RUNTIME_MODULES`. CP-26 remains 19/23 with step 19 in progress.

**2026-09-19, CP-26.19 in progress — the harness reads the installation's name (D-358).**
`installed_name_for(coordinate, scope)` reaches placement, so a delivered Skill lands at
`.claude/skills/code-review-company-project` and the same artifact at user scope is a second
directory. The delivery records `projected_name`, `projected_description` and, for a Skill only,
`projected_document`; `package_delivery` applies that projection before taking the tree digest and
`DeliveryEffectInterpreter` applies the same function after copying, so the recorded digest
describes what is on disk and a clean install does not read as drift. The payload stays
byte-for-byte what the Registry approved. MCP registration keys follow the same name, so `.mcp.json`
holds `github-company-project`.

One real regression was found and fixed inside the change: `consumer_machine` rebuilt a delivery's
expected destination from the *authored* name to decide which installations a status view holds, so
`marketplace status` listed nothing after any delivered install. It was green in every delivery test
and visible only end to end.

Evidence: `make unit` passes 4728 tests with one skipped; lint, format-check and typecheck pass.
Four targeted semantic mutations were red on their named tests and restored -- the authored name in
the destination, the executor skipping the projection, the digest taken before it, and the status
view's lookup. Scoped mutmut over `skill_projection.py` left 32 survivors; the two real ones are now
held, and one was a defect rather than a test gap (`\n` rows written into `\r\n` documents).
Hypothesis holds the universal half: the authored body survives whatever was written, and projecting
twice says what projecting once says. CP-26 remains 19/23 with step 19 in progress.

**2026-09-19, CP-26.19 in progress — Screen 07 collects once per installation.** D-357 completes
the visible collection half of D-353. Config and credential rows are keyed and labelled by their
installation owner; `_one_row_per_input` and `_addressed_to_owners` are deleted, so accepting one
row cannot answer another installation. The action maps an owner-qualified row back to exactly one
fresh draft field and creates one `OwnedInputSource`; stale rows are dropped. The TUI E2E enters a
value three times and installs only the two selected harnesses. Different ordinary values still
meet D-354's explicit refusal until the private runtime projection is per owner.

Evidence: the red-first multiple-row assertion failed against the collapsed screen; an owner-key
mutation made exactly the named E2E red and was restored. The focused set passes 61 tests and
`make unit` passes 4654 tests with one skipped. The previously owed address/component mutations and
scoped runs were completed; one test-provider gap was closed. File-scoped mutmut for
`consumer_ui.py` expanded to 2502 unrelated mutants and was stopped after 253; B-158 records that
tooling limitation. CP-26 remains 19/23 with step 19 in progress.

**2026-09-19, CP-26.20a minimal smoke contract accepted — implementation pending.** D-351
records the two-field `smoke_test` declaration, optional arguments/expectations, default 15-second
tool-call deadline and generic MCP error/schema evaluation. Existing tool outputs need no custom
format. Separate invocation success from optional assertions and actual service evidence; an
unproven service claim is NOT VERIFIED. The full hierarchy, real harness execution evidence and
read-only boundary remain. Specification, task acceptance, traceability, author guidance and active
handoff are updated; no task/status or runtime code changes. No new backlog item was necessary.

Verification passed: `make docs-check`, all five `tests.traceability_matrix_test` cases,
`handoff-plan validate` (27 epics / 161 units / 157 done), `git diff --check` and a focused scan
for superseded mandatory-assertion wording in active specification/task/handoff sections.
No runtime tests or mutations apply to this documentation-only contract update.

**2026-09-19, CP-26.20/20a local Registry flow clarified — implementation pending.** D-350
records local repo path + selected branch + alias → ordinary installation → installed-MCP smoke
tests. No new Candidate Test Install process is required. Add/Sync uses the selected branch's
committed snapshot independently of checked-out HEAD/worktree edits; missing branches and invalid
successors preserve last-known-good state. Specification, slice, author guidance, B-143 and active
handoff agree. No task/status changes or runtime implementation are claimed.

Verification passed: `make docs-check`, five `tests.traceability_matrix_test` cases,
`handoff-plan validate` (27 epics / 161 units / 157 done) and `git diff --check`.

**2026-09-19, CP-26.19 naming scope accepted — implementation pending.** D-349, §169.7 and
INV-253 add versionless artifact/Registry-alias/scope names within actual harness discovery and
name grammars, installed-only skill projection, and collision refusal. The owner explicitly
includes Keychain: complete owner plus input id determines service/account addresses; readable
labels use opaque root discriminators, and same-owner updates keep stable references. Acceptance
covers independent projects/profiles/aliases/inputs, no raw roots or secret material, and isolated
rotation/deletion. Issues #26/#28 map to existing task 19. No task/status change, runtime code
change or implementation evidence is claimed; order remains 19 → 20 → 20a → 21, 23 tasks / 19 done.
Enterprise index release customization is explicitly deferred in B-157.

Verification passed: `make docs-check`, five `tests.traceability_matrix_test` cases,
`handoff-plan validate` and `git diff --check`. A before/after plan comparison confirms only task
19's title changed in this segment, preserving all ids/statuses and the 23/19 counts; INV-253 has
one definition and one pending traceability row. No runtime tests or broad quality gate apply.

**2026-09-19, CP-26.20a accepted — installed-MCP smoke verification, implementation pending.**
The owner added CLI-only testing of all or selected already installed MCPs, both local
Candidate/Registry test installations and ordinary user installations from remote Registries.
§170, INV-248–252 and D-348 retain the full configuration/protocol/service/model-provider/harness
hierarchy. Only the predeclared read-only operation and arguments may execute. OpenCode CLI and
Tabnine CLI require real acceptance evidence; Claude Code is an additional adapter. Documentation
recommends local install/test before public Registry publication and consumer batch verification.
No TUI, scheduled CI or implicit setup mutation is included. Issue #27 maps to this task; B-073
remains open for scheduled live CI. Plan order is 19 → 20 → 20a → 21, **23 tasks / 19 done**;
existing statuses are unchanged and step 19 remains next. This segment changes documentation and
planning only; no smoke runner or new runtime behavior is claimed.

Verification passed: `make docs-check`, all five `tests.traceability_matrix_test` cases,
`handoff-plan validate`, a comparison preserving every pre-existing task/status and all other
epics, five unique new invariant definitions with pending traceability rows, and `git diff --check`.
No broad quality suite or runtime mutation testing applies to this documentation-only segment.

**2026-09-19, CP-26.18a complete — Push names the action that produced its commit.** The final
18a carry-over is implemented. Successful Registry init, rebuild, single promotion and bulk
promotion leave typed origin context in the reducer; a single promotion derives
`<artifact>-<version>` from its reviewed transaction. Push turns that context into
`aart-cli/init-registry`, `aart-cli/rebuild-registry`, `aart-cli/promote-<artifact>-<version>` or
`aart-cli/bulk-promote` without treating the suggestion as an operator-selected target. Restarted
sessions and unusable subjects fall back to `aart-cli/registry-update` (D-347). The per-origin
targeted mutation went red and was restored; scoped mutmut killed all 135 mutants in
`domain/publication.py`. `make unit` (4596 tests, one skipped) and `make integration` (402 tests)
reran step 16's executable install/README contract; lint, format, type, packaging, documentation and
secret-shape gates also passed. Step 19 is next. No broad `make quality` ran (D-317/D-334).

**2026-09-19, CP-26.19 in progress — every installation reaches its own Keychain item.**
`io/consumer_actions.py` addresses a secret with `credential_address(field.owner, field.input.id)`;
the per-machine `aart.<sha256(home)[:12]>` service is deleted, not kept beside it (D-334). Three
things moved with it in one slice, because any alone leaves the product broken. The launcher is one
file registered with every harness, so `plan_artifact_installation` carries
`credential_service_template` to `generate_launcher` (D-355) and the substitution happens inside an
argv word, since a provider may name the service as its own argument or fold it into one reference
string; the sentence the launcher prints when it cannot read the item passes the composed address
as a `printf` argument rather than substituting into prose. The placement carries both the template
(launcher text, naming nothing anyone holds) and `credential_addresses` (every installation's
concrete item), and the latter is what a provider is inspected for and what the receipt records
through `PlannedInstallation.credentials`. `prepared_placements()` folds each owner's own address
back to the template and compares what remains, so separate items stop reading as a disagreement
while a reference pointing anywhere else still refuses (D-354, narrowed). Reconciliation stopped
naming a credential component by its declared input alone (D-356): four installations of one
artifact name one component four times, which `DesiredState` refuses, so
`credential_component_names` names a whole set — an input still naming one item keeps exactly the
name it had, one that does not is suffixed with a short digest of its address, and both the desired
state and the observation take names from that one function. The characterization that changed is
the one that said it: two artifacts declaring one input were asked for once with both owners in a
single briefing and are now asked for separately, each in front of its own author's guidance. The
recording provider double held one `present` flag for every address, so storing one installation's
item made every other look ready and the second of two artifacts failed its pre-execution check
with "installed state changed after Review"; it now holds state per item, as a provider does.
Evidence: focused suites, `lint`, `format-check` and `typecheck` green. The later Screen 07 segment
completed the owed targeted mutations and scoped runs and reran `make unit`: 4654 tests pass with
one skipped.

**2026-09-19, CP-26.19 in progress — one launcher, four addresses.** `generate_launcher` composes
its credential address instead of carrying one (D-355). Given `credential_service_template` — the
installation's service with its harness left open as `HARNESS_PLACEHOLDER`, built from the same join
`credential_address` uses so the two cannot drift — the launcher emits the harness preamble it
already needed to find its configuration file (D-264), composes `AART_CLI_SERVICE` around
`"$AART_CLI_HARNESS"`, and substitutes it for the service element of the provider's resolution argv.
One generated file therefore reaches four Keychain items. Nothing composed is evaluated: `$1` is held
to a canonical slug before anything is built from it, each side of the template is single-quoted, the
placeholder itself is refused unless it is letters, digits, underscore or hyphen, and a template must
leave exactly one slot open. A provider whose argv does not name the service is refused
(`launcher-provider-unparameterised`) rather than silently given one address for every harness.
Evidence is executed, not inspected: the generated launcher runs against a stub provider that reports
the service it was asked for, once as `claude` and once as `opencode`, and the two differ and each
equals `credential_address` for that harness. 31 tests; one targeted semantic mutation — the composed
address naming a fixed harness — red on exactly the test that names it, then restored; scoped mutmut
286/316 killed, 28 unreached, two survivors both real and now held (`_error` could drop its message;
`partition` could become `rpartition`, which the one-slot guard makes equivalent). `lint`,
`format-check`, `typecheck`, `docs-check` green; dependent projection, proposal, verification and
planning suites green. No broad `make quality` (D-317). Without a template the launcher is
byte-for-byte unchanged, which is what lets this land before its call sites move: threading the
template through `plan_artifact_installation` belongs in one slice with writing the secret at
`credential_address` and deleting the D-354 divergence refusal, because a launcher reading the new
address before the secret is written there would find nothing at it.

**2026-09-19, CP-26.19 in progress — who an installation is.** `domain/installation_owner.py` is
the complete owner §169.4-6 names: Registry alias, artifact kind and name, scope, normalized
concrete root, harness and profile. The version is dropped inside `installation_owner()` so no
caller can keep it, because an owner that moved with the version would make every compatible update
ask for every value again. `credential_address()` derives
`aart-cli.<harness>.<profile|->.<scope>.<alias>.<kind>.<name>.<16 hex of sha256(root)>` with the
declared input as the account (D-352): readable labels for everything an operator needs to
recognize, the root hashed because a project directory is frequently a client's name, a slot the
profile keeps even when empty so the labels cannot shift, and a refusal rather than a truncation
above 255 characters. What it replaces is live and is why it exists — `io/consumer_actions.py`
addresses one Keychain item as `aart.<12 hex of the user home>` per declared input, so one artifact
in two harnesses, two scopes or from two Registry aliases reaches the same item, and rotating or
deleting for one installation silently does it for the others. That call site cannot adopt this
until the same step stops composing one field per `InputId` across artifacts, so the module is
recorded in `DELIBERATE_NON_RUNTIME_MODULES` with that dated reason and the next commit removes it.
Evidence: 15 tests including two Hypothesis properties (two addresses are equal exactly when the
owners are; no address holds the root or outgrows the bound), two targeted semantic mutations each
red then restored, and scoped mutmut killing 44 of 62 — one survivor was a real hole, a non-string
root returning `TypeError` instead of a refusal, and is now held. `lint`, `format-check`,
`typecheck`, `docs-check` and `validate` green. No broad `make quality` (D-317).

**2026-09-19, CP-26.19 in progress — every target collects its own answers.** The unit of
collection is `InstallationOwner`, not `InputId` (D-353). One field per `(owner, declared input)`,
one `BoundInputs` per owner, and answers that carry the installation that gave them
(`OwnedInputSource`). `placement_owners` names those installations from the harnesses a placement
actually reaches, through a registration target or through a delivery, merge or settings entry.
Two deletions rather than settings: `INPUT_DECLARATION_CONFLICT`, because two artifacts declaring
one id differently were a conflict only while the id was the key, and
`InstallationInputField.dependants`, because a field has exactly one owner and that list was what
made four installations share one value. §165.19's "a contract change must not touch credentials
owned by any other installation" is now held by separation instead of by refusing the pair.

Planning is not per installation yet and the gap is named (D-354). Where one placement's owners
answer ordinary configuration differently, `prepared_placements()` refuses by name until the
runtime projection becomes per owner. Screen 07 now uses `InputView.row`, shows one row per owner
and sends each answer only to that owner (D-357); `credential_address` is live and the launcher
composes its harness-specific service. Evidence: the original composition segment's `make unit`
passed 4628 tests; five targeted semantic mutations each went red then restored, one after exposing
a real multi-artifact hole; scoped mutmut killed 73 of 94 with one real argument-guard survivor now
held. The later form segment passes 4654 unit tests. No broad `make quality` (D-317).
`domain/installation_owner.py` is runtime-reachable and its reachability exception is removed.

**2026-09-19, CP-26.19 in progress — the name the harness shows.** `installed_name()` projects the
same owner to §169.7's harness-visible spelling: artifact name, Registry alias and scope joined
once — `github-company-project`, `github-company-user`. No version, because a name that moved with
every update would rename a directory the harness had already discovered; no harness and no root,
because the name lives inside that harness's root and a readable name is not an identity, which is
what `credential_address` carries. The composed name is held to the published skill contract that
OpenCode, Agent Skills and Tabnine CLI all discover — lowercase alphanumeric, single hyphens, 1-64
characters — so one bound serves every adapter. `installed_names()` names a whole operation at once
because the join is ambiguous by construction: the separator is legal inside the labels, so `github`
from `company-user` and `github-company` from `user` both spell `github-company-user-project`.
Neither is wrong and neither can be disambiguated silently, so the set is refused before a directory
exists to overwrite; an owner listed twice is not a collision with itself. Evidence: 26 tests, four
targeted semantic mutations each red then restored (scope dropped from the join, the length bound
removed, a collision accepted, a repeated owner counted twice), and scoped mutmut, whose two real
survivors inside these claims are now held — the `>`/`>=` boundary where §169.7 makes exactly 64
legal, and a refusal that could lose its remediation unnoticed. `lint`, `format-check`, `typecheck`,
`docs-check` and `validate` green; focused tests across the credential and input seam green. No
broad `make quality` (D-317). Still not runtime-reachable: the per-owner split of
`application/installation_inputs.py` is what removes the exception, and it is the next commit.

**2026-09-19, CP-26.18a in progress — the filesystem's names, and one portable home.** Two more
commits on `refactor/cp-26-legacy-removal`. `0fadd69` moved every name the filesystem sees: author
manifests `aart-cli.yaml`/`aart-cli.json`, generated `aart-cli-registry.json`,
`aart-cli-source.json` and `.github/workflows/aart-cli-registry.yml`, the managed marker
`<!-- >>> aart-cli memory:<name> >>> -->`, the project state directory `.aart-cli`, payload formats
`aart-cli-<kind>-v1`, compliance levels `aart-cli-native`/`aart-cli-compatible`, schema ids
`aart-cli.dev/<kind>/v1`, the `aart-cli-baseline` security provider and every `AART_CLI_*`
environment and CI variable. Three of those are content-addressed, so the rename is a format change
and is meant to be; a regular expression cannot see an assembled name, and the two places that
assembled one (`f"aart-{kind}-v1"` in a security fixture, the marker's literal text in two block
tests) were caught by the gates rather than by the sweep. `AART_DUMMY_USER`/`AART_DUMMY_TOKEN`
stayed: they belong to a fixture artifact, and an artifact binding whatever variable it likes is
what they demonstrate. `d113812` gave the product one home — `AART_CLI_HOME` if set, otherwise
`<user-home>/.aart-cli`, identical on macOS and Linux, no XDG or platform root anywhere near it.
Machine policy deliberately did not move with it, because a rule an environment variable can step
around is not a rule (D-344). `plan_factory_reset` was rewritten rather than renamed: it names the
managed entries and the configuration lock and never the home itself, so a reset cannot delete
whatever a variable pointed at, and a file the tool did not write inside its own home survives one
(D-345). `domain/installation_tree.py` holds §169.3's
`<harness root>/aart-cli/<kind>/<alias>/<name>` with the harness root as an argument, because which
directory each harness tolerates is measured in step 19 (D-346), and it is named in
`DELIBERATE_NON_RUNTIME_MODULES` with that dated reason until 19 wires it.
`docs/configuration/application-home-v1.md` documents the home and what the variable cannot move;
nothing documented it before, and the documentation-index gate is what noticed. Evidence: `make
unit` (4590 tests), `make integration` (402), `lint`, `typecheck`, `format-check`,
`packaging-check`, `docs-check`, `secret-shape-check`, `validate`, and four targeted semantic
mutations each red then restored; scoped `make mutants` over `configuration/paths.py` left fifteen
survivors, none of them a claim the slice makes. No broad `make quality` (D-317). Still open in the
step: the Push review's branch suggestion carried in from step 18 — its seam is traced and its
design written into the slice, with nothing implemented and a clean tree — and step 16's executed
installation/README contract re-run against the changed advertised commands.

**2026-09-19, CP-26.18a in progress — the name the machine sees.** The import package is
`aart_cli` (254 modules moved; nothing imports `agent_artifacts` any more), the single console
script is `aart-cli`, `prog` matches it, and every command line the product prints, documents or
executes begins `aart-cli ` (125 files). What carried the old name outside the package moved with
it: the Enterprise CI shim writes and version-checks `$bin/aart-cli`, the pin file is
`.aart-cli-version`, the diagnostic is `aart-cli-version-unsupported`, and
`scripts/distribution_smoke.py` looks for `aart-cli` on the routes it installs. The schema freeze
was regenerated in the same change because the rename moved every normative schema input's path,
which is exactly the case D-275 put in the unit gate. Two guards earned their keep rather than being
weakened: the install-route gate reported `documented install line installed no \`aart\``, catching
the one place the sweep had not reached, and the first-contact guard started reporting five invented
commands -- all from the Product Specification, which names commands the executable does not have
yet, on purpose, so it is now the one linked document that is not instructions to a reader, with
that reason recorded in the test. Nothing bridges: no alias, no fallback reader, no old-path probe
(D-334). Evidence: `make unit`, `make integration` (402 tests), `lint`, `typecheck`,
`format-check`, `packaging-check`, `docs-check`, `secret-shape-check`, all green. No broad
`make quality` (D-317). Still open in the step: manifest and generated-file names, managed block
markers, `.agent-artifacts`, `AART_*` -> `AART_CLI_*`, schema/URI ids and the branch prefix; then
`AART_CLI_HOME` with the §169.2 layout and the adapter-owned installation path policy.

**2026-09-19, CP-26.18 in progress.** Push belongs to screen 46's local workspace row and to
nothing else; the commit screen offers no `p`. Readiness is computed, never asserted: one gate list
in `registry_commands/publication.py` feeds `registry publish`, `read_registry_workspace` and the
generated workflow, and the list says where each gate runs -- rendering it whole had put `lock`
back into every generated registry's CI, the gate CP-26.5 removed because over the approved
representation it resolves nothing (D-342). Moving the list out of a `bytes` template made
`EveryVisibleCommandMentionTest` see a command it had never been able to read, and it was wrong:
`aart-cli registry validate --source . --strict --frozen` has been in every generated registry since
`0.0.1` and the CLI accepts neither flag, so that CI step has always failed (B-156). Recording
screen 46j in the frame matrix found three more faults -- labelled facts drawn among the rows,
`v`/`?`/`q` swallowed on the `continue` row, and four copies of the branch question, now
`needs_a_new_branch` (D-343). Evidence: `make unit` (4556 tests, green), `make typecheck`, Ruff,
and four targeted mutations each red then restored. No broad `make quality` (D-317). The slice
record names what the step's acceptance list still does not cover.

**2026-09-19, CP-26.17 complete.** `M1F1` is no longer an operational default anywhere a
deployment could inherit it. The generated workflow's `TOOL_URL` no longer carries a repository:
unset means empty, and the Git arm stops listing `AART_PACKAGE`, `AART_WHEEL_URL`, `AART_TOOL_PATH`
and `AART_TOOL_URL`/`AART_REPOSITORY` rather than cloning the maintainer's repository from an
instance where it does not exist (D-341). The generated Registry README, the registry-init
remediation in `curation/runtime.py` and the Enterprise rollout guide agree with that. The release
checklist's `approved_registry_origin()` lost its constant, so a fork no longer reconciles against
somebody else's registry; `release_test` now sets `REFERENCE_REGISTRY_URL` in `setUp`, which is what
a release run does, and its fixture origin is neutral -- it had been the maintainer's registry and
the script's default at once, so those tests passed by agreeing with a constant. `pyproject.toml`'s
project URLs named the predecessor repository and are corrected; the Product Specification's target
repository, the CHANGELOG and these records are facts rather than defaults, which is the line D-309
draws. The workflow's refusal is executed by the test, not read. Evidence: 6 tests in
`maintainer_default_test`, `make unit`, `make typecheck`, `make docs-check`, Ruff. No broad
`make quality` (D-317).

**2026-09-19, CP-26.16 complete.** The documented install lines are executed.
`run_install_routes` extends `scripts/distribution_smoke.py`, which already built and validated a
wheel: it puts that wheel where an authenticated download would leave it and runs the fenced blocks
of `docs/install/installing-aart-v1.md` with `X.Y.Z` substituted, through a shell, as written. Five
execute -- `uv`, `pipx` and `python -m pip` from the clipboard, `uv` and `pipx` from a file -- plus
the `gh release download` line this step added to the page, the concrete authenticating CLI the
Enterprise section previously only alluded to. Each answers `aart-cli --version` with the built version.
Four are declined with a reason recorded, and an unrecognised line fails the gate, so a line added
to the page must be declared runnable or unrunnable by whoever adds it. The `gh` stand-in parses its
arguments the way the real one does and refuses anything else; what it cannot prove is that a remote
answers, which is why the URL row stays declined as `network`. `UV_TOOL_DIR`, `PIPX_HOME` and their
bin directories are redirected into the workspace, so the gate cannot reinstall the developer's own
`aart` from a throwaway wheel. No eleventh quality gate: `integration` discovers `*e2e_test.py`, and
the structural half is loaded into the same test so that gate does not prove the lines work on a
page whose shape it never checked. Four targeted mutations -- a pip flag that does not exist, a `gh`
flag the real `gh` rejects, an unclassifiable line, a drifted wheel name -- each failed it.
Evidence: `make integration`, `make unit` (4537), `make typecheck`, `make docs-check`, Ruff check
and format. No broad `make quality` (D-317).

**2026-09-19, CP-26.15 complete.** The README's detail moved off the page into eight documents the
index already reaches, verbatim: 639 lines out, 783 down to 152, nothing rewritten. Install and
quick start, consumer lifecycle with MCP setup and reading/checking/undoing a setup, writing an
artifact, maintaining a registry, running inside a company, canonical package with interface and
verification, development dependencies with the ten gates, and releasing now live under
`docs/install`, `docs/using`, `docs/authoring`, `docs/registry`, `docs/ci`, `docs/development` and
`docs/release`. The page is the four sections §1.6 asks for, held as the whole ordered list rather
than as "the licence is last": a section growing back is the failure the move was for and would pass
a claim that only looked at the end. Moved-not-discarded is held by tests that read the destination
documents by path -- `InstallDocumentTest`, `QualityGateDocumentTest`, `ReleaseDocumentTest`,
`RegistryDocumentTest` in place of `ReadmeAdoptionTest` -- with every claim unchanged. The
command-surface claim widened to the README *and the documents it links* (D-338), read from the
page's own links: narrowing it would have reported the move as missing documentation, and widening
to all of `docs/` would let a file no route reaches count as documented, which D-336 refuses. One
gate would have been wrong at the new depth (D-339): `../../releases` reaches the repository root
from the README and `blob/branch/` from two directories down, so `docs_check` now computes the
fork-safe forms per file, red test first, refusing both the too-short and the too-long form. Seven
targeted mutations each failed the tests that name the claims they attacked; deleting the install
document failed three, correctly. `INVARIANT_TRACEABILITY.md`'s INV-101 citation was repointed at
the renamed class, caught by the traceability gate. Evidence: 31 adoption tests, `make unit` (4534),
`make typecheck`, `make docs-check`, Ruff check and format. No broad `make quality` (D-317).

**2026-09-19, CP-26.14 complete.** `## What AART is` is the second section and `## One contract`
is absorbed into it: what AART is a package manager of, all five artifact families, the four places
an artifact passes through -- Source, Candidate, Registry, Marketplace, introduced and tested in
that order -- then the three roles on the consumer's side, then the one-interface rule. The
explanation is bounded as a ratio rather than a number: under half the length of the route it
explains, 22 lines against 72. `## Documentation` follows, grouping all 25 public documents into
nine categories; before this step the README linked 15 of them. The index holds the direction
`docs-check` cannot -- that gate refuses a link with no target, this test refuses a public document
with no link -- and a separate test refuses any link into `docs/refactor`, which is the migration's
working record rather than something a reader is offered. Six targeted mutations: five failed
exactly the test naming the claim they attacked, and moving the orientation above the route failed
four, correctly, because it breaks the ordering and empties the section at once. One of them found
a real defect in this step's own test: "shorter than the route" admitted forty lines of invented
architecture, so the claim is now half the route and the mutation fires. `make unit` also surfaced a drift this step did not cause: the two protocol documents are normative schema inputs, the specification-alignment commit added warning banners to both, and `docs/release/schema-freeze.json` was not recomputed (D-275). `make release-freeze` was run; the diff is those two digests alone. 28 tests in
`adoption_first_contact_test`, `make unit`, `make typecheck`, `make docs-check`, Ruff check and
format are green. No broad `make quality` ran, under D-317.

**2026-09-19, contract consistency audit complete.** The Product Specification's ownership,
Collection aggregation, version identity and input invariants agree with §169. The invariant matrix
now includes INV-243–247 and withdraws affected historical completion claims. Root execution
instructions, CODEX_GOAL, slice index and local handoff identify the current CP-26 stream and focused
gates. No implementation task is marked done: 13/22 complete, 14 next, 18a/19/20 pending. See
`CONTRACT_ALIGNMENT.md` for the reviewed surfaces and remaining implementation/documentation work.

**2026-09-19, installation design accepted; implementation pending.** Product Specification §169
and D-332–D-334 establish `aart-cli` as the active namespace, `~/.aart-cli` / `AART_CLI_HOME` as
one portable macOS/Linux home for canonical content and metadata, and harness-owned private
installation files/runtime/configuration. Each new target collects its own inputs; four harnesses
mean four configuration/credential sets with no sharing, copying or cross-target prefill. Central
receipts hold references/digests, never artifact configuration values or secrets. Administrator
policy and secret providers remain outside the user home authority. CP-26.18a is added before 19;
19 now owns full target isolation and B-150 as mandatory acceptance. There are 22 tasks, 13 done;
14 remains next. Remote/local Registry aliases remain distinct entities and path namespaces even
for identical packages. Breaking changes are accepted throughout CP-26; no compatibility machinery
is required. Implementation checks stay focused and proportional, with full gates only at task 21.
This is a planning/specification segment, not an implementation or verification
claim for 18a/19. Existing task statuses and live installations are untouched.

**2026-09-19, CP-26.13 complete.** The README opens with the route a new user runs: install AART,
connect a Registry, find the artifact, install it into a harness, verify -- then the TUI as the
route for a person. `## One contract` and the three-names warning moved below it; nothing was
discarded, and `## Install and quick start` keeps its heading and content because step 16 still
gates it. Everything unknown is a placeholder and the section names no host, for the reason D-277
gives. The route is held as commands rather than prose: `QuickStartRouteTest` hands every `aart …`
line in the section to the shipped parser with placeholders substituted, and also holds the
ordering, the five steps, review-before-apply, and the absence of any address a fork would correct.
Three targeted mutations each failed only the test naming its claim. 20 tests in
`adoption_first_contact_test`, `make unit`, `make typecheck`, `make docs-check`, Ruff check and
format are green. No broad `make quality` ran, under D-317.

**2026-09-19, CP-26.12 complete.** `aart-cli author init` now
generates all five kinds the parser accepts: `guideline`, `hook` and `memory` joined `mcp` and
`skill`, and `GENERATED_KINDS == tuple(sorted(get_args(AuthorKind)))` is now a test. Evidence for
each shape was taken from the compiler rather than chosen: `native_tree` requires a guideline and a
memory payload to be **exactly one** Markdown document and nothing else, which is why neither
skeleton can offer a dependency file and the closing note says so; a hook's `hook.json` is
*authored* (unlike `mcp.json`, reserved for the compiler) and `package_hook` requires its `command`
to begin `${SCRIPT_DIR}/` and the file it names to be in the payload **and executable**.
Compilation does not catch a non-executable script -- installation does -- so `AuthorSkeleton`
payload entries became a `PayloadFile` value carrying an `executable` flag and
`write_author_skeleton` chmods it. Three kind-specific tests now hold those downstream shapes, and
five targeted semantic mutations each failed the tests naming their claim. Scoped mutation of
`skeleton.py` killed 771 of 1045; of the 274 survivors, 245 are case flips on generated prose and
the rest are about where a disabled block is *placed*, which the parsed-document oracles cannot
see (B-155). Two survivors were real and became tests rather than backlog: nothing asserted
`AuthorSkeleton.kind`/`.name`, and the refusal for an unknown kind could stop naming the kinds this
build does generate. The 65 tests in the three author modules are green. `make integration` passed 398 tests in the
sandbox; its sole macOS Keychain test was blocked there by `security create-keychain` exit 206 and
passed when rerun outside the sandbox. The README now names all five generated kinds. No broad
`make quality` ran, under D-317.

**2026-09-19, CP-26.11 complete.** `aart-cli author check` now answers §1.4's second claim: every
manifest that parses is compiled through `compile_author_manifests` and the check prints the
coordinate it would be promoted as. `read_author_workspace` returns the root and the
`local:<sha256>` revision the local reader computed, because compiling needs an identity and the
tree already has one. Two corrections came out of it. The explicit `parse_author_manifest` call was
deleted -- `make mutants` showed it survived being stubbed out, because the compiler parses first
and carries the parser's diagnostics, so the second call only duplicated text and gave §1.4's
ordering a second place to drift. And a Collection manifest is no longer judged as a broken
artifact: `registry scan` passes over one, so `check` reports it `skip` with the reason instead of
"missing required field 'artifact'" about a correct file (B-154 covers checking Collections
properly). Three targeted mutations each failed only the tests naming their claim; mutmut survivors
fell from 9 to 4, the rest being prose casing. `make unit`, `make integration`, `make typecheck`,
`make docs-check`, Ruff check and format are green. No broad `make quality` ran, under D-317.

**2026-09-19, CP-26.10 complete.** `aart-cli author check [--source DIR] [--json]` proves every
discovered manifest parses. `authoring/check.py` is pure -- snapshot in, one verdict per manifest
out -- and calls `discover_author_manifests` and `parse_author_manifest` rather than restating
either. The tree is read through the Source Sync reader (D-330), so `check` sees the file set a
sync would see. Every manifest is reported rather than the first refusal, and a tree with no
manifest is a refusal rather than an empty pass. Three targeted mutations each failed only the
tests naming their claim; M16 also exposed a process trap -- a same-length mutation leaves a
`__pycache__` entry CPython considers current, so the revert has to clear it or the source and the
running bytecode disagree. 87 tests across the five affected modules, `make unit`, `make
typecheck`, Ruff check and format are green. No broad `make quality` ran, under D-317.

**2026-09-19, CP-26.09 complete.** `aart-cli author init --kind skill` writes a skill workspace. The
generator now holds a `_Blueprint` per kind -- document, disabled keys, nested disabled positions,
closing notes, payload -- registered in `_BLUEPRINTS`, from which `GENERATED_KINDS` is derived; every
claim in the skeleton tests runs over every generated kind. A skill is delivered by copying its tree
into the harness, so the generator writes no `transport`, `runtime` or `launch` for one: the parser
accepts them and the compiled package then advertises `protocol=stdio`, which is a skill claiming to
be a server. They are named in a closing `#?` note instead, which keeps the anti-drift oracle
satisfied -- the mutation removing that note fails it. The payload carries the `SKILL.md` that
`native_tree` requires of a skill package. The alternatives test caught a real trap: the offered
`launch.arguments` item `- --once` does not parse, and the test now asks the emitter's own question
about any sequence item an author might uncomment. Three targeted mutations each failed only the
tests naming their claim. 43 tests in the two author modules, the CLI damage sweep, `make
docs-check`, Ruff and Mypy are green. No broad `make quality` ran, under D-317.

**2026-09-19, CP-26.08 amendment.** The generated `mcp` manifest named its payload under
`payload/`, and `compile_author_snapshot` places the author's files under the package's own
`payload/` root, so the generated workspace compiled to `payload/payload/server.py`. It parsed and
it compiled; no gate refuses the doubled form, and the shipped example in
`docs/examples/author-source` had the right shape all along. The skeleton now names `server.py` and
`requirements.txt`, and a new test compiles the generated workspace and asserts each payload file
arrives once, at `payload/<name>`. Two targeted mutations restoring either prefix fail exactly that
test. The test that had encoded the old convention was corrected to the claim it meant: the written
payload files and `payload.include` are the same set.

**2026-09-19, CP-26.08 complete.** `aart-cli author init --kind mcp --name <slug> [--into DIR]` writes
a full-surface authoring workspace: an `aart.yaml` carrying every field `parse_author_manifest`
accepts, with the optional blocks written out behind `# ` and a line of explanation above each, plus
the payload the manifest declares. Three prefixes are distinguished -- `# ` a disabled line of the
document, `## ` prose, `#? ` an alternative rather than an addition -- and uncommenting every `# `
yields exactly the full document, which a test proves by equality because the commented text is
produced by `emit_yaml` from the value itself. `author` is a new top-level group: a Registry is
where an artifact is published to, never where it is written. The generator restates no rule the
parser owns -- it parses what it just emitted with the real `parse_author_manifest` and returns that
refusal (D-329), and `--kind` offers `get_args(AuthorKind)` -- so the only thing it declares is
which kinds it can build, currently `mcp`. The writer checks every target with `lexists` before the
first byte and removes what it made if a later write fails, so an author's directory is either
whole or untouched. Two repository gates caught real drift and both were right: the package may not
name `aart-cli author check` before steps 10-11 ship it, and the README must document a route to every
shipped top-level command. Eight targeted mutations each failed only the test naming that claim;
`make mutants` over `io/author_workspace.py` killed 60 of 87 and its three substantive survivors
became three of those eight. The 127 tests of the affected modules, `make docs-check`, Ruff and
Mypy are green. No broad `make quality` ran, under D-317.

**2026-09-19, CP-26.07 complete.** `protocol/yaml.py` gained `emit_yaml`, specified and tested as
`parse_yaml`'s inverse over the finite AART subset: block mappings, sequences, plain scalars and
path-addressed comments. Quoting is decided by asking `_scalar` whether the plain form returns
identical, so `true`, `null`, `12` and `---` need no second list to stay in step. The emitter
refuses rather than writes an empty block, an invalid key, an out-of-range integer or a bare scalar
document, and a comment aimed at a position the document does not have is a refusal rather than a
silent drop (D-328). A Hypothesis round-trip property found one real hole -- `str.splitlines` ends a
line on `\x85`, which `ord(c) < 32` does not catch -- and did not find it again on the next run, so
that rule is held by a test that derives the breaking set from `str.splitlines` itself. Two targeted
mutations each failed their own claim. Twenty-one tests are green, as is the existing parser module;
Ruff and Mypy are green. No broad `make quality` ran, under D-317.

**2026-09-19, CP-26.06 complete.** The authoring-manifest field surface is collected from
`protocol/authoring.py` by reading it, not transcribed. `tests/authoring_field_surface.py`
discovers field-accepting helpers from their signatures, reads a wrapper's own fixed fields from its
body, and reports seventeen sites — including the two `_nested_type(value, "transport", path=path)`
calls the first draft dropped, which pass no field keyword yet accept `type`. A field set that
cannot be resolved statically is reported as unresolved rather than as empty, so the generator in
steps 7 to 12 can never be told a site accepts no field when it accepts a computed one; three sites
are unresolved today, all in the dynamically dispatched input and descriptor parsing (D-327). Two
targeted mutations — dropping keyword-less call sites, and reading a computed field set as empty —
each failed exactly one named test. Eleven tests including a Hypothesis property over new field
names are green; Ruff and Mypy are green. No broad `make quality` ran, under D-317.

**2026-09-19, B-149 closed.** `aart-cli registry vendor` no longer writes the retired unversioned
package layout. `project_vendored_package` writes `artifacts/<kind>/<name>/<version>/`, and both
`vendor` and `revendor` hand the projected package to `plan_bulk_promotion`, so the immutable
version, its promotion record and the derived catalogs come from one reviewed workspace plan
(D-326). `read_vendored_artifact` reads the latest approved `VENDORED` version, so drift is reported
against the copy actually published. `validate_registry_graph` keys duplicate detection by identity
**and** version, resolves a dependency against any approved version in bounds, and assigns
collection membership per version; two registries claiming one identity is still a refusal. The
seven vendoring modules D-323 kept red are green, as is `registry_index_test`. Every test module was
then run one process at a time and no module outside the repair changed state. Two targeted
mutations: reverting the package root to the unversioned path failed only the projection claims,
which showed that the approved layout is now owned by `plan_bulk_promotion` rather than by the
vendoring writer; writing the staged package instead of the promoted one failed the canonical gates
and the vendor command, delivery and projection claims together. Ruff and Mypy are green tree-wide. No broad `make quality` ran, under D-317.

**2026-09-18, CP-26.05 complete.** The retired authoring-workspace representation has no schema, no
fixtures and no planning half left: `protocol/registry_tree.py`, every entry/lock/index parser and
serializer, `build_registry_index`, the mutation port and its application service, the `registry-v1`
fixture tree and six test modules are deleted. B-057 closes. Two commands were decided rather than
dropped: `aart-cli security scan` reads the approved Registry through `--registry DIR` (D-322, closing
B-147), and `promote-native`/`refresh-native` are withdrawn with the reference mechanism, taking
`validate --strict --frozen` with them (D-321). One rule was rebound rather than lost:
`validate_registry_graph` lost its only caller with `build_registry_index`, so
`registry_native_content` calls it directly and the approved representation is still held to
`requires`-resolves-inside-one-registry and to derived collection membership (D-325). Two targeted
mutations — blanking the retired-path refusal, and deleting the new graph call — went red on exactly
their own tests. Every test module was run one process at a time before and after; Ruff, Mypy and the
regenerated schema freeze are green. Twenty-six tests across seven vendoring modules remain red on
B-149, which is critical and is what step 6 has to answer. No broad `make quality` ran, under D-317.

**2026-09-18, CP-26.04 complete.** The consumer projection and the Registry source validator have
one representation each. Both ask the shared authority whether a snapshot carries a retired path
and whether it is a canonical approved Registry, and both refuse by name instead of falling through
to the workspace compiler. The retired external-reference mechanism went with the branch that fed
it (D-320), and committed registry attestations now bind the recomputed canonical registry state
rather than `aart.index.json` (D-319). Two targeted mutations — reopening the mixed-checkout hole in
the validator, and deleting the consumer's retired-path refusal — went red on exactly their own
tests. 117 focused tests plus 63 consumer install/marketplace E2E tests are green; tree-wide Ruff,
Mypy over both changed production modules and secret-shape are green. Scoped mutation left three
survivors inside each changed function, all spelling variants or pre-existing (B-148). A step-3
leftover was repaired in passing: the rs09 audit test now builds a canonical Registry on disk. The
twelve remaining step-3 leftovers in the legacy vendor/quality-planning modules are step 5's, as
D-318 records. Step 5 is next; broad verification remains deferred to CP-26.21.

**2026-09-18, CP-26.03 complete.** An initialized Registry now takes the canonical maintenance
route even before its first version. Canonical `lock`, `build`, `validate`, `audit`, `format` and
aggregate `publish` remain; the separate CLI Push remains, while all seven surfaces reject retired
entries/lock/index/unversioned-package state. `publish` builds the canonical catalogs, gates and
commits locally without pushing. The focused 32-test set, changed-file Ruff and production Mypy are
green. The targeted empty-Registry mutation was killed; scoped mutation killed every new shape
detector mutant and left ten pre-existing extraction survivors as B-146. Step 4 is next; broad
verification remains deferred to CP-26.21.

**2026-09-18, CP-26.02 complete.** `registry scaffold` is removed end to end while canonical
`registry publish` remains parseable and retains its approved-Registry aggregate. Active public and
generated guidance now names Source `scan`/`promote`; historical refactor evidence is unchanged.
A deliberate parser restoration made the withdrawal test red and restoration made it green. The
focused damage-radius set is 118 tests; Ruff passed 23 changed Python files, Mypy passed 12 changed
production files, and docs/secret-shape checks are green. Scoped template mutation killed 16/46;
two survivors are equivalent UTF-8 spellings and 28 pre-existing workflow-helper survivors are
B-145. No broad suite ran under D-317. CP-26.03 followed and is recorded above.

**2026-09-18, CP-26 test cadence (D-317).** Tasks 2–20 use focused red/green tests, checks over
changed files and measured damage radius, affected integration/E2E modules, Hypothesis for
universal claims and scoped mutation over changed production modules. Broad repository runs are
deferred to the new CP-26.21 closeout: full quality, full integration/E2E where separate, packaging,
docs, secret-shape and cross-phase acceptance. CP-26 cannot be verified before task 21 is green.
This records execution policy only; step 3 is now current after step 2 completed.

**2026-09-18, consumer-first README contract (D-316 / Product Specification §168).** CP-26 steps
13–16 now serve one primary reader: a normal user installing an artifact. README starts with the
shortest complete install path, then briefly explains AART, then provides categorized links to the
detailed consumer, authoring, Registry, Enterprise, protocol/security, contributor/testing and
release documentation. Detailed current prose moves into those documents rather than disappearing.
The existing MIT License wording and copyright/footer remain the final content. The documentation
gate executes the install forms and checks section order, explanation size, links and License
placement. This changes the planned documentation contract only; CP-26 step 3 is now current.

**2026-09-18, CP-26 sequence and retained-command audit.** The implementation tasks form five
product phases followed by one closeout phase:
dependency phases: canonical Registry cleanup (1–5), author loop (6–12), final documentation and
its executable install gate (13–17), Registry Maintainer Push (18), and target-safe local Registry
consumption (19–20), then full-slice verification (21). CP-26 step 3 removes only older-representation branches. Canonical `lock`,
`build`, `validate`, `audit`, `format` and `publish` remain; `publish` is the
build/validate/audit/local-commit aggregate and never pushes. Push remains a separate explicit
operation on Registry Maintainer's local-workspace row. CP-23 task 05/D-255 is historical evidence
and is superseded by Product Specification §164.7/D-312. The install execution gate moved after the
README rewrite, the remaining author kinds correctly point to step 12, and Registry-origin
authoring is explicitly outside this slice. This is plan clarification, not implementation; step 2
remains next.

**2026-09-18, B-143/B-144 promoted into CP-26.** The owner added the two newest backlog findings
to the active critical-path slice. B-144 is CP-26.19: establish Registry-alias- and
installation-target-qualified configuration, credential bindings, setup state, receipts and
lifecycle ownership, including collision-resistant Keychain identity and explicit-only sharing.
B-143 is CP-26.20: admit canonical Registries from local Git checkouts through the same validated
snapshot, Marketplace, resolution and installation path used by remote Git. Step 19 precedes step
20 because the state collision already affects remote Registries and must not be amplified by a
second transport. Both are planned, not implemented; CP-26 step 2 remains next.

**2026-09-18, general installation input-state boundary (D-313 / INV-243 / B-144).** Registry
transport is irrelevant to configuration and credential identity. For remote URL and local checkout
Registries alike, the complete owner key is Registry alias + artifact + concrete project/user root +
harness/profile + input id; macOS Keychain must use a unique item per key. The same MCP installed
from two aliases, into two projects, or into project and user targets therefore owns independent
values and bindings. Explicit selection of one provider reference may still share a credential and
retains every dependant edge. Current `InputId`-global form composition, one-source-for-all-targets
projection and default Keychain identity are recorded in B-144; B-143 depends on it. This is
specified, not implemented; it is now CP-26.19 and does not change active step 2.

**2026-09-18, CP-26 publication correction and TUI push scope (D-311/D-312).** `registry publish`
is retained as the canonical build → validate → audit → local-commit aggregate; step 2 removes only
`registry scaffold`, and step 3 removes `publish`'s older-representation branch. CP-26 gains step 18:
Registry Maintainer's local workspace row distinguishes accepted snapshot, local snapshot/`HEAD`
and publication readiness, then offers `[p] Push` only for a clean committed tree that passes the
shared full Registry gate contract. Every blocker is visible. The existing named current branch is
the only target when it is neither `main` nor the Registry default; otherwise the maintainer may
create a new review branch. Literal `main` and the default branch are always refused. The worktree
containing `working_at` must itself be the canonical Registry; Source, connected snapshots and
unrelated repositories are never push targets. Product Specification §164.7 and the slice carry the
full acceptance contract. This is planned, not yet implemented.

**2026-09-18, CP-26 scope addition.** The owner added step 17 to remove `M1F1` and
`M1F1/aart-cli` as generated Registry and operational defaults. The slice names the affected
production files and confines the change to user-facing output and defaults. The CP-26 removal
sequence is unchanged; The released `v0.3.0` precedes implementation.

**2026-09-18, PR #21 CI repair.** The D-308 refusal now offers parseable `registry scan --help`
and `registry promote --help` commands. `source_remediation_test` reproduced the CI failure before
the fix, passed afterward, and failed on a deliberate removal of `--help` from `promote` before
restoration. Both affected test modules (28 tests) and `make lint format-check typecheck` pass.
PR #21 and release PR #22 later passed and produced `v0.3.0`; CP-26 step 2 remains next.

**2026-09-18, PR #21 second CI repair (D-310).** Two tests' literal credential URLs are now
assembled by `credential_fixtures.credential_url`. The scanner was red with two findings before
the fix, green after it, and red with one finding under a deliberate restoration of one literal.
The scanner now runs in the quality action before dependency installation; moving it back afterward
made the new ordering test red. The affected 100 tests and
`make lint format-check typecheck secret-shape-check` pass locally.

**2026-09-17, post-review install guidance (D-303).** README gained parameterized, self-contained
public Release-wheel download blocks for `pipx` and `uv tool`. A ZIP test catches a sign-in page
before installation, and the private-Enterprise boundary is stated explicitly. After owner feedback,
`pipx` pins the `python3` on PATH rather than its potentially broken cached default. Both installers
and their entry points were exercised in isolated tool directories against the public `v0.1.2`
wheel; `docs_check` passed. B-136 records optional checksum publication.
No release workflow or runtime code changed. PR #18's matrix was green before this docs update and
must be rechecked after it is pushed.

**2026-09-17, CP-25.16 done; CP-25 code and gates verified (D-301).** The first full
`make quality` after task 15 reached its last gate and failed `secret-shape-check`: two new
redaction tests each contained a fake token-shaped literal. Both now assemble that fixture through
`tests.credential_fixtures.access_token()`; 28 focused tests and the scanner pass. A targeted
restore of one literal made the scanner red with exactly two findings. The rerun of full
`make quality` passed: 4,441 tests (1 skipped), 86.07% branch coverage, and every non-redundant
gate green. The branch was rebased onto current `origin/main` without changing release-version
files and opened as draft PR #18 (D-302). Its matrix is pending; the owner chose `0.2.0`,
expressed by the PR's `feat:` title.

**2026-09-17, CP-25.15 done (D-300).** The owner promoted B-135 into CP-25 after a fork smoke PR
titled `test` spent a full quality run before being refused. The unchanged title validator is now
the composite quality action's first step. A red-first workflow-ordering test holds that it runs
before setup and the gates; the title syntax and release semantics are unchanged. The full quality
gate was later completed as recorded above; this earlier pending status is superseded.

**2026-09-17, CP-25.13 done (D-298).** Screen 22a draws Configuration and Credentials as two
sections: a blank after each heading and one between a completed Configuration block and the
Credentials heading (issue #16). The spacing manufactures no row -- `rows` still comes from the
identifiers and references -- and the credential boundary is unchanged.

**2026-09-17, CP-25.12 done (D-297).** Screen 22 parts one artifact's group from the next with a
single empty line (issue #12). The separator is drawn and never a row, so the cursor still lands on
artifacts only and search, selection and Fast/Verbose are untouched.

**2026-09-17, PR #18 is green on every required check.** The `pr-check` matrix ran against the
published head `3668a70` — the same commit as the local branch — and passed on Python 3.10, 3.11
and 3.14, with the narrowed `pr-check` job itself green in 3 s. The `private image` job reports
`skipping`, which is what it does when the registry credentials are absent; it is not a failure and
not a gate that was dodged. CP-25 therefore has no executable work left. Taking the pull request out
of draft, approving it and squash-merging it under its existing `feat:` title are the owner's
actions, deliberately not taken here (D-302).

**2026-09-17, CP-25.14 done (D-299) — CP-25 complete.** Installed Artifact Details names where
AART actually put things (issue #17). Every path is read off the receipt written when the effects
ran and joined to its component observation by `ComponentId`, never reconstructed from an assumed
harness layout; an installation with no receipt claims no location rather than guessing one. A path
nothing measured reads `unobserved` rather than `matched` — `installed_state._reported` legitimately
drops an undamaged payload nobody desired, so a reopened session really can carry a delivery and no
payload, and saying `matched` there would report a verification that never happened. Absent and
divergent components are named too, with what was measured. Scope is reported only where an MCP
registration recorded one; disagreeing registrations collapse to nothing. Fast names the payload and
the harness destinations, Verbose adds the launcher and the interpreter. 17 tests, two of them
driving a real installation through the public TUI and reopening the screen in a fresh composition
so the paths are proven durable and checked against the filesystem. `format-check lint typecheck
validate unit` green. **The full `make quality` has not been run since; it is required before CP-25
is called verified.**

**2026-09-17, CP-25.11 done (D-296).** The Python dependency backend is a per-install choice
seeded by Settings (issue #11b). `preferred_installer` was inert plumbing -- supplied by nothing,
held by no test -- so every install took the name-ordered default. Settings now carry the
preference, Review Selection offers the backends this contract, machine and policy all allow, and
one operation may differ from the preference without rewriting it. The offer is reported from the
preparation that measured the machine, so a screen cannot offer what the plan would refuse. Two
findings: the composition's preference survived a mutation until a test authored an artifact that
really declares Python dependencies, and four tests addressed settings rows by ordinal and broke
when a control was inserted above them.

**2026-09-17, CP-25.10 done (D-295).** An installation's scope travels with the operation instead
of being re-read from Settings at the effect boundary, so one install can differ from the preference
without rewriting it (issue #11a). `offer_install_scopes` computes the offer as the intersection of
every resolved artifact's declared scopes, minus `project` where no project target exists, and
refuses when that is empty; a Hypothesis property holds it. Review Selection now draws the offer as
radio rows after the harness rows -- only when there is a choice to make -- and pressing one
re-prepares the plan at that scope. Two findings came out of the work: a third `PREPARE_ACTION`
construction site that dropped the scope, and the row ordering, which first put scope above the
harnesses and silently moved the first keypress of every existing install onto another control.

**2026-09-17, CP-25.09 done (D-294).** A Marketplace row leads with the coordinate, the approval
standing, the installation state and the eligible harnesses; the description is disclosed in
Verbose and on Artifact Details instead of being printed on the row and repeated (issue #10).
State is read from the canonical lifecycle projection and harness eligibility from the approved
artifact projection -- the renderer probes nothing. Search still reads the summary it no longer
shows, and a test holds that, because it is the obvious thing to break here.

**2026-09-17, CP-25.08 done (D-293).** The Maintainer Dashboard counts Candidates by whether a
maintainer can still act on them. `CandidateState` is split into `ACTIVE_CANDIDATE_STATES` and
`SETTLED_CANDIDATE_STATES` in the domain, the projection derives the arithmetic once, and the
renderer reclassifies nothing. The durable records are kept and still totalled, so the audit
contract is untouched; the screen simply stops reporting promoted history as pending work
(issue #9). The targeted mutation survived on the first suite and became the finding — see D-293.

**2026-09-17, CP-25 tasks 04–07 done, and the full suite is green.** The usage-reporting withdrawal
is committed (`7af06be`). `make quality` passed complete — format-check, lint, typecheck, unit,
validate, coverage, packaging-check, docs-check, secret-shape-check — which discharges the baseline
the entry below was still waiting on. Old configurations carrying a `reporting` block still load:
the field is accepted, read to nothing, and never written again. All four targeted mutations were
killed; they ran in a copy of the working tree, because a gate run was in flight and
`scripts/quality.py` fails any run whose tracked files change under it.

**2026-09-17, CP-24 closed.** The slice held itself open on a release that was the owner's to
merge, and that merge happened: pull request #14, Release Please's #15 at 10:48 UTC, `v0.1.2`
tagged on `origin`. A finished slice left open stops the progress bar for every slice after it.

**2026-09-17, CP-25 expanded through task 14 (D-291).** At the owner's instruction CP-25 is the
active stream for every open product issue in `M1F1/aart-cli`: #9, #10, #11, #12, #16 and #17.
They are written as tasks 08–14 after the usage-reporting withdrawal. Issue #11 is two tasks because
installation scope changes ownership/paths while the Python backend changes remediation/execution;
the two whitespace reports remain separate because they name different screens. At the time of
writing no implementation of tasks 04–14 had started; tasks 04–08 have since been done, as the
entries above record.

After that review the owner clarified the task-07 boundary (D-292): GitHub Issues, Pages, the static
dashboard and the old usage payload all go, while Activity gains a transport-neutral application
port and disabled adapter for a future explicitly configured server integration. The port itself
does not send anything and carries no GitHub or network policy.

The clean baseline requested by the handoff reached green format, lint, typecheck and unit (4,356
tests, 1 skipped). It was stopped during coverage when the owner asked for the task review, so a
complete green `make quality` is still required before CP-25 verification.

**2026-09-17, CP-25 release-gate part done (D-290).** A release pull request is gated on what it changes rather
than on everything. INV-096 asked for "a required quality gate" without saying what it must cover,
which put it in tension with INV-097 and INV-102 -- both of which forbid repeating the complete
source suite for a tree that has already passed it. It now names the subject: the release identity,
the artifact that identity produces, and the documents it rewrites. `pr-check` runs
`packaging-check validate docs-check release-bump` on one interpreter for a release pull request
(15 seconds against roughly 17 minutes) and everything on three for every other one.

The narrowing is conditional, and the condition is checked rather than assumed. A branch named
`release-please--...` is not evidence -- anyone who can push can push onto it -- so
`scripts/release_pr_scope.py` reads the diff first and refuses the narrow path for any path outside
release bookkeeping, and for an empty diff, which means the comparison did not work rather than that
nothing was out of scope. Its permitted list is derived from `release-please-config.json` by a test,
so widening the engine cannot silently widen what may skip the suite. The condition lives in the two
existing gate jobs rather than a third, because `container.credentials` cannot be made conditional
and a third job would have needed a fourth beside it.

**2026-09-16, CP-24 opened.** The owner filed issues #7 and #8 against the released `v0.1.1`.
A Source whose stored Candidate history does not bind its pinned revision makes the whole local
state unloadable, with no repair short of deleting files; the installation review names an
installer twice, counts effects a reader cannot reconcile, and reports nothing while it installs.
CP-24 carries all of it and ends by releasing the fixes.

**2026-09-16, CP-24.01 done (D-280).** Candidate history that does not bind the pinned snapshot is
ignored rather than fatal: that Source reads `ATTENTION` and names the remedy, its Candidates are
projected nowhere, and every other Source, Candidate and Registry still loads. Misfiled and
unreadable history still refuse. **2026-09-16, CP-24.02 done (D-281).** A Source Sync compiles and reconciles before it publishes
the pin, so a refusal after the fetch leaves the Source as it was rather than pinning a revision
whose Candidates were never recorded. **2026-09-16, CP-24.03 done (D-282).** `aart-cli doctor` reports a Candidate history that does not bind
its pinned snapshot and names the repair, and the Maintainer Source Sync will now run over that
state instead of refusing it -- so a store already in it is repaired by a command rather than by
deleting files. **2026-09-16, CP-24.04 done (D-283).** An installation review offers one Python
backend per dependency contract -- the one that will run -- because selection and review now share
`chosen_installer`; a policy narrowed to one backend narrows which is named rather than removing the
offer. **2026-09-16, CP-24.05 done (D-284).** An installation review counts what each change is
rather than which effect kind carries it, so one MCP server no longer reports two launchers written:
the launcher and each harness's configuration file are counted apart, and a placement's deliveries
are named instead of counted as "other change". **2026-09-16, CP-24.06 done (D-285).** An
installation no longer runs silently: `execute_repair` announces each step -- the reviewed plan's
own steps, in the order they run -- to an observer it is given, the shell lends a reporting handler
a redraw for the duration of one execution and takes it back afterwards, and the running report is
drawn in the frame every other screen uses. **2026-09-17, CP-24.07 done in the repository
(D-286).** Full `make quality` is green (4,325 tests, 85.96% branch coverage) and so is a standalone
`make integration` (395 tests, B-108 did not reproduce); the scoped mutation runs over
`execution.py` and `consumer_views.py` turned every survivor inside this slice's claims into a test.
What is left is the owner's: merge #14, then #13 with its `fix:` title and commit override, then the
Release Please pull request, which cuts `0.1.2`.

**2026-09-17, CP-24 extended and flattened to one pull request.** The owner ran the gates in a
container on their Enterprise instance; three failures there were about the machine rather than the
product, and became tasks 08, 09 and 10. The two open pull requests were flattened into #14
(`fix/cp-24-01-stale-scan` -> `main`), which carries the `fix:` title and the commit override;
`plan/cp-24` is not to be merged. **2026-09-17, CP-24.08 done (D-287).** A test whose subject is a
permission stands down where permissions do not apply: `tests/privileges.py` holds the one guard,
the sealed-lab test in `tests/manual_test_lab_test.py` carries it, and the two files that had grown
their own copy were moved onto it. No product code changed.
 **2026-09-17, CP-24.09 done (D-288).** An executable requirement
may name the file it really is -- `python3.11`, `node20`, `clang-15` -- because `executable_name`
holds a file name's rule rather than an identifier's, while `RequirementId` stays kebab-case.
`InstallExecutable` moved onto the same rule: planning derives one from the requirement's own
executable name, so a machine that can install `python3.11` would have crashed the planner at the
moment it offered to.
 **2026-09-17, CP-24.10 done (D-289).** `actions/setup-python` is gone
from every workflow and every composite action: a step-level `if:` decides whether a step runs, not
whether its action is fetched, so an instance that does not carry it could never have escaped it by
configuration. Every job now takes its interpreter from a container image, and unset `AART_CI_IMAGE`
falls back to the official `python:<version>` image per matrix entry, so the public run still
exercises all three interpreters. The same trap in the registry template's Pages job is B-134.

**2026-09-15, 0.1.0 has no wheel (D-279).** The release run failed before building: its action
installed no Poetry, which the wheel build needs. It now installs the locked tools the quality
action installs, and a test holds the order. Every release step passes in a clean virtualenv.
`v0.1.0` cannot pick up the fix, so `0.1.1` is the first release with a wheel.

**2026-09-15, 0.1.0 not released (D-278).** Merging release PR #2 produced no tag, release or wheel.
Release Please skipped the PR because `package-name` gave it a component the release branch does
not carry. `package-name` is removed and a test holds that. The next Release Please run on `main`
releases #2 as `v0.1.0`.

**2026-09-15, first release PR (D-277).** Release PR #2 failed `pr-check`, and would have tagged
`aart-cli-v0.1.0`, which the release run refuses. Tags are now `vX.Y.Z`. The README writes `X.Y.Z`
instead of a version the generic updater mangled, and is no longer rewritten by the engine. Two tests
hold both. B-129 fixes a random `pr-check` failure: the manual lab raced git's background repack.

**2026-09-15, fresh start (D-276).** The predecessor project's plans, designs, PRD, progress logs,
residue register, task-era boundary notes and CHANGELOG are deleted; git history keeps them.
Manual-acceptance items now live in `docs/testing/manual-acceptance.md`, and the register's open rows
are B-125, unverified. `docs_check.py` keeps only DOC001/DOC002. Code comments no longer cite finding
ids, program tags or predecessor versions. The GitHub Enterprise rollout is documented in
`docs/ci/github-enterprise-rollout.md`; `registry push` without `origin/HEAD` is B-126.

**2026-09-15, release readiness for PR #1 (D-275).** The first Release Please release would have
been published with no wheel: `release.py check` failed `schema-freeze-stale` after the tag. There
is now one unversioned `docs/release/schema-freeze.json`, refreshed by `make release-freeze` in the
change that moves a schema input and compared by the unit gate on every pull request. The 67
numbered release documents of the predecessor project are deleted. The TUI registry tests now patch
`os.environ` with their XDG directories, which had failed every Linux CI job. The PR is titled
`feat:` with a `BEGIN_COMMIT_OVERRIDE` block, so its squash releases `0.1.0`. Still outside the
repository: the setting that lets GitHub Actions create pull requests is off, so Release Please
cannot open its release PR until the owner enables it.

**2026-09-16: CP-23 CLOSED by the owner.** Tasks 01–16 are done in code and task 15's gates are
recorded below. The manual acceptance walk was never recorded in this repository; the owner closed
the slice on 2026-09-16 rather than waiting for it, so no manual result is claimed here.

**2026-09-15: CP-22 CLOSED; CP-23 IMPLEMENTED (tasks 01–16).**

Task 15's recorded gates:
- **`make quality`:** green at `085d5df`. 4,273 tests with 1 skipped, 85.94% branch coverage, and
  packaging, docs and secret shape all pass.
- **Standalone `make integration`:** 393 tests with 1 error, B-108's temporary-Keychain creation
  recurring. It was not retried or skipped.
- **Scoped `mutmut`:**

  | module | killed | survived |
  |---|---:|---:|
  | `tui_consumer` | 1,912 | 1,892 |
  | `tui_maintainer` | 624 | 782 |
  | `consumer_ui` | 1,111 | 1,166 |

  The CP-23-owned survivors were re-run against the full focused modules. They became tests or were
  shown equivalent; the rest are B-122.

Before/after frames and the acceptance checklist are in the slice and the walkthrough.
Task 14 (D-268–D-274) now enforces §167's Frame/Verbose contract without per-screen exceptions.
The final recorded matrix explicitly inventories all 74 Consumer and Maintainer screens, adds eight
modal/form/failure states, checks every cursor in Fast and Verbose, and proves text and curses
projection including clipped footer retention. The 242 focused task-14 tests pass; four final
targeted mutations were killed. Full-suite, scoped `mutmut` and manual acceptance remain task 15.
Task 16.4–16.5 (D-267): screens 22b–22d edit one ordinary value for a chosen harness subset as a
reviewed CONFIGURATION-only lifecycle, with compare-and-swap against the reviewed digests and a
refusal when the installation has unrelated drift. The receipt it records holds only digests. An
absent credential offers Set through the provider with the authored briefing, then verifies. The
real E2Es edit one, several and all of Claude/OpenCode/Tabnine and find the value only in those
files. Ten targeted mutations were killed. The lab `dummy-mcp` gains a `dummy-user` config input,
and the secret-shape gate is green again.
Task 16.3 (D-266): screen 22 now groups runtime inputs by installed artifact and screen 22a keeps
Configuration and Credentials as separate sections. Composition strictly reads each
artifact-owned per-harness file and reports matched, changed outside AART, missing or unreadable;
invalid content is neither guessed nor projected. Existing credential Details and Action screens
remain the deeper route. Five targeted mutations were killed and 137 focused tests pass.
Task 16.2 (D-265): screen 07 collects required ConfigInputs before screen 05, with defaults that
require Enter, domain-owned inline validation, masked credential-shaped mistakes, and a separate
credential-provider section. Continue re-prepares INSTALL with PromptedConfigValues; target changes
carry the same answers. A real OpenCode+Tabnine shell E2E writes only those configuration files and
finds no value in AART state. Five 16.2 mutations and the six owed 16.1 mutations were killed.
Task 13 (D-263): credential guidance reaches screen 07 (Fast), the lent terminal before the
provider's prompt, and the CLI refusal. It proves the author's `help` survives compile, promotion and
the vendored Registry. Other changes:
- missing guidance falls back to the maintainer;
- manual issuance needs no link;
- control and format characters are refused;
- a shared credential keeps each owner's help.
A pre-existing shared-credential transaction defect is B-121. Fourteen targeted mutations were
killed.
Task 12 (D-262): Credential Action's actions are rows. Replace and Delete open review 24a. Confirm
plans with the credential lifecycle, executes the reviewed digest with the provider holding the
terminal, then re-inspects. Verify answers in place. The lifecycle had named effects by input only,
which no interpreter could act on; it now uses the whole reference and is runtime-reachable
(B-074 resolved). Esc keeps the credential as the subject. A pre-existing D-260 fixture break in the
terminal-handover test was fixed. Eleven targeted mutations were killed. No Activity receipt yet
(B-120).
Task 11 (D-261): Details and installation share one eligibility rule. Empty declarations are
unconstrained, and an excluded platform refuses placement (a Windows-only Skill had installed on
darwin). Details shows eligible vs detected harnesses, Space selects the focused artifact, and the
decorative actions line is gone. A production E2E proves Details equals screen 05's targets. Seven
targeted mutations were killed.
Task 10 (D-260): installation screen 05 offers explicit eligible harness rows even when there is
one, supports several, re-prepares and executes only the chosen subset, keeps stale/incomplete
choices as visible refusals, and fails closed at execution on an empty choice. Isolated E2Es prove
exact Skill and MCP delivery plus receipt profiles for OpenCode and Tabnine; the manual fixtures
declare Claude, OpenCode and Tabnine. Five targeted mutations were killed; 147 focused tests plus
the 11-test temporary manual-lab module pass. Updates keep their recorded harnesses (B-119).
Task 09 (D-259): a Candidate the Registry trees already record reads `Promoted locally` (or
`Promoted`), and review, diff, bulk and the transaction refuse it. A restart derives the same state.
Ten targeted mutations were killed.
Task 08 (D-258): Remediation says what AART will change, Continue is a row, and routine harness
configuration no longer forces the stop. Ten targeted mutations were killed.
Task 07 (D-257): the focused Marketplace offer is described from its approved summary below the
list in Verbose, following the search, with no render-time IO. Six targeted mutations were killed.
Task 06 (D-256): Success's three actions are rows reaching Installed, this operation's exact
receipt and Marketplace. Esc no longer re-enters the finished wizard, and Undo is explained, not
offered (B-117). Six targeted mutations were killed.
Task 05 (D-255): TUI push was removed entirely at this CP-23 checkpoint; screen 45 ends at the local
commit and lists the manual Git steps before Registry Sync. A recording transport proves no push;
five mutations killed. This historical result is superseded for the current product by Product
Specification §164.7/D-312/CP-26.18, which restores Push on Registry Maintainer.
Task 04 (D-254): Validation reaches Policy only through Enter; `p` removed; two mutations killed.
Task 03 (D-253): Candidate file diffs are screen 37's Verbose projection; `f` and its state are
removed; five targeted mutations killed.
Task 02 (D-252): screen 35's focused Candidate is the shared Verbose cursor description below the
table; four targeted mutations killed, 328 focused tests OK.
The existing Add Source changes now have complete focused evidence. Successful connection names
and focuses the Source, explains explicit Sync/Candidate discovery and keeps the Sync key separate
from the notice. The real workflow also exposed and fixed lost focus when returning from Source
Details or cancelling Sync review (D-251). Five semantic mutations were killed; 83 focused tests
and 193 subtests pass, including a Hypothesis row-selection property and real local Source history.
Scoped mutation analysis is recorded; format, lint, typecheck, unit (3,978 OK) and validate
passed. Per-task work runs only the verifying gates; the full suite is task 15.

[`CP-23`](slices/CP-23-actionable-tui-workflows.md) is closed by the owner; its manual acceptance
walk was never recorded here, and nothing in this document claims it passed. Owner requirements in §167/D-249–D-250 retain manual
publication, explicit target choice, credential acquisition guidance, and complete Frame/Verbose
compliance with no standard in-TUI exceptions. The automated all-screen audit is complete; no human
retest or new CP-22 gate result is claimed.
The operator's manual lab and untracked notes remain untouched.

## Historical CP-22 checkpoint (2026-09-11; closed above)

**CP-22 was 16 of 17 steps done — one screen structure.** The full `make quality`
half of step 16 is green on `d60bdd5`: two discovery runs each passed 3,924 tests (one skipped),
branch coverage is 85.47%, and every format, lint, type, repository validation, packaging, docs
and secret-shape gate passed. The operator then walked the built screens and reported seven more
findings, which are step 17 and are now all landed: `QA-092`…`QA-097` say one thing per statement
and say it in its own block (`8f5605b`, `D-245`, `D-246`), and `QA-098` makes the registry this
project publishes a row whose description is its lifecycle — repository, branch, remote branch,
what is unpushed, and that AART will not push it for you (`D-247`). Two things are deliberately
left: the initialization stage report needs a durable record of the last bootstrap run and is in
`BACKLOG.md`, and the operator's message for `QA-098` ended mid-sentence, so one addition of theirs
is still to be asked for. Step 16 stays open on the operator's next manual run.

The operator walked CP-21's skeleton and reported that it is real but filled differently by every
screen, with the rule stated by name: actions and view status never share a block. The first two
steps established the structure: `working at` is the footer's caption, drawn flush on its rule so
the terminal's padding falls above it rather than between it
and the keys (`QA-086`, `D-242` revising `D-235`, `f43e9ff`). And the skeleton is now a type rather
than a call convention: `Frame` names the blocks, its field order is the layout, `render` derives
the arrangement from `dataclasses.fields` so no second place can disagree, and the claims are
Hypothesis properties over generated frames rather than examples (`QA-087`, `4869c10`).

The source now answers blocks rather than lines: `ConsumerScreenSource.lines` is `actions`, what
only reads moved to `status`, and `tests/screen_block_structure_test.py` holds that over every
screen with `MIXED_SCREENS` as a named, shrinking allow-list that nothing may be added to. Fifteen of
its sixteen steps are done — both dashboards, Registries, Settings, Doctor, Registry Maintainer,
and all five forms. That form carried the slice's one open question, and the operator
settled it on the rendered frame: *"Wszystko pod pola (jak reszta)"* — a form is not an exception,
so `Frame` gains no block above the rows and the introduction, the reassurance and the key prompt
all read below the rule, with `QA-029` preserved by moving the prompt's block rather than its
position. The four remaining forms followed through one table rather than four branches, so
`MIXED_SCREENS` is now empty and the sweep speaks for every screen there is.

Reading the screens back to the operator then found three more, each one the last fix making the
next visible. A form described four keys in a sentence directly above a legend advertising two of
them (`QA-088`). A rebuild row glued its purpose onto its label, so five choices read as five
sentences; the purpose now follows the cursor under `[v]` (`QA-089`). And every review drew one
line telling the reader to press a key, and nothing about what it was confirming — `_review_facts`
states the subject now (`QA-090`), and a screen with no rows draws no actions block at all, read
off the row model rather than off a set of named screens (`QA-091`, `D-244`). `QA-085` closed with
them: a reset empties the lab before it removes the marker, so a failed reset always leaves a lab
that is still resettable, and an already-unmarked one has a recovery the tests actually run.

Step 17 settled how a screen states anything. A notice — what an action left behind — is a block
of its own rather than a paragraph inside whichever block the screen happened to have (`QA-093`,
`D-245`), and a view's status is a list of statements rather than a paragraph, marked always and
capitalised where the words become a screen rather than where a diagnostic is written (`QA-096`,
`D-246`). Screen 46 lost its duplicate statements and its headings, and gained its explanation
under `[v]`; Settings gained one explanation per row.

What is left is step 16's manual half — the operator's run over `QA-044`…`QA-098` — and `QA-098`
itself. Slice: `docs/refactor/slices/CP-22-one-screen-structure.md`; epic `CP-22` in `plan.json`.

**CP-20 IMPLEMENTED — awaiting manual retest (2026-09-09).** All seven machine-readable plan steps
are done. Connected Registry snapshots and the current local project are distinct; internal route
identifiers no longer leak through the reported paths; Fast installation omits a no-decision
inspection stop; Success returns to Marketplace; shared sections and Settings are spaced; Registry
disconnect is a reviewed exact-identity transaction; and the credential-bearing MCP fixture,
marker-owned fresh Git lab and doubly confirmed CLI-only AART factory reset are implemented.

Closing evidence: the focused CP-20 set passes 177 tests plus eight subtests and six deliberate
semantic mutations were killed. `make quality` passes 3,677 tests (one skipped), 85.36% branch
coverage and every format/lint/type/validation/package/docs/secret gate; separate
`make integration` passes all 381 E2E tests. A real setup/reset smoke created three working
repositories plus three local bare remotes on unique branch `manual/7fd37689f593`, then removed
only its exact marker-owned lab. B-108 did not reproduce in the closing gates and remains durable
as an intermittent historical isolation finding. CP-19 remains closed at `e9616dd`; CP-20 now waits
only for the operator to retest QA-044 through QA-052 before their checkboxes and commit are final.

> Source of truth for **where implementation currently is**.
> Product truth lives only in the Product Specification.

## State model

`NOT STARTED → IN PROGRESS → IMPLEMENTED → VERIFIED → MIGRATED → LEGACY REMOVED`

`BLOCKED` may be used with explicit evidence and unblock condition.

| Slice | Status | Evidence | Legacy authority remaining |
|---|---|---|---|
| CP-00 Canonical planning baseline | VERIFIED | Bootstrap commit `5515e11`; docs/secret/validation gates pass | Historical docs remain non-authoritative reference |
| CP-01 Repository characterization | VERIFIED | 242-row traceability matrix; 32 boundary + 86 focused tests pass; 1,903-test baseline recorded | Current implementation remains behavior evidence |
| CP-02 Clean architecture seam | VERIFIED | Architecture boundary tests; frozen domain scan; format/lint/typecheck/validate/docs/secret gates green | Legacy orchestration remains outside the new seam for strangler migration |
| CP-03 Five core algebras | VERIFIED | Frozen five-algebra modules; Hypothesis monotonicity/determinism properties; full gates green | Legacy/subsystem models remain flow authority until later adapters migrate |
| CP-04 Authoring manifest/compiler | VERIFIED | Explicit JSON/YAML discovery; five-kind canonical compilation; input-digest properties; real-filesystem integration; 1,935 unit + 46 E2E tests, 83.45% coverage and all quality gates green | Existing native/source commands remain public-flow authority until CP-05 routes Source Sync through the compiler. Extended under CP-13: the manifest now also declares §91 runtime inputs and the §107/§108 dependency descriptor (D-054, D-055) |
| CP-05 Source/Candidate/Registry | VERIFIED | Frozen Candidate/registry lifecycle; digest-aware Source Scan; atomic versioned promotion and lifecycle plans; public scan/review/local-promote flow; 1,959 unit + 46 E2E tests, 83.23% coverage and all quality gates green | Older curation `promote-native`/vendor paths remain supported legacy authority until later registry migration/removal evidence |
| CP-06 Marketplace/Selection/Collections | VERIFIED | Published-only aggregation; frozen Selection/versioned Collections; ownership-preserving constraint/dependency resolution; 1,975 unit + 46 E2E tests and 83.22% coverage green | Existing consumer CLI/TUI projection remains on the characterized catalog resolver until CP-12/13 migration |
| CP-07 Inspection/Remediation/Policy/Plan | VERIFIED | Frozen secret-free `EnvironmentFacts`/`InstallPlan`; pure aggregate/assess/filter/plan pipeline; read-only local inspector adapter; capability∩policy∩risk remediation intersection, non-interactive fail-closed and deterministic review digest; 1,989 unit + 46 E2E tests, 83.17% coverage and all quality gates green | Legacy per-artifact `installation/*`, `setup_engine/*` and `consumer/runtime_requirements.py` planning remains public-flow authority until CP-10/12/13 route the canonical plan |
| CP-08 Inputs/Credentials | VERIFIED | Secret/config, binding and value-source kept on three separate axes; `SecretInput` has no value field and binds only to a provider reference; dependant-aware inspect/store/verify/replace/delete planning with policy as a required argument; `TransientSecret` confined to `io/` and unpicklable, uncopyable, single-use; `MacOsKeychainProvider` proven against `security` itself, replacement measured to need delete-then-add (D-017), 128-byte truncation measured in child processes; 2,034 unit + 46 E2E tests, 83.19% coverage and all ten quality gates green | Legacy `setup_runtime.py` Keychain authority and `setup_engine/*`/`configuration/*` input seam remain public-flow authority until CP-10 routes a real MCP installation through the provider port |
| CP-09 Python environments/dependencies | VERIFIED | Dependency specification and installer backend kept separate, with one lock-compatibility rule shared by spec and requirement; `ArtifactEnvironment` derives every path from the artifact root so an interpreter outside it cannot be supplied; installer chosen by compatible∩available∩permitted with preference selecting inside it; effects carry the base interpreter, descriptor kind and installer so they reach the review digest; interpreters refuse unowned paths before any process starts and refuse a locked project rather than installing loose versions; proven against real `venv`, pip and uv with a self-built wheel and no network; 2,066 unit + 46 E2E tests, 83.20% coverage and all ten quality gates green | Legacy `setup_runtime.py` environment authority remains public-flow authority until CP-10 routes a real MCP installation through the environment port |
| CP-10 MCP stdio vertical slice | VERIFIED | Declarative `LaunchContract` plus a POSIX quoter property-tested through a real `/bin/sh`; pure launcher generation where a secret becomes a provider command substitution resolved at launch and never a written value (D-022), a stdin binding is refused because the transport owns stdin (D-023) and a file binding is refused rather than written (D-024); the writer refuses paths outside the artifact and re-digests after writing; measured Tabnine/Claude MCP targets merged without disturbing neighbours or permissions (D-025, D-026); receipts fingerprint config rather than copying it (D-027) and verification names six drift findings, counting an unmeasurable launcher as drift (D-028); proven end to end against a real venv, a real generated launcher and a real stdio MCP server that reports `aart_cli` is not importable, with the macOS run resolving a 256-bit token from a real temporary Keychain; 2,126 unit + 55 E2E tests, 83.26% coverage and all ten quality gates green | Legacy `setup_render.py` launcher/settings rendering and the `setup.py`/`lifecycle` merge remain public-flow authority until CP-12 routes install, repair and uninstall through reconciliation over this projection |
| CP-11 Reconciliation engine | VERIFIED | Seven independently inspectable components ordered by dependency; `DesiredState` and `CurrentState` kept as separate types and a component nobody observed counted as drift rather than a match (D-029); a desired component says both how it is established and how it is corrected, so a missing credential is stored and a wrong one replaced (D-030); planning takes only the drifted components' effects, in dependency order rather than canonical review order (D-031), and fails rather than dropping a repair the policy forbids (D-032); components whose effects are not independently repairable escalate by name, giving the CP-07 capability metadata its first consumer; the CP-10 receipt/observation bridge is paired so describing less cannot invent drift (D-033); proven against a real installation where an edited launcher plans a launcher-only repair and a deleted harness entry a harness-only repair; 2,161 unit + 56 E2E tests, 83.33% coverage and all ten quality gates green | Legacy `setup_verify.py`, `setup_verify_probes.py` and `setup_undo.py` remain public-flow authority until CP-12 routes repair and uninstall through this engine |
| CP-12 Installed lifecycle | VERIFIED | All eight intents lower through one reconciliation planner; executor rechecks the reviewed plan under a per-scope lease, always re-inspects, reports partial/interrupted/unverified outcomes, restores failed updates only after reversible effects, respects Collection ownership and retains credentials by default; real MCP damage/repair/start and reverse-uninstall E2E; 2,196 unit + 65 E2E tests, 83.25% coverage and all ten quality gates green | Legacy `lifecycle/application.py`, `setup_verify.py` and `setup_undo.py` remain public-flow authority until CP-13 migrates the consumer TUI/commands to the canonical intents and executor |
| CP-13 Consumer TUI | VERIFIED (legacy removal deferred to CP-14) | Accepted screens 01–29 have canonical Fast/Verbose projections, a pure reducer/keymap and a persistent injected shell (D-039–D-049). Durable action/installation receipts, ownership and machine reload are verified across processes (D-044–D-051, D-064–D-066). Authored packages lower once through reviewed execution; configured approved Selection resolution, screen-07 input references, object-store placement, capability-bound interpreters and one prepare/complete adapter are verified for real MCP installation (D-052–D-076). B-033 is complete: kind-neutral placed receipts and delivery reconciliation now take a real authored Skill through promotion, configured review, installation, durable reload, drift detection and reverse uninstall without a launcher or environment (D-077–D-078). Public direct approved-registry `install`, `status`, `update` and `uninstall` all use the configured action (D-079-D-081, D-083). B-034 is complete: memory owns a delimited region of a file the user writes in, measured by digesting the region rather than the file (D-084), and a hook is delivered and merged at once, owning one entry of one list inside a settings file the harness and its user share (D-085) -- so every artifact kind the Product Specification defines now installs, measures, repairs and removes canonically. B-025 is complete: the default terminal route is the canonical consumer application. `run()` composes machine, offers, configuration and credential adapters once and calls `run_consumer` before any wizard composition; a repair is bounded by its receipt and fails closed on what the receipt cannot describe (D-086); a refusal is drawn under the screen it was asked from rather than raised (D-087); and the Marketplace is now the configured registries' approved published versions, with trust taken from the promotion record that approved each one (D-088, INV-026), so what is browsed is installable. Evidence is `tests/consumer_application_e2e_test.py`, which drives the real shell over the production handler through install, reinstall-converges, verify/repair after a deleted delivery, uninstall, and two refusals. B-037 was promoted from backlog to the critical path and fixed: `plan_bulk_promotion` rebound only the version records in its own transaction while the catalogs took the new content digest, so the second promotion into any registry made it unreadable to every consumer -- a live defect on `aart-cli registry promote`, not a fixture problem. Every retained approved record is now rebound to the snapshot its own transaction produces, as metadata only, with the published package proven byte-identical (D-089). That unblocked D-088's last piece of evidence: a Marketplace row stands for the highest approved SemVer of an identity, and an older approved version is superseded rather than declined. Screen 28 is the last accepted screen to go live: four controls with a cursor, `v` and Detail level unified as one preference, and a durable `<data_root>/state/consumer-settings.json` read strictly rather than repaired -- an opt-in that had to be re-chosen every session was not an opt-in, and Maintainer Mode is the boundary CP-14's whole surface sits behind (D-090). CP-13's remaining legacy retirement is re-triaged as a CP-14 dependency rather than two open product questions: the Product Specification already settles both, and both answers land in CP-14 -- 145.1 makes a Collection versioned and CP-14 owns collection candidates (B-031); 1737 and INV-019-INV-026 put consumer installation over approved registry content and CP-14 owns Sources screens 31-34 (B-038, D-091). Full suite now 2,958 tests green in 179s, with lint, format-check, typecheck, docs-check and secret-shape-check green; coverage and the remaining gates deferred to the end of the CP-13 block. | Direct approved-registry `install`, `status`, `update`, `uninstall` and the default TTY are canonical for all five kinds; Collections and direct/local lifecycle commands still route to legacy authority, and no legacy implementation has been removed. `_run_curses` and the wizard composition are now unreachable from `run()` on a terminal but retain direct test callers (B-039). Collections still have no live versioned source (B-031); a deprecated registry version is declined rather than offered because the row cannot render the warning (B-036); native sources are listed but offer nothing, pending a product answer (B-038). |
| CP-14 Maintainer TUI | VERIFIED | Step 1 names screens 30–53 inside the shared mode-gated state machine (D-092, INV-193). Screens 30–32 bind configured authoring Sources, durable health and exact pinned Source Scans through strict Candidate history (D-093–D-095, INV-229/239). Screens 33–34 are now the production typed `SOURCE_SYNC` action: read-only digest-bound review; approved-registry and Source/history precondition checks; acquire/validate/publish, exact manifest compile/reconcile, atomic history write/readback under one Source lease; no registry mutation (D-096–D-097, INV-007/200/201). A real temporary installation syncs a local Source through the shared shell and proves the registry observation unchanged. Step 3 puts screens 35–37 in that same shell: the Candidate list is keyed by stable Candidate ID so two Sources publishing one artifact name cannot collide, narrowing is the typed `MaintainerCandidateFilter` rather than renderer string matching, screen 36 carries the full authoring detail with secret inputs valueless, and screen 37 is semantic diff first with the bounded redacted file diff behind an explicit `f` toggle that no navigation carries forward (D-098, INV-202). Drawing the three screens opens no file and rescans nothing; the shell draws the scans `read_maintainer_views` already read once, and corrupt history still refuses the whole observation. Codex's step-3 checkpoint left format-check, lint and typecheck red and all three were repaired rather than relaxed. Step 4's engine is landed ahead of its screens: `application/candidate_validation.py` makes validation an ordered pipeline of named checks with warnings, errors and a non-passing `not-run` kept distinct, refuses a warning or error carrying no actionable detail, and routes policy through the previously unread `EffectivePolicy.required_checks` so a required check that did not pass yields `APPROVAL_REQUIRED` rather than `WARNING` (D-099); which checks can actually fail was established by probing the compiler first, so the re-verification checks are tested against doctored canonical trees and the two that bite on clean artifacts -- a secret bound to argv, an executable payload file -- are tested directly. Step 4 is complete: screens 38-40 project one run per active Candidate, addressed by `"<candidate-id>:<check>"` row pairs that parse back to a typed value rather than being split inside a renderer, with the policy judgement composed into the run so screens 38 and 40 cannot disagree about the same Candidate (D-100). `read_maintainer_views` now takes the `EffectivePolicy` and validates every active Candidate once at composition time; drawing all three screens opens no file. `make quality` and `make integration` are both green after step 4: 3,052 unit tests, 209 E2E tests, 83.35% branch coverage. Step 5 now has screens 41–45 live. Screens 41–43 review, choose and plan without writing (D-101–D-102). Screen 44 projects pre-write validation of the promoted registry and its Candidate-policy evidence. Explicit confirmation on screen 45 rechecks the digest, exact Candidate, approved baseline and checkout; revalidates and replans; refuses movement; atomically applies the existing promotion plan; validates persisted versions and audit provenance; then creates one local Git commit containing only reviewed paths, with no push capability (D-103). Drawing screens 44–45 opens no file. A real temporary production installation walks screens 30 and 35–45, commits a promoted registry into a clean checkout with no remote, and validates the persisted readback. `make quality` is green with 3,098 tests and 83.28% branch coverage; format, lint, type, validation, packaging, docs and secret-shape gates pass. `make integration` is separately green with 210 E2E tests. Screen 46 now reads the registry back: validity is the named check that every approved version carries a promotion approval record, and recent promotions are ordered by walking the audit snapshot chain backwards from the approved snapshot rather than by any clock, because no promotion record carries one and stamping one at read time would make the order a property of when a Maintainer looked (D-104). Working-tree state is a separate observation of the D-103 project-root checkout, digested over the whole synchronized tree -- the same `source_snapshot_digest` D-103 requires a checkout to match before it may be promoted from -- while the audit chain head is read separately in the published-content `registry_state_digest` space the audits themselves name; the composition E2E caught the first attempt comparing the two spaces, which made a correct checkout read as diverged. After a local commit the checkout is legitimately ahead of the synchronized approved snapshot and the line says so rather than calling it an error, and a promotion now recomposes the Maintainer views the way a Source Sync already did, because the commit it just made moved the checkout. Enter on screen 45 confirms only while an action is pending and otherwise continues to screen 46. Drawing screen 46 opens no file. The E2E walk now runs from the consumer dashboard through diff, validation, promotion, the local commit and out to the registry view. `make quality` and `make integration` are both green: 3,167 tests. Screen 47's selection surface is live: what one registry's transaction may carry, with promotability read off the run screens 38–40 showed, Candidates of another registry not offered at all, and a refused Candidate named with its reason rather than silently absent; selection reuses the reducer's existing typed `selection` with `Space` (D-105). Screen 47's transaction is now live and is genuinely one transaction: `PreparedCandidatePromotionTransaction` carries a tuple of promotions rather than a single one, `plan_promotion_transaction` plans the whole set through the existing `plan_bulk_promotion`, and the single-Candidate path is the one-element case of it rather than a second path -- so there is one review flow and one chance for it to be right. Confirmation reads the approved baseline once and then rechecks every Candidate against it, because reading it per Candidate would let one transaction assemble members against two different registries. Screens 44 and 45 now carry a tuple of Candidates each with its own validation-report and effective-policy digests, and screen 45's commit subject names the artifact for one and the count for several. Screen 47's one forward route is screen 44, not screen 43, because a bulk selection has no single-Candidate diff to open, and the configured handler re-checks at action time that the confirmed selection is still a subset of what screen 47 composed (D-106). A real temporary production installation ticks two Candidates on screen 47 and proves they reach the checkout as exactly one commit, one registry snapshot and a clean working tree -- which a loop over single promotions could not produce. B-041 is complete and so is step 5: promotion audits now discriminate a 40-hex Git revision from a typed local snapshot SHA-256, canonical legacy Git records remain readable, and a local pin in that legacy field is refused (D-107). Direct tests prove local screen-43 planning and the audit shape; the production E2E takes a real filesystem Source through sync, validation, promotion, persisted registry validation and one clean local commit whose audit digest matches the durable Candidate-history pin. Mixed Git/local bulk planning remains one transaction and one registry snapshot, and D-089/B-037 rebinding is unchanged. Focused gates are green; full checkpoint results are in the active slice. Screen 53 completes the filter half of step 6: the Product Specification names four Candidate filter facets and the one typed filter now carries all four, with closed sets typed (`states`, `kinds`) and open sets as aliases (`sources`, `registries`) because that is what each facet is. Its rows are `"<facet>:<value>"` addresses parsed back by `parse_candidate_filter_row` and toggled through one entry point, not four; the offered values come from every composed Candidate rather than the narrowed list, since a row that vanished when ticked could never be unticked; and each option states what choosing it would leave, so a narrowing that selects nothing is legible before it empties screen 35 rather than after. `f` opens it from screen 35 and ticking a row puts nothing in `selection`, which is what every action reads. `f` now means the raw file diff on screen 37 and the filters on screen 35, each meaning what its own screen is about; the characterization test that pinned `f` as inert on screen 35 was corrected to the new behaviour rather than relaxed (D-111). Drawing screen 53 opens no file. `make quality` and `make integration` are both green. Screens 51-52 complete step 6. They already had projections, a renderer, validation against approved registry state and durable composition; what they lacked was a route, so every test entered by constructing a session already sitting on screen 51 -- the same gap screens 35-37 had in step 3. `c` on the Candidate list is the way in, because "Collections are candidates too" puts them on the Candidate surface and the accepted screen 30 panel describes no Collections entry to add one to (D-112). Writing the walk forced a real distinction into the open: the fixture first compiled through `compile_author_snapshot` and got no Collections at all, because that boundary returns artifacts only, while production Source Sync uses `compile_author_source`, which carries both kinds. A Collection authored beside an artifact in one tree is now compiled once, persisted once, reached with `c` and resolved on screen 52 to the exact version the registry approved, over one real installation. | Step 6 is complete. Step 7 is under way: its first removal deleted the legacy curses wizard shell `_run_curses`, the two setup shims it alone called and the seven tests that existed only to drive it, on evidence that already existed -- `run()` never reached it and ERR05 is pinned on the canonical `run()` (D-113). `run()`, `_run_text` and the whole text route stay, because no-TTY is a supported environment rather than a broken one, as do the wizard's curses primitives the surviving stages still compose. Step 7 is now done apart from a mechanical sweep: the whole wizard front-end is removed (D-115, D-116, D-117) and `tui.py` is 2,747 lines, down from 5,705. Its stated remainder -- `consumer/application.py`, `lifecycle/*`, `installation/*`, `setup_engine/*` -- was a wrong reading and is not removed: `commands/marketplace.py`, the public `aart-cli marketplace install|update|uninstall|setup`, composes `ConsumerApplicationService` and runs the setup queue through it, and the canonical shell's own `tui_marketplace.py` takes `LifecycleItem` and `InstallMode` from that stack. B-039 is closed; B-038's remainder is restated as an `aart-cli marketplace install` question. What step 7 actually leaves behind is **B-044 (critical)**: the canonical shell reaches none of that stack, so it performs no post-install setup and offers no usage report (D-118). |
| CP-15 Edge-case hardening | VERIFIED | Step 1 closes the registry-state half of INV-218 at the surface that uses it. `tests/source_sync_command_e2e_test.py` is the first thing anywhere to drive `aart-cli source sync` over a real source whose upstream published an invalid revision -- a new payload plus an `aart-registry.json` that does not parse, so the refusal is observable rather than indistinguishable from the good snapshot. Eight tests hold the whole scenario through public verbs: the refusal is per-source and carries its remediation into the human rendering; the store still points at the last good snapshot and `marketplace list` offers every artifact of it digest for digest; the source degrades to `could-not-check` with a named `source-invalid` diagnostic rather than being withdrawn; an installation made from the good snapshot is byte-identical, its recorded state unchanged, and still `current`; installing after the refused sync places the accepted revision's bytes and updating is a no-op; and a repaired upstream publishes, so the refusal was about the content rather than `sync` being inert. Writing them found D-132: `could-not-check` -- exactly what the explicit last-known-good fallback `SyncDisposition.RETAINED` produces -- was read as "this source is gone" in three places, so one invalid upstream revision made `marketplace status` report every installation as `source-unavailable`, and made `install` and `update` fail on a plan-construction invariant with no remediation on it. Product Specification 165.11 settles it and both sets now admit it, with `missing` and `not-synchronized` still excluded because those mean there is no snapshot. Both seams carry their own red-first claims (`canonical_lifecycle_test`, `canonical_install_planning_test`), and reverting the `RS-08` refusal in `sources/validation.py` turns all eight end-to-end tests red. INV-218 moves to EVIDENCED; INV-210 stays PARTIAL with real evidence in place of "scattered safeguards". Step 2 asks what a *moving* upstream may rewrite. `tests/source_upstream_movement_e2e_test.py` republishes into the real source and proves a sync leaves the installation record identical in every field, the new revision is offered rather than applied (`update-available`, reviewed bytes still on disk), an explicit `update` is what rebinds it, and an upstream rolled back to its first revision is new work rather than an erased event. That last one is the case content addressing makes counter-intuitive: republishing the first revision's bytes republishes its digest, so the store looks untouched, and only the record remembers that the second revision happened. On the registry side `promotion_planning_test::test_a_second_promotion_rewrites_one_field_and_no_provenance` pins D-089's rebinding -- the one place an already-approved record is written over -- to `registry_snapshot` alone, with the promotion audit byte-identical. Mutations: deciding `check_installations` on version alone turns two of four end-to-end tests red; re-deriving one further field of a retained record turns the promotion test red, and it is the only one of that file's sixteen that catches it. INV-219 moves to EVIDENCED; INV-216's consumer half is closed and its Git revert half waits on CP-17. Step 3 takes Product Specification 165.11's decomposition of offline installability -- metadata cached / canonical payload cached / runtime dependencies cached -- and asks whether AART's single `--offline` boolean collapses them. It does not, and `tests/offline_capability_test.py` now pins that: an unsynchronized source refuses by naming the cache (`aart-cli source sync`) rather than the artifact; a cached-metadata, uncached-object install refuses under a different code with the words "while offline" separating it from the connected case; and the dependency installer is denied an index (`pip --no-index`, `uv --offline`) exactly when offline is asked for, in both backends, with that flag the *only* difference between the connected and offline argument vectors. The three codes are asserted pairwise distinct, which is the invariant's actual prohibition -- conflating them is what sends an operator to re-sync a source to fix a missing wheel. Layers 1 and 2 collapse for a local source (the object store is empty before the first install and the object is published from the cached snapshot during it), so layer 2 is measured at the planning seam; that is the fixture's property, not the code's. Three mutations, one per layer: emptying `flags` in both branches of `io/python_runtime.py::_install_argv` turns three of four red; `if False:` in place of `if offline:` in `marketplace/catalog.py::_resolution_failure` turns one red; dropping the `" while offline"` suffix in `installation/application.py` turns a different one red. The dependency layer had no test at all before this -- `python_environment_integration_test` runs real offline installs and would have stayed green with the flag removed, silently reaching the network on every `--offline` install. INV-223 stays PARTIAL, now against a named gap rather than "scattered safeguards": nothing *reports* the three capabilities before an install is attempted, which is the reading 165.11 shows, recorded as B-051 for CP-16's `aart-cli doctor`. Step 4 split into two halves with different subjects, and 4a is done: verification failure and the compensatable restore. `tests/verification_failure_e2e_test.py` runs a declared setup whose recipe writes one managed block and then runs a command that exits non-zero. Product Specification 165.12 makes two claims about that moment and they came apart. The report half already held: `aart-cli marketplace setup` exits non-zero, the item is `verification-failed` -- its own word, not `apply-failed-rolled-back` and not `cancelled` -- the counts read `configured=0, incomplete=1`, the human rendering names the artifact and the retry rather than only a count, 165.13's compensatable-restore branch removed the block, and the separately placed payload is still `current`. The evidence half did not: the receipt recorded the verification result and the final health and recorded no applied effects at all, because `_apply_effects` dropped the step receipts whenever the rollback succeeded -- so `receipt show` said a check had failed while saying nothing about what had already been done to the machine before it did. D-133 keeps them, marked `setup_disposition: "compensated"` (the word the persistence-failure path already writes, and which all three readers already honour), and moves `rollback_command` to depend on the steps still standing, so a fully compensated record offers no undo to run. The two evidence tests were red against the shipped code while the four report tests were green, which measures the split rather than asserting it; reverting `standing` to `receipts` in `_record` turns the undo claim red on its own. INV-224 keeps EVIDENCED with public-flow evidence in place of seam-only evidence; B-052 records the consent-declined sibling branch, which the CLI's all-or-nothing `--approve-setup-effects` cannot reach. Step 4b closes INV-226 over the public verbs. `tests/interrupted_execution_e2e_test.py` uses a real custom entrypoint whose apply fails and whose rollback then also fails -- the one path that raises without removing its run directory -- so the working copy it asserts on is one the engine really created and really failed to clean up, rather than one a patched-away cleanup produced. It had to be that route: a run directory is opened only by `custom.install@1` and `docker.build@1`, so step 4a's managed-block recipe can leave no orphan and the claim answers `true` about a directory that was never made. Six claims: an incomplete compensation is `rollback-incomplete` and not `apply-failed-rolled-back`, and carries a recovery line (165.13); the working copy survives; `receipt verify` finds it, exits non-zero and names the directory the engine actually created, cross-checked against the record's plan hash; verify leaves it exactly where it is (`LAF-61`); the receipt reads back as JSON; and a retry re-plans rather than resuming -- a different review digest, the protocol restarted from its first phase, and both working copies then reported. The JSON claim exists because writing the file found the defect: a parsed record's steps are frozen recursively and the projection copied each shallowly, so `receipt show --json` ended in a `TypeError` for exactly the run whose evidence is hardest to reconstruct by hand; `setup.py`'s `_plain` is now public as `plain_value` and the projection uses it. Mutations: pointing the probe's run root at the project root -- the `LAF-66` defect class at the one seam `setup_verify_test` cannot reach -- turns two red; the shallow projection turns two red; calling an incomplete rollback a completed one turns two red. A fourth attempt killed nothing and is recorded in the slice: the outer `_rollback_all` re-creates the directory when it writes the receipt its own compensation needs. INV-226 moves to EVIDENCED. D-134 adds mutation adequacy as tooling: `mutmut` joins the dev group behind `make mutants ONLY=... TESTS=...` (`scripts/mutants.py`), advisory and always scoped, and `AGENTS.md` now names it and Hypothesis as the two tools that check the tests themselves. | All eight steps are done and every invariant the slice declared is EVIDENCED. Exact collection drift stayed out of scope, waiting on the Collection capability B-038 is sequenced behind (D-131). |
| CP-16 Doctor/supportability | VERIFIED | Step 1 adds the top-level, read-only `aart-cli doctor` over real canonical project and user installations (D-139). One durable observation feeds both the accepted screen-29 health projection and `prepare_configured_repair`; six E2E tests hold healthy/no-plan, one-drift/one-plan, both scopes, source independence and unreadable-receipt refusal. Step 2 adds D-140's pre-install offline-readiness report: Source/artifact metadata, exact approved canonical payload and runtime-dependency evidence stay separate in JSON and human text. Eight public E2E scenarios cover cold, referenced, dependency-free, dependency-declaring, disabled/plain/multiple sources, multiple artifacts and a deprecated version without installing or publishing. Manual mutations independently break all three capabilities; fresh scoped mutmut runs killed 30/30 application and 73/76 I/O mutants, with three reviewed equivalent/unproducible survivors. Full gates are green: 3,251 tests, 1 skipped, 85.37% branch coverage and 287 separate integration tests. Step 3 adds the reviewed repair entry point (D-141): `aart-cli doctor --repair` returns a complete plan and its review digest and applies nothing; `--yes` requires that digest; a machine moved between review and confirmation returns the recomputed plan instead of applying the stale one; and a machine moved after the command's own re-plan is refused by the lifecycle adapter as `execution-review-stale`, because the staleness check is deliberately made twice against two different things -- the command owns the operator-facing check and the adapter owns the effect-facing one. Confirmed repair records a `repair` receipt whose steps equal the observed drift, after which a plain `aart-cli doctor` independently reports the machine ready. Eight E2E scenarios and five targeted mutations, each red only where claimed. The finding is the exactness test: named source *and* version, it only ever omitted the source, so dropping the version requirement killed nothing; both under-specified forms now run as subtests and each mutation half kills its own. B-059 records the one remaining survivor, an exactly-one-match guard whose duplicate case is not known to be representable. INV-194 is EVIDENCED. Step 4a makes the orphaned-run diagnostic reachable without a receipt to name it (D-142): `orphan_run_directories` filters the run root by one receipt's `plan_hash[:16]`, so finding an interrupted run's working copy required already knowing which run was interrupted -- and being interrupted is usually why the operator stopped watching. `aart-cli doctor` is told nothing and reports the working copy at the path the engine actually created, with the plan-hash prefix that ties it back, cross-checked against the receipt. `LAF-61` is preserved: the report names it and leaves it, contents unchanged, and says it does not delete them. `LAF-66` is preserved: the run root is supplied by the caller, never derived a second time. "No working copy" and "the run root could not be read" stay distinct. Seven E2E scenarios over CP-15 step 4b's real failing custom entrypoint, seven targeted mutations, and a fresh scoped run of 43 mutants at 40 killed, whose survivors found four gaps the manual mutations had not -- a falsey-but-not-`false` `readable` that is `null` in JSON, and `continue`/`break` and `or`/`and` at the loop guards, which one working copy alone can never distinguish. Step 4b puts the audit trail behind a verb (D-143). `project_activity`, `activity_from_receipts`, `activity_view_to_data` and `render_activity` all existed and were referenced only by the TUI's assembly, so the record INV-191 makes the audit evidence was reachable from the interactive shell and nowhere else -- the third capability in this slice found sitting at a seam with no verb reporting it. The report now carries the day-grouped timeline and each recorded action's own undo answer, asserted to share the same recorded moments so they are one observation rendered twice. INV-192 is held as a pair one flow produces: an install reports an undo naming `delivery:claude` and `payload`, and the uninstall that follows reports none because nothing retained can reverse a removal. D-143 records what the first draft got wrong -- it cross-checked Doctor's undo against `marketplace receipt show`, which returns the *setup* receipt, a different record with no `recorded_at` or `undo` at all. Six mutations, each red only where claimed; the finding was that removing the "nothing has been recorded yet" line killed nothing, leaving the human report free to print a bare header that reads as a failed rendering rather than an idle machine. Step 4c completes step 4 by reporting the two configurations a machine honours in silence (D-144). A source with `enabled: false` is skipped by every other part of the report deliberately, so an operator asking why nothing offers an artifact saw a report that source did not appear in at all; and an organization policy that sets a reporting field replaces the value in the user's own configuration file, where `_locked_override_diagnostics` answers only the *runtime* override and `EffectiveConfiguration.locked_fields` had no reader anywhere in the package. Credentials were the fifth capability in this slice found built at a seam with no verb reporting it. Both empty cases are answered in words, and the no-leak guarantee is asserted structurally against `CredentialObservation`'s field names, so a future field called `value` fails there rather than reaching the report. Two claims are held at the seam for reasons named in the test file -- a populated credential list would write to the developer's real Keychain, and installing an organization policy would mean writing to a root-owned system path -- which is CP-15 step 8's recorded precedent. Nine targeted mutations, each red only where claimed. The finding came from the scoped run before a single mutant executed: its baseline failed on step 2's `assertNotIn("installed", output.lower())`, which scanned the whole report while claiming something about the offline capabilities alone, and the new credential section legitimately says "no installed artifact references one". The assertion is now scoped to the offline block and a mutation putting the word into that renderer still turns it red; D-144 records the general form. A second finding repeated step 4b's exactly: six credential payload keys and the disabled source's `kind` were published with no test reading any of them, and the human line for a credential nothing depends on was unheld -- all closed, taking the scoped run from 421/595 killed to 450/595 with no survivor left in any of this step's four functions; the remaining 145 are B-060's 84 in `_run_repair` and the new B-061's 47 in the report composition. Step 5 closes the slice on three things (D-145). The front door: `aart-cli doctor --help` still described the step-1 report, naming one of the six sections the command now carries, so four steps of newly reachable capability stayed undiscoverable short of running the verb and reading its output; the help now names every section, says the report alone changes nothing, and is held by `doctor_help_e2e_test`. The universal halves: three times in this slice a scoped run found a gap whose immediate fix was to add a second item to a fixture -- `continue`/`break` in 4a, the undo separator in 4b, the dependant and locked-field separators in 4c -- which fixes the instance and not the kind, so `doctor_properties_test` states the claims as Hypothesis properties and eleven targeted mutations prove they hold, three of them (`disabled[:1]`, `dependants[:1]`, `runs[:1]`) being exactly what no single-item fixture can express. That run then found two real gaps in step 4a's own claims: the unreadable-run-root branch had no human-output assertion anywhere, leaving the report free to answer "I could not look" the way it answers "there is nothing here" -- the confusion D-142 exists to refuse, standing on the surface an operator actually reads -- and `LAF-61`'s promise was held by the fragment "does not delete" rather than its sentence. Both closed; `orphaned_runs.py` now kills 25 of 25, up from 40 of 43. The invariant walk moves INV-189, INV-191 and INV-192 to EVIDENCED and deliberately leaves INV-190 PARTIAL, because its sentence has two halves and a read-only report that lists affected consumers does not show that `replace` and `verify` account for them. | CP-16 is VERIFIED across all five steps. `aart-cli doctor` is a complete read-only support surface -- installed health with minimal repair plans, offline readiness, interrupted-run working copies, the activity trail with each action's undo answer, credential health and the configuration the machine is ignoring -- and mutates nothing unless `--repair --yes --expect` are all present. Open questions are backlog only: B-060 and B-061 (unclassified mutation survivors in the repair entry point and the report composition) and B-062 (no credential provider reads as no credentials). |
| CP-17 Git-backed live acceptance | VERIFIED | Steps 1 and 2 are VERIFIED. Step 1 (D-146): the exact candidate from a real system-Git acquisition survives validation, atomic publication and a fresh store read, including Git's real SHA. Step 2 (D-147/D-148): a real user configuration retains a valid HTTPS source identity while only the acquisition port substitutes the temporary Git transport; public `source sync`, `marketplace list` and `marketplace install` then carry the real SHA into the returned and durably re-read lifecycle receipt and place the promoted Skill bytes. Its first RED exposed B-057's consumer half -- a promoted versioned registry was interpreted as an older compiled maintainer workspace -- so validation now dispatches each representation to its own existing authority and the read-only Marketplace reuses the canonical approved-registry projection. The legacy `registry publish` disagreement remains backlog. A placeholder-revision mutation fails exactly at the receipt; fresh scoped mutmut killed omission of the revision and omission of promoted-registry validation after adding the empty/stale-catalog negative. Full `make quality` is green with 3,295 tests, one skipped and 85.39% branch coverage; separate `make integration` is green with 324 E2E tests.  Step 2 was then independently reviewed (D-149), adding tests only. D-148's two guarantees -- a revision is a pinned Source revision, and every added field is optional so existing receipt bytes keep their canonical form -- are claims about inputs the chain cannot produce, so they were re-measured rather than accepted, and they came apart: deleting the `is_pinned_source_revision` clause from `ResolvedArtifact.__post_init__` left all 3,349 tests passing, while the decode tolerance was held incidentally by a round-trip whose name speaks of rebuilding an activity entry over a fixture that happens to carry no revision. `tests/git_revision_provenance_test.py` states both -- the shape as a Hypothesis property over every string that is not a pinned revision (D-145), the durability as the D-138 pair, plus the distinction between a key omitted and a key written as `null` -- with three mutations each red only where claimed and a scoped run leaving no survivor in the code those tests claim (B-063 records its twelve, all in `_safe_line` and the sort keys).  Step 3 is split the way CP-16 step 4 was, because the installed artifact *starting* and the installation *following* its upstream need different fixtures. Step 3a is done: the same Git-backed fixture re-promotes the registry with both versions, replaces the repository's working tree and commits, and one continuous run then holds five claims through public verbs -- a second sync reports the new commit; the delivered bytes are still the ones reviewed at install, so the sync offered and applied nothing; `marketplace update` without `--yes` reviews, names 1.3.0 and writes nothing; the confirmed update with the review's `--expect` digest converges the delivery and records a receipt naming the new commit; and the durable audit trail holds both revisions at once. Three mutations, of which the third justifies the increment: writing the source store's current pointer once and never advancing it turns this test red on a stale `1.2.0` offer while step 2's chain test still passes, because a fixture that syncs once from an empty store cannot see a pointer that never advances. Going to look for a second instance of D-149's gap also found one -- `ApprovedRegistrySnapshot` validates its `resolved_revision` exactly as `ResolvedArtifact` does, and deleting that guard likewise left all 3,357 tests passing -- and both are now stated as properties. No production code changed in either increment.  Step 3b completes step 3. `mcp_stdio_e2e_test` starts a real MCP server but assembles the installation itself -- payload written by hand, environment created by hand, `generate_launcher` called directly -- so nothing joined that runtime to the chain in front of it. `git_backed_runtime_e2e_test` carries an MCP artifact through the same real Git repository with public verbs only; the receipt's four effects (`copy-tree`, `create-python-environment`, `write-file`, `configure-harness`) show a virtual environment was really built, and the launcher the install wrote then answers `initialize`, `tools/list` and `tools/call` over stdio, running on the interpreter the install created, with the `--strict` argument the manifest declared, unable to import `aart_cli`. A second test starts what `.mcp.json` names. The artifact declares no inputs as a claim rather than a choice: the CLI has no flag that answers one, so an artifact declaring one is refused with `consumer-invalid` naming each field, and nothing is built -- no runtime directory, no harness entry, no receipt. The finding is where that refusal lives: disabling the adapter's own guard in `io/configured_installation.py` killed nothing because the CLI never reaches it, and the refusal an operator meets is `commands/marketplace.py`'s, the adapter's being a second line of defence with no public flow through it. Three mutations, each red only where claimed. B-064 records the CLI-cannot-answer-inputs capability question; B-065 records that `marketplace list` publishes a provenance `resolved_commit` of all zeros beside the real `source.resolved_revision`, which is the maintainer half of the chain still being synthetic.  Step 4 asks what `aart-cli doctor` says about the installation the chain built, and is the first step in this slice to change production code. Measured against the live Git-backed MCP installation under four kinds of real damage, a rewritten launcher was reported `broken`, divergent and repairable -- while all three kinds of payload damage were reported `health: ready, drift: []`, with the server itself exiting 1. D-150 has the cause: both observers measure the payload, and both current-state builders then discarded it through `item.id in wanted`, because a doctor supplies no `payload_source` and so nothing desires the payload. Omitting it from the *desired* state is right -- guessing where a tree came from would overwrite it from somewhere nobody chose -- but that is a statement about repair, and it was being used as a reason not to report. INV-228 (external drift is surfaced) and INV-175 (AART says when it cannot repair rather than fabricating a guarantee) are both about reporting, and neither asks for an invented repair. `_reported` now keeps a damaged undesired payload and `compare_states` names it by what is wrong (`missing`/`divergent`) rather than `UNEXPECTED`, whose remedy is uninstall; `repairable` stays false, and the repair planner already escalates it. The first attempt kept every damaged undesired component and broke 15 tests, two of them rightly: `installation_health` turns any unrepairable drift into BROKEN including UNVERIFIABLE, and on a removal state absence is the goal -- so the keep-rule is payload-only and ABSENT/DIVERGENT-only, and mutation 4 is those tests catching the widening. The change also exposed a fixture that was lying: `placed_machine_e2e_test` recorded `"a" * 64` as its payload digest while measuring the real tree only for the delivery, so every `ready` it asserted was about a payload nobody had (D-091's shape again, surfacing as `'ready' != 'broken'`). And it forced D-029's distinction into the type: `InstallationObservation.payload_present` was `bool = False`, so any partial observation implicitly claimed the payload was deleted, and is now `bool | None`. Four targeted mutations, each red only where claimed. INV-228 and INV-175 move to EVIDENCED for the placement path, where a tree digest exists on both sides. B-066 records what is left: the installation path has no tree digest on the observation or the receipt, so an MCP payload rewritten in place is still invisible and only whole-tree deletion is caught -- stated in the observed component's detail rather than claimed as health. Step 4's other two halves complete it. Uninstall was proven reverse reconciliation only against installations a fixture assembled; `GitBackedUninstallE2ETest` starts the server first, then removes it through the public verb -- four effects in reverse dependency order, every step applied, the runtime gone, no `notes` left in `.mcp.json`, and doctor reporting a clean machine rather than a record for something that no longer exists (which after D-150 would now read `broken` forever rather than merely stale). Dropping the harness components from `removal_state_from_receipt` leaves `.mcp.json` pointing at a deleted launcher; removing the tree non-recursively turns all three red and does it honestly, with `Directory not empty` and a `partial` session rather than success over a tree still standing. Rollback's honest answer here is that there is none, which is INV-192's actual subject: building a virtual environment is not reversible by anything retained, so the receipt reports `undo.available: false` naming `runtime-environment` rather than refusing generically, and asking anyway is refused as `receipt-no-setup` with remediation while the tree stays untouched and the server still answers `initialize`. Forcing `irreversible` empty makes the receipt claim it can be undone and turns that one red alone. **Step 4 is VERIFIED.** All nine quality gates are green; `make integration` is green. Step 5 splits. Its bulk half is VERIFIED: an MCP server and a Skill published into one repository and installed in one confirmed run, each getting the installation its kind needs -- the server built into a runtime that starts beside the Skill, the Skill placed with neither an environment nor a launcher -- both carrying the same real commit into one receipt, with doctor reporting both ready. Forcing `_is_delivered` false turns all four red with an honest `installation-not-described`; letting only an `mcp` member carry its revision turns exactly the one test claiming it red. Its Collection half is blocked and that is the finding: `io/configured_selection.py` skips every approved version whose kind is `collection` and leaves `ApprovedRegistrySnapshot.collections` at its default, so no public verb can ever see a Collection -- `marketplace list` returns `"collections": []` while offering both members, and installing one answers `collection-not-found` with empty remediation. B-067 records it; `CollectionsAreNotReachableTest` pins the gap as an honest refusal so it cannot become a partial install. D-151 decides it: B-067 is not reclassified, and step 5 is complete for what CP-17 can prove. The gap is not a projection bug -- `CollectionCandidate` reaches six modules and `promotion.py` is not among them, `collection_active` reaches candidate history and stops, so no collection candidate is promoted, no registry version of kind `collection` is published anywhere, and no test publishes one; resolution is the one built part, which is what makes it look smaller than it is. Closing it needs promotion, registry representation, the configured projection and member install planning together, which is a vertical capability slice rather than a step inside an acceptance slice. **CP-17 is VERIFIED.** | CP-18 migration and release gate, unless the Collection capability is scheduled first: B-067 now carries the four-layer scope, and INV-186 and INV-213 cannot be evidenced through any public verb until it exists. |
| CP-18 Migration/release gate | VERIFIED | Steps 1–4 are complete: runtime purity is checked against the import graph; the CI/release profile contract is evidenced; only genuinely replaced legacy authority was removed; and public documentation is reconciled against the real parser. Step 5 is complete: the traceability matrix moved from 121 PARTIAL rows to 234 EVIDENCED / 8 honest PARTIAL / 0 CONFLICT. INV-081–105 are now held by one Release Please authority, Conventional Commit PR-title validation, a human-merged generated release PR, and artifact-first release CI. The manual version/changelog/cut-release stack is removed; issued schema freezes remain immutable (D-160–D-165). `scripts/release_artifact.py` verifies the wheel against its tag, including zero runtime dependencies and a clean-environment smoke run. Three deliberate mutations independently broke SemVer mapping, runtime-dependency refusal and workflow wiring. A fresh scoped mutmut run generated 373 mutants: 174 killed, four inspected equivalent/cosmetic survivors, and 195 real-install/entry-point mutants exercised by the closing artifact gate rather than per mutant. The run exposed and fixed the runner's hard-coded source root (D-166). B-068 became critical when the new manually dispatched deep-quality workflow invoked mutmut unattended; the regenerated lock now provisions mutmut/Textual under a dev-only Python `<4` marker. D-167 then corrected the first public-run failures without relaxing a gate: Poetry/tomli are locked, RFC 3339 UTC parses on 3.10, and platform/configuration fixtures are isolated. | All six steps are VERIFIED. Closing evidence: nine quality gates green over 3,322 tests on clean Linux Python 3.10, 3.11 and 3.14 (at least 85.09% branch coverage), 343 separate E2E tests green locally, a consistent Poetry lock, and a real built `aart_cli-0.0.1-py3-none-any.whl` passing metadata, dependency and clean-install smoke verification against tag `v0.0.1`. The mandatory execution plan is complete; eight traceability rows remain honestly PARTIAL against named absent capabilities/process claims. |

### Post-refactor manual acceptance (2026-09-04)

B-077 is done (D-168). The canonical TUI now advertises `↑/↓`, Enter, Space, Esc, `?` and `q` on
its first frame and every frame thereafter. Its complete contextual key list remains behind `?`;
the permanent footer is the discoverable route to it. Curses pins the footer below the body instead
of clipping it with a long screen. Both regression tests were red against the prior behavior; 67
focused shell, terminal-entry, text-fallback and layout tests are green.
Full verification is also green: all nine quality gates over 3,324 tests at 85.35% branch coverage,
and the separate 343-test integration run.

B-078 through B-082 are implemented for the next manual pass (D-169–D-171). Esc's terminal-prefix
delay is explicitly 50 ms; the highlighted Dashboard destination has a short explanation; zero
sources produces a `SETUP REQUIRED` first-run callout above Dashboard navigation and matching
guidance in Registries. Screen 21 now connects an
approved remote Git registry through the canonical source-add transaction after an exact review;
local paths remain Maintainer authoring Sources. The two August user-level
registry subscriptions were reviewed and removed via `aart-cli source remove`, including their managed
snapshots, and a fresh public list returns no sources. The focused consumer/source suites pass 113
tests and typecheck. Per operator request, this feedback increment deliberately did
not rerun the full quality or integration gates; it awaits manual acceptance before commit.

D-172 makes that remaining acceptance repeatable. The full Registry → Marketplace → Install →
Update → Doctor/Repair → Uninstall walk now lives in
`docs/testing/END_TO_END_ACCEPTANCE.md`, with separate maintainer and consumer homes and real Git
publication boundaries. Findings from the walk have one queue: the current section at the top of
root `TODO.md`. Its older body remains the historical `M1F1/agent-artifacts` tracker and is not
product authority.

The TUI-first expansion uses `aart.yaml` in both external author repositories and exposed two more
honest surface gaps (D-173): Maintainer Sources has Sync but no Add Source (B-083/QA-009), and
consumer Registries has Add but no refresh after a new publication (B-084/QA-010). The local
machine-specific guide marks both minimal CLI fallbacks at their exact boundaries; it does not
count the downstream TUI flow as evidence for the missing actions.

OpenCode is also an honest gap, not an installed target (B-085/QA-011, D-174). OpenCode 1.18.29 is
present on the acceptance Mac, but the canonical MCP, delivery, memory and hook tables contain no
OpenCode targets and the TUI fixes its harness set to Claude/Tabnine. The dormant best-effort
profile is not reused because its MCP shape disagrees with OpenCode's current native configuration.
The local walkthrough now measures the no-write refusal explicitly.

Codex is likewise an honest unsupported target, recorded separately because its native contracts
are different (B-086/QA-012, D-175). Codex CLI 0.152.0 is present on the acceptance Mac, but the
canonical tables, built-in registry and TUI contain no Codex target. The local walkthrough declares
Codex compatibility and measures its no-write refusal; a future slice must use `.agents/skills`,
layered `AGENTS.md` and Codex's TOML `mcp_servers` format rather than aliasing another harness.

The operator's first real Registry initialization added B-087/QA-013 and B-088/QA-014. Optional
usage-reporting files are emitted even without the opt-in destination and then described as inert;
the confirmed human output also prints the same three warnings twice and repeats its path inventory
inside a long follow-up command. Both are post-refactor usability findings and do not change CP-18's
VERIFIED status.

Auditing that empty Registry added B-089/QA-015: the command passes, but renders two
not-applicable checks as dense warnings about unassessed risk and partial provenance. The empty
human result needs one clear explanation; actual missing evidence on a populated Registry must
remain visible.

The same bootstrap exposed B-090/QA-016: screen 46 cannot initialize a new Registry, leaving five
AART commands and the publication handoff outside the TUI. The desired local flow is one form, one
review and a fail-fast init/lock/build/validate/audit pipeline, optionally followed by an explicit
local commit. Automatic push and Git-host configuration remain outside AART's publication authority.

The next interactions added B-091/QA-017, B-092/QA-018 and B-093/QA-019. Add Registry leaks literal
CLI commands into a clipped TUI notice and leaves a refused preparation stranded on a Review screen
with nothing to confirm. Adding the Superpowers Source then correctly refused its sole Git symlink
but called it only an `unsafe entry`, giving no actionable explanation. These are post-refactor
manual-acceptance findings; no security boundary is to be weakened.

The clarified acceptance model exposed critical B-094/QA-020. Superpowers is intentionally a
monitored authoring Source; explicit YAML should become a Candidate and only its selected promotion
should enter the Registry. `source add` instead validates through the canonical native-package
loader before Maintainer Sync reaches the YAML compiler, so the accepted Source → Candidate path is
blocked. Neither print-only `registry scan` nor direct vendoring supplies the missing monitored TUI
flow. CP-18 remains historically VERIFIED, but post-refactor live acceptance cannot continue past
this mandatory entrance until B-094 is fixed.

B-094/QA-020 and B-083/QA-009 are now **fixed and awaiting manual retest** (D-176, D-177).
`validate_authoring_source_candidate` separates authoring-Source admission from consumer
native-package validation: a tree declaring root `aart-source.json` is still read by
`load_native_source`, any other tree is admitted when `discover_author_manifests` finds at least one
explicit `aart.yaml`/`aart.json`, and a tree declaring neither is refused by name. Admission is
discovery rather than compilation, because 164.2's `3 manifests · 1 invalid` Source row makes an
invalid manifest a Candidate state, not a subscription refusal. No transport, identity, symlink,
special-file or last-known-good boundary moved: symlinks and special entries never reach validation
at all, and the E2E fails itself if the public path requests weakened transport. An authoring
Source's declared identity is its configured alias, so an upstream commit is not read as an identity
transition, and its consumer Marketplace contribution is empty rather than an `Err`, which is what
stops one subscribed author repository from emptying the Marketplace. Maintainer screen 31 gained
`a` Add Source with its own form (31a) and review (31b), accepting only `source-git`/`source-local`
and executing through the same `add_configured_source` transaction as the CLI. Evidence:
`tests/authoring_source_admission_e2e_test.py`, `tests/source_validation_test.py`,
`tests/consumer_runtime_test.py`, `tests/maintainer_source_addition_test.py`,
`tests/maintainer_navigation_test.py`; ten targeted mutations, all killed. Focused suites, `ruff` and
`mypy` are green; full gates are deferred to the end of this manual-acceptance batch by the
operator's instruction. CP-18 remains historically VERIFIED.

B-084/QA-010 and B-087/QA-013 are now **fixed and awaiting manual retest** (D-179, D-180). Screen 21
routes `s` to a distinct `REGISTRY_SYNC` action whose review (21c) names the ref that will be
fetched, states PS 161.7's rule that a registry refresh is not an artifact update, and says a failed
fetch keeps the snapshot already held; execution goes through `sync_configured_sources`, the single
transaction `aart-cli source sync` also uses, and `_prepare_registry_refresh` refuses a row that is not
a connected registry, so INV-199 stays testable rather than asserted. `registry init` now writes the
usage-reporting Issue Form and its two workflows only when `--usage-reporting-repository` names a
destination, and the generated README describes the registry that was actually created. Evidence:
`tests/consumer_registry_refresh_test.py`, `tests/registry_init_scaffold_test.py`; targeted
mutations killed, focused suites green.

B-089/QA-015 and B-088/QA-014 are now **fixed and awaiting manual retest** (D-181, D-182). An empty
registry's audit reports the provenance-coverage and installation-risk checks as `info` notes —
what the audit did rather than what it found — and both become warnings again the moment an
external reference or an owned package exists. A confirmed Maintainer action states its result
once: the outcome no longer repeats the warnings its review just stated, drops an `observed:` count
equal to its own headline, and the follow-up commands are the AART pipeline without the `git diff`
line that re-listed every reviewed path. `registry init` also stopped warning that the
usage-reporting templates were inert, because D-180 no longer writes them. `--json` is unchanged
and still carries review and outcome in full. Evidence: `tests/registry_empty_audit_test.py`,
`tests/curation_outcome_brevity_test.py`, `tests/registry_cli_integration_test.py`; thirteen
targeted mutations, all killed; verified through the public CLI.

B-093/QA-019 is now **fixed and awaiting manual retest** (D-183). The Git acquisition refusal is
unchanged and still fail-closed, but each refused entry names the kind that was observed — symbolic
link, submodule, unsupported Git mode, unsafe path or excessive depth — and carries remediation for
that case. A symlink's target is never printed, because it has not passed the repository's
path-safety rules. Deciding the entry kind before reading the size also stopped reporting every
submodule as a malformed listing, since `ls-tree -l` gives a gitlink no size. Evidence:
`tests/git_unsafe_entry_diagnostic_test.py` and a real committed symlink driven through the public
`source add` in `tests/authoring_source_admission_e2e_test.py`; nine targeted mutations, all killed.

B-092/QA-018 is now **fixed and awaiting manual retest** (D-184). A preparation that refuses returns
the session to the screen the action was asked from and clears the pending action, so no screen goes
on advertising a confirmation for a plan that does not exist and a later Enter cannot reach the
execution boundary. For Add Registry that screen is the form, with the operator's values intact. The
notice is drawn there because `_ANSWERABLE` now includes `ACTION_REQUEST_SCREENS`, derived from
`_ACTION_REVIEW` rather than hand-listed twice. Two consumer E2Es were corrected to the new landing
screen — both of their names already described it — keeping every other assertion and gaining a
check that no action stays pending. Evidence: `tests/consumer_declined_preparation_test.py`,
`tests/consumer_application_e2e_test.py`; five targeted mutations, all killed.

B-091/QA-017 is now **fixed and awaiting manual retest** (D-185). `Diagnostic` carries an
`interactive` projection beside `remediation`: the same next step written for somebody already
inside the application. `_refusal` renders that when a diagnostic has it and otherwise only the
remediation steps that name no command, so an unconverted producer degrades to saying less rather
than to printing shell syntax, and a refusal whose every step was a command still says that the next
step lives elsewhere. The duplicate alias, duplicate origin and ref, changed declared identity and
the two unsynchronized-source catalog refusals now carry prose that names this machine's own state.
CLI and JSON remediation contracts are untouched. Evidence:
`tests/tui_has_no_cli_commands_test.py` — the projection, `QA-017`'s own scenarios, a sweep over
every `ConsumerScreen` and `MaintainerScreen` drawn with a command-carrying refusal on it, a
sensitivity test for that sweep, and a Hypothesis property for the universal half; seven targeted
mutations, all killed.

B-090/QA-016 is now **fixed and awaiting manual retest** (D-186). Maintainer screen 46 offers `n`
Initialize Registry: a form (46a) collecting the registry ID, display name, an optional
usage-reporting destination and the one opt-in local commit, and a review (46b) that names all five
stages and states that nothing will be pushed or merged. One confirmation runs init → lock → build →
validate → audit fail-fast through `aart_cli/io/registry_bootstrap.py`, which is the ordering
and nothing else: the three writing stages go through the same `LocalCurationService` prepare/
finalize pair the CLI drives and the two gates are the same planning functions. The commit is part
of the review digest, so the two commit choices are two plans, and a test records every `git` call
the run makes and asserts none is `push` or `merge` — 165.27's publication authority stays with the
repository. A partial run is a report rather than an exception: the stages are a prefix of the five,
nothing is re-read, and the result says which stage stopped it. Evidence:
`tests/maintainer_registry_init_test.py` (19 tests, including one end-to-end confirmation that
leaves four real files in a project checkout); eleven targeted mutations, all killed.

Two regressions in the uncommitted manual-acceptance work were found and repaired while proving this
increment (D-178): the first-run welcome panel replaced the Dashboard body on a machine that had no
configured source but did have an installation, and the deferral of `load_local_reporting_service`
into `completion_factory` outran a test seam that substituted it only around composition. The
deferral is correct and kept; the panel now also requires nothing installed.

B-095/QA-021 records a second, complementary onboarding capability: scan explicit YAML manifests in
a repository without persisting it as a Source, select artifacts, and vendor only their declared
payload with pinned provenance. Four existing registry commands hold fragments of that flow but
nothing joins them or exposes it in TUI. Upstream movement would be an explicit per-artifact check,
not continuous Source monitoring.

Its **application half is now built and green** (D-187): `aart_cli/io/registry_adoption.py`
joins those fragments. `scan_repository` reads one pinned commit of a credential-free Git URL,
compiles only committed `aart.yaml`/`aart.json` manifests, reconciles and validates in memory, and
writes nothing — no configuration, no Source (INV-199/INV-200), held by a `git status --porcelain`
comparison across the call. The `scan-<slug>` alias compiling needs is in-memory only; registry
content is published under the registry's own alias, held by a test that reads every written file.
`prepare_adoption` makes one selection one atomic `plan_bulk_promotion` in VENDORED mode and
`apply_adoption` re-checks the review digest before `finalize_promotion`, so only each manifest's
declared `payload.include` is copied and the adopted package records the upstream URL, resolved
commit, manifest path and input digest as native provenance. Evidence:
`tests/registry_repository_scan_test.py` (14 tests); five targeted mutations, all killed.

The **TUI half is also built and green** (D-188): Maintainer Registry exposes `s` Scan Repository,
46c collects one URL/ref without subscribing, 46d lists every explicit manifest but makes only
validation-cleared rows selectable, and 46e names the complete local registry transaction before
Enter applies its review digest. The production composition binds scan and adoption to the current
project checkout; an E2E test substitutes only Git transport and proves the real ports write only
the selected declared payload while saving no Source. The machine-complete CLI equivalent and
explicit per-artifact `Check upstream` remain open under B-095.

The first `Check upstream` RED exposed one missing input and D-189 records the correction: an
adopted package pinned the commit it observed but did not retain the branch/tag that can move. New
adoptions add `aart.repository-adoption: {ref: ...}` to the package's immutable native provenance.
It writes no Source and does not enter the author's canonical input digest; it only gives the
explicit check an honest acquisition target.

The **application check is built and green** (D-190). It reads adoption records only after
validating the Registry's immutable version/object bindings, reacquires the recorded ref once, and
compares the explicit manifest input digest rather than commit movement. Unchanged, changed,
missing, unreachable and invalid-manifest are separate results. Same-version movement cannot carry
an overwrite plan; a validated upstream version bump carries a normal `PreparedAdoption` and still
needs its separate digest confirmation. Eight real-Git scenarios hold it.

The **TUI projection is built and green** (D-191). Screen 46's `u` action opens 46f over only
packages carrying adoption provenance; Enter runs the one focused check and 46g renders the exact
typed answer. A validated new version alone offers `a`, which enters the existing 46e review and
cannot apply without its digest. The production composition test adopts 2.1.0, commits 2.2.0 to a
real Git `main`, checks it and adds 2.2.0 without removing or rewriting 2.1.0. Three TUI mutations
were killed.

B-095/QA-021 is now **complete and awaiting manual retest** (D-192). `aart-cli registry adopt` and
`aart-cli registry check-upstream` are the machine-complete CLI projection, and they are a skin over
`io/registry_adoption.py` rather than a second implementation: no planning, discovery or provenance
logic lives in `commands/registry.py`, so the CLI and the TUI cannot drift into two answers about
what adopting means. `adopt` with no `--artifact` is a complete answer on its own — it lists every
declared coordinate and writes nothing — because an operator has to see what a repository declares
before naming any of it; repeating `--artifact KIND/NAME@VERSION` reviews exactly that selection and
reports the digest and the paths it would change; `--yes` is the only thing that writes. The three
phases (`scan`, `review`, `adopted-local`) are named in the payload rather than inferred from which
keys are present, and `applied` is stated in all three. `--expect` is optional but verified whenever
given, which is what makes `check-upstream`'s two acquisitions safe: a stale digest refuses instead
of adopting whatever upstream declares now. Upstream that changed without releasing proposes nothing
and says so, because INV-203 makes the published coordinate immutable. Evidence:
`tests/registry_adoption_cli_test.py` (8 tests over the real public CLI, a real Git repository and a
real Registry checkout, substituting only transport) and the action-set contract in
`tests/registry_cli_test.py`; five targeted mutations, all killed, three of which found unheld claims
— both `--expect` checks and the listing order.

### CP-14 current increment (2026-09-02)

**The wizard front-end is gone, and the stack under it turns out not to be legacy.**
`_run_user_curses_wizard`, `_run_user_text_wizard`, `_prompt_curation_request`, the
`_curses_source_*` maintenance screens with `_selected_source_row`, `_offer_usage_report`,
`_run_canonical_setup_queue`, `_is_canonical_maintainer_workspace`, `_type_rank` and the 22 further
definitions the fixpoint sweep found once they were gone are deleted -- 1,515 lines. `tui.py` is
**2,747 lines**, down from 5,705 when step 7 began. `tests/tui_curation_test.py` and
`tests/reporting_tui_test.py` go with them, along with `SourceLifecycleCursesTests` and
`CursesWizardFlowTests`.

**The plan the last three increments carried was wrong, and the correction matters more than the
removal.** `MIGRATION_STATUS.md`, `NEXT.md` and the slice file all said the wizard stages were the
last thing holding `consumer/application.py`, `lifecycle/*` and `setup_engine/*`, and that those
followed. They do not. `commands/marketplace.py` -- the public `aart-cli marketplace
install|update|uninstall|setup` -- composes `ConsumerApplicationService` directly and runs the setup
queue through it (`service.setup_queue`, `service.finalize_setup_queue`), and `tui_marketplace.py`,
which the canonical shell imports, takes `LifecycleItem` and `InstallMode` out of
`lifecycle/model.py` and `installation/model.py`. That stack is load-bearing for a public flow. Like
`installation/*` before it, it goes by symbol if at all, never by package, and nothing further was
removed for it (D-117).

Two of the removed tests held an assertion nothing else did, and the assertion moved to the
reachable surface rather than going with the test. **LAF-90**: `RS-02`'s loop covers every registry
action except `init`, because `init` is the one that owns `--minimum-version`/`--maximum-version`,
so an operator who supplies neither gets the parser's defaults and the wizard test was the only
thing checking they admit the running executable -- restated in `tests/registry_cli_test.py`,
verified red against a dead `1.0.0..2.0.0` window. **The usage-report offer**:
`_render_cli_reporting` in `commands/marketplace.py` had no test at all, and the wizard test was the
only thing pinning that consent defaults to no, that the exact payload is readable before anything
opens, and that a reporting failure leaves the marketplace outcome unchanged -- privacy boundaries,
so they are now `tests/reporting_cli_offer_test.py` (7 tests), verified red against a consent
default of yes, with two properties the CLI has and the wizard did not: the second prompt can still
stop a report the first accepted, and a non-interactive stdin is a refusal rather than an unanswered
prompt. The rest went against evidence that already existed -- the canonical planner's refusal of a
snapshot with no `aart-registry.json`, the Maintainer E2E's local-commit-never-pushed test (which
showed the "AART never commits or pushes" menu label was stale rather than carried), the `aart
source` surface, and the canonical shell's drawn refusal and discard-on-quit prompt.

**What the removal exposed is now the critical work: B-044.** `io/consumer_actions.py` performs no
setup and no reporting, so since D-115 put the canonical application on both terminal routes, an
artifact installed from the TUI that declares setup requirements lands unconfigured and no usage
report is offered -- while the Product Specification names interactive setup as work AART performs
and screens 09/11 summarize an install as "configured MCP servers, isolated environments ...
securely stored credentials". That is a mandatory invariant a shipped path no longer satisfies, so
it is promoted to the critical path rather than filed as backlog. `_canonical_setup_run` and
`_complete_canonical_consumer_action` are deliberately **retained** as the material to wire it back
(D-118): deleting them as orphans would have been the mechanical reading of D-091 and the wrong one,
since they are not legacy authority but the only implementation of a capability the replacement
lacks. `aart-cli marketplace install` carries both and is unaffected.

One live output the removal falsified is fixed here: `InternalFailureContext.stage` was typed
`WizardStage` and set only by the wizard, so every canonical crash would have reported `stage:
onboarding`, naming a screen that no longer exists. It takes a `CanonicalBoundary` (`compose` /
`curses` / `text`) now, `run()` sets it, and an untyped defect from the composition -- which reads
local state and carries paths in its message -- is redacted through `internal_failure_lines` instead
of propagating (D-119). 571 lines of `tui.py` remain production-orphaned, held only by widget tests,
and are the next sweep minus the two helpers B-044 holds. `make quality` and `make integration` are
both green.

**The legacy text wizard shell is removed, and everything only it reached with it.** D-115 left
`_run_text` in exactly the position `_run_curses` was in before D-113: defined, exercised by tests,
reachable from nothing. It is gone, with `_runtime_source_stage_context`, `_dispatch_result` and the
26 further private definitions in `tui.py` that became unreferenced once it was -- 1,546 lines out of
`tui.py`, about 2,200 with the tests that existed only to drive it. The sweep was mechanical and
repeated to a fixpoint rather than hand-picked, because removing one orphan orphans its callees and a
list written by eye would have left a tail. Every removed test's capability was checked against a
public flow before it went rather than assumed: scaffolding against `aart-cli registry scaffold`
(`registry_init_scaffold_test.py`, `registry_cli_integration_test.py`); source add/remove/sync/
resubscribe against the `aart-cli source` command surface (`source_cli_command_test.py`, 23 tests pinning
the same review-then-finalize semantics); vendoring against the flags half of the parity it was
testing, with the assessment rendering pinned by `registry_vendor_assessment_test.py`; ERR04's
`install-state-legacy` against four other modules; ERR06 refusals and the setup queue against the
canonical shell's drawn notice. Two entry tests asserting "not the legacy wizard" were restated as
"and nothing else", since a comparison to something that no longer exists pins nothing, and the
module docstring that still opened "Two front-ends, one body" was rewritten (D-116). `tui.py` is
4,262 lines, down from 5,705. `lifecycle/*` and `setup_engine/*` are now reachable only through
`consumer/*`, and `curation/*` only through the public flag-mode commands.
`ConsumerApplicationService` survives because the curses wizard *stages* still compose it and 36
tests still cover them; those stages, then `consumer/application.py` with `lifecycle/*` and
`setup_engine/*` behind it, are what step 7 removes next. `make quality` and `make integration` are
both green, 3,173 tests.

**The text fallback is now the canonical application rather than a second product.** Surveying what
step 7 could remove next turned up the reason it could remove nothing: every remaining target --
`consumer/application.py`, `lifecycle/*`, `setup_engine/*`, and B-038's legacy direct-install from a
native Source -- is reachable only through `_run_text`, which is built on `ConsumerApplicationService`
and through it on that entire stack. The blocker was a missing replacement, not missing evidence,
and a no-TTY environment (CI, a pipe, a dumb terminal, SSH without a pty) was being handed a
different product from the one a terminal gets. ERR05 permits a text fallback for exactly one
condition -- the terminal cannot host curses -- and says nothing about the application changing; the
shell already takes its terminal as a port of two methods, so text is an adapter rather than a second
frontend. `_TextTerminal` draws with `write` and reads with `read`, naming the keys a line editor
cannot send (`up`, `down`, `enter`, `esc`, `back`, `space`), treating a single-character line as that
character and a blank line as Return, giving an unknown word no meaning at all, and answering `q`
then `y` on EOF so a pipe that ends mid-selection does not redraw the discard prompt forever.
`run()` now composes the application once for whichever terminal answers and hands the same
composition to `run_consumer` or `run_consumer_text`; its whole legacy tail -- source-stage
composition, consumer/reporting service factories, the `_run_text` call -- is gone (D-115). Evidence
is `tests/consumer_text_terminal_test.py`, including two walks over a real temporary installation:
reaching the dashboard through a pipe and opening the Marketplace the configured registry approved.
The ERR05 tests in `tests/tui_fallback_boundary_test.py` were retargeted at `run_consumer_text`
rather than duplicated, and the assertions that had become vacuous were restated rather than left
standing. `make quality` and `make integration` are both green. `_run_text` and the stack below it
now have no production caller -- the position `_run_curses` was in before D-113 -- so the removals
step 7 exists for are unblocked.

**Screen 21 now lists the configured sources, and a native one says why it offers nothing.**
B-038's remaining CP-14 dependency was one sentence of wording, and writing the test for it exposed
that screen 21 had nothing to say it about: nothing on the composition path ever projected the
configured sources, so `machine.registries` stayed the empty default and a machine with a configured
registry on disk opened on an empty screen 21 and a dashboard reading "0 registries" -- the same gap
screens 02-04a had before the Marketplace was composed, on the screen next to it.
`read_consumer_offers` already reads the configured catalog once and now also projects it through
`project_registries`, carrying the rows on `ConsumerOffers`; `screens_from` takes them and
`LocalConsumerActions.source()` passes them, keeping the read at composition where an effect
belongs. Which sources are configured is configuration rather than durable machine evidence, which
is why it arrives through the offers seam instead of being read a second time by the machine.
The B-038 half is INV-026: a Marketplace projects configured registries, so an enabled `SOURCE_GIT`
or `SOURCE_LOCAL` contributes health and offers nothing -- and a bare "0 artifacts" describes that
correct state as a fault while an advertised sync names an effect that source cannot have.
`RegistryView` gains a typed `is_registry` decided in the projection rather than by a renderer
splitting `kind` (D-100, D-111); a non-registry row reads "An authoring Source, not a registry" with
`actions` of `("details",)`, and the dashboard counts the registries among the configured sources
because "2 registries" over one registry and one authoring Source is a false count (D-114). Evidence
is `tests/consumer_registries_screen_test.py`, including the production composition
(`tui._canonical_consumer_actions` over a real temporary installation) putting the configured
registry on screen 21 rather than a `screens_from` call a test made. The characterization test that
pinned `("details", "sync")` on every row was corrected to state what each kind of row now offers
rather than relaxed. `make quality` and `make integration` are both green. B-038 is partly closed:
removing the legacy route's ability to install directly from a native Source remains.

**Step 7 began with its first removal: the legacy curses wizard shell is gone.** `_run_curses`
(754 lines), the two setup shims it alone called (`_legacy_setup_stage_failure`,
`_run_post_install_setup`) and the seven tests that existed only to drive it are removed. No new
test was written for the removal because B-039's evidence pre-existed on both halves: `run()` has
composed `_canonical_consumer_actions` and called `run_consumer` before any wizard composition since
B-025/D-087, so no terminal reached `_run_curses`; and ERR05 -- the one condition under which a text
fallback is legitimate -- is pinned on the canonical `run()` by `tests/tui_fallback_boundary_test.py`
(text starts exactly once when curses is unavailable, an internal defect never restarts at
onboarding, an unexpected terminal-probe error is not silently downgraded). Three duplicates of
those were written against the entry test and then reverted rather than left as second coverage of
one behaviour. The text route stays, because no-TTY is a supported environment rather than a broken
one, and so do the wizard's curses primitives, which the surviving stages still compose and 36 tests
still cover. `_dispatch_result` lost its last production caller here but stays until the command
dispatch path retires, because a live test still patches it to prove the canonical text route does
not dispatch legacy commands. The removal exposed one alias worth naming: a text test reached the
legacy `model.Err` through `tui.Err`, which existed only because `tui` happened to import it; it now
imports from `aart_cli.model` directly, assertion unchanged (D-113). `make quality` and
`make integration` are both green. B-039 is partly closed -- the shell is gone, the semantic paths
behind it (`consumer/application.py`, `lifecycle/application.py`, `installation/*`,
`setup_engine/*`) are not.

Screens 48–50 are now live. Candidate lifecycle joins exact retained history with matching
version/audit evidence and never infers promotion from Candidate state (D-108). Provenance
cross-checks compiler output against domain metadata and exposes typed Git/local pins, importer
identity/version and the complete payload path set (D-109). Immutable coordinate/version conflicts
show both digest sets when available, retain the durable refusal when registry evidence is
unavailable, and only prescribe a new version (D-110, INV-203/239). Focused tests, lint and
typecheck are green. Screens 51–53 are live as well (D-111, D-112), so step 6 is complete. The
table's CP-14 legacy-removal boundary otherwise remains in force: each remaining legacy route goes
only behind the public-flow evidence D-091 requires.

**B-044's fixture and characterization are landed; the item is wider than it was recorded.** A
setup-declaring artifact could not be produced by any existing harness, because the authoring format
has no setup section -- `setup` appears zero times in `protocol/authoring.py` -- so a declaration
genuinely enters at packaging rather than at authoring. `AuthoredSetup` and `_with_setup` in
`tests/configured_installation_draft_e2e_test.py` model exactly that: they write `artifact.json`'s
`setup` reference, `setup/installer.json` and `SETUP.md` into the *compiled* package, recompile it
with `compile_native_package` -- which is what proves the declaration valid rather than merely
well-formed -- and send the result through the whole real promotion transaction, so every digest is
derived. The fixture threads through `_promote_one`, `_published_registries`, `_published_registry`
and `_environment(authored=..., setup=...)`, leaving every existing caller unchanged.

`tests/configured_setup_gap_test.py` characterizes what the two front ends then do with it. Its
first test guards the other three by asserting the approved registry really does carry the
declaration and its recipe, so a fixture that silently stopped declaring setup could not leave the
defect tests passing. What they record corrects D-118: **`aart-cli marketplace install` skips setup
too.** For an approved registry coordinate it reaches `_configured_lifecycle`, which calls
`complete_configured_installation` -- the same seam `io/consumer_actions.py::_execute_installation`
uses -- and reports `session_status: succeeded` with no `setup` key, no diagnostic, and the
configuration file the recipe declares unwritten. Setup runs only on the legacy path, which
`_configured_registry_selection` selects by returning `None` for a direct or local source. There is
no operator recovery either: `aart-cli marketplace setup` afterwards refuses with `registry company has
invalid root manifests`, because it resolves through the legacy catalogue and a promoted registry
snapshot carries no root manifests. So B-044 is one fix at one shared seam rather than a TUI wiring
gap (D-120), and what still blocks the green is the installed-record question: the setup engine
resolves what to configure from the install-state manifest that `io/consumer_machine.py` treats as
the *legacy* store (D-069), while the configured seam writes receipts.

The working route has its evidence as well (D-121):
`marketplace_lifecycle_e2e_test.py::DeclaredSetupE2ETest` runs a declared setup end to end from the
CLI over the legacy native-local-source route and asserts each of its four gates — `install` names
the setup it did not run, an unreviewed source refuses without `--authorize-untrusted-source`, an
authorized plan applies nothing until its effects are separately approved, and both together write
the delimited managed block. It is `skipUnless(darwin)` because `setup.py:562` accepts only
`['darwin']` recipes. Applying the preserved B-044 draft's hardcoded `TrustClass.COMPANY_REVIEWED`
now fails two of those four, where before it passed all 3,216 tests.

**The canonical receipt now names its object (D-122).** This was B-044's blocking question and it
was decided by measurement, not preference: after a canonical `aart-cli marketplace install`, the
receipt store held the coordinate, `payload_digest`, `root` and the deliveries and no object digest,
while the legacy install-state record's `ArtifactEvidence` carries one — and
`setup_engine/application.py::_prepare_setup_object` needs that digest to read the package at all,
because setup is declared on the package manifest. So the receipt was not missing a convenience; it
could not answer "which package is this", which repair needs as much as setup does. `object_digest`
is now on `PlacedArtifactReceipt` and `InstallationReceipt`, populated by the installation proposal
from the `RegistryArtifactVersion` the Selection already resolved. It is optional and older receipts
read back as unknown rather than defaulted, because an installation whose object nobody wrote down
is honestly unknown and a default would be a dangling identity on a real installation.
`tests/installed_object_identity_test.py` proves the recorded digest resolves to a real object in
the store whose manifest is the installed package's; each receipt shape carries a round-trip, an
older-document read and a malformed-digest refusal. The alternative — having the configured seam
also write the legacy install-state record — was rejected because it writes new records into the
store the strangler is retiring. Two things step (3) still has to answer: the engine's
`MarketplaceCatalog` cannot read a promoted registry snapshot and `RegistryArtifactVersion` carries
no `manifest_digest`, and `persist_setup` records that setup ran inside the legacy install-state
record, which the canonical route has no equivalent of.

**Both front ends now name the setup they do not run (D-123).** The configured seam reported a
finished install and said nothing about the setup it skipped, which is the worse of the two
failures the legacy route has: that route at least names it (D-121's first gate), so an operator
knows there is a step left, while silence tells somebody a Skill is configured when it is not.
`complete_configured_installation` now reads the objects it just recorded, carries what they
declare as `pending_setup`, and both `aart-cli marketplace install` (an additive `pending_setup` key,
rendered) and the persistent shell (under screen 11's success) say it. This is the first use of the
receipt's object identity and it is not scaffolding: setup is declared on the package manifest
rather than on anything the plan carries, so the reading is the first half of the engine's own
`_prepare_setup_object` for the canonical route. The key is absent rather than empty when nothing
declares setup, and the reading is done from the durable record after completion rather than from
the plan, so it states something about the machine instead of repeating the action's intention. An
object a receipt names and the store cannot produce is an error rather than a quiet "nothing to
configure". Half of `tests/configured_setup_gap_test.py` inverted;
`tests/configured_setup_report_test.py` owns the assertions that moved, and what stays
characterized is that the work is still not performed.

**The engine's subject is now separate from its object (D-124).** B-044 read as "the engine cannot
be reached" rather than "the engine needs a second subject" because `_prepare_setup_object` did
both jobs in one function: every canonical fact was blocked behind a legacy install-state read and
a legacy catalogue resolution. It now takes a typed `_InstalledSubject` and validates the object
that subject names, with `_install_state_subject` building the legacy one. Nothing behaves
differently -- the 27 engine tests and the darwin end-to-end route are the characterization -- and
the canonical route has one seam to fill rather than a function to fork. Step 7i of the CP-14 slice
records what filling it needs: canonical marketplace evidence, a precondition that does not
re-resolve through the legacy catalogue, and a durable setup record the canonical route owns.

**The engine now takes a subject port rather than a marketplace catalogue (D-125).** Two of those
three are closed as a shape: `prepare_setup`, `prepare_setup_attempt`, `finalize_setup` and
`execute_setup_queue` take `(SetupRequest) -> Result[_InstalledSubject]`, `install_state_subject`
is the legacy implementation, and `_preconditions_current` re-asks that port instead of
re-resolving the catalogue and separately re-reading install state -- so what was two checks that
could drift is one. The subject carries the trust decision and the indexed setup declaration rather
than a `MarketplaceItem`, which is all the plan ever read from it. No behaviour changed; the
engine's trust-downgrade, source-removed, capability-mismatch and missing-record tests are the
characterization. What remains for the canonical route is one implementation of that port and a
durable setup record it can own.

**The engine no longer names the store that recorded the installation (D-126, D-127).** The plan's
last two install-state-shaped fields are now `installation_record_path` /
`installation_record_lock_path` -- the durable file that says this artifact is installed here and
the lock guarding it, whichever store holds it -- and `InstalledSubject` holds those two paths
instead of an `InstallStatePaths`. The identity JSON that derives `setup_state_ref` deliberately
keeps its old `install_state_path` key, because it is a digest input and renaming it would rename
every existing setup record. The last check only a separate index could satisfy is now a union:
`IndexedSetupDeclaration` keeps the legacy cross-check unchanged, and `ApprovedObjectIdentity`
checks the loaded object against the digest the approved registry publishes for the coordinate --
two values from two documents, where the alternative would compare a value read out of the package
against a value compiled out of the same package. No behaviour changed; the engine tests are the
characterization and three new ones cover the new arm.

What (3b) still needs is a canonical `SetupSubjectPort` and a canonical `persist_setup`. Every
field the port must produce is now traced to a real source, including `manifest_digest`, which this
file previously recorded as not constructible: `native_tree.py:512` defines it as
`json_digest(artifact_manifest_to_json(manifest))` over the package's own `artifact.json`, which
the object carries. Recording it is not the same as cross-checking against it, and the independent
check is the approved object identity above. Step 7j of the CP-14 slice carries the rest.

## CP-14 step 7 — the wizard implementation is swept (D-129)

`aart_cli/tui.py` is **2,767 -> 1,087 lines**. The removal was driven by reachability
computed to a fixpoint from the module's live entry points, not by a single-pass reference scan:
the retired wizard's definitions call each other, and the one-pass estimate this file and `NEXT.md`
previously carried (~571 lines) kept whole clusters alive by their own internal references. The
true figure was 1,680, and the sweep terminates with the detector reporting `0 dead definitions`.

No test file was deleted before D-091 was applied to every assertion it held. That produced one new
file and five retargeted ones. The new file matters on its own account:
`tests/setup_receipt_cli_test.py` drives `aart-cli marketplace receipt show|verify|undo` on real
on-disk records, which nothing did — the renderers and the rollback were characterized, but the
only front-end reachability test for them drove the retired wizard skins. Three assertions were
carried into `tests/consumer_shell_test.py` and each proven red against a real production mutation.
Three behaviours the canonical shell does not have (a filter's match count, refusal wrapping, the
dot-separator rule) are recorded as B-047, B-048 and B-049 rather than asserted as though they held.

Step 7 of CP-14 is therefore complete. The next executable work is B-046.

## Canonical setup runs are readable through the public receipt verbs (D-130)

`aart-cli marketplace receipt show|verify|undo` follows the setup pointer off a canonical installation
receipt as well as out of the retiring install-state manifest. Before this, a configured install
performed a real setup run (D-128) and then answered every question about it with "this scope has
no installation state": the effect was on disk, the record was under the data root, and neither was
reachable. The canonical store is asked first and the manifest second, so a machine holding only
legacy installations answers exactly as it did before.

Three things the canonical store's shape forced, each measured: scope is checked against the record
rather than rebound to it, because the store partitions nothing by scope; the profile is taken from
the record, because a receipt can serve several harnesses while setup ran for one; and the
manifest's "no installation state in this scope" is kept only when the canonical store is also
empty, because on a configured machine it names a file that will never exist. An install that
declines setup writes a `cancelled` record with its retry command, and `receipt show` finding that
is the useful answer, not a refusal -- an expectation this work corrected rather than enforced.

Acceptance is `tests/configured_setup_gap_test.py::ConfiguredReceiptVerbsTest`, which installs
through the public command and drives all three verbs over what that install recorded, with no
fixture standing in for any part of the chain.

## AART says what removing a leaked credential does not do (CP-15 step 5, D-135)

Product Specification 165.10 requires two things and CP-15 step 5 measured them apart.

The purge boundary held on shipped code, in the strongest available form: there is no `purge` verb
anywhere in `aart_cli`, and the registry lifecycle only deprecates and revokes. So
`tests/withdrawal_and_purge_e2e_test.py` measures the ordinary case instead -- a real upstream that
deletes an artifact and re-points its Collection, then `aart-cli source sync`. The artifact stops being
offered and installing it is refused with a remediation; what is already installed is byte-identical
and reports `removed-upstream`; the payload stays in the content-addressed store; and `uninstall`
still works, so not-deleting never becomes not-removable.

The erasure claim did not hold. The `embedded-credential` finding -- the only place AART tells
anyone a credential is sitting in artifact content -- said "remove the value, rotate it if real",
which by saying "remove" with no caveat implies removing is what closes the leak. Artifact content
is published from a version-controlled source, so it is not. The remediation now states that
removing the current payload does not guarantee removal from Git history and names the repository's
own secret-removal procedure as still owed. The ruleset revision label stays `baseline-v1.1`
(D-135): the remediation is inside `BASELINE_RULES_DIGEST`, so recorded evidence goes stale on its
own, and the label is quoted in published compatibility documents as naming a *detection* ruleset
that did not change.

INV-221 and INV-222 both move from PARTIAL to EVIDENCED. Six targeted mutations, one per claim
group. The scoped `make mutants` run over `security/baseline.py` returned its first finding worth
acting on -- the assignment credential detector decided nothing in any test, because every fixture
also carried a vendor-shaped token -- and `security_baseline_test` gained the prose case that
isolates it. B-055 records the `ArtifactLifecycle.REMOVED` merge path no production caller reaches.

## What is installed now says whether the policy still allows it (CP-15 step 6, D-136)

`aart-cli marketplace status` reported one word per installation and it was about the payload. An
artifact installed under a permissive policy, on a machine whose administrator later required
`registry-reviewed` trust for user scope, reported `current` -- while `aart-cli marketplace install`
would have refused the very same artifact. Product Specification 165.21 makes compliance part of
health, and 165.23 asks that a development install stay distinguishable from a reviewed one after
the install is over. Both turn on the same fact: the trust an artifact's content came from.

Every lifecycle item now carries a `PolicyStanding` -- compliant, non-compliant with the unmet
requirement named, or `not-evaluated` where no current trust can be read -- plus the trust itself,
reported in the JSON payload and in the human rendering. It is a dimension beside `status` rather
than a new status value (D-136), because an installation can be out of date *and* non-compliant and
one slot cannot say both. The rule is the installer's own: `trust_shortfall` is now public and
`lifecycle` asks that function, so the gate and the health report cannot drift apart.

Nothing is mutated by the drift: 165.21 asks for a decision, and status remains a read.
`tests/policy_drift_e2e_test.py` drives it over a real machine whose administrator policy is
rewritten between commands, and asserts on both sides -- that the installation is untouched, and
that the operator is told. INV-233 and INV-237 move from PARTIAL to EVIDENCED.

Writing it found that the domain `EffectivePolicy` never reaches the consumer path at all: both
consumer seams construct the permissive default and nothing composes one from configuration
(B-056). The policy that is live is the administrator's `OrganizationPolicy`, and that is what the
compliance report judges.

## A local promotion is not a publication, and now something says so (CP-15 step 7, D-137)

Product Specification 165.27 splits the authority -- AART owns artifact and registry validation and
preparation, existing Git hosting owns branch protection, review and merge authorization -- and
165.28 draws the consequence: a local promotion or commit is not yet Published. Publication is
presence on the canonical consumer-visible branch, which a person or CI puts it there.

`registry promote --yes` already honoured that boundary exactly. It reports `commit: false` and
`push: false`, and it makes no commit, creates no branch, adds no remote and leaves every path it
wrote untracked for someone to stage. Nothing said so. `tests/promotion_publication_boundary_e2e_test.py`
now does, in nine tests, and it is the one CP-15 increment that changed **no production code** --
which is the finding, not a disappointment. The failure it guards against is a promotion quietly
becoming visible to consumers, and that failure is invisible in the maintainer's own terminal, where
everything looks like it worked.

The arrangement carries the claim (D-137). A maintainer's registry checkout and the published
registry a consumer is subscribed to are two separate directories, because in production they are
two states of one repository separated by a push and a merge. Promoting straight into the consumer's
source gets the right answer for the wrong reason: the consumer stops seeing the artifact because
`registry promote` writes a versioned layout the source validator then rejects (B-057), not because
the promotion was unpublished. The consumer here re-synchronizes after the promotion and is still
offered exactly what it was offered before, digest for digest, and still refuses to install the
promoted coordinate.

Two mutations found gaps in the new tests before they found anything else. The evidence test omitted
both required digests at once, so making either `--validation-report` or `--policy-result` optional
on its own survived it -- half the requirement could have been deleted under a green test named for
it; each is now asserted independently, in its own workshop. And the install-refusal test was resting
on a stale snapshot rather than on the boundary, staying green under a simulated push; it now
synchronizes first. The simulated push -- the promoted tree copied across, which is the publication
AART deliberately omits -- turns exactly the three consumer claims red and nothing else.

INV-238, 240, 241 and 242 move from PARTIAL to EVIDENCED. The Git hop itself stays with CP-17:
`git_location_parts` admits no `file://` remote, so branch protection, pull requests and the merge
that constitutes publication cannot be driven from this repository. Probing the two verbs against
one checkout also found B-057 -- `registry promote` writes a versioned layout `registry publish`
refuses, and `publish` requires an `aart-registry.json` workspace marker that `promote` does not --
which whoever opens CP-17 should read before driving them in sequence.

## The credential another artifact still needs (CP-15 step 8, closing the slice)

Product Specification 165.19 says old credentials remain if still referenced by other installed
artifacts. Nothing held it, and the reason was structural rather than an oversight: every credential
test in this repository has exactly one installation in scope, and what happens to B when A changes
cannot be measured with only an A.

Nothing needed changing. `aart-cli marketplace uninstall` already says `credentials: retained` in both
renderings, `delete_credentials` defaults false through `prepare_configured_uninstall` and no
command-line verb sets it, and `_dependants` keys on the credential reference rather than the
provider account -- so two artifacts sharing an account but binding different inputs are not
dependants of each other's credential. `tests/credential_contract_migration_e2e_test.py` holds all
of it, together with 165.19's other two statements: a value already held is not asked for again, and
a redeclaration conflicting with one another owner still binds is refused, naming both owners.

The finding is what the third mutation exposed. The first draft asserted "no effect in the reviewed
removal deletes a credential" through the CLI, and switching credential deletion on by default
**killed nothing** -- the fixture registry's Skill declares no inputs, so the test asserted an
absence in a scenario where nothing could ever have been present. The native source protocol has no
`inputs` field at all, so a native-source artifact reaches a credential only through its setup
recipe. The claim is now a pair of calls differing in one keyword: the call the command makes, and
the same call when asked to delete. The absence in the first is evidence only because the second
shows the deletion was reachable. A fourth draft test was cut for the same reason -- it read a
receipt step's `effect` as a dict when it is a string, filtering every step away and asserting over
an empty set.

INV-231 and INV-232 move from PARTIAL to EVIDENCED. **CP-15 is VERIFIED**: all sixteen invariants it
declared -- INV-210, 216, 218, 219, 221, 222, 223, 226, 231, 232, 233, 237, 238, 240, 241, 242 --
now carry public-flow evidence in place of the words *scattered source/registry/lifecycle
safeguards* they all shared at slice start. Exact-collection drift remains out of scope, waiting on
the Collection capability B-038 is sequenced behind (D-131).

B-086/QA-012's **Skills and instructions half is measured, built and green** (D-193). Codex CLI
0.152.0 was measured with `codex debug prompt-input`, which renders the model-visible prompt
including the skill roots it is about to read and the instruction files it has loaded, and which
contacts no network. That observation put four rows in `domain/harness.py`: Skills at
`.codex/skills/<name>` at both scopes, `AGENTS.md` at the repository root and `$CODEX_HOME/AGENTS.md`
for the user. `.agents/skills` is a real Codex root but is the cross-vendor interop directory the
same binary migrates other agents' installations from, so an installation asked for by harness name
lands in Codex's own first root instead. `$CODEX_HOME/instructions.md` is measured *not* read by
this build and is absent rather than listed. There is no guideline row (that build documents no
guidelines directory), no hook row (unmeasured), and no MCP row: Codex keeps servers as TOML tables
that `LocalHarnessRegistry` cannot edit without risking the keys around them, and INV-071 leaves no
room for a TOML dependency — `B-096` carries that finding, including that a project-scope
registration is inert until the operator trusts the project.

Harness selection stopped being an MCP question at the same time. `_canonical_marketplace_target`
derived the machine's harness set from `MCP_TARGETS` alone, so a harness AART can install Skills and
instructions into stayed invisible until it also started a server; it is now the union of every
measured table, which is what "harnesses this machine has measured" always meant. Evidence:
`tests/codex_harness_test.py` (10 tests, two of which build a temporary project and `CODEX_HOME`,
write into the destinations the table names and assert the installed Codex finds them); five
targeted mutations, all killed, three by the live observation alone.

B-085/QA-011's **Skills, instructions and MCP are measured, built and green** (D-194), by the same
method. OpenCode 1.18.29 ships `opencode debug skill`, `debug config` and `debug paths`, which name
the skills it found and the file each came from, print the merged configuration, and print the
roots; the runs used a temporary `HOME` with the XDG variables cleared. Six rows followed: Skills at
`.opencode/skills/<name>` and `.config/opencode/skills/<name>`, `AGENTS.md` at the repository root
and `.config/opencode/AGENTS.md`, and MCP under the `mcp` key of `opencode.json` and
`.config/opencode/opencode.json`. As with Codex, the roots belonging to other harnesses
(`~/.claude/skills`, `~/.agents/skills`) were observed working and deliberately not used.

The MCP half needed a contract change rather than a row: a local server in `opencode.json` is
`{"type": "local", "command": ["/path", "--flag"]}`, not a command string beside `args`. That
difference is the target's, so `McpTarget` gained an `entry_shape` (`McpEntryShape`, defaulting to
the shape already written) and `registration_entry` switches on it; nothing else in the pipeline
learned that harnesses differ. One measured contradiction is recorded rather than smoothed: this
build also reads `~/.opencode/opencode.json`, which its own shipped documentation denies, so the
user-scope row is a deliberate choice of the documented config root and a test says so. No guideline
row (no documented directory) and no hook row (unmeasured). Three tests that had used `"opencode"`
as the name of an unmeasured harness now name `cursor`, which genuinely is one. Evidence:
`tests/opencode_harness_test.py` (9 tests, two of which run the installed OpenCode); six targeted
mutations, all killed.

Codex hooks were then measured, and the measurement kept the row out rather than putting one in
(D-195, B-097). `codex features list` reports `hooks` stable and enabled — a first-class configured
capability, not a plugin extension, with twelve events and four handler kinds. What refuses it is
that the configuration is reached through a path key in `config.toml` (B-096's TOML problem
unchanged), that project-local hooks stay disabled until the operator trusts the project, and that
every new or changed hook is held for interactive review before it runs. AART could write the file
and report success, and the hook still would not run; a receipt for something that did not happen is
worse than a refusal by name, so `hook_target("codex", …)` keeps raising.

Both harnesses were then taken from measured tables to installed and read back (2026-09-09), which
is what the request "mcps, skills for opencode in first place then for codex" actually asks for and
what tables alone never prove.

That verification immediately found a defect in the OpenCode half that was already shipping
(`D-197`). Writing a registration had learned about `McpEntryShape`; reading one had not, so every
vector-shaped entry read back as nothing. The file was correct, the server started, and the
installation never converged — status showed drift that was not there and repair would have
rewritten a correct file forever. `registered_command` is now the inverse of `registration_entry`,
held by a property over every measured target, and `observed_command` moved onto the registry port
so whoever writes a harness's servers is who reads them back.

That move is also what let Codex MCP land (`D-196`), closing `B-096` by measurement rather than by
choice. Codex's own `mcp add`/`remove`/`list --json` keep the promise `LocalHarnessRegistry` makes
and a hand-rolled TOML writer could not — an operator's comment, an unrelated key, another server's
table and a following table all came back byte-identical around an add and a remove. So the target
names `McpEditor.HARNESS_COMMAND`, the registry routes to it, a missing Codex is named rather than
reported as registered, and there is no fallback to writing the file directly. User scope only,
because `codex mcp add` writes the global configuration and offers no project flag.

Both paths are now proven end to end: an author's manifest compiled, published, planned, installed,
and then the launcher that landed started and asked a question, answering with the arguments the
author declared, the config value supplied and the secret read at launch. OpenCode's Skill half goes
through the public command and lands in `.opencode/skills/<name>` and in neither `.claude` nor
`.agents`. Nine targeted mutations for Codex and six for OpenCode, all killed; three survived first
and each was a finding — a test that skipped where it should have failed, an unmeasured assumption
that `codex mcp add` refuses duplicates (it overwrites), and the reader defect above.

**Next:** OpenCode's guidelines and hooks are unmeasured, and Codex's hooks stay refused for the
review-gate reason in `D-195`/`B-097`, which delegation does not change. `B-098` notes that Claude
has no install-and-start MCP test of its own and that the three E2E modules want a shared fixture
before a fourth harness arrives; neither is on the critical path. Nothing in the QA-001–QA-021 batch
is open, so the batch is handed back for manual retest.

**Batch verified (2026-09-08).** With QA-011 and QA-012 landed, every QA-001–QA-021 finding has a
fix or a recorded, named refusal, so the full gates were run rather than the focused suites this
manual-acceptance batch had been using: `make quality` green (format-check, lint, typecheck, unit
— 3503 tests, validate, coverage 85.18%, packaging-check, docs-check, secret-shape-check) and
`make integration` green (357 tests). The batch is handed back for manual retest; TODO.md's Open
section is empty and its Fixed section is the retest list.

**Re-verified after the harness install work (2026-09-09).** `make quality` green (3538 unit tests)
and `make integration` green (369 tests), on the branch that carries `D-196` and `D-197`.


## Update rule

Never mark a slice beyond the strongest evidence actually present.
`IMPLEMENTED` means code exists; `VERIFIED` requires relevant tests; `MIGRATED` means callers/flows
use the new path; `LEGACY REMOVED` requires the old authority/path to be safely removed.

**QA-022 / QA-023 (2026-09-09).** Turning the operator's local walkthrough into a TUI manual found
two defects the batch itself had created, and both are fixed. Codex being measured put it in the
shell's harness set; Codex hosts no project MCP server; `placement_for` refused a profile it could
not place; so the persistent shell could no longer install *any* MCP artifact, for any harness, on
this machine. `placement_for` now takes `profiles_requested` — a command's profiles were typed and a
harness that cannot host the artifact is a refusal naming it, while the shell's are every harness
this build measured and one that cannot host this kind at this scope is simply left out of that
artifact's plan. A harness no table names stays a refusal either way, and a Selection every profile
left out stays a refusal (D-198).

Screen 28's `Default scope: Project/User` was written, persisted and drawn, and nothing read it:
composition fixed the installation host at project scope, so choosing User installed into the
project. The scope is now derived from the stored preference at the point of use, so it applies in
the session that changed it; each review records the host it was prepared against and its
confirmation acts on that one; and the maintainer registry root follows the checkout rather than the
installation scope (D-199).

Both were red before implementation and three targeted mutations were killed. The full unit suite is
green at 3,606 tests, and `make typecheck`, `ruff check` and `ruff format --check` are clean. The
walkthrough at `.local/END_TO_END_ACCEPTANCE_M1F1_TUI.md` now drives every product operation from
the screens and uses the terminal only for Git/GitHub work and for reading back what the TUI wrote.

**QA-024 / QA-025 (2026-09-09).** The operator asked for the four registry commands the walkthrough
still ran after a TUI promotion — `lock`, `build`, `validate`, `audit` — to stop being something a
maintainer types from memory. Screen 46 gained `b`: 46h offers the whole sequence and each stage on
its own, 46i reviews the named stages, and both run through the same `_run_stages` authority `init`
uses, so there is one implementation of a stage and one place the canonical order lives. `init` is
not offered; a registry is created once, and a picker that offered it would let a rebuild rename the
registry it was rebuilding. No commit toggle either: initialization creates a tree that a commit
makes reviewable, while a rebuild writes generated files into a checkout whose changes belong to
whatever caused them (D-200). `B-099` closes as done rather than answered.

Walking the new keys in a headless shell then found three defects nothing had caught, all sharing a
cause — every piece was tested where it was written, and no test had pressed the keys in order.
`Enter` translated to no event at all on screens 31b and 46b, so Add Source and Initialize Registry
could be typed and reviewed but never confirmed. `_ANSWERABLE` derived its request screens from the
action table and then hand-listed five of its values, so those reviews drew their prompt with no
plan under it and results reported that a run happened without saying what it did; it is now derived
from both tables. And `_request_action` reads `state.focus or state.current_row`, so the first
confirmed rebuild asked to rebuild the registry alias focused back on screen 46 rather than the
stage under the cursor — an action whose subject is its screen's own row now says so (D-201).

Red before implementation, four targeted mutations each red only where claimed, and the full unit
suite green at 3,623 tests with `make typecheck`, `ruff check`, `ruff format --check` and
`make docs-check` clean.

**Next:** the operator's manual retest of QA-001–QA-025. The walkthrough at
`.local/END_TO_END_ACCEPTANCE_M1F1_TUI.md` now drives the generated-file run from screen 46 in both
places it used to shell out; the only remaining CLI `registry validate` is over a *fresh clone*
after the merge, which is a different checkout than the maintainer session.

**QA-026 (2026-09-09).** The fixed shell legend is replaced by a contextual footer (D-202): local
actions first, universal movement/back/help/quit second, with structural keys derived from the same
selectable/searchable/form/review classifications the reducer enforces. Letter bindings carry their
event and display meaning together, so adding a key cannot silently omit it from the footer. Screen
46's body-level shortcut copy is removed. The focused 238-test interaction/boundary set, `mypy` on
the changed modules, and `ruff check`/`ruff format --check` are green; full gates remain deferred by
the operator during the manual batch.

**Next:** QA-027, Enter from completed result screens back to the list that began their sequence.

**CP-19 planning checkpoint (2026-09-09).** The operator separated post-refactor manual acceptance
from the closed refactor by opening CP-19 (D-203). QA-026, QA-034, QA-025/QA-032, QA-033, QA-027 and QA-028 are its completed steps 1, 8, 9, 10, 3 and 4; the rest of
QA-030 are scoped, unimplemented interaction/layout steps. QA-031/B-100 records the blocking second
promotion: local `cc7c01d` contains an unpublished Skill promotion while synchronized remote `main`
is `027ba7f`, so exact baseline equality correctly refuses the MCP transaction. The gap is the
generic diagnosis, not the guard. Implementation is paused while manual discovery continues; the
unfinished QA-027 RED file was removed.

**Next:** publish the existing Registry branch through Git review, update local `main`, synchronize
the Registry in the TUI and resume the walkthrough at the MCP Candidate. Record findings only.

**QA-032 (2026-09-09).** The real Registry PR made B-057 critical. Generated run `34341007222`
rejects TUI promotion's versioned Registry in both matrix arms using the legacy workspace validator,
lock, build, audit and compatibility commands; public `registry-git` acquisition accepts exact
remote head `cc7c01d` as healthy. CP-19 step 9 must make the generated gate validate the canonical
representation without deleting the gate's claims or producing a second legacy index (D-204).
Implementation remains paused during discovery.

**QA-033 (2026-09-09).** A refused Rebuild remains on its review screen after execution. The body
says the run stopped, while the header and contextual footer still ask for Enter confirmation even
though the adapter cleared the pending plan; the next Enter can only say nothing was prepared.
CP-19 step 10/B-101 owns the action-agnostic failed-result transition. Implementation remains paused.

**Current manual checkpoint (2026-09-09).** Registry PR #1 was merged at `f37d182` and synchronized.
The lab's local `main` has the MCP promotion at `259af24`, one commit ahead of `origin/main`, plus
the uncommitted adopted `skill/commit-message-discipline@1.0.0` transaction. Resume from Registry
Maintainer → `u` Check upstream; after the required Rebuild retest fails, Escape twice returns to
that screen and the broken run must not be retried.

**QA-025 retest correction (2026-09-09).** Rebuild was not accidental; the manual procedure
required it. Its real promoted input immediately disproved the earlier route-level conclusion:
screens 46h/46i exist and order stages, but the stages use the legacy authored-workspace authority
and reject canonical promotion output. QA-025/B-099 reopen and join QA-032/B-057 in CP-19 step 9
(D-205). Skip that broken checkpoint while discovery continues.

**QA-034 blocking Consumer checkpoint (2026-09-09).** A clean Consumer synchronized the merged
Registry `main` at `f37d182` as healthy and stored the real version, manifest and payload, but
Marketplace is empty. The promoted record remains `promoted-local` after Git merge and every
consumer projection requires `published`; no public transition joins them. CP-17's Git-backed
fixture performed that transition internally before repository creation, so it did not evidence
the accepted publication chain. CP-19 step 8/B-102/D-206 is next and must preserve the rule that a
local promotion is not publication.

**QA-035–QA-043 UX scope (2026-09-09).** The operator completed the discovery batch by recording
missing Dashboard section hierarchy, workflow progress, Candidate Back context, readable help,
Vendored/Referenced explanation, Registry row grouping, compact keycap footer layout, connected-row
focus and the dishonest authoring-Source details route/internal diagnostic on Registries. They are
bounded as CP-19 steps 11–14 with B-103–B-106. No implementation was started. Full gates remain
deferred until the implementation batch is handed back.

**CP-19 step 8 complete — QA-034/B-102 closed (2026-09-09).** The missing transition was a missing
*reading*, not a missing write. INV-242 makes published mean present on the canonical
consumer-visible branch; the maintainer necessarily writes `promoted-local` before review exists,
and the merge that publishes it moves a commit without editing a byte inside it (INV-241). A
consumer that waited for a stored flag was waiting for a write no accepted workflow performs.
`load_published_registry_versions` now applies the transition at the four consumer read seams —
configured offers, Selection resolution, the installation re-read and offline readiness — while the
maintainer workspace projection, source validation, promotion planning and Candidate reconciliation
keep the record exactly as written (D-207). Selection and the installation re-read had to move
together or an install would refuse the version Marketplace had just offered.

Evidence is `tests/git_publication_transition_e2e_test.py`: a real promotion transaction on `main`,
a second promotion committed to a review branch, `git merge --no-ff`, public sync, `marketplace
list`, an install receipt naming the merged revision, and the assertion that the merged version
records still read `promoted-local` on disk. It was RED with the operator's exact symptom. The
`_published_registries` fixture was split so `_promoted_local_registries` stops where a maintainer
stops. One test asserting the replaced belief was rewritten rather than removed. Focused suites,
changed-module `mypy`, `ruff check` and `ruff format --check` are green; full gates stay deferred to
CP-19 step 15. QA-025/QA-032 (step 9) is now the blocking pair.

**CP-19 step 9 complete — QA-025/QA-032/B-057/B-099 closed (2026-09-09).** The promoted registry was
never corrupt; maintenance was reaching the wrong reader. Two representations exist (`B-057`): the
authoring workspace with its unversioned `artifacts/<kind>/<name>/artifact.json` compiled into
`aart.lock.json` and `aart.index.json`, and the approved representation promotion writes — one
version record per `registry/versions/<kind>/<name>/<version>.json`, one package per version, and
the two derived catalogs. Both the generated `.github/workflows/aart-registry.yml` and screen 46's
Rebuild ran the first reader over the second shape, so `lock` refused a path nothing writes any
more and Registry PR CI failed a healthy branch.

Each verb now dispatches on the representation it is handed (`D-208`), following `D-147`'s precedent
for source validation: `is_promoted_registry` answers from the presence of `registry/versions/`.
`validate` drops the compiled-lock requirement because `validate_promoted_registry` is the stricter
check and subsumes it; `build` derives exactly `registry/index.json` and `registry/snapshot.json`,
reading version records with a parse-only `read_registry_version_records` so a stale catalog can be
repaired rather than refused; `lock` becomes a read-only prepared curation, since approved versions
are pinned by their own records and `RegistryWorkspacePlan` cannot be empty; `publish` chains the
same build, validate and audit with no lock half. Screen 46 reaches the same authority through
`refresh_registry_workspace`, so it is repaired at the same seam rather than a second one. The verb
names and the generated workflow are unchanged, so registries already scaffolded keep working, and
nothing writes a second legacy representation.

`tests/promoted_registry_maintenance_e2e_test.py` builds its workspace through the public `registry
init` → `registry scan` → `registry promote --yes` chain, not a fixture, and runs the six generated
verbs in the workflow's own order. It also holds that maintenance never writes `aart.lock.json` or
`aart.index.json`, that `build` restores a damaged catalog, that a damaged version record is still
refused, that `publish` gates without locking, and that screen 46's port passes all four stages.
Four targeted mutations were killed. Focused suites, changed-module `mypy`, `ruff check` and `ruff
format --check` are green; full gates stay deferred to CP-19 step 15. Both blocking findings are now
awaiting the operator's manual retest, and the remaining CP-19 work is the UX batch.

**CP-19 step 10 complete — QA-033/B-101 closed (2026-09-09).** A confirmed run that refused left the
session on its own review screen, still advertising `Enter Confirm` over a plan the action adapter
had already discarded, so the advertised key could only answer `nothing was prepared for this
action`. The cause was one event carrying two facts: `_failed` emitted an empty `ACTION_RECORDED`,
which the reducer reads as nothing recorded and therefore as no transition. `ACTION_FAILED` splits
them (`D-209`). The reducer clears `action`, sets `failed_action`, and leaves the screen where it is
so the refusal stays drawn; the footer offers `Enter Back to list`, `key_event` navigates through
the same `_ACTION_RESULT` table a recorded run uses, the review's prompt is replaced by what
happened, and the heading gains `- did not run`. State validation refuses `action` and
`failed_action` both being set, because a plan cannot be awaiting confirmation and finished with at
once. Navigating away clears it: the terminal state belongs to one attempt.

`tests/failed_action_terminal_state_test.py` holds the claims over four confirmed action kinds as
subtests -- Registry rebuild, Registry init, Source add and Registry add -- plus the frame the
operator actually read, and the `QA-024` claim that a review nobody has confirmed still asks for its
confirmation. `_owning_screen` is the shared mechanism `QA-027` (step 3) extends rather than
duplicating.

**CP-19 step 3 complete — QA-027 closed (2026-09-09).** Screen 34 is where a Source Sync ends and it
had no forward key at all, so the only way anywhere was Esc through every screen of the journey just
completed. It now binds `Enter -> Sources` through `_SCREEN_BINDINGS`, which is already consulted
before the generic Enter fallbacks and already suppresses the generic Enter when a screen binds it,
so the footer names where the key goes because it is drawn from the same entry. The matching edge is
declared in the navigation map: `_navigate` refuses a target the map does not carry, so a binding
without the edge would be exactly the silent key being fixed. Registry Maintainer binds
`c Candidates`, closing the promotion half -- the screen a finished promotion lands on is one key
from the next one. Screen 45's own Enter still goes on to Registry, which `QA-027` cites as the
correct pattern (`D-210`). `tests/terminal_result_return_test.py` holds the key, the declared route,
the footer label, the move it makes, both halves of the finding, and that a review still waiting for
its confirmation is not a result. Three targeted mutations killed.

At the operator's instruction the batch runs targeted tests and quality gates only; the full suites
run at step 15 once it is handed back.

**CP-19 step 4 complete — QA-028 closed (2026-09-09).** Adding a second Source opened its form still
holding the first Source's answers, and nothing said whether confirming would replace that
subscription or add another. The draft was never reset -- which is also what makes `QA-018` work,
because a refused preparation returns to the form with everything typed still in it. The two
requirements look identical from the screen and are opposites, so the distinction is drawn where the
paths differ: direction. `_navigate` empties the draft the entered form owns; `_declined_preparation`
and `_back` walk the session history and touch no draft (`D-211`). Only that form's draft is
emptied, so opening Add Source does not discard a half-typed Add Registry. Both add forms now also
say in words that they add another one and change nothing already connected.
`tests/form_draft_lifecycle_test.py` holds all five claims; three targeted mutations killed.

**CP-19 step 5 (QA-029) — layout rule for prompts and groups.** `Press Enter to synchronize.` was
the ninth line of an undifferentiated block. The rule is now stated once in the pure layout kernel
and applied at the seams every screen already passes through, rather than screen by screen:
`tui_layout.separate` joins blocks with exactly one blank line and drops an empty one,
`tui_layout.action_prompt` puts the facts, a blank, then the single line saying what a key press
will do, and `is_action_prompt` recognises that line from the line itself so
`CanonicalScreenSource.lines` can lift a screen's prompt and re-place it last — under the notice it
is about, where the old `(*body, "", *notice)` had put the notice below the ask. Four review prompts
were reworded to stop saying "below" about a plan that is now above them, and the two Source Sync
screens were regrouped into what it is / where it stands / what it will do / the evidence (`D-212`).
`tests/action_prompt_layout_test.py` states the rule as a sweep over every Consumer and Maintainer
screen, run with and without a notice, plus the three maintainer reviews the sweep cannot reach
without typed views, in every profile; six targeted mutations killed. The sweep also caught a step-4
regression in `consumer_declined_preparation_test`, whose fixture planted a draft before navigating
into the form; the claim is unchanged and the fixture now types on the form, as the shell does.
The scoped advisory `make mutants` over the kernel recorded pre-existing width-arithmetic survivors
as `B-107`, which CP-19 step 6 must address before building the Candidates columns on them.

**CP-19 step 6 (QA-030) — tabular lists hold their columns.** Screen 35 drew a hand-spaced header
and fixed-width rows, so a name wider than its literal pushed every later column right while the
header stayed put. The header is now a row of the same grid and `tui_layout.columns` lays them out
together; the cursor mark is its own column; a cut cell is repeated in full in a `field_block` under
`Under the cursor:`, which is also where the verbose per-row detail line went. Screen 47's
selectable rows were moved onto the grid for the same reason (`D-213`).
`tests/tabular_list_columns_test.py` holds the operator's own two rows, an oversized name that must
be cut, the focused row in full, an unfocused one that must not be, and a property that the grid
holds for any names inside the content measure; five targeted mutations killed. The scoped advisory
run over the kernel moved from 70 survivors to 67 — `B-107` stays open for what these claims do not
reach.

**CP-19 step 7 complete — QA-031/B-100 closed (2026-09-09).** The exact Registry snapshot
comparison remains unchanged and authoritative. On a mismatch, the configured adapter now observes
the real Git top level, configured origin, worktree status, HEAD and merge base and supplies a typed
cause to the pure application refusal. A clean descendant is named as unpublished work awaiting Git
review/merge, a clean ancestor as a stale checkout, managed-path changes as uncommitted drift and a
different origin as the wrong workspace. The unpublished case orders publication, local update and
Registry synchronization without exposing CLI commands (`D-214`). Four real temporary repository
tests were RED against the generic prior answer; the configured-seam mutation kills all four. The
whole focused set is green at 1612 tests plus 639 subtests. Step 11 is next.

**CP-19 step 11 complete — QA-036/QA-037/B-103 closed (2026-09-09).** Typed workflow routes are
validated against the same navigation graph the reducer obeys. Session history supplies completed
steps; shared chrome marks completed/current/upcoming and wraps long trails at the content measure.
Back retains a stable focus only inside the same declared workflow, which fixes every reverse edge
of Candidate promotion without changing unrelated detail/list behavior (`D-215`). Removing the
chrome and restoring unconditional focus clearing each turn their named tests red. The 136 nearest
tests plus 23 subtests, `ruff` and `mypy` are green. Step 12 is next; full gates remain deferred.

**CP-19 step 12 complete — QA-035/QA-038/QA-040/QA-041/QA-042/B-104 closed (2026-09-09).** One
shared section rule and card composition now structure Dashboard explanation/activity, Registry
records, help and footer chrome. Registry card heads show the stable focus; help is one binding per
line; the footer is one bounded keycap block with local actions before global navigation (`D-216`).
Five independent mutations killed. The 93 nearest tests plus 182 subtests and `ruff` are green;
step 13 is next and full gates remain deferred to step 15.

**CP-19 steps 13–14 complete — QA-039/B-105 and QA-043/B-106 closed (2026-09-09).** Promotion-mode
ownership, availability and upstream consequences now come from the domain and both choices are
visible before confirmation, with Vendored identified as the enterprise default (`D-217`). Screen
21 is Registry-only; a preceding Source cannot hide a Registry and refresh always targets the
visible connection rather than stale navigation focus (`D-218`). The 1513-test cross-family set is
green, with targeted semantic mutations killed and the stale-focus claim stated as a Hypothesis
property.

**CP-19 step 15 checkpoint (2026-09-09).** `make quality` is green across all nine gates: 3653
tests, one skipped, 85.38% branch coverage, packaging, docs and secret-shape checks clean. The
separate integration gate is not recorded green: two 381-test runs completed 380 product scenarios
and failed when the real macOS Keychain test received Security.framework `errSecParam`. The same
test passed alone and twice inside `make quality`; diagnostic prefix runs found no environment,
working-directory or tempdir leak and immediate retry did not recover. B-108 is promoted into step
15. CP-19 implementation is complete, but the slice awaits that clean standalone gate and operator
manual retest.

**CP-21 opened — the second manual TUI run is captured (2026-09-10).** The operator walked the
maintainer route from an empty Registry through initialization, Sources, Candidates, promotion and
publication, then the consumer route through Marketplace, install and credentials. Twenty-six
findings are recorded as `QA-058` through `QA-083`; the slice document is
`docs/refactor/slices/CP-21-second-manual-tui-run.md` and the epic is `CP-21` in `plan.json`.

Four are already fixed and await retest. `QA-058`: the Initialize Registry form typed a space into a
text row whenever the operator followed its own `[Space] Toggle` legend, and the refusal named none
of its three fields. `QA-059`: the TUI walkthrough went from Add Source straight to Sync, which
cannot work — Source Sync classifies Candidates against a default target Registry, so the Registry
just initialized must be pushed and subscribed to first. `QA-061`: the default lab pre-promoted its
fixtures from different manifest bytes and under different Source aliases than the author
repositories hold, so the first Sync of an untouched lab reported every artifact `invalid` with
`registry-version-immutable` — a real product refusal fired by a fixture that disagreed with itself.
`QA-062`: once a version is published the next Sync records its Candidate as `promoted`, and an
author editing the payload without bumping the version then drove `reconcile_source_scan` into
`supersede_candidate`, which refuses to move a promoted record and raised a `ValueError` no boundary
catches; `D-227` indexes the published record and the Candidate under review separately.

The rest are open. `QA-081` is blocking: credential entry leaves the TUI, hands the terminal to an
interactive `security` prompt and reaches a macOS keychain-reset dialog, so the MCP cannot be
installed. `QA-074`/`QA-073` break the promotion path. `QA-067`/`QA-068` are the absent screen
skeleton behind most of the readability findings. `QA-082` requests a Registry branch push and is
blocked on a 161.7 decision, since the Product Specification is the sole authority; it supersedes
the open question in `QA-055`. `QA-066`/`QA-069` revise the `QA-053`/`D-224` placement of the launch
directory and must be settled together with `QA-071`/`QA-083`.

**CP-21 steps 2 and 10 are done (2026-09-10).** Step 2 closed the blocking credential finding and a
lab fault behind it. `QA-081` was a drawing fault, not a secrecy one: `MacOsKeychainProvider.store`
already keeps the value off argv and out of this process, but the prompt was spoken over a frame
curses was still drawing. `D-229` lends the terminal instead of taking entry into the TUI —
`CredentialEffectInterpreter` wraps only `provider.store` in an optional `terminal_handover`, and
`_CursesHandover` gives the screen up and takes it back, so the CLI and the text terminal are
untouched. `QA-084`, split out of it, was the lab: `security` resolves the default keychain from
`HOME` — measured — and the lab home had no `Library/Keychains`, so macOS offered to reset the real
one. The lab now creates, defaults, lists and unlocks its own `aart-manual.keychain-db`, with no
product change.

Step 10 closed `QA-063`, taken out of order because it touches the authoring and sync layers rather
than the screens steps 3–8 are rebuilding. `compile_author_manifests` compiles each manifest on its
own merits and answers with `(artifacts, refusals)`, a `ManifestRefusal` carrying the manifest path
beside its diagnostics; a fault in the tree itself still refuses whole, and `compile_author_snapshot`
survives as a strict wrapper so adoption and publication are unchanged. A refusal reaches the
operator through `SourceSyncExecutionResult`, `MaintainerSourceSyncResultView` and the Sync result
screen's `Could not read N manifests:` section. `D-230` records why a refusal is reported beside the
scan rather than persisted as an `invalid` Candidate: a Candidate is reconciled and promotable, and
a refusal has no compiled artifact behind it.

Ten targeted mutations across the two steps, all killed — one survived first, a schema refusal
turned into a silent skip, and named the test that was missing. New tests:
`tests/credential_terminal_handover_test.py`, `tests/source_partial_compilation_test.py`,
`tests/source_sync_refusal_report_test.py`, and two keychain tests in
`tests/manual_test_lab_test.py`. Step 3 (`QA-073`/`QA-074`) is in progress; steps 4–9 and 11 are
open.

**CP-21 step 9 is started (2026-09-10) — three layers, not four.** `D-228` turned publication into
AART's own action, and the layers that do not draw are built. `aart_cli/domain/publication.py`
answers which branch a registry publishes to from two strings — what was requested, and what a
subscriber reads — so `refs/heads/main`, `HEAD` and `Main` are refused as the default branch under
other spellings rather than treated as three targets. `application/registry_publication.py` binds
one reviewed revision to one branch on one remote and has no `force`, `merge`, `fast_forward` or
`delete` field to set. `io/registry_publication.py` pushes `<revision>:refs/heads/<branch>`, so the
reviewed commit moves rather than whatever `HEAD` has become, and repeats the default-branch refusal
against the remote's own advertised `HEAD`, because a configured ref can disagree with the remote it
names.

Evidence uses a real bare remote: 30 tests across `tests/registry_publication_branch_test.py`
(including two Hypothesis properties), `tests/registry_publication_test.py` and
`tests/registry_publication_io_test.py`, which pushes and then reads the remote back to assert
`main` did not move. Five targeted mutations were killed; `make mutants` found four more the
targeted set had missed — the adapter's guard-clause branches and its held-commit check — and those
are closed. Remaining survivors are message prose and equivalent mutants, plus one class belonging
to `Diagnostic` itself (`B-109`); `B-110` records that `make mutants` reuses a stale working copy
when `ONLY` changes.

The Registry Commit screen's action, the publication branch as configuration, and the receipt's
place in the maintainer frame are not built. They live in `tui_maintainer.py` and the maintainer
views; CP-21 step 3 has landed, so they are now the next executable work.

### CP-21 step 8 — QA-078 diagnosed and deferred (2026-09-10)

`QA-078` is settled as an analysis and left unbuilt on purpose. Artifact Details answers from the
manifest (`evaluate_compatibility`, `compiler/graph.py:791`); the install plan answers from the
request (`_deliveries`, `io/artifact_placement.py`), which has never read the manifest. `D-231`
records the rule the fix needs — an absent `compatibility` block and an explicit `[]` are the same
`()` under `allow_empty=True`, so empty means unconstrained, and narrowing applies only against a
non-empty declaration.

The narrowing was implemented at the placement boundary, proven to deliver, and then backed out:
the receipt records the narrowed harness set while the host still carries every measured one, and
`configured_consumer_completion` refuses with `configured-setup-invalid: setup requires one exact
configured installation receipt`, leaving the `CONFIGURED` marker unwritten. Narrowing changes what
is offered, so it belongs in the consumer setup and remediation path CP-21 step 3 established, not
in the placement that serves the offer. Landed there it also settles `QA-080`.

### CP-21 step 3 — QA-073/QA-074 done (2026-09-10)

The Candidate review path now keeps one subject across its optional inspection screens without
pretending those screens are required progress stages (`D-232`). A separate reverse-edge table
covers Candidate Lifecycle, Provenance and Version Conflict returning directly to Candidate Details
or to their nested owner, and Validation Details returning to Validation. Back from Validation to
Candidate Diff reduces the composite `candidate:check` focus to the bare Candidate ID the Diff
projection consumes. Leaving the workflow still clears focus, so stale Candidate state does not
leak onto the Maintainer Dashboard.

Validation Details now advertises `[Enter] Policy` and projects Policy Review as its destination.
That transition reuses the validation evidence already composed for the screen and executes no
effect; the direct `p` shortcut remains on Validation but is labelled `Policy`, not `Promote`. The
production-composition E2E follows the operator's route by opening a validation check and pressing
Enter again to reach Policy.

Five deliberate semantic mutations were killed: removing an optional Candidate-inspection edge,
removing the Validation Details edge, retaining the composite row on Diff, removing the Details
destination, and changing its Enter binding. The scoped
advisory runs also killed every mutant in the changed navigation helpers and six selected mutants in
the Details/Policy projection; whole-file survivors were outside this slice's claims. Focused tests,
Ruff, mypy and docs checks are the closing evidence. Step 4 is next; no full quality or integration
suite was run at the operator's request.

No product code changed. `measured_host_profiles_test.py` and `git_backed_runtime_e2e_test.py`
currently assert the defect and are expected to change when the fix lands.

### CP-21 step 4 — one screen skeleton, an anchored footer, and a toggle that means something (2026-09-10)

`QA-065`, `QA-067`, `QA-068` and `QA-070` are closed. `tui_layout.screen_frame` composes title,
menu/list, cursor description, help, view status and footer, separating regions with a rule only
where both sides have something to say (`D-232`); an empty section can no longer draw the doubled
rule the operator saw, because the rule is a separator rather than a border. `footer_start` and
`anchor` let the curses adapter place the whole legend on the bottom rows without the frame ever
learning the terminal height (`D-234`), and screen keys now sit above the universal ones. `[v]`
toggles the cursor descriptions, which makes the label it already carried true and settles `QA-064`
(`D-233`).

Five targeted mutations killed; `make mutants` found six further unheld claims in the new kernel and
all six are closed, leaving message prose and one equivalent mutant. `tests/screen_skeleton_test.py`
holds the claims; five existing tests changed because the skeleton moved the landmarks they read by,
or because `QA-070` reversed what they asserted.

Full unit suite green at 3851 passed, with `ruff`, `format-check`, `typecheck` and `docs-check`
clean. Step 5 owns where the launch directory and the view path live; the skeleton deliberately
leaves the heading region's internals alone.

### CP-21 step 5 — the launch directory moved, and nested titles became a trail (2026-09-10)

`QA-066`, `QA-069`, `QA-071` and `QA-083` are closed as two settled pairs. The launch directory left
the header for a region immediately above the key legend (`D-235`, revising `D-224`), so the top line
carries only the trail. The trail itself is built from `ConsumerSession` history rather than the
declared navigation graph (`D-236`) — the graph declares four parents for Review Selection alone, so
it cannot answer without guessing — and a dashboard passed through drops the word, which is what
makes `AART / Maintainer / Sources` name its parent while saying "Maintainer" once.

Four targeted mutations killed. `make mutants` left one survivor in `_step`, equivalent within the
real screen catalog and recorded as such. Twenty-two existing assertions changed because they
identified screens by the flat `AART / <screen>` scheme `QA-071` replaces; `QA-053`'s own
characterization records the revision in its docstring rather than changing quietly under it.

Full unit suite green at 3860 passed, `ruff`, `format-check`, `typecheck` and `docs-check` clean.
`B-111` filed: `make mutants` aborts when a Hypothesis property test is in `TESTS`.

### CP-21 step 6 — a finished sequence leaves the back stack (2026-09-10)

`QA-072` is closed by two rules (`D-237`). `ConsumerSession.navigate` rewinds when its target is
already in history rather than pushing, so a journey that ends by returning to the list it started
from takes itself off the stack; no register of "finished" journeys is needed, because returning is
what finishing looks like. Separately, Esc from a dashboard-owned list goes to that dashboard,
read from the declared navigation and guarded on the owner actually being on the stack so that
leaving never invents a forward step.

Four targeted mutations killed, including the guard that `make mutants` showed nothing was holding.
No existing test changed — nothing had asserted the defect. Full unit suite green at 3869 passed
before the two guard tests were added; `ruff`, `format-check`, `typecheck` and `docs-check` clean.

`B-112` filed: the mutation run over `consumer_views.py` mutated no class method at all, so a clean
result there says nothing about the session, settings and draft code that module exists for.

### CP-21 step 7 — screens tell the truth about state (2026-09-10)

All four findings are closed and await the operator's retest.

`QA-077` is fixed where the wrong value is made, not where it was seen. A dashboard's rows *are*
screens, so `current_row` on one holds a screen identifier and `_navigate` carried it forward as the
next screen's `focus`; it survived `SET_ROWS` loading the real aliases and reached
`prepare_configured_source_sync` as a `SourceAlias` nothing could match, which is why both Sources
read `Stale` at once. `is_screen_identifier` (`application/consumer_views.py`) asks the two screen
enums and `_navigate` drops a focus that is one — a single guard on the single carrying-forward
point, asserted over all 86 declared routes.

`QA-075` and `QA-060` were one complaint from two screens: neither said that the Registry the
maintainer had just created is not yet a *subscribed* one. Both now say so in the same words
(`D-228`). `QA-060` also turned up a constraint worth recording: `Diagnostic` normalises
`remediation` with `tuple(sorted(set(...)))`, so several remediation lines are an unordered set and
alphabetical is the only order they can have — backwards, here. Steps that must happen in sequence
are one remedy on one line; `D-238` says why, so it is not rediscovered by watching a test fail.

`QA-076` is fixed in reconciliation, not hidden in the screen (`D-239`). An unchanged artifact or
Collection Candidate is now compared with the target Registry's exact approved coordinate,
Candidate ID and content digests, so a Registry publication changes `New` to `Promoted` on the next
Sync even when the Source revision did not move. A mismatch stays
`registry-version-immutable`, unrelated approved records do nothing, and `PROMOTED`, `SUPERSEDED`,
`REJECTED` and `SOURCE_REMOVED` history is retained rather than illegally reassessed. Collections
take the same path because Product Specification 164.10 makes them Candidates too. `QA-062`'s
promoted/current split remains intact.

Tests: `tests/empty_state_truthfulness_test.py`, `tests/screen_identifier_leak_test.py`,
`tests/maintainer_version_conflict_test.py`, and `tests/maintainer_collection_history_test.py`.
Two deliberate semantic mutations were killed. The scoped mutation run generated 472 mutants and
killed 353; none survived in the exact Registry-match helpers or the new refresh branches. The
agreed broad set passes 1767 tests / 799 subtests. `ruff check`, `ruff format --check`,
`make typecheck`, and `make secret-shape-check` are clean; `make docs-check` follows the handoff
updates.

### CP-21 step 9 — publication to a review branch is finished (2026-09-10)

Codex built most of this and stopped at its own rate limit with four acceptance tests red; this
segment finished it. What was missing was not the effect — the push, its command, receipt and IO
were done and passing — but the screen that drives it.

`D-240` records the defect worth naming: key interpretation treated screen 45 as a form from the
moment a commit existed, while the row source treated it as one only once `p` had opened it. The
two disagreeing meant every unrecognised key was swallowed, `q` included, so three acceptance walks
hung instead of failing. Gating both on `registry_publication_configuring` fixes it and leaves the
swallow exactly where it belongs, since `q` is a legal branch character.

Three test fixtures under-declared the same thing and were corrected rather than worked around:
two built the form's rows without saying the form was open, and one asked the renderer for the
configuration block without passing `configure_publication`. Two assertions were also placed on the
wrong frame — `screen_containing` returns the *first* match, which after a commit is the screen that
correctly says publication has not happened — so the publication-target claims moved to the review
frame that actually makes them. The bulk-promotion walk never configures a remote at all, so its
assertion now says what that walk really reaches: publication has not happened.

The review line gained the joined target (`Ready to push the reviewed commit to origin/review/registry`)
because that is the name a reader recognises, and the legend gained `[p] Publish to a review branch`
— the mirror of `QA-058`, a key that worked and was advertised nowhere.

Three targeted mutations, all killed: removing the form-open guard, dropping the joined target from
the review line, and dropping `p` from the legend. Broad set: **1777 passed / 801 subtests**. Gates:
`ruff check`, `ruff format --check`, `make typecheck`, `make docs-check`, `make secret-shape-check`
— all clean. `mypy` needed one real change: the receipt-implies-command invariant is now nested
rather than stated as two side-by-side conditions, which is what makes it visible.

### CP-21 step 8 — harness delivery is one honest answer (2026-09-11)

`D-231` had diagnosed `QA-078` to the line and deliberately not landed it, expecting the consumer
setup path that step 3 was rebuilding. Step 3 turned out to be the promotion path, so that host
never arrived and the deferral had to be re-examined rather than re-deferred.

What the re-examination found is that the refusal `D-231` backed out on was not an obstacle to the
fix; it was the other half of the same defect. Setup iterated `host.profiles`, every harness this
build measured, and asked the receipt store for evidence about harnesses the install had never
touched. That is `QA-080` in the operator's own words as well: four `configure harness` rows for an
artifact installed into one harness, three of them about nothing.

So `D-241` states the rule the two findings share — a setup step is owed for a harness the artifact
actually reached — and `receipt_profiles` already answers it from recorded effects rather than from
the request. With that in place the narrowing lands in `placement_for` at a single point, reusing
the existing `_skippable` asymmetry rather than inventing a second one, and sharing `supported_label`
with `evaluate_compatibility` so the two screens cannot word the same fact differently.

`QA-079` is closed by explanation rather than by a picker: the harness set is derived from the
machine and the manifest together, so nothing is left to choose, and screen 09 now names it and
says where it came from instead of leaving the operator to find out afterwards. `QA-080`'s
remaining half — rows that legitimately repeat must be told apart — is closed by reading the
identifying value out of the summary the projection already builds.

Four targeted mutations, all killed: an empty declaration ceasing to mean unconstrained, setup
ignoring what the receipt served, the remediation row dropping its subject, and the review dropping
its harness line. **The whole unit suite passes: 3915 passed, 1 skipped, 2091 subtests.** Gates:
`ruff check`, `ruff format --check`, `make typecheck`, `make docs-check`, `make secret-shape-check`
— all clean.

### CP-21 step 11 — the batch's evidence, and what the mutation run said (2026-09-11)

The full suites were deferred to the end of the batch at the operator's request, so this step pays
that debt and reads the advisory mutation run over the module step 8 changed.

`make mutants` over `aart_cli/io/artifact_placement.py` named three unheld claims inside
step 8's own function and two more in the asymmetry it reused. The identity passed to
`compile_native_package` was invisible to every test, so narrowing would have applied whatever
manifest the stored object happened to hold. The refusal's promise to name the supported set was
prose only. And `test_a_declaration_that_leaves_nothing_is_refused_rather_than_silently_empty` took
the *typed* refusal instead of the branch it is named after, leaving the measured-set-empties branch
with no test at all. In `_deliveries` and `_merges`, `continue` → `break` survived because every
fixture put the unusable harness last, and `requested=None` survived because a typed unusable
harness refuses either way — once by name, once for having narrowed to nothing.

All five are `QA-078`'s shape one layer down: an install that reports success while reaching less
than it says. Three tests were added and one corrected; eight targeted mutations were killed, each
by the test whose name says it. The scoped run went from 99 survivors to 77 and left none at all in
`_declared_narrowing`; what remains is recorded as `B-113` rather than swept — about sixty refusal
sentences, about ten arguments on a hook path this scope never walks, and three real behavioural
gaps in `placement_for` and `_merges` that predate this slice and are named there.

Closing evidence: `make quality` passes all nine gates it ran, over 3,866 tests with one skipped, at
85.43% branch coverage; it skips `integration` as redundant because all 381 of that gate's tests are
among the 3,866, and the standalone `make integration` run passes all 381 separately.

**CP-21 IMPLEMENTED — awaiting manual retest (2026-09-11).** All eleven plan steps are done and
every finding from `QA-058` to `QA-084` is closed in the tree. None of it has been seen at a
terminal by a person since the run that produced the findings, so CP-21 is implemented and not
verified; `QA-044`…`QA-057` were already waiting and this batch joins that queue.
