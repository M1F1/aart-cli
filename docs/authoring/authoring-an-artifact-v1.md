# Writing an artifact

`aart-cli author init` starts one in the directory you name. It writes an `aart-cli.yaml` carrying every
field this build accepts — the optional blocks commented out, one line of explanation above each —
so narrowing the manifest down to what your artifact needs is an edit rather than a search through
a schema. A payload skeleton is written beside it, and nothing already in the directory is
replaced.

```sh
aart-cli author init --kind guideline --name commit-style --into ./commit-style
aart-cli author init --kind hook --name guard-bash --into ./guard-bash
aart-cli author init --kind mcp --name github-mcp --into ./github-mcp
aart-cli author init --kind memory --name team-context --into ./team-context
aart-cli author init --kind skill --name code-review --into ./code-review
aart-cli author check --source ./github-mcp
aart-cli author check --source . --json
```

This build generates `guideline`, `hook`, `mcp`, `memory`, `skill`, and OpenCode `plugin` skeletons. Each carries the
payload its package format requires: one Markdown document for a guideline or memory, an executable
script and `hook.json` for a hook, an entrypoint for an MCP server, or `SKILL.md` for a skill. Each
skeleton also names the blocks it deliberately leaves to you.

Inside a Git repository, AART reads what Git would commit: the tracked files and the untracked ones
your ignore rules do not exclude. Keep `.venv/`, caches and editor state in the repository and
ignore them as usual; they are never part of the upstream input. Outside Git, the whole directory is read.

`aart-cli author check` reads the directory the way an Upstream Sync reads one and puts every `aart-cli.yaml`
and `aart-cli.json` it finds through the parser *and* the compiler a Registry uses. A manifest that
passes here parses and compiles to the package `aart-cli maintain upstream scan` would accept, and the check
prints the artifact identity it compiled:

```
ok    github-mcp/aart-cli.yaml  ->  mcp/github-mcp
```

It is the command to run in a loop while editing; `--json` makes the verdict machine-readable.

## Pointing to your documentation

A summary is one line and an input's `help` a few. When installing your artifact takes more than
that, such as a manual, the steps to get a credential, or a configuration walkthrough, put it on a
page and name the page in `artifact.documentation`:

```yaml
artifact:
  documentation: "https://docs.example.com/github-mcp"
  kind: mcp
  name: github-mcp
```

The link must be a plain `http` or `https` URL, at most 2048 characters, with no user information,
no space, and nothing that looks like a credential, such as a token in the query. `author check`
refuses anything else. The link is approved with the package. aart-cli never fetches it and prints
it whole wherever your artifact or its inputs are explained:

- Marketplace's More info;
- next to every credential and configuration value the artifact asks for;
- Credentials and variables;
- `consume list`, the install review and the install result.

When a credential's `help` does not say where to get it, the reader is sent to this page
(Product Specification §197).

## Configuration values: defaults, options and empty

A `kind: config` input is a value the installer may keep or change. Declare `default` for the value
you expect most people to keep: the install review, the install result and `consume inputs list`
mark it `(default)`, and a different one `(changed, default: ...)`.

When the value is one or several of a fixed set, declare `choices` so nobody has to know the names:

```yaml
- id: tools
  kind: config
  default: teams-read
  inject:
    type: environment
    variable: TOOLS
  choices:
    multiple: true
    options:
      - label: Read Teams chats
        value: teams-read
      - label: Send to chosen Teams chats
        value: teams-send
  help:
    empty_means: "no tool group: the server offers no tools"
```

- `multiple: true` stores the chosen options in the order you list them, joined by commas;
  `multiple: false` takes exactly one.
- There are 1 to 32 options. A `value` is one line with no comma and is unique; a `label` is one
  line.
- `default` is made of those options. `choices` cannot be declared with `validation`, or on a
  secret.

When leaving a value empty means something, say what in `help.empty_means` (one line, at most 200
characters), for example `"no chat"`. It is shown as `(empty: no chat)`. It is useful on an input
with `required: false`, and a `help` that declares it needs no `label`.

**These fields need aart-cli 0.35.** `choices` and `help.empty_means` are not `x-` extensions:
aart-cli 0.34 and older refuse a manifest that uses them (`unknown field`). Adopt them once the
people installing your artifact have upgraded (Product Specification §220).

## Author Mode in the TUI

Open `aart-cli`, enable **Author Mode** in Settings, then open **Author**. This preference is
off by default and independent of Registry Maintainer Mode. **Workspace** remembers one normalized
absolute directory outside AART's application home. Choose your upstream checkout there.

**Check** uses the CLI's Git-visible reader and compiler, lists every manifest and opens each
manifest's full diagnostics. Press `r` to rerun after editing. **New artifact** asks for kind,
name and an optional workspace subdirectory, writes the CLI's template without replacing existing
files, then checks and focuses that manifest. A destination cannot escape the workspace through
`..` or symlinks, or land in the application home. These author actions neither connect an upstream
nor modify a Registry.

