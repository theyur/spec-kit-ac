# Changelog

All notable changes to spec-kit-ac are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/). After a release, `master` carries the next `.dev0`
version and an `## [Unreleased]` section until the next release.

## [Unreleased]

## [0.1.9] - 2026-12-28

### Fixed

- The guard denies the main agent a `Grep` glob with a `\` in an excluded part (`*.cs !tests\App.AcceptanceTests\**`),
  with a hint to write `/` (#50). ripgrep reads the `\` as an escape, so such an exclusion matched nothing and the
  search read the step definitions it meant to leave out.

### Upgrade

- Run `speckit-ac upgrade` to get the new guard. An exclusion with a `\` is denied for every folder, also outside the
  AC project (`!src\obj\**`): write `!src/obj/**`.

## [0.1.8] - 2026-12-28

### Fixed

- `/speckit-ac-critic features` tells the critic not to read `research.md`, `data-model.md`, `contracts/` and
  `tasks.md` either, as stage `ac` already did. They exist when the features are translated again after
  `/speckit-plan`, and could sway a review that must judge against the acceptance criteria and the spec alone.

## [0.1.7] - 2026-12-19

### Changed

- `speckit-ac --help` explains the `--version` option.

### Fixed

- A simple `Grep` glob that names a file or folder without a wildcard and then excludes the AC folder
  (`Program.cs !tests/App.AcceptanceTests/**`, also with a comma or with `\` separators) is allowed. The guard
  also read the whole glob as one path, so it took the excluded folder for a search root and denied the search.
  A simple `Grep` glob is now judged by its parts only, as Claude Code splits it; a `Glob` pattern and a `Grep`
  glob that is not simple still count as a whole too. (Correction: with `\` separators the search was allowed, but
  ripgrep excluded nothing; denied since 0.1.9, #50.)
- A `\` inside a folder name in a `Glob` pattern or `Grep` glob no longer hides `StepDefinitions`, `Support` or the
  AC folder from the main agent's by-name rule (`**/Step\Definitions/*.cs`, `**/S\upport/*.cs`, also `**\Step\Definitions/*.cs`
  and absolute patterns). ripgrep reads such a `\` as an escape, while the guard folded it to `/`. A `\` is now read
  as a separator, as ripgrep reads it on Windows, as an escape, and as Claude Code splits an absolute pattern; the
  search is denied if any reading reaches those folders. A `\` right before `{`, `}`, `,` or whitespace, or a `\` in
  a pattern with a `[...]` class, is denied with a hint to write `/` as the separator.

## [0.1.6] - 2026-12-07

### Fixed

- The guard denies the main agent a `Glob` pattern or `Grep` glob that picks the step definitions by name below
  any folder: one with a `StepDefinitions` or `Support` segment anywhere, also after a wildcard or in a brace
  expansion (`**/StepDefinitions/*.cs`, `*/Support/*.cs`, `**/{StepDefinitions,x}/**`, case ignored), or with the AC
  folder's name followed by a wildcard (`**/App.AcceptanceTests/**`). Run from the repo root, such a search never
  named the AC folder, so it listed or read the hidden step definitions. A pattern like that over another
  project's `Support/` folder is now denied too: give that folder as the `path` instead.
- A negated part of a `Grep` glob (`!tests/App.AcceptanceTests/**`) no longer counts as a search root, so
  excluding the AC folder from a search is allowed. This holds only for a simple glob (no `[`, `]`, `{`, `}` or
  non-ASCII whitespace); in any other glob each part counts as positive, so a glob that Claude Code splits
  differently cannot hide a positive part behind a `!`.

## [0.1.5] - 2026-12-04

### Added

- The critic's model and effort are chosen at `/speckit-ac-init`: Fable / high (default), another model and
  effort, or the main agent's model. The answer is stored in the new optional `critic` key of
  `.workflow/config.json`, and `/speckit-ac-critic` reads it. Its finish report names the critic.
- Existing configs have no `critic` key and keep Fable / high. Run `speckit-ac upgrade` to get the new command
  text; to change the critic, edit the config in an editor outside Claude Code (a broken
  config blocks every tool call) and run `/speckit-ac-init` to verify.
- `/speckit-ac-tests-analyze full` runs every feature's AC tests. It combines with a feature and with
  `--current`, for example `/speckit-ac-tests-analyze 003 full`.
- New optional config key `acTestFilter`, written by `/speckit-ac-init` for the framework and runner: for
  example `--filter Category={tag}`, or `--filter-trait Category={tag}` for xUnit v3 on Microsoft.Testing.Platform
  (docs/CONFIG.md). Init check [8] runs the filtered command and fails if it selects another feature's tests or
  none of the feature's own.
- `ac_scope.py` decides each analyze run's scope, records it in the analyze folder (`ac-scope.json`), and names
  the feature's last full run. Every tests-analyze report ends with that line, and warns when there has been no
  full run since the latest writer run.
- `speckit-ac doctor` warns when the config has no `acTestFilter`.

### Changed

- `/speckit-ac-tests-analyze` runs only the current feature's tests by default. It runs every feature's
  instead when the config has no `acTestFilter`, or when a writer report since the last full run lists
  cross-feature changes. A current run warns when the feature's spec names another feature, because a `SUPERSEDED` result shows up only in a full
  run.
- `ac-results.md` starts with `Scope:` and `Date:` lines. In a current-feature run its regression section says
  "not run" instead of zero counts. `summarize_trx.py` fails a current-feature run that holds another feature's
  results, and a `--scope` that differs from the one recorded in `ac-scope.json`.
- The guard now hides the step definitions and `Support/` of every folder named like the AC project folder (a
  clone, a worktree, or the main checkout seen from a worktree) from the main agent's searches and paths. This
  also covers a search with no `path`, which runs in the current folder, and a `Glob` pattern or `Grep` glob that
  leads into such a folder. Main-agent searches inside such a folder that were allowed before are now blocked,
  for example `Glob tests/<ac>/*.csproj` from the repo root, or a `Grep` without a `path` from inside the AC
  folder. A non-string `path`, `pattern` or `glob` of `Grep`/`Glob` now blocks the call.

### Upgrade

- Run `speckit-ac upgrade` to get the new command text and scripts. Until the config has `acTestFilter`, every
  analyze run stays full, as before. To get the short loop, add the key for your framework and runner from
  docs/CONFIG.md, editing the config outside Claude Code (a broken config blocks every tool call). Then run
  `/speckit-ac-init`: check [8] proves the filter.
- `ac-results.md` files written before the upgrade have no `Scope:` line; `ac_scope.py last-full` counts them as
  full runs, because every run was full then.

## [0.1.4] - 2026-11-16

### Fixed

- The raw test results `specs/*/ac/runs/**/ac-results.trx` are git-ignored. A TRX file holds the user's login, the
  machine name and local paths; only the cleaned `ac-results.md` is a run record (#19).
- `ac-results.md` holds no absolute local path any more (#18):
  - paths below the project root (a worktree included) are written repo-relative, for example
    `tests/App.AcceptanceTests/StepDefinitions/…:line 42`;
  - every other Windows drive or UNC path becomes `[external path]`. That covers the user profile, the NuGet
    cache, SDK folders and a network share.
- The test writer and the judge can read and search only the API listings in `<refsDir>/api/`. They can no longer
  Grep the reference DLLs beside them, which confirmed guessed type names (#17).
- `speckit-ac doctor` advises `speckit-ac upgrade` for a missing `.gitignore` / `.gitattributes` block. Re-running
  `/speckit-ac-init` only verifies, so the old advice did not help.
- `export_refs.py` no longer fails on members that reference assemblies keep even without `InternalsVisibleTo`:
  `internal virtual` and `internal abstract` members, internal members of a public interface, and a public
  struct's `internal` and `private` fields. The listing drops them.
- `/speckit-ac-init` copies the implicit `Microsoft.AspNetCore.App` framework reference of a Web SDK surface into the
  AC project. Before, the writer's ref-mode build failed with CS0012 as soon as a step used an ASP.NET Core type.

### Changed

- `speckit-ac upgrade` refreshes the managed blocks in `.gitignore` and `.gitattributes` when
  `.workflow/config.json` exists. Only the text between the markers changes. `doctor` warns when a block is out of
  date.
- An AC surface project may use `InternalsVisibleTo` for its own unit tests (#15). `/speckit-ac-init` shows it as
  information instead of stopping. `export_refs.py`:
  - writes into the API listing only the members that code outside the assembly can use (public, protected,
    protected internal). Internal, private and private protected members and accessors go, with their
    attributes and bodies, and so do the `[assembly: InternalsVisibleTo(...)]` lines;
  - fails when a friend assembly is the AC project's own assembly (its `AssemblyName`, any case, any public key);
  - fails when anything hidden is still left after the filter, or when the friend lines can't be read;
  - removes the refs folder after any failure once it has started, so no unchecked DLL is left for the ref-mode
    build.

  The testability text that init offers for the constitution now reads "`InternalsVisibleTo` never names the AC
  assembly".
- An `Exe` project (a worker service, a web API) may be the AC surface, chosen by hand, for a product that is one
  host project (#16). `/speckit-ac-init` still proposes only libraries:
  - detection lists the `Exe` projects as `hostProjects`;
  - with no library it always asks which host to use, and with neither it stops;
  - the summary marks a chosen host as "host (`Exe`)";
  - it asks for the target framework again when the chosen projects need a higher one than proposed.

### Known limits of the path cleaning

- POSIX paths other than the project root stay as they are; most are routes (`/api/users/42`). So do MSYS forms
  such as `/c/Users/…`.
- An external path hides up to its last separator on the line. Words between two such paths can be hidden too,
  while words after the last separator stay. For example, `C:\Users\First Last` keeps `Last`, and a file name
  with a space keeps its tail. The same goes for a path with mixed separators, a path with an unclosed quote, and
  a drive path glued to a word (`dirC:\…`).
- JSON-escaped UNC paths (`\\\\server\\share`) and long-path UNC forms (`\\?\UNC\…`) are not recognised.
- A sibling folder whose name is the root plus a space (`repo 2`) gives `. 2\…`.

### Known limits of the API listing

- With `InternalsVisibleTo`, internal member names (no bodies) stay in the reference DLLs. Only the compiler
  reads those; the writer and the judge cannot. A guessed internal name gives CS0122 rather than CS0117, which
  tells the writer that the name exists. The same was already true of internal types.
- A public type that implements an internal interface still names it, in its base list and in its explicit
  implementations (`void IInner.M()`). That holds with or without `InternalsVisibleTo`.
- A DLL that mentions `InternalsVisibleToAttribute` without granting any friend fails the export with "shows no
  friend line". This happens, for example, when a public API uses the attribute type. The check is a byte
  search, not a metadata read, so it fails closed rather than trusting a listing that may have lost its friend
  lines.

### Known limits of an `Exe` surface

- `WinExe` projects (WPF, WinForms) are not offered; they need a `-windows` target framework in the AC project.
- In normal mode the AC project's output also gets the host's `appsettings*.json`, so a test that builds the host
  reads the product's configuration.

### Upgrade

- Run `speckit-ac upgrade` in existing installs. It adds the TRX line to the `.gitignore` block.
  - It stops before any change, and names the file, when `.gitignore` or `.gitattributes` is not UTF-8 or holds
    a broken block.
- Init writes the AC project once, so an existing AC project with a Web SDK surface does not get the framework
  reference: add `<FrameworkReference Include="Microsoft.AspNetCore.App" />` to it by hand if its steps need ASP.NET
  Core types.
- Untrack TRX files that are already committed with `git rm --cached -- "specs/*/ac-results.trx"`, then commit.
  Git history keeps them.
- `ac-results.md` files written before the upgrade are not rewritten.

## [0.1.3] - 2026-11-14

### Fixed

- `export_refs.py` no longer reads a multi-line string literal (verbatim `@"…"`, raw `"""…"""`) or a multi-line
  `/* … */` comment as logic. A keyword such as `return` or `if (` on a later line of one used to fail the logic
  check with "the listing contains logic, not only stubs" (#9).
- The `/speckit-ac-*` skills show their argument hint in Claude Code's autocomplete again. spec-kit drops
  `argument-hint` when it renders the skills; install and upgrade now copy it from each command (#10).
  `speckit-ac doctor` warns when a skill lacks it.

### Changed

- `/speckit-ac-critic`: the critic sub-agent replies with the full pass summary (verdict, counts, one line per
  MAJOR and MINOR note), so its own window shows the findings even when the host collapses the main agent's
  mid-turn text (#11).

### Upgrade

- Run `speckit-ac upgrade` in existing installs to get the argument hints and the new critic reply.

## [0.1.2] - 2026-11-12

### Fixed

- `export_refs.py` no longer reports return-value attributes such as `[return: NotNullIfNotNull("name")]` as
  logic in a reference-assembly listing. Any nullability contract on a return value used to fail the export.
- `export_refs.py` ignores keywords inside string and char literals and comments, for example a public
  `const string` that contains "return".

### Changed

- `export_refs.py` (the start of `/speckit-ac-translate` phase 2 and `/speckit-ac-tests-write`) first checks
  that the AC project still references every package of the AC surface projects that is not implicit or
  `PrivateAssets=all`.
  - `/speckit-ac-init` adds these packages once. A package the surface gains later was missing in ref mode,
    which compiles against the reference assemblies only, so the writer's build failed (for example
    `ServiceCollection` not found).
  - The check fails before anything is built and prints the `dotnet add` line for each missing package. It
    never edits the AC project.
- `/speckit-ac-tests-write`: when the writer reports missing packages, the command names the next step: add
  them to the AC project, then run the command again without `fresh`.

**Upgrading:** a project whose AC surface gained packages after `/speckit-ac-init` now stops at
`export_refs.py` until the listed packages are added to the AC project.

## [0.1.1] - 2026-11-11

### Changed

- `/speckit-ac-critic` shows a pass summary after every pass, before it verifies anything: the verdict,
  the counts, and one line per MAJOR and MINOR note. Its finish report lists every note with its
  outcome (fixed, partly fixed, rejected with the reason, or open). Before, the user often saw only the
  verdict and the counts.

## [0.1.0] - 2026-11-10

First release. Tested on Windows with uv, PowerShell 7, spec-kit 1.0.2 (`--script ps`) and
interactive Claude Code; first used in a real project (Habit Tracker).

### Added

- `speckit-ac` CLI: `install`, `uninstall`, `upgrade` and `doctor`. It checks the prerequisites, adds
  the spec-kit extension `ac`, and deploys the Claude-side files:
  - the three AC agents;
  - the guard registration in `.claude/settings.json`;
  - human-only `speckit-ac-*` skills;
  - a marked `CLAUDE.md` block;
  - a hashed deploy manifest.

  An install followed by an uninstall leaves the project byte for byte as it was.
- `/speckit-ac-init`: once per project, it detects the solution, the test framework and the runner,
  and asks only what it can't detect. It writes `.workflow/config.json`, scaffolds the Reqnroll
  acceptance-test project (xUnit v2/v3, NUnit, MSTest on VSTest or Microsoft.Testing.Platform), and
  verifies the setup. `smoke` runs the live guard smoke test.
- `/speckit-ac-translate`: drafts and locks `acceptance.md` per feature, then translates it into
  tagged Reqnroll `.feature` files. Every acceptance item gets a scenario or is recorded as skipped.
- `/speckit-ac-tests-write`: writes step definitions in isolation, from the spec, the acceptance
  criteria and reference assemblies only.
- `/speckit-ac-tests-analyze`: runs the AC tests of every feature and judges each failure
  (`TRANSLATION_FAULT`, `TEST_FAULT`, `IMPLEMENTATION_FAULT`, `SPEC_AMBIGUITY`, `UNEXPRESSIBLE`,
  `SUPERSEDED`).
- `/speckit-ac-critic`: independent critic review of a spec, plan, tasks, acceptance criteria or
  feature files.
- A fail-closed `PreToolUse` guard that enforces the isolation:
  - per-role read and write rules;
  - fixed subagent prompts;
  - the active-run marker;
  - content-hash locks.
- An end-to-end sample with a planted implementation bug and a contradicting second feature
  (`tests/e2e/`).

[Unreleased]: https://github.com/theyur/spec-kit-ac/compare/v0.1.9...master
[0.1.9]: https://github.com/theyur/spec-kit-ac/compare/v0.1.8...v0.1.9
[0.1.8]: https://github.com/theyur/spec-kit-ac/compare/v0.1.7...v0.1.8
[0.1.7]: https://github.com/theyur/spec-kit-ac/compare/v0.1.6...v0.1.7
[0.1.6]: https://github.com/theyur/spec-kit-ac/compare/v0.1.5...v0.1.6
[0.1.5]: https://github.com/theyur/spec-kit-ac/releases/tag/v0.1.5
[0.1.4]: https://github.com/theyur/spec-kit-ac/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/theyur/spec-kit-ac/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/theyur/spec-kit-ac/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/theyur/spec-kit-ac/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/theyur/spec-kit-ac/releases/tag/v0.1.0
