# ARTIFACT-ACCOUNT — An MCP that keeps its own sign-in is driven through its own commands

Status: implemented on `feat/artifact-managed-account` (2026-12-09), not pushed. §219, §170.2
amended, D-537, D-538, D-539, D-540, INV-344, INV-345; B-283 to B-286 recorded.

## Why

m365-mcp signs a person in itself (device-code OAuth, tokens in the login Keychain, refreshed by
the server). There is no credential for aart-cli to collect, and the token must never pass through
aart-cli. Before this slice such a server installed "ready" and its `mcp test` said `FAIL` (the
tool reported `isError`) where the truth was "nobody has signed in yet", setup refused it as
declaring no setup, and uninstall left the sign-in behind.

## What was done

- **Manifest** (`aart_cli/protocol/authoring.py`, `aart_cli/domain/artifact_account.py`): the
  optional `account` block, `mcp` with an entrypoint only, kept in the authoring extension and read
  back with the same parser; `AccountDeclaration`, the fixed exit-code table (`sign_in_state`,
  `logout_succeeded`), `account_argv`. The skeleton names the block (MCP) and refuses it elsewhere.
- **Launcher** (`aart_cli/domain/launch.py`, `aart_cli/application/runtime_projection.py`,
  `aart_cli/application/artifact_installation.py`): `LaunchContract.forwards_arguments`, set only
  for an account-declaring artifact; such a launcher always takes the harness, shifts it and
  passes `"$@"`, and its registration always passes the harness. Other launchers are unchanged.
- **Effects** (`aart_cli/io/artifact_account.py`): find an installation's declaration, check its
  launcher against the receipt, run `status`/`logout` with no stdin and output discarded (30 s),
  run `login` on the terminal (stdout to stderr), never read anything they print.
- **Surfaces** (`aart_cli/application/artifact_account.py` pure, `aart_cli/commands/_artifact_account.py`):
  `mcp test` (`aart_cli/io/installed_smoke.py`), `consume setup` (`marketplace._configured_setup`,
  `_sign_in_only`), `doctor`, `consume status`, `consume inputs list`, `consume uninstall`
  (`aart_cli/io/configured_uninstall_action.py`: `_sign_outs`, `_sign_out`; review digest via
  `sign_out_review_digest`).

## Each command in each state

| | signed in (0) | not signed in (3) | configuration error (2) | unknown (other, none, timeout) |
|---|---|---|---|---|
| `consume mcp test` | protocol stage runs as before | installation `NOT CONFIGURED`, setup command named; protocol `NOT RUN`, server not started | `NOT CONFIGURED`, `consume inputs list` named | `BLOCKED`; protocol `NOT RUN` |
| `consume setup` (review) | shows the state | shows the state, the command, and that `--yes` runs `login` here | shows the state | shows the state |
| `consume setup --yes`, terminal | nothing run, `PASS` | runs `login`, asks `status` again: `PASS` or `NOT CONFIGURED`, exit 1 | `NOT CONFIGURED`, login not run | `BLOCKED`, login not run |
| `consume setup --yes`, no terminal | `PASS` | runs nothing, `NOT CONFIGURED`, "not run: no terminal", the command | as left | as left |
| `doctor` | `signed in`, ok | needs attention, exit 1, command | needs attention | shown, not attention |
| `consume status`, `inputs list` | `sign_in.state` | with `command` | with `command` | with reason |
| `consume uninstall --yes` | `logout` runs first, unless another installation of the artifact remains (then kept and named); a failed `logout` is reported with its command and the removal goes on | same | same | same |

## Evidence

- `tests/artifact_account_test.py` (23 tests, pure) and `tests/artifact_account_launcher_test.py`
  (4, generated launchers run for real): exit-code table and Hypothesis properties (every
  other code is unknown; only 0 is a successful logout; any declared command reaches the argument
  vector exactly; the plan signs out or keeps each removed installation exactly once and signs out
  only where nothing of the artifact remains; the review digest is unchanged without sign-outs and
  covers each; the installed intent reads back every valid declaration; a forwarding launcher run
  for real passes any arguments after the harness exactly), manifest acceptance and refusals (other
  kinds, no entrypoint, missing/extra/empty/padded fields), configured forwarding launcher reading
  its harness file, non-forwarding launcher without `"$@"`/`shift`.