Manifests carry no version. The Registry assigns a version when a maintainer approves an artifact.
Collections are defined in the Registry from approved artifacts, using
`aart-cli maintain registry collection` or its Collections TUI; authors do not define them in an
upstream manifest.

## Local MCP smoke verification

Before publishing a new MCP to a remote
Registry, the recommended workflow is: commit its canonical package to a branch in your local
Registry repository, add that local repo and branch as a Registry under its own alias, install the
artifact through the normal Marketplace/CLI flow, then run `aart-cli consume mcp test`
command for the intended harness installations, review all stage results, then publish the tested
content. After changing and committing the content, synchronize that Registry, update the local
installation and test again. No separate Candidate Test Install process or remote push is required.
To bring a local author checkout into that Registry, use `maintain upstream scan --checkout DIR` and
then `maintain candidate promote` with the same flags and `--candidate SHA256` (see each command's
`--help`), because `maintain upstream adopt` reads only HTTPS and SSH URLs.

The command operates only on already installed MCPs, individually or in batches, and also lets a
consumer check existing installations without an authoring workflow. It reports two stages
separately: installation configuration, then MCP startup and protocol. Only a predeclared, reviewed
read-only tool and arguments may be called; absent declarations cannot trigger guessed operations.
The test starts the installed launcher directly for the chosen harness; it does not ask a harness
agent to evaluate a response. The interactive application offers the same test, optionally, right after an install that
made an MCP installation; it never changes that install.

This recommendation does not introduce an automatic publication gate. See
[Product Specification §170](../product-specification/PRODUCT_SPECIFICATION.md#170-local-mcp-smoke-verification)
for the verification contract.

The minimal declaration is a top-level manifest block:

```yaml
smoke_test:
  tool: get_current_user
  read_only: true
```

Choose an existing reviewed read-only tool; no special health tool or `{"ok": true}` response
is required. Optional `arguments` supplies fixed JSON values or an explicit installation-local
non-secret configuration reference such as `tenant: {configuration: tenant}`. Otherwise an empty
argument object is used and checked against the tool's schema. Tool calls default to a 15-second
timeout; `timeout_seconds` may be from 1 through 60. Those four fields are the whole block: any
other key is refused as unknown.

Missing credentials and any ordinary or secret `AART_NOT_SET` input yield `NOT CONFIGURED`
and protocol `NOT RUN`; no server starts. Provider inspection does not read secret values.

The generic evaluator checks protocol completion and errors and the declared schemas, accepting
supported text, structured, image and empty results. It does not guess business meaning from
keywords or ask a model to decide success. A passing protocol stage is not proof that the server
reached its external service: a server that turns an upstream failure into an ordinary result
passes it. The read-only flag is a reviewed declaration, not a sandbox guarantee.

For a server you control, break its configuration once on purpose (a wrong token, say) and run
the test. If the protocol stage goes red, the server reports upstream failures as MCP errors, and a
pass from it means something for that server. If it stays green, the test cannot tell a working
service from a broken one for this server.

Default-off `--show-response` permits bounded inspection of the server response in current output,
without application persistence. These behaviors are specified in Product Specification §170.

## An MCP that signs a person in itself

A server that runs its own sign-in -- a device-code OAuth whose tokens it keeps in the Keychain and
refreshes itself -- has nothing for aart-cli to collect at install, and its token must never reach
aart-cli or the server's environment. Declare its own account commands instead:

```yaml
account:
  summary: Microsoft 365 sign-in (device code)
  commands:
    status:
      - status
      - --json
    login:
      - login
    logout:
      - logout
      - --json
```

Each command is up to eight literal arguments of your `launch.entrypoint`; aart-cli runs them
through the installed launcher, with the harness the installation is for, so they see the same
configuration the server starts with. Only the exit code is read, and its meaning is fixed:
`status` exits 0 when signed in, 3 when not, 2 on a configuration error (anything else is
*unknown*); `login` exits 0 once signed in; `logout` exits 0 when no sign-in is left. Nothing a
command prints is read or kept: `login` speaks to the person's terminal, and `status` may print an
account name for a person running it by hand.

With the block, `consume mcp test` reports *not signed in* as `NOT CONFIGURED` without starting the
server, `consume setup <artifact> --profile <harness> --yes` runs `login` on a terminal, doctor and
`consume status` show the sign-in, and `consume uninstall` runs `logout` before removing the files,
unless another installation of the same artifact remains. Installing or setting up a second
installation of the artifact (another harness or scope) says that it shares the first one's
sign-in, and that one's state.

An open OpenCode session picks up a user-scope installation as soon as it is installed and loses it
at uninstall, without a restart; that is OpenCode reading its configuration, and expected. See
[Product Specification §219](../product-specification/PRODUCT_SPECIFICATION.md#219-an-mcp-that-keeps-its-own-sign-in-is-driven-through-its-own-commands).
