# Changelog

## [0.37.0](https://github.com/M1F1/aart-cli/compare/v0.36.0...v0.37.0) (2026-12-15)


### Added

* **upgrade:** aart-cli updates itself to the version its Registry pins, before every command and the TUI, when the Registry turns it on (AART_CLI_AUTO_UPDATE=1); a person can turn it off, CI never updates, and a failure never blocks the command ([0dba534](https://github.com/M1F1/aart-cli/commit/0dba534dfa3e89d0824b63d4234b24d76fa06383))

## [0.36.0](https://github.com/M1F1/aart-cli/compare/v0.35.0...v0.36.0) (2026-12-14)


### Added

* **inputs:** the post-install value editor has the install form's toggles, marks and reset, and a change to an artifact with its own sign-in says whether signing in again is needed ([c52e554](https://github.com/M1F1/aart-cli/commit/c52e554a7db4e26a0d3afde79e8e7952c34ef87e))


### Fixed

* **inputs:** consume inputs set shows a default as the value it changes from, and clearing a value that is already the default is not an error ([c52e554](https://github.com/M1F1/aart-cli/commit/c52e554a7db4e26a0d3afde79e8e7952c34ef87e))
* **tui:** a value typed or ticked in the config form is the answer, Continue names what is missing, Esc asks before dropping edits, and Ready lists the values it will write ([c52e554](https://github.com/M1F1/aart-cli/commit/c52e554a7db4e26a0d3afde79e8e7952c34ef87e))
* **usage:** a usage hook belongs to the aart-cli installation that wrote it; another one never overwrites or removes it ([c52e554](https://github.com/M1F1/aart-cli/commit/c52e554a7db4e26a0d3afde79e8e7952c34ef87e))

## [0.35.0](https://github.com/M1F1/aart-cli/compare/v0.34.0...v0.35.0) (2026-12-11)


### Added

* **inputs:** config values declare their options and what empty means, show whether each is the default, can be edited from every install screen that shows them, and can be set later even when left empty ([08353b7](https://github.com/M1F1/aart-cli/commit/08353b777da78515659129c41429d42df15d864c))


### Fixed

* **inputs:** consume inputs and the variables screens pick an installation by its project ([08353b7](https://github.com/M1F1/aart-cli/commit/08353b777da78515659129c41429d42df15d864c))
* **uninstall:** a project-scope uninstall, status, update or doctor acts only on that project's installations, and a symlinked spelling of a project is the same project, and doctor stays environment-wide ([08353b7](https://github.com/M1F1/aart-cli/commit/08353b777da78515659129c41429d42df15d864c))

## [0.34.0](https://github.com/M1F1/aart-cli/compare/v0.33.0...v0.34.0) (2026-12-10)


### Added

* **mcp:** an MCP may declare its own sign-in commands, and aart-cli drives them ([#154](https://github.com/M1F1/aart-cli/issues/154)) ([7f428c7](https://github.com/M1F1/aart-cli/commit/7f428c7d15770ca06a68619a2ba2c532bdc772f1))

## [0.33.0](https://github.com/M1F1/aart-cli/compare/v0.32.3...v0.33.0) (2026-11-30)


### Added

* OpenCode 2's uses say which OpenCode version delivered them, sent as harness_version to a telemetry server of contract revision 8 ([e7c1b36](https://github.com/M1F1/aart-cli/commit/e7c1b36c3a707122a7312e9c8551c3656d8d67cc))

## [0.32.3](https://github.com/M1F1/aart-cli/compare/v0.32.2...v0.32.3) (2026-11-28)


### Fixed

* opencode usage counts an MCP tool only when opencode has its server, so built-in and plugin tools are no longer sent as MCP uses ([a87b067](https://github.com/M1F1/aart-cli/commit/a87b0678637307d8768749dceabe78e369885069))
* opencode's first MCP call is recorded even when the run ends right after it ([a87b067](https://github.com/M1F1/aart-cli/commit/a87b0678637307d8768749dceabe78e369885069))
* opencode's last tool uses before it exits are recorded, and the recorder gets none of opencode's secrets ([a87b067](https://github.com/M1F1/aart-cli/commit/a87b0678637307d8768749dceabe78e369885069))
* the opencode usage plugin is rewritten only when it changes, so open OpenCode 2 sessions are not reloaded ([a87b067](https://github.com/M1F1/aart-cli/commit/a87b0678637307d8768749dceabe78e369885069))

## [0.32.2](https://github.com/M1F1/aart-cli/compare/v0.32.1...v0.32.2) (2026-11-27)


### Fixed

* doctor --repair accepts several artifacts, reviewed and confirmed together, so moving many entries is one review ([4b63f2b](https://github.com/M1F1/aart-cli/commit/4b63f2b8b98e3ec4b55a3f127b6a5fd370fb7eb6))
* doctor --repair-settings, then --yes, moves every OpenCode entry to the file OpenCode reads without naming any; the TUI's Doctor does it with m, and every consume command says when one is needed ([4b63f2b](https://github.com/M1F1/aart-cli/commit/4b63f2b8b98e3ec4b55a3f127b6a5fd370fb7eb6))
* doctor names an OpenCode entry left in the settings file OpenCode does not read, and its repair moves it ([4b63f2b](https://github.com/M1F1/aart-cli/commit/4b63f2b8b98e3ec4b55a3f127b6a5fd370fb7eb6))
* doctor that finds something to fix is no longer sent as an aart-cli failure, the settings move is reviewed in plain words, and the TUI Dashboard says what OpenCode does not load ([4b63f2b](https://github.com/M1F1/aart-cli/commit/4b63f2b8b98e3ec4b55a3f127b6a5fd370fb7eb6))
* OpenCode settings files are edited as JSON with comments, keeping every comment, and aart-cli's entries are marked "managed by aart-cli" ([4b63f2b](https://github.com/M1F1/aart-cli/commit/4b63f2b8b98e3ec4b55a3f127b6a5fd370fb7eb6))
* uninstall removes a settings list or object it emptied, so a file returns to what it was ([4b63f2b](https://github.com/M1F1/aart-cli/commit/4b63f2b8b98e3ec4b55a3f127b6a5fd370fb7eb6))
* user MCP servers and plugins for OpenCode go into opencode.jsonc when it exists, so an OpenCode 2 started by a launcher loads them ([4b63f2b](https://github.com/M1F1/aart-cli/commit/4b63f2b8b98e3ec4b55a3f127b6a5fd370fb7eb6))

## [0.32.1](https://github.com/M1F1/aart-cli/compare/v0.32.0...v0.32.1) (2026-11-16)


### Fixed

* doctor reports an MCP whose environment lacks a declared package, and its repair installs it, also when it rebuilds the environment ([a1e630d](https://github.com/M1F1/aart-cli/commit/a1e630d9e5af0f64f465280af164231fd05275dc))
* running an install again after pip failed installs the missing packages instead of reporting success ([a1e630d](https://github.com/M1F1/aart-cli/commit/a1e630d9e5af0f64f465280af164231fd05275dc))

## [0.32.0](https://github.com/M1F1/aart-cli/compare/v0.31.0...v0.32.0) (2026-11-16)


### Added

* a failed pip or uv step in an install points at aart-cli doctor --check-index ([b477800](https://github.com/M1F1/aart-cli/commit/b4778003a8f4812c16d2a2593f393268235077fa))
* aart-cli doctor --check-index asks pip's and uv's package index from a throwaway environment built the way an install builds one, and names the cause when it fails ([b477800](https://github.com/M1F1/aart-cli/commit/b4778003a8f4812c16d2a2593f393268235077fa))
* aart-cli doctor shows pip and uv as an install runs them: the interpreter, the pip new environments get, pip's configuration and the shell variables pip and uv are not given ([b477800](https://github.com/M1F1/aart-cli/commit/b4778003a8f4812c16d2a2593f393268235077fa))


### Fixed

* a failed pip or uv run reports the line naming the cause (certificate, proxy, network, access) instead of pip's last line ([b477800](https://github.com/M1F1/aart-cli/commit/b4778003a8f4812c16d2a2593f393268235077fa))
* pip and uv receive XDG_CONFIG_HOME, so a relocated pip.conf or uv.toml is read ([b477800](https://github.com/M1F1/aart-cli/commit/b4778003a8f4812c16d2a2593f393268235077fa))


### Documentation

* "When pip or uv fails" in the consumer lifecycle guide ([b477800](https://github.com/M1F1/aart-cli/commit/b4778003a8f4812c16d2a2593f393268235077fa))

## [0.31.0](https://github.com/M1F1/aart-cli/compare/v0.30.3...v0.31.0) (2026-11-05)


### Added

* consume search prints each artifact's documentation link under its row, and --json gives it as documentation ([fb1241b](https://github.com/M1F1/aart-cli/commit/fb1241bab8e08d7f3a1ccaa907c12a91030ea2fa))


### Documentation

* the README and the consumer guide say search shows the documentation link ([fb1241b](https://github.com/M1F1/aart-cli/commit/fb1241bab8e08d7f3a1ccaa907c12a91030ea2fa))

## [0.30.3](https://github.com/M1F1/aart-cli/compare/v0.30.2...v0.30.3) (2026-11-05)


### Fixed

* after Required Inputs the screen stays until the next one is ready, so Review Selection is not drawn again ([137783c](https://github.com/M1F1/aart-cli/commit/137783c20df9e3923dc4b5dd388a1061569b33ad))
* installing a Collection names each member, how many are done, and the running member's steps ([137783c](https://github.com/M1F1/aart-cli/commit/137783c20df9e3923dc4b5dd388a1061569b33ad))
* Ready's Less info shows only the summary; the changes, stored credentials and AART_NOT_SET inputs are in More info, and storing a credential is no longer listed ([137783c](https://github.com/M1F1/aart-cli/commit/137783c20df9e3923dc4b5dd388a1061569b33ad))
* Review Selection no longer asks pip or uv; the Settings Python installer is used and Ready names the one that runs ([137783c](https://github.com/M1F1/aart-cli/commit/137783c20df9e3923dc4b5dd388a1061569b33ad))
* the credentials screen opens on the credential after Required Inputs ([137783c](https://github.com/M1F1/aart-cli/commit/137783c20df9e3923dc4b5dd388a1061569b33ad))

## [0.30.2](https://github.com/M1F1/aart-cli/compare/v0.30.1...v0.30.2) (2026-11-05)


### Fixed

* 07b asks again for a credential whose item still holds a Set later's AART_NOT_SET ([9bca86a](https://github.com/M1F1/aart-cli/commit/9bca86acf1a29e07671598f58d699f9a2d6b47ef))
* a harness that cannot host a Collection is no longer listed as not offered ([9bca86a](https://github.com/M1F1/aart-cli/commit/9bca86acf1a29e07671598f58d699f9a2d6b47ef))
* screen 05 draws its own rows while an install is prepared instead of "[ ] None", and says it is preparing ([9bca86a](https://github.com/M1F1/aart-cli/commit/9bca86acf1a29e07671598f58d699f9a2d6b47ef))

## [0.30.1](https://github.com/M1F1/aart-cli/compare/v0.30.0...v0.30.1) (2026-11-04)


### Fixed

* a plugin installed for opencode loads on OpenCode 2 as well as 1.x, through an index.js in its tree ([b3eda2f](https://github.com/M1F1/aart-cli/commit/b3eda2f88d9b57e4307c0bd9acfb46dfce4b0fd8))
* the opencode usage plugin loads on OpenCode 2 as well as 1.x, and OpenCode 2's own opencode_&lt;tool&gt; tools are not recorded as MCP uses ([b3eda2f](https://github.com/M1F1/aart-cli/commit/b3eda2f88d9b57e4307c0bd9acfb46dfce4b0fd8))

## [0.30.0](https://github.com/M1F1/aart-cli/compare/v0.29.0...v0.30.0) (2026-11-03)


### Added

* events say how an action ran and came, and a use its session pseudonym, scope and Claude Code tool ([222bfad](https://github.com/M1F1/aart-cli/commit/222bfad3041338f738505affca784e9654c89f3f))

## [0.29.0](https://github.com/M1F1/aart-cli/compare/v0.28.0...v0.29.0) (2026-11-03)


### Added

* each event says its Registry alias, harness, scope and tool, to a server that holds revision 7 ([f1302e5](https://github.com/M1F1/aart-cli/commit/f1302e5bee30172256ad44c59b6d9ab8a33541e4))

## [0.28.0](https://github.com/M1F1/aart-cli/compare/v0.27.1...v0.28.0) (2026-11-03)


### Added

* a consume command puts the usage hook in place where recording is on, as the TUI does ([755c920](https://github.com/M1F1/aart-cli/commit/755c92064d9c9670d521618744fa4ac3bb46c67a))
* installing a plugin is sent as installing each of its skills too ([c671663](https://github.com/M1F1/aart-cli/commit/c6716632188378eacde6da2f8c6a1ece1b57af34))

## [0.27.1](https://github.com/M1F1/aart-cli/compare/v0.27.0...v0.27.1) (2026-11-03)


### Fixed

* a default Registry the first run could not connect is named, with how to sign Git in ([f5ebde6](https://github.com/M1F1/aart-cli/commit/f5ebde67901aa390b411a70f98887f8e4067ca9a))

## [0.27.0](https://github.com/M1F1/aart-cli/compare/v0.26.0...v0.27.0) (2026-11-03)


### Added

* an end by SIGTERM or SIGHUP (a supervisor stopping aart-cli, a closed terminal) is journaled as an interruption at the command or terminal action that was running, and the process still ends by that signal ([6d431d4](https://github.com/M1F1/aart-cli/commit/6d431d46db2819717d71a76f3cb544d86d62baf9))
* Settings' Telemetry row turns telemetry on and off, and says where it sends, what it sends, what waits, the last success and whether this machine counts as a person or as automation ([6d431d4](https://github.com/M1F1/aart-cli/commit/6d431d46db2819717d71a76f3cb544d86d62baf9))

## [0.26.0](https://github.com/M1F1/aart-cli/compare/v0.25.0...v0.26.0) (2026-11-03)


### Added

* a crash keeps what its exception was raised from, and sends it ([2bcd8bb](https://github.com/M1F1/aart-cli/commit/2bcd8bb1487983760da514a95394c15371ed0a4b))

## [0.25.0](https://github.com/M1F1/aart-cli/compare/v0.24.1...v0.25.0) (2026-11-02)


### Added

* automation such as a CI job says so, and the telemetry server counts it apart from people ([ee9c25d](https://github.com/M1F1/aart-cli/commit/ee9c25d1fecc086e673cbf0e2e5061b8df622776))


### Fixed

* a key that ends in a credential word is a credential's shape ([7112e4c](https://github.com/M1F1/aart-cli/commit/7112e4c8c2fafac17893ac259eeced3b32471eda))

## [0.24.1](https://github.com/M1F1/aart-cli/compare/v0.24.0...v0.24.1) (2026-11-02)


### Fixed

* consume report says printing it sends nothing, not that nothing left the machine ([f9857b8](https://github.com/M1F1/aart-cli/commit/f9857b8c391328bf6cb0b1f8664a0f6eb8382c13))

## [0.24.0](https://github.com/M1F1/aart-cli/compare/v0.23.0...v0.24.0) (2026-11-02)


### Added

* aart-cli journals the failures it meets, prints them with consume report and sends them as aart_cli.failed ([1a8ede9](https://github.com/M1F1/aart-cli/commit/1a8ede9a2776f895f147b05133fd9a9d0faa86fd))

## [0.23.0](https://github.com/M1F1/aart-cli/compare/v0.22.0...v0.23.0) (2026-10-30)


### Added

* a plugin's skills are installed with it, and Activity and telemetry count their uses as the plugin's ([b5d00d7](https://github.com/M1F1/aart-cli/commit/b5d00d7bfe2710d6476dc59fecbf3804803d6cf0))
* telemetry sends uses of tools aart-cli did not install, unless the build or the person says not ([9c95bfb](https://github.com/M1F1/aart-cli/commit/9c95bfb982cea7e1a228dcde7fe989122b57aa6e))


### Fixed

* an update keeps the configuration its installation holds, and screen 16 asks what is new ([9c95bfb](https://github.com/M1F1/aart-cli/commit/9c95bfb982cea7e1a228dcde7fe989122b57aa6e))
* turning usage on says where uses are sent while telemetry is on ([b5d00d7](https://github.com/M1F1/aart-cli/commit/b5d00d7bfe2710d6476dc59fecbf3804803d6cf0))

## [0.22.0](https://github.com/M1F1/aart-cli/compare/v0.21.0...v0.22.0) (2026-10-30)


### Added

* a build whose AART_CLI_TELEMETRY_ENDPOINT names a server starts with telemetry on, and turning it on sends Activity's history, each record once ([0026091](https://github.com/M1F1/aart-cli/commit/002609182201a675b1388e8f7ae8f05f3781ef57))
* telemetry sends installs, updates, removals and artifact uses to a telemetry server, with consume telemetry ([0026091](https://github.com/M1F1/aart-cli/commit/002609182201a675b1388e8f7ae8f05f3781ef57))

## [0.21.0](https://github.com/M1F1/aart-cli/compare/v0.20.0...v0.21.0) (2026-10-29)


### Added

* a newer aart-cli that a Registry runs is announced, with the command that installs it ([c7e5ad9](https://github.com/M1F1/aart-cli/commit/c7e5ad9683a827830f57b47a0057e9f0e657fe9a))
* Activity is kept in SQLite and shows which skills and MCPs each harness uses, ranked, with consume usage ([c7e5ad9](https://github.com/M1F1/aart-cli/commit/c7e5ad9683a827830f57b47a0057e9f0e657fe9a))
* the release variable AART_CLI_DEFAULT_USAGE_HARNESSES chooses which harnesses record usage without asking, and unset records nowhere ([c7e5ad9](https://github.com/M1F1/aart-cli/commit/c7e5ad9683a827830f57b47a0057e9f0e657fe9a))


### Fixed

* consume mcp test accepts ALIAS/KIND/NAME without a version ([c7e5ad9](https://github.com/M1F1/aart-cli/commit/c7e5ad9683a827830f57b47a0057e9f0e657fe9a))

## [0.20.0](https://github.com/M1F1/aart-cli/compare/v0.19.0...v0.20.0) (2026-10-28)


### Added

* a credential is entered on the TUI's credentials screen, and deleted again if the install does not happen ([f81e918](https://github.com/M1F1/aart-cli/commit/f81e918cf91ab4f7d470ffe82f7b18e85a917d58))
* a credential may declare its length, and a value the Keychain prompt cut is entered through a macOS dialog ([f81e918](https://github.com/M1F1/aart-cli/commit/f81e918cf91ab4f7d470ffe82f7b18e85a917d58))
* a running action shows that it is working, and Test MCP finds a user installation from a project and says why a test failed ([f81e918](https://github.com/M1F1/aart-cli/commit/f81e918cf91ab4f7d470ffe82f7b18e85a917d58))
* an install asks the scope before configuration and credentials ([f81e918](https://github.com/M1F1/aart-cli/commit/f81e918cf91ab4f7d470ffe82f7b18e85a917d58))
* consume mcp test reads every schema FastMCP generates ([f81e918](https://github.com/M1F1/aart-cli/commit/f81e918cf91ab4f7d470ffe82f7b18e85a917d58))
* every screen taller than the terminal scrolls with PgUp and PgDn ([f81e918](https://github.com/M1F1/aart-cli/commit/f81e918cf91ab4f7d470ffe82f7b18e85a917d58))
* Installed shows the user's and this project's installations, and every project's on request ([f81e918](https://github.com/M1F1/aart-cli/commit/f81e918cf91ab4f7d470ffe82f7b18e85a917d58))
* screen 46 lists each Registry in a few lines, and only the Registry here opens, with its promotions and commands ([f81e918](https://github.com/M1F1/aart-cli/commit/f81e918cf91ab4f7d470ffe82f7b18e85a917d58))
* uninstall deletes the credentials of the installations it removes ([f81e918](https://github.com/M1F1/aart-cli/commit/f81e918cf91ab4f7d470ffe82f7b18e85a917d58))

## [0.19.0](https://github.com/M1F1/aart-cli/compare/v0.18.0...v0.19.0) (2026-10-27)


### Added

* aart-cli consume inputs list, set and set-credential configure an installed artifact from the command line, and a credential is only ever typed into the credential store ([e3760e8](https://github.com/M1F1/aart-cli/commit/e3760e827a1cf8dfb18ea9d000642c5cbe3ec526))
* consume install lets the credential store ask for each credential in a terminal, and refuses without one; --secret-env is removed ([e3760e8](https://github.com/M1F1/aart-cli/commit/e3760e827a1cf8dfb18ea9d000642c5cbe3ec526))
* Installed and Updates read like Marketplace, with d for details and More info for the row under the cursor ([e3760e8](https://github.com/M1F1/aart-cli/commit/e3760e827a1cf8dfb18ea9d000642c5cbe3ec526))
* the footer shows the aart-cli version beside the working directory ([e3760e8](https://github.com/M1F1/aart-cli/commit/e3760e827a1cf8dfb18ea9d000642c5cbe3ec526))
* the TUI's credentials screen marks which credentials the store asks for while installing, and never reads one ([e3760e8](https://github.com/M1F1/aart-cli/commit/e3760e827a1cf8dfb18ea9d000642c5cbe3ec526))


### Documentation

* a published release tag is never moved ([96d3200](https://github.com/M1F1/aart-cli/commit/96d320098ce0d48ae1b4872cc6470b1eb8d4cf98))

## [0.18.0](https://github.com/M1F1/aart-cli/compare/v0.17.0...v0.18.0) (2026-10-26)


### Added

* an artifact can point to its documentation, shown wherever it is explained ([1fb3841](https://github.com/M1F1/aart-cli/commit/1fb38413f187abf795e7dc3de8b050ef2ba07892))
* Marketplace shows Artifact and Type, with the other columns one key away ([dbf2bb3](https://github.com/M1F1/aart-cli/commit/dbf2bb3f5957a5196c47cbe07742c720a531d013))

## [0.17.0](https://github.com/M1F1/aart-cli/compare/v0.16.1...v0.17.0) (2026-10-23)


### Added

* the TUI shows newer approved versions and registries to sync ([6dd8b53](https://github.com/M1F1/aart-cli/commit/6dd8b53d4712b25c0bed39f7207728e2c4f7ac74))


### Fixed

* an update replaces only the installation chosen, at its own scope ([0c49dcc](https://github.com/M1F1/aart-cli/commit/0c49dccd4f8c8a765f4ab74564574d736e17290b))
* one installation is one row, measured and changed where it was made ([0c49dcc](https://github.com/M1F1/aart-cli/commit/0c49dccd4f8c8a765f4ab74564574d736e17290b))

## [0.16.1](https://github.com/M1F1/aart-cli/compare/v0.16.0...v0.16.1) (2026-10-23)


### Fixed

* publish-index names a Release's wheel from its metadata, so a labelled fork wheel reaches the index as X.Y.Z+label instead of the X.Y.Z.label name GitHub gives the asset, which pip refuses ([5275381](https://github.com/M1F1/aart-cli/commit/5275381834c1bbd6b3967fa288a2c5e2889e5dac))

## [0.16.0](https://github.com/M1F1/aart-cli/compare/v0.15.0...v0.16.0) (2026-10-23)


### Added

* a first consume command connects the build's default Registry, as the terminal already did; consume registry add and --offline do not seed ([1275a6f](https://github.com/M1F1/aart-cli/commit/1275a6fd6d336dab64a3dcc6f385400bc236e55b))
* a fork may label its wheel's version with AART_CLI_LOCAL_VERSION_LABEL (X.Y.Z+label), so it never shares a filename with the public wheel on PyPI; aart-cli==X.Y.Z still selects it ([5d85234](https://github.com/M1F1/aart-cli/commit/5d852345c60733d38b1cd7a091403bdc34859dd9))


### Documentation

* the public release can be published to PyPI with publish-index.yml; Enterprise installs aart-cli from its hosted repository ([5d85234](https://github.com/M1F1/aart-cli/commit/5d852345c60733d38b1cd7a091403bdc34859dd9))

## [0.15.0](https://github.com/M1F1/aart-cli/compare/v0.14.0...v0.15.0) (2026-10-22)


### Added

* the Registry view lists each promoted version as kind/name@version, with digests in Verbose ([d6aea1b](https://github.com/M1F1/aart-cli/commit/d6aea1be42eaa406638e7213773e4542777c6499))


### Fixed

* a Collection published with registry collection --yes passes the Registry's own validate, audit, build and format ([d6aea1b](https://github.com/M1F1/aart-cli/commit/d6aea1be42eaa406638e7213773e4542777c6499))


### Documentation

* the Registry check to require on the default branch is registry-quality-gate ([d6aea1b](https://github.com/M1F1/aart-cli/commit/d6aea1be42eaa406638e7213773e4542777c6499))

## [0.14.0](https://github.com/M1F1/aart-cli/compare/v0.13.0...v0.14.0) (2026-10-22)


### Added

* a uv-locked project installs exactly its uv.lock with uv sync --frozen ([b9d9ece](https://github.com/M1F1/aart-cli/commit/b9d9ecea4514b50b886f97e52ac7036d727b785e))
* consume install and update answer inputs on the command line with --input, --secret-env and --set-later ([b9d9ece](https://github.com/M1F1/aart-cli/commit/b9d9ecea4514b50b886f97e52ac7036d727b785e))
* optional inputs are asked on the install form and never reach the server as AART_NOT_SET ([b9d9ece](https://github.com/M1F1/aart-cli/commit/b9d9ecea4514b50b886f97e52ac7036d727b785e))
* the generated Registry CI refuses versions promoted from a local checkout or adopted off the upstream's default branch (registry audit --for-default-branch) ([b9d9ece](https://github.com/M1F1/aart-cli/commit/b9d9ecea4514b50b886f97e52ac7036d727b785e))

## [0.13.0](https://github.com/M1F1/aart-cli/compare/v0.12.0...v0.13.0) (2026-10-22)


### Added

* **registry:** adopt an artifact under another Registry name with --rename or the TUI Registry name row ([81606b9](https://github.com/M1F1/aart-cli/commit/81606b9b442781d7e5ee70ab74207e5473232c5e))
* **tui:** Collections name their Registry, and o opens them only from a Registry row ([81606b9](https://github.com/M1F1/aart-cli/commit/81606b9b442781d7e5ee70ab74207e5473232c5e))
* **tui:** Marketplace and Installed rule their column headings off from the rows, and Installed names its columns ([81606b9](https://github.com/M1F1/aart-cli/commit/81606b9b442781d7e5ee70ab74207e5473232c5e))
* **tui:** Marketplace draws a page of ten offers, one line each, so More info stays on screen ([81606b9](https://github.com/M1F1/aart-cli/commit/81606b9b442781d7e5ee70ab74207e5473232c5e))
* **tui:** Marketplace shows Registry and Upstream columns, and the Artifact column drops the Registry alias ([81606b9](https://github.com/M1F1/aart-cli/commit/81606b9b442781d7e5ee70ab74207e5473232c5e))
* **tui:** the Collection Editor filters its artifacts with / and keeps ticks the filter hides ([81606b9](https://github.com/M1F1/aart-cli/commit/81606b9b442781d7e5ee70ab74207e5473232c5e))
* **tui:** the Unset column becomes Configuration, saying configured or how many inputs are missing ([81606b9](https://github.com/M1F1/aart-cli/commit/81606b9b442781d7e5ee70ab74207e5473232c5e))


### Fixed

* **install:** a Skill, guideline, hook or memory is delivered as one copy where the harness reads ([81606b9](https://github.com/M1F1/aart-cli/commit/81606b9b442781d7e5ee70ab74207e5473232c5e))
* **registry:** a launch directory that is not the Registry checkout is refused naming the directory and the Registry ([81606b9](https://github.com/M1F1/aart-cli/commit/81606b9b442781d7e5ee70ab74207e5473232c5e))
* **registry:** adopting a kind/name this Registry took from another upstream is refused instead of becoming its next version ([81606b9](https://github.com/M1F1/aart-cli/commit/81606b9b442781d7e5ee70ab74207e5473232c5e))
* **tui:** no message names a screen by its number ([81606b9](https://github.com/M1F1/aart-cli/commit/81606b9b442781d7e5ee70ab74207e5473232c5e))
* **tui:** the Collection Editor keeps its Collection after a refused Continue or Back ([81606b9](https://github.com/M1F1/aart-cli/commit/81606b9b442781d7e5ee70ab74207e5473232c5e))

## [0.12.0](https://github.com/M1F1/aart-cli/compare/v0.11.0...v0.12.0) (2026-10-20)


### Added

* **cli:** aart-cli docs prints the command reference read from the parser, and every command and argument has help text ([fcfb9a8](https://github.com/M1F1/aart-cli/commit/fcfb9a80cc7d114c1e36595f026fc9aedbf99dbf))
* **docs:** docs-check refuses a documented aart-cli command the parser does not accept ([fcfb9a8](https://github.com/M1F1/aart-cli/commit/fcfb9a80cc7d114c1e36595f026fc9aedbf99dbf))
* **tui:** Default lists the Settings values that cannot install the selection and points to Custom ([fcfb9a8](https://github.com/M1F1/aart-cli/commit/fcfb9a80cc7d114c1e36595f026fc9aedbf99dbf))


### Changed

* **ci:** repository variables that name a secret end in _SECRET_NAME ([fcfb9a8](https://github.com/M1F1/aart-cli/commit/fcfb9a80cc7d114c1e36595f026fc9aedbf99dbf))


### Documentation

* Default installs exactly what Settings says or names what does not fit ([fcfb9a8](https://github.com/M1F1/aart-cli/commit/fcfb9a80cc7d114c1e36595f026fc9aedbf99dbf))
* llms.txt points agents at aart-cli docs ([fcfb9a8](https://github.com/M1F1/aart-cli/commit/fcfb9a80cc7d114c1e36595f026fc9aedbf99dbf))
* one guide for maintaining a registry, and fewer documents restating the command reference ([fcfb9a8](https://github.com/M1F1/aart-cli/commit/fcfb9a80cc7d114c1e36595f026fc9aedbf99dbf))
* the Enterprise rollout, release sequence and walkthroughs describe 0.11 ([fcfb9a8](https://github.com/M1F1/aart-cli/commit/fcfb9a80cc7d114c1e36595f026fc9aedbf99dbf))

## [0.11.0](https://github.com/M1F1/aart-cli/compare/v0.10.0...v0.11.0) (2026-10-19)


### Added

* **author:** add an independent workspace and authoring TUI (Author Mode) ([0142db7](https://github.com/M1F1/aart-cli/commit/0142db7bbc20afb0c1aec946ff9df000e5072109))
* **cli:** consume, maintain and author replace the source, marketplace and registry command families ([0142db7](https://github.com/M1F1/aart-cli/commit/0142db7bbc20afb0c1aec946ff9df000e5072109))
* **config:** keep Registries and Upstream repositories in separate lists ([0142db7](https://github.com/M1F1/aart-cli/commit/0142db7bbc20afb0c1aec946ff9df000e5072109))
* **consume:** a consumer installs only from Registries; author repositories are Upstream repositories ([0142db7](https://github.com/M1F1/aart-cli/commit/0142db7bbc20afb0c1aec946ff9df000e5072109))
* **maintain:** candidate list shows the recorded Candidates ([0142db7](https://github.com/M1F1/aart-cli/commit/0142db7bbc20afb0c1aec946ff9df000e5072109))
* **marketplace:** keep complete artifact details under More info ([0142db7](https://github.com/M1F1/aart-cli/commit/0142db7bbc20afb0c1aec946ff9df000e5072109))
* **marketplace:** wrap complete labeled columns and scroll narrow views ([0142db7](https://github.com/M1F1/aart-cli/commit/0142db7bbc20afb0c1aec946ff9df000e5072109))
* **reset:** back up the AART state and start clean, with --restore ([0142db7](https://github.com/M1F1/aart-cli/commit/0142db7bbc20afb0c1aec946ff9df000e5072109))
* **tui:** name Upstream repositories and Registry by role ([0142db7](https://github.com/M1F1/aart-cli/commit/0142db7bbc20afb0c1aec946ff9df000e5072109))


### Fixed

* **mcp:** report unset credentials and configuration before smoke ([0142db7](https://github.com/M1F1/aart-cli/commit/0142db7bbc20afb0c1aec946ff9df000e5072109))
* **sources:** read a local author checkout as Git would commit it ([0142db7](https://github.com/M1F1/aart-cli/commit/0142db7bbc20afb0c1aec946ff9df000e5072109))


### Documentation

* explain role commands, Author Mode and inline Marketplace details ([0142db7](https://github.com/M1F1/aart-cli/commit/0142db7bbc20afb0c1aec946ff9df000e5072109))

## [0.10.0](https://github.com/M1F1/aart-cli/compare/v0.9.0...v0.10.0) (2026-10-17)


### Added

* **author:** author check judges a Collection instead of skipping it (CP-31 step 4) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))
* **author:** author init --kind collection writes a versionless Collection (CP-31 step 3) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))
* **install:** a Collection installs as one artifact on 05 and 07a (CP-31 step 7) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))
* **install:** choose the Default or Custom path after Install (CP-31 step 10) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))
* **installed:** an installed Collection is one row with its members under it, and uninstalls as one (CP-31 step 9) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))
* **marketplace:** Marketplace and Installed rows are a column grid (CP-31 steps 11–12) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))
* **marketplace:** the configured Marketplace offers approved Collections (CP-31 step 6) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))
* **registry:** a Collection Candidate is approved from the TUI and registry promote (CP-31 step 5, part 2) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))
* **registry:** promotion publishes a Collection and the Registry reads it back (CP-31 step 5, part 1) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))
* **registry:** the Registry assigns every version; manifests carry none (CP-31 step 2) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))
* **registry:** the Registry owns Collections and bumps them with their members (CP-31 steps 17–19) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))


### Changed

* **registry:** remove the vendor family; adoption by manifest is the only way in (CP-31 step 14) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))
* **registry:** the content mode is RegistryContentMode, self-contained or pinned-reference (CP-31 step 13) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))


### Documentation

* **spec:** §173, Collections end to end and Registry-owned versions (CP-31 step 1) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))
* **spec:** the Registry owns Collections and bumps them with their members (D-430) ([41d7034](https://github.com/M1F1/aart-cli/commit/41d7034583903300727f83af279a5357e362b250))

## [0.9.0](https://github.com/M1F1/aart-cli/compare/v0.8.0...v0.9.0) (2026-10-16)


### Added

* **harness:** Tabnine installs Skills, memory, hooks and MCP at user scope under ~/.tabnine/agent ([de9ac39](https://github.com/M1F1/aart-cli/commit/de9ac3948c2eb62aae863ecf1c2aa0a7303e8e5f))
* **inputs:** a skipped input is stored as AART_NOT_SET and blocks nothing ([de9ac39](https://github.com/M1F1/aart-cli/commit/de9ac3948c2eb62aae863ecf1c2aa0a7303e8e5f))
* **install:** one transaction installs every artifact, harness and scope pair, writing secrets through stdin without prompting ([de9ac39](https://github.com/M1F1/aart-cli/commit/de9ac3948c2eb62aae863ecf1c2aa0a7303e8e5f))
* **tui:** ask each configuration input once per artifact and copy it into every installation, with Set later first ([de9ac39](https://github.com/M1F1/aart-cli/commit/de9ac3948c2eb62aae863ecf1c2aa0a7303e8e5f))
* **tui:** choose a scope per artifact and harness pair, starting on the Settings default ([de9ac39](https://github.com/M1F1/aart-cli/commit/de9ac3948c2eb62aae863ecf1c2aa0a7303e8e5f))
* **tui:** choose harnesses per artifact on a matrix screen, with an "All artifacts" row ([de9ac39](https://github.com/M1F1/aart-cli/commit/de9ac3948c2eb62aae863ecf1c2aa0a7303e8e5f))
* **tui:** enter each secret once per artifact before Ready, through a hidden prompt ([de9ac39](https://github.com/M1F1/aart-cli/commit/de9ac3948c2eb62aae863ecf1c2aa0a7303e8e5f))
* **tui:** Ready lists the AART_NOT_SET placeholders, and Doctor, Installed and Credentials and variables warn about them without reading secrets ([de9ac39](https://github.com/M1F1/aart-cli/commit/de9ac3948c2eb62aae863ecf1c2aa0a7303e8e5f))


### Fixed

* **tui:** give each Artifact Details statement its own block and name only eligible harnesses ([de9ac39](https://github.com/M1F1/aart-cli/commit/de9ac3948c2eb62aae863ecf1c2aa0a7303e8e5f))
* **tui:** leave the Undo explanation on Success to More info and the receipt ([de9ac39](https://github.com/M1F1/aart-cli/commit/de9ac3948c2eb62aae863ecf1c2aa0a7303e8e5f))


### Changed

* **tui:** name presentation profiles LESS_INFO and MORE_INFO ([de9ac39](https://github.com/M1F1/aart-cli/commit/de9ac3948c2eb62aae863ecf1c2aa0a7303e8e5f))


### Documentation

* **spec:** specify the per-artifact install flow with optional inputs (§172) ([de9ac39](https://github.com/M1F1/aart-cli/commit/de9ac3948c2eb62aae863ecf1c2aa0a7303e8e5f))

## [0.8.0](https://github.com/M1F1/aart-cli/compare/v0.7.0...v0.8.0) (2026-10-16)


### Added

* **authoring:** refuse inputs on a plugin artifact, because its harness imports the module and AART has nothing to hand a value to ([d68d74d](https://github.com/M1F1/aart-cli/commit/d68d74d13da43f5c41c63ea07da30e3d50eaf4c1))
* **plugin:** install OpenCode plugins as a vendored artifact kind, registered in opencode.json's plugin list at high-risk-execution risk ([d68d74d](https://github.com/M1F1/aart-cli/commit/d68d74d13da43f5c41c63ea07da30e3d50eaf4c1))


### Fixed

* **authoring:** a payload glob that reaches a directory selects the files under it ([d68d74d](https://github.com/M1F1/aart-cli/commit/d68d74d13da43f5c41c63ea07da30e3d50eaf4c1))
* **registry:** root-anchor every Registry .gitignore entry, so a vendored payload's own .opencode/ or build/ directory is kept ([d68d74d](https://github.com/M1F1/aart-cli/commit/d68d74d13da43f5c41c63ea07da30e3d50eaf4c1))
* **setup:** count an installed plugin's settings entry as setup evidence instead of reporting no effect ([d68d74d](https://github.com/M1F1/aart-cli/commit/d68d74d13da43f5c41c63ea07da30e3d50eaf4c1))


### Documentation

* **spec:** add OpenCode plugin artifacts as a vendored, high-risk kind (§171) ([d68d74d](https://github.com/M1F1/aart-cli/commit/d68d74d13da43f5c41c63ea07da30e3d50eaf4c1))


### Packaging

* **dev:** enforce module boundaries with tach as a quality gate, with circular dependencies forbidden ([d68d74d](https://github.com/M1F1/aart-cli/commit/d68d74d13da43f5c41c63ea07da30e3d50eaf4c1))

## [0.7.0](https://github.com/M1F1/aart-cli/compare/v0.6.0...v0.7.0) (2026-10-15)


### Added

* **maintainer:** remove an authoring Source from Maintainer Sources behind its own review, and add it again from Add Source ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** fold Remediation into Ready, the one final review, which lists the material changes AART will make ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** rename Maintainer Mode and Maintainer Dashboard to Registry Maintainer Mode and Registry Maintainer Dashboard, and screen 46 to Registry Workspace ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** show on each Marketplace row which harnesses already have that artifact installed ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** show only what the reader acts on in Fast, and name [v] More info / Less info ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** test one or several installed MCPs from Installed and Installed Artifact Details ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** tick several installations on Installed and uninstall them in one reviewed removal ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))


### Fixed

* **maintainer:** promote a new version into a Registry connected by its local path instead of refusing it as not configured ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **maintainer:** run Source Sync against the only connected Registry when none is the default instead of refusing it ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **maintainer:** say why a registry's approved state did not read instead of calling it not synchronized yet ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **mcp:** say whether an installed MCP declares no smoke_test or one with a key this version no longer accepts ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **registry:** list, read and disconnect a local Registry on Registries and Registry Maintainer like a Git one ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **registry:** make registry promote run and state each Candidate's validation and policy evidence instead of taking digests on the command line ([#62](https://github.com/M1F1/aart-cli/issues/62)) ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** after the configuration form, go on to Ready instead of asking for the harness again ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** give each list item one dash, and leave a heading over its list unmarked ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** name each change AART will make once, without impact lines repeating the list ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** open Doctor when one artifact is installed into two harnesses ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** report a defect in a running screen instead of restarting in the text terminal ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** return to Installed after an uninstall's receipt instead of reopening the same receipt ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** separate each configuration field with a blank line and drop the credential and storage text under the form ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** separate the credential briefing's sentences with blank lines when the TUI hands the terminal to the provider ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** show a Marketplace row as the offer alone, with its description under Verbose instead of cut off on the row ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** show why the text terminal took over, and where in the package a defect was raised ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** start each list item lower-case, separate items with a blank line, and wrap long lines instead of cutting them ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))
* **tui:** stop restating the ticked harnesses on the harness choice, and part statements on Installing, the MCP test and the Dashboard with blank lines ([4c970c3](https://github.com/M1F1/aart-cli/commit/4c970c31b149da0f5b6058bcdf06dc85d3ef0e95))

## [0.6.0](https://github.com/M1F1/aart-cli/compare/v0.5.0...v0.6.0) (2026-10-14)


### Added

* **mcp:** verify an installed MCP in two stages, installation configuration and MCP startup and protocol; a smoke_test block takes exactly tool, read_only, arguments and timeout_seconds ([5c9416d](https://github.com/M1F1/aart-cli/commit/5c9416dcbefaddb761433545fb791b7db0822dc2))
* **tui:** offer "Test installed MCPs" on Success after an install that made MCP installations; the test runs only when confirmed and never changes the installation ([5c9416d](https://github.com/M1F1/aart-cli/commit/5c9416dcbefaddb761433545fb791b7db0822dc2))


### Fixed

* **mcp:** accept JSON Schema annotations such as description and default in a server's tool schema ([5c9416d](https://github.com/M1F1/aart-cli/commit/5c9416dcbefaddb761433545fb791b7db0822dc2))
* **mcp:** start an installed launcher with the harness it belongs to ([5c9416d](https://github.com/M1F1/aart-cli/commit/5c9416dcbefaddb761433545fb791b7db0822dc2))
* **tui:** choose the harness before any installation input is asked ([5c9416d](https://github.com/M1F1/aart-cli/commit/5c9416dcbefaddb761433545fb791b7db0822dc2))
* **tui:** show one row per installation in User Variables and Credentials ([5c9416d](https://github.com/M1F1/aart-cli/commit/5c9416dcbefaddb761433545fb791b7db0822dc2))
* **tui:** treat a local Registry checkout as a Registry on the maintainer screens ([5c9416d](https://github.com/M1F1/aart-cli/commit/5c9416dcbefaddb761433545fb791b7db0822dc2))


### Changed

* **mcp:** remove the harness route, which was mcp test --prompt, mcp test --report and mcp report, together with the expect and reaches_service smoke_test keys ([5c9416d](https://github.com/M1F1/aart-cli/commit/5c9416dcbefaddb761433545fb791b7db0822dc2))


### Documentation

* describe the two smoke stages and the test after installation in the authoring and consumer guides ([5c9416d](https://github.com/M1F1/aart-cli/commit/5c9416dcbefaddb761433545fb791b7db0822dc2))

## [0.5.0](https://github.com/M1F1/aart-cli/compare/v0.4.1...v0.5.0) (2026-09-21)


### Added

* **config:** a release may bake one default Registry, so a first run starts connected ([38ed446](https://github.com/M1F1/aart-cli/commit/38ed4469ff68dae0a307e27792f87daf8056093b))


### Fixed

* **config:** a Git location carrying surrounding whitespace is refused on every interpreter ([38ed446](https://github.com/M1F1/aart-cli/commit/38ed4469ff68dae0a307e27792f87daf8056093b))

## [0.4.1](https://github.com/M1F1/aart-cli/compare/v0.4.0...v0.4.1) (2026-09-20)


### Fixed

* **docs:** the documented download names the repository it downloads from ([6e9f466](https://github.com/M1F1/aart-cli/commit/6e9f4660605ad552f2fb5f2ad9db162fc7f8f7df))
* **release:** run the console script by the name the wheel installs ([6e9f466](https://github.com/M1F1/aart-cli/commit/6e9f4660605ad552f2fb5f2ad9db162fc7f8f7df))


### Documentation

* **readme:** lead with the authenticated install and the TUI, say what you need as a list, and describe Marketplace as the view across one or several registries ([6e9f466](https://github.com/M1F1/aart-cli/commit/6e9f4660605ad552f2fb5f2ad9db162fc7f8f7df))

## [0.4.0](https://github.com/M1F1/aart-cli/compare/v0.3.0...v0.4.0) (2026-09-20)


### Added

* **authoring:** `aart-cli author check` answers with the parser and the compile rather than a lint ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **authoring:** `aart-cli author init` writes a full-surface workspace for guideline, hook, mcp, memory and skill ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **identity:** each installation owns its harness-visible name, credential address, configuration and runtime, and a collision is refused before anything is written ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **inputs:** every target collects its own configuration and credentials; nothing is shared or prefilled across installations ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **installed:** one row, one focus and one lookup address exactly one installation ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **mcp:** verify installed MCPs from the CLI over configuration, protocol, expectation and external-service stages, with an operator-run harness prompt and an attested report ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **paths:** one portable application home under `~/.aart-cli` or `AART_CLI_HOME` ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **protocol:** a deterministic AART YAML emitter, written as the parser's inverse ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **registry:** Registry Maintainer shows publication readiness and can push its validated local snapshot, never the default branch ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **registry:** review branches are named after the action that produced the commit ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **sources:** a Registry repository on this disk is a Registry, read one committed branch at a time ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))


### Fixed

* **authoring:** the smoke hint names a command the parser accepts ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **registry:** refuse to mix the two registry representations ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **registry:** stop shipping the maintainer's repository as a default ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))


### Changed

* **mcp:** the harness leg is operator-run -- AART composes a prompt and grades a report instead of driving a CLI ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **naming:** one command and one import package, with no second name anywhere the filesystem can see ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))
* **registry:** remove `registry scaffold` and the retired representation's schema, fixtures and branches ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))


### Documentation

* **readme:** open with the route a new user runs, say what AART is, and link the detail rather than inlining it ([12c83e8](https://github.com/M1F1/aart-cli/commit/12c83e8ffe86f8dee4796b7fa10b6c99f8d38201))

## [0.3.0](https://github.com/M1F1/aart-cli/compare/v0.2.0...v0.3.0) (2026-09-18)


### Added

* **registry:** let the git arm authenticate to a private AART copy ([3fa5ebb](https://github.com/M1F1/aart-cli/commit/3fa5ebbd903b818440cb1243082618bb461fe32e))


### Fixed

* **registry:** refuse to mix the two registry representations ([3fa5ebb](https://github.com/M1F1/aart-cli/commit/3fa5ebbd903b818440cb1243082618bb461fe32e))
* **registry:** run the registry's AART step under a POSIX shell ([3fa5ebb](https://github.com/M1F1/aart-cli/commit/3fa5ebbd903b818440cb1243082618bb461fe32e))
* **registry:** trust the workspace before the gates read it ([3fa5ebb](https://github.com/M1F1/aart-cli/commit/3fa5ebbd903b818440cb1243082618bb461fe32e))

## [0.2.0](https://github.com/M1F1/aart-cli/compare/v0.1.2...v0.2.0) (2026-09-17)


### Added

* **details:** name the exact paths an installation owns ([04241e8](https://github.com/M1F1/aart-cli/commit/04241e8917d534aab6b3c2f2357edbadf56df908))
* **install:** let one installation choose its scope without changing the preference ([04241e8](https://github.com/M1F1/aart-cli/commit/04241e8917d534aab6b3c2f2357edbadf56df908))
* **install:** let one installation choose pip or uv without changing the preference ([04241e8](https://github.com/M1F1/aart-cli/commit/04241e8917d534aab6b3c2f2357edbadf56df908))
* **install:** let the review screen choose where an installation lands ([04241e8](https://github.com/M1F1/aart-cli/commit/04241e8917d534aab6b3c2f2357edbadf56df908))
* **reporting:** withdraw GitHub-issue usage reports and the registry dashboard ([04241e8](https://github.com/M1F1/aart-cli/commit/04241e8917d534aab6b3c2f2357edbadf56df908))


### Fixed

* **ci:** validate PR titles early and assemble fake tokens at runtime ([04241e8](https://github.com/M1F1/aart-cli/commit/04241e8917d534aab6b3c2f2357edbadf56df908))
* **inputs:** draw screen 22a's two sections as two ([04241e8](https://github.com/M1F1/aart-cli/commit/04241e8917d534aab6b3c2f2357edbadf56df908))
* **inputs:** part one artifact's inputs from the next on screen 22 ([04241e8](https://github.com/M1F1/aart-cli/commit/04241e8917d534aab6b3c2f2357edbadf56df908))
* **maintainer:** count Candidates by whether anyone can still act on them ([04241e8](https://github.com/M1F1/aart-cli/commit/04241e8917d534aab6b3c2f2357edbadf56df908))
* **marketplace:** lead a row with installation state and harnesses, not prose ([04241e8](https://github.com/M1F1/aart-cli/commit/04241e8917d534aab6b3c2f2357edbadf56df908))


### Documentation

* **install:** install a release wheel by copying its link ([04241e8](https://github.com/M1F1/aart-cli/commit/04241e8917d534aab6b3c2f2357edbadf56df908))

## [0.1.2](https://github.com/M1F1/aart-cli/compare/v0.1.1...v0.1.2) (2026-09-17)


### Fixed

* **install:** name one Python backend per dependency contract in a review ([ba443a6](https://github.com/M1F1/aart-cli/commit/ba443a6596e0cc8b5e909ddf3683176b7ffc2dda))
* **install:** say which step of an installation is running ([ba443a6](https://github.com/M1F1/aart-cli/commit/ba443a6596e0cc8b5e909ddf3683176b7ffc2dda))
* **maintainer:** keep the local state loadable when one Source's history is stale ([ba443a6](https://github.com/M1F1/aart-cli/commit/ba443a6596e0cc8b5e909ddf3683176b7ffc2dda))
* **maintainer:** name the repair for a stale Candidate history and let Sync perform it ([ba443a6](https://github.com/M1F1/aart-cli/commit/ba443a6596e0cc8b5e909ddf3683176b7ffc2dda))
* **maintainer:** pin a Source revision only once its Candidates are reconciled ([ba443a6](https://github.com/M1F1/aart-cli/commit/ba443a6596e0cc8b5e909ddf3683176b7ffc2dda))
* **requirements:** let an executable requirement name the file it really is ([ba443a6](https://github.com/M1F1/aart-cli/commit/ba443a6596e0cc8b5e909ddf3683176b7ffc2dda))
* **review:** count what each change is, not which effect kind carries it ([ba443a6](https://github.com/M1F1/aart-cli/commit/ba443a6596e0cc8b5e909ddf3683176b7ffc2dda))


### Documentation

* **cp-24:** record the field reports, the decisions and the manual checks ([ba443a6](https://github.com/M1F1/aart-cli/commit/ba443a6596e0cc8b5e909ddf3683176b7ffc2dda))

## [0.1.1](https://github.com/M1F1/aart-cli/compare/v0.1.0...v0.1.1) (2026-09-15)


### Fixed

* **release:** install the build tools before the release run builds ([#5](https://github.com/M1F1/aart-cli/issues/5)) ([7545869](https://github.com/M1F1/aart-cli/commit/75458691ca05ca4d135a23c8bbe2b868006690d8))

## [0.1.0](https://github.com/M1F1/aart-cli/compare/v0.0.1...v0.1.0) (2026-09-15)


### Added

* **authoring:** compile explicit aart.yaml and aart.json manifests that declare an artifact's payload, inputs, dependencies and setup ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **ci:** give generated registries an aggregate quality gate ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **credentials:** keep credential references apart from values, explain each credential where it is asked for, and set absent ones from the TUI ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **doctor:** report offline readiness, ignored configuration, credential health and the audit trail, and apply one reviewed repair ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **install:** deliver Skills, memory files, hooks and MCP servers where Claude, Codex and OpenCode read them ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **install:** install, update and remove artifacts through canonical transactions whose receipts record what was installed, why, and from which object ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **install:** keep configuration per harness beside the artifact and edit it after installation ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **marketplace:** resolve selections and plan an installation from immutable environment facts into one reviewed plan ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **registry:** adopt artifacts from repositories that are not a Source and check them against their upstream ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **registry:** promote Candidates into an approved Registry snapshot, singly or in bulk, as one reviewed transaction ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **runtime:** give each Python artifact an environment it owns and start installed artifacts without AART ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **setup:** run an artifact's declared setup and keep the effects of a failed or stopped run inspectable ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **sources:** admit registry and authoring repositories as Sources and keep the last-known-good snapshot installable when a sync is refused ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **tui:** add maintainer mode for Sources, Candidates, validation, policy, promotion, registry initialization, rebuild and publication to a review branch ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **tui:** add the consumer application for the Marketplace, install review, installed artifacts, Registries and settings ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))


### Fixed

* **registry:** rebind approved versions to each promotion snapshot and maintain the registry a promotion writes ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))
* **release:** tag as vX.Y.Z and stop rewriting versions into the README ([#3](https://github.com/M1F1/aart-cli/issues/3)) ([8e3bd1b](https://github.com/M1F1/aart-cli/commit/8e3bd1bbe6dfa36200eb071b4147c5630816c0e4))
* **tui:** draw every screen on one frame with cursor rows, a contextual key legend and detail behind Verbose ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))


### Changed

* **tui:** remove the legacy curses and text wizard shells ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))


### Documentation

* **ci:** add a walkthrough for rolling AART and a company registry out on GitHub Enterprise Server ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))


### Packaging

* adopt Release Please so versions and the CHANGELOG come from Conventional Commit titles ([5d21a26](https://github.com/M1F1/aart-cli/commit/5d21a26c65ba09139a4c2bd2227b8189a5749ea9))

## Changelog

All notable AART changes are documented here. The project follows semantic versioning for the
executable; protocol, schema, artifact, importer, profile, and registry versions remain independent.

Release Please writes this file from the Conventional Commit titles that reach `main`, and inserts
each new release below this paragraph.