- `tests/artifact_account_e2e_test.py` (14 tests, real installs through the public commands into
  a temporary home and a real venv, fake server `tests/fake_account_artifact.py` whose sign-in is a
  file in a temporary directory): `mcp test` NOT CONFIGURED then PASS after signing in, without the
  server started; status 2 → NOT CONFIGURED, 1 and 7 → BLOCKED; setup review, setup without a
  terminal runs nothing and names the command, setup on a real pseudo-terminal runs `login`, a
  login the person did not finish stays NOT CONFIGURED; doctor, status and inputs in all four
  states; uninstall runs `logout` before the files go, a failing `logout` is reported and the
  removal completes, a sign-in shared by an opencode installation is kept; the installed launcher
  runs the account commands, and one that differs from its receipt is never run. Every output is checked not to hold the token-shaped string the fake
  server prints from every command. `WithoutAnAccountTest` characterizes an artifact without the
  block: launcher without `"$@"`/`shift`, `mcp test` exactly as before (`FAIL`, `isError`),
  no `sign_in` anywhere, setup still refuses, uninstall review without `sign_out`.
- The new tests with every existing suite the change reaches (authoring and skeleton, runtime
  projection, artifact installation, mcp smoke, installed MCP test, setup, configured install and
  uninstall, doctor, inputs, credentials, docs and traceability): 89 modules, 832 tests, OK.
  `make lint`, `ruff format --check`, `make tach`, `make typecheck` (309 files) pass.

## Targeted mutations

Each applied alone to the source, its named test run, then restored; all twelve turn it red.

| | Mutation | Killed by |
|---|---|---|
| T1 | `smoke_installation` skips the sign-in check | `test_mcp_test_is_not_configured_before_the_sign_in_and_passes_after_it` |
| T2 | unknown state reported as `FAIL`, not `BLOCKED` | `test_mcp_test_reads_a_configuration_error_and_an_unknown_state` |
| T3 | `status` output inherited instead of discarded | `test_setup_on_a_terminal_runs_login_there_and_asks_status_again` (the token reaches stdout) |
| T4 | setup runs `login` without a terminal | `test_setup_without_a_terminal_runs_nothing_and_names_the_command` |
| T5 | setup does not ask `status` again after `login` | `test_setup_on_a_terminal_runs_login_there_and_asks_status_again` |
| T6 | doctor's `ok` ignores a sign-in a person owes | `test_doctor_status_and_inputs_show_each_state` |
| T7 | the CLI uninstall does not ask for the sign-out | `test_uninstall_reviews_and_runs_logout_before_the_files_go` |
| T8 | remaining installations not read (a shared sign-in signed out) | `test_a_sign_in_another_installation_shares_is_kept` |
| T9 | every `logout` counted as a success | `test_a_failing_logout_is_reported_and_the_uninstall_goes_on` |
| T10 | the forwarding launcher does not `shift` the harness | `artifact_account_launcher_test` |
| T11 | the manifest's account does not make the contract forward | `test_the_launcher_a_harness_runs_also_runs_the_account_commands` |
| T12 | the launcher digest is not compared with the receipt | `test_a_launcher_that_is_not_the_one_recorded_is_never_run` |

T4 first hung rather than failed: the fake `login` waited on the test's stdin. The fake now ends
(exit 3) when stdin is no terminal, as a device-code login with nobody to ask should, and T4 fails
in seconds.

### Mutation adequacy (mutmut-generated mutants, `tests/artifact_account_test.py`)

`make mutants ONLY=<module> TESTS=tests/artifact_account_test.py` generated the mutants, but its
runner reported every one as a timeout on this machine although each mutant run by hand
(`MUTANT_UNDER_TEST=<name> pytest -x tests/artifact_account_test.py` in `mutants/`) ends in about
a second; the mutants were therefore run one by one that way. The launcher tests, which start real
processes, moved to `tests/artifact_account_launcher_test.py` so the pure file stays fast.

- `aart_cli/domain/artifact_account.py`: 45 mutants, 32 killed, 13 survived, all of them the text
  of an error message (`None`, `XX...XX`, upper case) -- out of claim.
- `aart_cli/application/artifact_account.py`: 96 mutants. The first run left 12 alive; one was a
  finding: dropping the removal's digest from the sign-out digest went unnoticed, so
  `SignOutDigestTest` now pins the documented SHA-256 and that another removal is another digest
  (also killing the algorithm-name mutants). Now 90 killed, 6 survived: four reason texts, `partition`
  -> `rpartition` on a coordinate with one `@`, and `utf-8` -> `UTF-8`, all equivalent.

## Manual check against m365-mcp

m365-mcp needs the `account` block in its `aart-cli.yaml` and its `status` must exit 0/3/2 as its
SPEC says. With a temporary `AART_CLI_HOME`, a local Registry holding the package, install into a
project for `claude` and `opencode`, then `aart-cli consume mcp test --all --harness claude`
(NOT CONFIGURED), `aart-cli consume setup lab/mcp/m365-mcp --profile claude --yes` on a terminal
(device code), `mcp test` again (PASS), `doctor`, and `consume uninstall ... --profile claude`
(sign-in kept: opencode remains) then `--profile opencode` (signed out).

## Findings of the m365-mcp enterprise test (2026-12-10)

Every row of the enterprise test with m365-mcp passed; three findings were addressed on the branch.

1. **Uninstall left empty folders** (`~/.config/opencode/aart-cli/mcp/lab/`, `.opencode/aart-cli/mcp/lab/`
   and a near-empty `opencode.json`). Reproduced on origin/main (0.33) with an MCP that declares no
   account, so a pre-existing defect: fixed in its own commit, D-541 (§169.3 amended). After
   removing an installation's tree, the empty `<alias>/`, `<kind>/` and `aart-cli/` above it go;
   the harness's own directory and a `{}` settings file stay, backlogged as B-287 because deleting
   them needs to know aart-cli created them. Evidence: `tests/managed_tree_pruning_test.py`
   (property over generated roots, other shapes refused, public install/uninstall at project and
   user scope for opencode, a person's file and a directory made beforehand kept). Targeted
   mutations P1 (pruning not called) and P2 (`rmdir` -> `rmtree`) killed; `managed_parents`
   26 mutmut mutants, 25 killed, 1 equivalent (`parts[-3:]` -> `parts[-4:]` adds `aart-cli`, which
   matches the component pattern).
2. **Install and setup said nothing about a shared sign-in.** D-542 (§219 amended): the review and
   the result say `Sign-in shared with <installation>: <state>` for each other installation of the
   artifact, from its `status` (exit code only), with the JSON field `shared_sign_in`. Evidence:
   `SharedSignInTest` (pure, with a property) and three e2e tests plus the characterization of an
   artifact without an account.

   | id | mutation | killed by |
   |---|---|---|
   | S1 | install result drops `shared_sign_in` | `test_install_names_the_installation_whose_sign_in_it_shares` |
   | S2 | install review drops the line | same |
   | S3 | setup drops `shared_sign_in` | `test_setup_names_the_installation_whose_sign_in_it_shares` |
   | S4 | the line says the summary, not the state | install test |
   | S5 | subjects are the installs that keep no sign-in | install test |
   | S6 | a reinstall at the same key counts as another installation | `test_install_says_nothing_when_no_other_installation_shares_it` |
   | S7 | setup drops the line | setup test |

   `shared_sign_ins`, `_unversioned`, `shared_artifact`: 19 mutmut mutants, 18 killed, 1 equivalent
   (`partition("@")` -> `rpartition("@")` on a coordinate with one `@`). A setup with a recipe and
   an account goes through the same `setup_sign_in_report` as the sign-in-only setup the tests run.
3. **Open OpenCode sessions** pick up a user-scope installation at once and lose it at uninstall:
   expected harness behaviour, said in §219 and the authoring guide; no code.

