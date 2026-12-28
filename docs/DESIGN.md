# spec-kit-ac — design decisions

**Status:** agreed with the user on 2026-11-07, before any code. This file is the source of truth for
*what* the package is. Change a decision only with the user's explicit agreement, and record it in
the "Decision log" at the end.

## 1. Purpose

A spec-kit extension for **.NET** projects that adds an isolated acceptance-test (AC) workflow:

1. Acceptance criteria are written **before** implementation, reviewed by a human, and **locked**.
2. An isolated subagent translates them into Reqnroll `.feature` files and never guesses.
3. The implementation is written normally (`/speckit-implement`), with its own unit tests.
4. An isolated subagent writes the step definitions **without seeing the implementation or the unit
   tests**. It sees only the spec inputs, the AC, golden samples, and the **public API** taken from
   reference assemblies (listed as C# stubs by `ilspycmd`).
5. The AC tests run against the real implementation. An isolated judge (also blind to the
   implementation) classifies every failure.

Isolation is enforced **technically** (a fail-closed `PreToolUse` guard, tool lists, fixed prompt
templates, deterministic scripts as the only channel, content-hash change checks, `omitClaudeMd`),
not only by instructions.

The original design and a working implementation exist for one project (CT):

- `docs/reference/WORKFLOW-SETUP-CT.md`: the original setup document. Sections 0–9 are the generic
  method; section 10 (CT's own choices) is not part of this copy, and CT specifics must **not** be copied.
- `<original project>\.claude\` (read-only source to port from): `hooks/guard.py`, `hooks/test_guard.py`,
  `scripts/*.py` (10 scripts), `agents/ac-*.md` (3), `skills/ac-*/SKILL.md` (3). About 1,400 lines,
  mostly config-driven already.
- `~\.claude\skills\speckit-critic\SKILL.md`: the critic skill to port.

## 2. What we may assume about a target project

**Only:** spec-kit is installed (`.specify/`, `specs/NNN-*/`, `.specify/memory/constitution.md`,
`.specify/feature.json`, `.specify/extensions.yml`), there is a `CLAUDE.md`, and the product is a
.NET solution (`.sln` or `.slnx`).

**Everything else varies** and is detected or asked once by `/speckit-ac-init`, then stored in
`.workflow/config.json`: AC-surface projects, test framework (xUnit v2/v3, NUnit, MSTest) and runner
(VSTest or Microsoft.Testing.Platform), Python command (`python3`, `python`, `py -3`,
`uv run --no-project python`), OS, existing hooks/settings, `InternalsVisibleTo`, extra spec inputs.
Never hard-code SPEC.md, ARCHITECTURE.md, CONTEXT.md or any other non-spec-kit file.

**v1.0 developer environment (fixed):** Windows + uv + PowerShell 7, with spec-kit initialised with
`--script ps` (`"script": "ps"` in `.specify/init-options.json`). The guard and scripts run via uv
(`uv run --no-project python -I`); no Python on PATH is required. Other OSes, spec-kit `sh`/`py`
scripts and PATH-Python detection are deferred; known traps are listed in
`docs/steps/01-platform-spike.results.md` (N1–N3 and the decision-4 follow-up).

## 3. AC source (option B)

- Per feature: `specs/NNN-x/acceptance.md`, Gherkin-like, written for humans. Items carry IDs and
  traceability: `AC-001 (FR-003; US1-AS2)`. Every value is a concrete literal.
- spec-kit's own `spec.md` scenarios stay abstract; `acceptance.md` makes them concrete.
- Lock group `sources` = `acceptance.md` + the feature's golden samples. The lock **also stores the
  hash of `spec.md`**: if `spec.md` changes after locking, later steps stop and ask the user to
  confirm the AC are still valid or to unlock / edit / relock.
- Coverage rule: every FR has at least one AC item; every spec scenario is covered or listed as
  "not testable through the API" with a reason.

## 4. Spec inputs for the AC subagents (per feature)

- Always: `specs/NNN/spec.md`, `.specify/memory/constitution.md`, `specs/NNN/acceptance.md`.
- Optional: extra project documents listed in config (asked at init; the main agent never adds them).
- Never: `plan.md`, `research.md`, `data-model.md`, `contracts/`, `tasks.md`, `CLAUDE.md`.
- Rules that live only in `CLAUDE.md` never reach the subagents. The draft phase flags them; init
  offers a testability section through `/speckit-constitution` (never edits the constitution itself).

## 5. Flow inside spec-kit

```
/speckit-specify → /speckit-clarify → (/speckit-ac-critic spec)
→ /speckit-ac-translate   phase 1: draft acceptance.md (+ coverage table) → (/speckit-ac-critic ac) → user review → lock sources
→ /speckit-ac-translate   phase 2: isolated translator → skip/fix/stop → (/speckit-ac-critic features) → approve → lock features
→ /speckit-plan → /speckit-tasks → /speckit-implement
→ /speckit-ac-tests-write → /speckit-ac-tests-analyze
```

After every step the agent reports and **stops**; it never starts the next step on its own.

## 6. Commands (skills) — spec-kit extension id `ac`

| Command | Skill | Notes |
|---|---|---|
| `speckit.ac.init` | `/speckit-ac-init` | Detect + ask, scaffold the AC project, write config, verify. Required once per project. |
| `speckit.ac.translate` | `/speckit-ac-translate` | Two phases (draft, translate), each ends with a stop. |
| `speckit.ac.tests-write` | `/speckit-ac-tests-write` | Per feature; passes the judge's feedback; `fresh` argument. |
| `speckit.ac.tests-analyze` | `/speckit-ac-tests-analyze` | The current feature's tests by default, `full` for every feature's; `--current` narrows the judge. |
| `speckit.ac.critic` | `/speckit-ac-critic` | Port of speckit-critic. Stages `spec`, `plan`, `tasks`, plus `ac` and `features`. Critic model and effort from the config, default Fable / high (§7). |

Optional hooks in `extension.yml` (offered, never auto-run): `after_clarify` → translate and critic;
`after_plan` / `after_tasks` → critic; `after_implement` → tests-write.

## 7. Critic AC stages

- `ac`: reviews `acceptance.md` before `sources` is locked. Reference material: `spec.md`,
  constitution, configured spec inputs only; **no code reading** (prompt rule; not enforceable by
  the guard, since the critic has main-agent permissions). Checks coverage, concreteness, consistency
  with the spec, boundary/edge-case discrimination. Normal revise loop (max 3 passes).
- `features`: compares each `.feature` scenario with its `acceptance.md` item before `features` is
  locked. **Report-only**: nobody may edit `.feature` files; findings go to the user (approve /
  re-translate / fix `acceptance.md`).
- Both stages forbid the critic the same solution artifacts: source code, unit tests, `plan.md`,
  `research.md`, `data-model.md`, `contracts/`, `tasks.md`, `CLAUDE.md` (prompt rule, as above).
- **Critic model** (step 17): the optional config key `critic` is `{"model", "effort"}` (Agent-tool
  aliases and effort levels) or `{"model": "inherit"}` (the main agent's model; nothing passed). Absent,
  or no config: Fable / high. `/speckit-ac-init` asks once in setup mode and always writes it; verify mode
  shows it; it changes by hand. The critic command reads it from the config; a model that is not
  available still stops the command, which never reviews in the critic's place.

## 8. Multi-feature model

- One AC project for all features, outside the solution file.
- Layout inside the AC project: `Features/F00N/`, `Samples/F00N/`, `StepDefinitions/F00N/`,
  `Support/F00N/`, `Support/Shared/`.
- Per-feature records: `specs/NNN-x/acceptance.md`, `specs/NNN-x/ac/{sources.lock,features.lock}`,
  `specs/NNN-x/ac/runs/{translate-NNN,run-NNN/analyze-K}/`.
- Tags: feature tag `@F00N` (added by the translator, enforced by `check_features.py`) plus `@AC-NNN`
  (unique within a feature). Reports key on `F00N/AC-NNN`. Every `acceptance.md` item has one scenario,
  or the translator lists it as an issue and the user skips it (`skipped.json`); `check_features.py`
  and `ac_lock.py lock features` enforce this.
- Reference assemblies + API listings: **one repo-level folder shared by all features**,
  `refsDir` in `.workflow/config.json` (default `artifacts/refs/`, git-ignored), regenerated by the
  export script at the start of translate and tests-write (as in CT).
- Writer binds with `[Scope(Tag = "F00N")]`; shared helpers only in `Support/Shared/`.
- Features are `specs/NNN-name` folders (sequential numbering only in v1.0); the tag is `F` + `NNN`.
- **Active run:** the run scripts (`new_run.py`, `new_analyze.py`) write `.workflow/active-run.json`
  (role, feature, run, analyze) right before a subagent starts. The guard pins every AC-role rule to
  that feature and run, and denies AC-role calls without a matching marker.
- Visibility: the translator sees only its own feature; the writer sees its own feature's spec and AC
  plus all AC project folders; the judge sees every feature's `spec.md` and `acceptance.md`.
- Writer may make **minimal compile fixes** in other features' step definitions after an API change,
  and must list each one in its report.
- `tests-analyze` runs only the current feature's tests by default, through the config's
  `acTestFilter` (per runner, written by init); `full` runs every feature's. It switches to `full` when the
  config has no filter or a writer report since the last full run lists cross-feature changes, and in a
  current run warns when the spec names another feature. `ac-results.md` records the scope; a current-feature run says "regression not run"
  and fails on any other feature's result. Every report names the feature's last full run and warns when
  there was none since the latest writer run. Results are grouped "current feature" vs "regression". A
  failed build reports only error counts and codes (original rule).
- Judge verdicts: `TRANSLATION_FAULT`, `TEST_FAULT`, `IMPLEMENTATION_FAULT`, `SPEC_AMBIGUITY`,
  `UNEXPRESSIBLE`, `INCONCLUSIVE`, and new **`SUPERSEDED`** (an earlier feature's AC conflicts with a
  later feature's `spec.md`; the judge reads the failing scenario's feature spec plus the current
  feature's spec).

## 9. Packaging and distribution

The project resumed releases with v0.1.6. The earlier freeze remains in the
[decision log](#decision-log).

- Own repository (this one). Habit Tracker (`<habit-tracker>`) is only
  the first consumer.
- A **native spec-kit extension** (`extension.yml`, id `ac`). spec-kit 1.0.2 facts checked on
  2026-11-07: command names must match `^speckit\.([a-z0-9-]+)\.([a-z0-9-]+)$`; the extension folder
  is copied to `.specify/extensions/<id>/`; `--dev` installs are recorded as `"source": "local"`;
  `--from` accepts only http(s) URLs; there are **no install/remove lifecycle hooks**.
- Therefore a **deploy step** handles the Claude-side files spec-kit doesn't know about: the three
  agents in `.claude/agents/`, the guard registration in `.claude/settings.json` (merged, added last,
  `onFailure: "block"`), marked blocks in `CLAUDE.md`, and a deploy manifest with hashes (`.workflow/deploy.json`,
  committed; not in the extension folder, which `upgrade` and `uninstall` replace). The marked
  blocks in `.gitignore` and `.gitattributes` depend on `acProjectDir` and `refsDir`, so
  `/speckit-ac-init` writes them (step 5 decision). `upgrade` refreshes them from the config when one exists,
  and stops before any change when one of the files cannot be rewritten (step 12). `uninstall` removes them with
  the same helper.
- **Human-only `/speckit-ac-*` skills (two layers, step 1 result):** spec-kit 1.0.2 drops
  `disable-model-invocation` from extension skills, so the model could start them itself.
  1. The deploy step **patches** `disable-model-invocation: true` into every generated
     `.claude/skills/speckit-ac-*/SKILL.md`, and copies the `argument-hint` line of the skill's command
     (spec-kit drops it too; step 11), changing only those two keys (`metadata.source` must stay:
     spec-kit's uninstall uses it). `doctor` checks the flag (FAIL) and the hint (warning); `upgrade` re-applies it after its
     `extension add --force`. A user's own `specify integration upgrade` or `extension add --force`
     reverts it silently. `--dev` installs make these `SKILL.md` files **symlinks** into
     `.specify/extensions/ac/.specify-dev/`; the deploy step replaces each link with a real file
     (content read through the link, flag patched) and records its hash in the deploy manifest.
     Step 6 verifies what git records, what a clone gets, and that `specify extension remove`
     still deletes the real files.
  2. The **guard** blocks (exit 2) a main-agent `Skill` call whose `tool_input.skill` starts with
     `speckit-ac-`, so the rule holds even when the patch was reverted. Users still run the skills by
     typing `/speckit-ac-…`.
- Distributed as a Python CLI `speckit-ac` (mirrors `specify`) from GitHub, pinned to a release tag:
  `uv tool install speckit-ac --from git+https://github.com/theyur/spec-kit-ac@v0.1.9` (no PyPI).
- **Releases (step 9):** a `vX.Y.Z` tag on `master` triggers `.github/workflows/release.yml`, which
  checks that the tagged commit is on `master` and that the tag, `pyproject.toml` and `extension.yml`
  carry the same final `X.Y.Z` version, runs the
  tests, builds, and creates the GitHub Release with the wheel, the sdist and the `CHANGELOG.md`
  section as notes. A tag is never moved; a failed release is re-run or superseded by the next patch.
  **Version rule:** the README pins the newest released (dated) changelog version, never a dev version.
- **PR gates** (as in Habit Tracker): PRs against `master`; required checks `test (3.11)`,
  `test (3.14)` (pytest on `windows-latest`), `SonarCloud Code Analysis` (CI scanner with coverage,
  `SONAR_TOKEN`) and `CodeQL` (default setup); ruleset `master protect` blocks deletion and
  non-fast-forward pushes. The user merges.
  - `install`: prerequisite checks → `specify extension add --dev <bundled payload>` → deploy.
  - `uninstall`: undo deploy (keep user-modified files, warn) → `specify extension remove ac`.
  - `upgrade`: re-add with `--force` + redeploy. `doctor`: hashes, guard registration, Python command.
- **Supported host: interactive Claude Code only** (terminal, desktop app, IDE). Headless `claude -p`
  is not supported (no `SubagentHandback` tool, no workspace trust). The guard **allows
  `SubagentHandback`** for the three AC roles — the subagents' only reporting channel — with CT's
  content check on the hand-back text, and never relies on seeing it. Confirmed in the interactive
  smoke test (steps 7–8).
- After install, the target repo is self-contained: teammates don't need the uv tool to use the flow.
  The guard command in the committed `settings.json` must **never** point into the uv tool's
  environment. Install writes it before any config exists, so it uses the v1.0 Python command
  (`uv run --no-project python -I`, the same constant init writes into the config); `doctor` checks
  that the config's `python` matches it. Hook `timeout` 30 s (a cold uv start is slower than the
  spike's 15 s, and a timeout blocks the call).
- Uninstall takes the guard registration off first (a registered guard whose file is gone blocks every
  call), keeps agents the user changed, and removes spec-kit's empty bookkeeping (`.registry` without
  extensions, `extensions.yml` in its empty state, empty `.backup/`) only where it did not exist before
  install, so a fresh project round-trips byte for byte. `doctor` never writes and runs no dotnet.
- Runtime code (guard, scripts, CLI): Python 3, standard library only. pytest for development only.

## 10. Known risks to verify early (step 1 spike)

- Whether spec-kit preserves `disable-model-invocation: true` in generated SKILL.md frontmatter.
- Whether optional hooks in `extensions.yml` prompt as expected after clarify / plan / tasks /
  implement.
- Whether extra payload files (agents, scripts, templates) land in `.specify/extensions/ac/` and are
  removed by `specify extension remove`.
- Current Claude Code support for `omitClaudeMd`, hook `onFailure: "block"`, `agent_type` in hook
  input, and the `SubagentHandback` tool name (the CT doc relied on Claude Code 2.1.271+ / 2.1.295+).

**Step 1 results (2026-11-07, specify 1.0.2 / Claude Code 2.1.318, headless; details in
`docs/steps/01-platform-spike.results.md`):** flag dropped (FAIL → two-layer workaround in §9);
optional hooks prompt and are not auto-run (PASS); payload files copied and removed (PASS);
`omitClaudeMd`, `onFailure: "block"` (missing interpreter and timeout), `agent_type` (PASS);
no hand-back tool call reached the hook in headless mode (PARTIAL → interactive-only support, guard
allows `SubagentHandback`, §9).

## Decision log

| Date | Decision |
|---|---|
| 2026-11-07 | Option B: separate locked `acceptance.md` per feature, drafted inside `/speckit-ac-translate`. |
| 2026-11-07 | Target projects: assume only spec-kit + .NET + CLAUDE.md. |
| 2026-11-07 | Own repo; native spec-kit extension `ac` + deploy step; `speckit-ac` CLI via `uv tool install`. |
| 2026-11-07 | Critic ported as `/speckit-ac-critic`, with `ac` (revise loop) and `features` (report-only) stages. |
| 2026-11-07 | AC runs cover all features by default; `@F00N` tags; writer compile fixes across features; `SUPERSEDED` verdict. |
| 2026-11-07 | Defaults: runs under `specs/NNN/ac/runs/`; one AC project for all features. |
| 2026-11-07 | Every implementation step goes through `/spec-implement` with a per-step spec; progress in `docs/steps/TRACKER.md`. |
| 2026-11-07 | Refs: one shared `refsDir` (default `artifacts/refs/`, git-ignored, configurable), not per feature. |
| 2026-11-07 | License: MIT (same as spec-kit). `LICENSE` added in step 0; `extension.yml` uses `license: MIT`. |
| 2026-11-07 | Step 1 gate, risk 1 (option C): deploy patches `disable-model-invocation: true` into the `speckit-ac-*` skills **and** the guard blocks main-agent `Skill` calls for `speckit-ac-*` (§9). |
| 2026-11-07 | Step 1 gate, N1 (option A): deploy replaces the `--dev` skill symlinks with real, patched files (§9); verified in step 6. |
| 2026-11-07 | Step 1 gate, hand-back (option A): interactive Claude Code only, `claude -p` unsupported; guard allows `SubagentHandback` for AC roles with a content check (§9). |
| 2026-11-07 | v1.0 environment: Windows + uv + pwsh, spec-kit `--script ps` (§2). Resolves N2 for v1.0 (PowerShell scripts need no PATH Python); other environments deferred. |
| 2026-11-07 | Step 2 spec: active-run marker `.workflow/active-run.json` (§8); missing config → guard allows the main agent, denies AC roles (invalid config blocks all); v1.0 supports only `specs/NNN-name` features; per-role visibility (§8); main agent may not write lock files, `runs/`, `refsDir`, the marker; scripts share `aclib.py`, guard standalone; spec drift = `ac_lock.py verify` exit 3 + `confirm-spec`; CT's experiment log dropped. |
| 2026-11-08 | Step 3 spec: each agent file defines its task-message template; config key `testFramework` (`xunit2`/`xunit3`/`nunit`/`mstest`, no runner key); `ac_feature.py --all` for the judge; one `.feature` file per feature; translator stops on build errors outside its feature; writer scopes every `[Binding]`, no bindings in `Support/Shared/`, `API-CHANGED:` pending steps for unfaithful cross-feature fixes; `SUPERSEDED` only for regression scenarios; writer feedback only what the current feature's writer can fix. |
| 2026-11-08 | Step 4 spec: `task_message.py` builds each subagent's task message from its agent file and records it in the active-run marker; the guard lets the main agent start an AC role only with that exact prompt, in the foreground (also fixes the writer launch the step-definition text rule blocked); `changed_files.py check` deletes the marker; `acceptance.md` format (Coverage table, `### AC-NNN (refs) title` items) with `check_acceptance.py` before `sources` is locked (every FR covered, a scenario may be "not testable through the API"); translate picks its phase from the lock state; tests-analyze always runs all features' tests, `--current` narrows only the judge's input; tests-analyze verifies every feature's existing locks (drift elsewhere warns); critic on Fable/high, `ac` revises only before the lock, `features` is one report-only pass; manifest checked by the real `specify` (test skipped without it), `requires.speckit_version: ">=1.0.2"`. |
| 2026-11-08 | Step 6 spec: deploy manifest `.workflow/deploy.json` (committed; hashes the installed extension files too, so `doctor` needs no bundled payload); guard hook `timeout: 30`, Python = the v1.0 constant, checked against the config by `doctor`; `settings.json` re-serialised with `indent=2` (no content in the manifest); uninstall removes spec-kit's empty leftovers only when they did not exist before install; `doctor` runs no dotnet; uninstall needs the manifest; no `argument-hint` patch; payload `.extensionignore`. Implementation: hashes fold CRLF to LF (an `autocrlf=true` clone); the settings file's line ending is recorded before spec-kit rewrites it and restored on uninstall. |
| 2026-11-08 | Step 5 spec: `/speckit-ac-init` = command + deterministic scripts (`init_detect`, `init_config`, `init_scaffold`, `init_verify`, `smoke_test`), one summary confirmation before any write; init (not deploy) writes the `.gitignore` / `.gitattributes` managed blocks (§9); LF pinned for every locked text file, samples `binary`; ref mode references `<refsDir>/*.dll` by one glob; packages from a fixed framework × runner recipe plus the surface's public packages (central pins, then the surface's, then the unit tests' versions, then latest stable); verification never writes into product projects; re-running init with a config only verifies; the smoke test writes its own marker (`/speckit-ac-init smoke`); only verified pairs are supported (7 of 8: xUnit v2 has no Microsoft.Testing.Platform runner); `.workflow/active-run.json` is git-ignored. |
| 2026-11-09 | Step 8 (user, after the Habit Tracker PR review): `new_run.py` / `new_analyze.py` **refuse** while another run's active-run marker exists instead of overwriting it (option B). Subagents run in the background, so re-pinning a still-working subagent to another run would break it silently. The user ends an interrupted run with the new `changed_files.py clear` (`smoke_test.py end` for a smoke marker); `/speckit-ac-tests-analyze` runs `clear` itself at every stop before the judge. Config validation tightened on every load (guard and scripts): spec inputs, `refsDir` and the AC project may not overlap implementation or protected folders, every path is project-relative, `acRefBuildCommand` is exactly the generated command (WORKFLOW §3.9, CONFIG.md) |
| 2026-11-09 | Step 8 (Copilot sixth review on the Habit Tracker PR, user chose the fixes): an `acceptance.md` item without a scenario fails `check_features.py` unless it is in the latest translation report's Issues table, and `ac_lock.py lock features` refuses until it is in that run's `skipped.json`. The scaffold writes `xunit.runner.json` (`parallelizeTestCollections: false`) for xUnit v2/v3: scenarios usually share one test environment, and xUnit is the only supported framework that runs collections in parallel by default. |
| 2026-11-10 | Step 9 (user): history rewritten before the first push (§10 of the reference doc and every local absolute path replaced by placeholders, `CLAUDE.local.md` maps them); public repo `theyur/spec-kit-ac`; PR gates as in Habit Tracker (pytest on Windows 3.11/3.14, SonarQube Cloud, CodeQL default setup, ruleset `master protect`); releases built by a tag-triggered workflow; version rule `.dev0` after a release, README pinned to the newest released tag (§9). |
| 2026-11-11 | Fix after HT slice 1 (user): `/speckit-ac-critic` shows a pass summary after every pass, in its own message before verifying (verdict, counts, one line per MAJOR and MINOR note), and the finish report lists every note with its outcome (fixed, partly fixed, rejected with the reason, open). Before, the summary was one loose line mid-loop and the finish listed only verdicts, so the user saw "REVISE with 5 MAJOR and 12 MINOR" and nothing else. |
| 2026-11-12 | Step 10 (user, fixes from HT slice 1): `export_refs.py` scans each listing line for logic outside string/char literals and comments, and `return` followed by `:` (the `[return: …]` attribute target) is not a statement. It also checks **package drift** before anything is built or deleted: every package of each `acSurfaceProjects` entry that is not implicit or `PrivateAssets=all` (init's set; project-to-project dependencies not included) must be among the AC project's `PackageReference` ids in ref mode (ids only, case-insensitive; versions not compared; transitive presence does not count). Otherwise it **fails** and prints the `dotnet add` lines (the surface's highest version, none under central package management); the AC project is never edited automatically. Rejected: warn only, auto-sync through a generated props file, docs only. `/speckit-ac-tests-write` names the next step for the writer's missing packages (add them, rerun without `fresh`). |
| 2026-11-14 | Step 11 (user, GitHub issues #9–#11 for 0.1.3): **reverses step 6 decision 7**. The deploy patch also copies the `argument-hint` line verbatim from the skill's command (found through `metadata.source: ac:commands/<file>` in the installed extension, file name allow-listed), replacing a different one; no hint found means none added, never a failure. `doctor` warns (not FAIL) on a missing or different hint. `export_refs.py` blanks literals and comments over the whole listing in one pass, so verbatim and raw strings and `/* */` comments may span lines (newlines kept, a line-count mismatch raises); regular strings, char literals and `//` still end at their line. The critic sub-agent replies with the full step-2 pass summary; the main agent's loop is unchanged. |
| 2026-11-16 | Step 12 (user, GitHub issues #17–#19 for 0.1.4): the raw `ac-results.trx` is git-ignored (`/specs/*/ac/runs/**/*.trx` in the `.gitignore` block); it stays on disk for local debugging. `upgrade` refreshes the `.gitignore` / `.gitattributes` blocks from the config when one exists (amends §9), after a pre-check that stops before any change on a non-UTF-8 file or a broken block; `doctor` warns on an out-of-date block and advises `speckit-ac upgrade` for a missing one. `ac-results.md` holds no absolute local path: `summarize_trx.py` finds the project root by its own prefix (resolved root plus the cwd form; both separators; case ignored on Windows) and writes repo-relative POSIX paths, then replaces every other Windows drive or UNC path with `[external path]` up to its last separator (quote, or `:line` in a frame), preferring hiding to leaking; POSIX paths other than the root stay (routes); candidates are never resolved. The writer and the judge read and search only `<refsDir>/api/`; the DLLs are for the compiler. |
| 2026-11-16 | Step 13 (user, GitHub issue #15 for 0.1.4): an AC surface project may use `InternalsVisibleTo`; init reports it as information, no longer as a blocker, and the source scan in `export_refs.py` is gone. The API listing keeps only members visible outside the assembly (`public`, `protected`, `protected internal`, modifier-less): `internal`, `private` and `private protected` members and accessors are stripped with their attributes and bodies, on every listing (this also fixes `internal virtual` / `abstract`, internal interface members and struct fields, which failed the export before); hidden accessors are removed from one-line accessor lists; structure is read on `code_only`; `[assembly: InternalsVisibleTo]` lines are removed. Backstops: `NON_PUBLIC` (unchanged) and a keyword check (`private`, or `internal` not after `protected `, anywhere in the code). Friend check from the listing: a friend whose name (before the comma, any case, key ignored) is the AC project's ref-mode `AssemblyName` fails the export; an unreadable friend line, or DLL bytes naming `InternalsVisibleToAttribute` with no friend line, fail too. Any failure after `<refsDir>` is recreated removes it. Known limit: internal member names stay in the DLLs (compiler only; CS0122 confirms a guessed name). The `private` stripping, the keyword check, the bytes backstop and the wider cleanup were added during the plan review (3 rounds). |
| 2026-11-16 | Step 14 (user, GitHub issue #16 for 0.1.4): an `Exe` project may be the AC surface, chosen by hand, for a product that is one host project (WORKFLOW §0 keeps hosts out of scope otherwise). Libraries stay the only proposal (`acSurfaceProjects`); detection adds `hostProjects` (non-test, `OutputType` `Exe`, any case; `WinExe` not offered: desktop hosts need a `-windows` TFM, not verified). Init: with a library, ask as before and list the hosts as information; with only hosts, always ask; with neither, stop; only values from the two lists are accepted; the summary marks a host; the target framework is asked again when the chosen surface needs a higher one than proposed. The scaffold also copies an implicit `Microsoft.AspNetCore.App` (the Web SDK's; ref mode failed with CS0012 without it), explicit framework references as before. `export_refs.py` and the guard are unchanged: an `Exe` listing exports like a library's (probe, committed fixture). Plan review (Opus, 2 rounds) withdrew a TFM-fallback deviation in favour of the command rule. |
| 2026-12-04 | Step 16 (user): development moved to a successor repository after 0.1.4. Its 0.1.5 product code and tests are brought back once (steps 17, 18 and 21, plus the tests of two test-only steps), released here as v0.1.5 from `master`, and this repository is frozen at 0.1.5: no `.dev0`, no further releases. The successor's mutation tooling and its branch and release flow do not come in. |
| 2026-12-03 | Step 17 (user, for 0.1.5): the critic's model and effort are chosen at `/speckit-ac-init` and stored in the **optional** config key `critic` (schema stays 1, so existing configs stay valid and mean Fable / high). Forms: `{"model": <fable\|opus\|sonnet\|haiku>, "effort": <low\|medium\|high\|xhigh\|max>}` or `{"model": "inherit"}`; closed lists, checked by `aclib` and the guard alike. `/speckit-ac-critic` reads the key; its finish report names the critic. |
| 2026-12-03 | Step 18 (user, for 0.1.5): `/speckit-ac-tests-analyze` runs only the current feature's tests by default and every feature's with `full`; this reverses the 2026-11-08 decision "always runs all features' tests". The filter is the **optional** config key `acTestFilter` (`{tag}` → `FNNN`), written by init per (framework, runner) and proved by init check [8]; without it every run is full. `ac_scope.py plan` decides the scope (full on request, without a filter, or after cross-feature changes; a warning when the spec names another feature) and records it in `ac-scope.json`; `summarize_trx.py --scope` writes `Scope:` / `Date:` and refuses a current run that holds another feature's results; `ac_scope.py last-full` names the last full run in every report. |
| 2026-12-04 | Step 21 (user, for 0.1.5): for the main agent's tools every copy of the AC folder counts — any folder named like its last segment (case ignored), in the project, a worktree, a clone, or the main checkout seen from a worktree. A `Grep`/`Glob` is denied when its search root is a copy or lies in its `StepDefinitions/`/`Support/`; the root is the `path` (or the cwd) and also that joined with the leading literal folders of the `pattern`/`glob` (amendment A1); other paths are resolved against the cwd and checked against every copy; the shell cwd rule covers a cwd in any copy. The text rule stays as it is (amendment A2). A search rooted above the AC folder with a wildcard in or before its segment remains a documented limit (WORKFLOW §6). |
| 2026-12-07 | Fix for 0.1.6 (user, Copilot on the habit-tracker's PR 49): narrows the step-21 limit. For the main agent a `Grep`/`Glob` is also denied when its Glob `pattern`, or a positive part of its Grep `glob`, has `StepDefinitions` or `Support` as a whole segment anywhere (bounded by `/` or the ends, in every brace expansion, a `[...]` class one unit; a pattern that cannot be expanded — unbalanced, over 64 braces or alternatives — or over 4096 characters is denied; case ignored, `./` and `\` folded), or the AC folder's name as a whole segment not followed by a literal folder or file (`**/<ac name>/**`), whatever its root. A Grep part starting with `!` is negated, and adds no search root, only in a simple glob (once `\` is folded: no `[`, `]`, `{`, `}`, no non-ASCII whitespace), where the guard and Claude Code split it alike; in any other glob every part counts as positive (over-deny, never under-deny). Still a documented limit (WORKFLOW §6): a wildcard in or attached to the folder's own segment, a wildcard standing for the AC folder, and a plain repo-wide search. |
| 2026-12-07 | Release 0.1.6 (user): **reverses step 16's freeze**. This repository releases again: 0.1.6 carries the guard fix of PR 29 (the course-exam project installs from here), and a `.dev0` version with an `## [Unreleased]` section follows each release as before step 16. |
| 2026-12-19 | Fix (user, GitHub issue #39): narrows the 2026-12-07 rule. A `\` in a Glob `pattern` or Grep `glob` is no longer only folded to `/`: the by-name rule and the search roots judge four readings of it — as a separator, as ripgrep reads it on Windows (a separator after `**` and as an escaped `\\` before `**`, else an escape), as an escape everywhere, and as Claude Code splits an absolute Glob pattern (separators before the first wildcard's folder) — and deny if any reaches the folders. The split into parts and the negated-part rule are unchanged (still on the folded text). Also (user confirmed): a `\` right before `{`, `}`, `,` or whitespace, a `\` in a pattern with a `[...]` class, or a NUL is denied outright with its own message (write `/`), since there ripgrep and the guard read the structure differently. |
| 2026-12-28 | Step 28 (user, GitHub issue #50; made in the successor repository and brought in unchanged): amends the negated-part rule of the 2026-12-07 and 2026-12-19 rows. A main-agent `Grep` glob with a `\` in a part starting with `!` is denied, with the hint to write `/`, in any glob and whatever folder the part names: ripgrep reads the `\` as an escape, so `*.cs !tests\<ac name>\**` excluded nothing and the search read the step definitions. The guard does not judge what an exclusion matches, so a harmless one (`!**/Step\Definitions/**`) is denied too. A `Glob` pattern is still one positive pattern. Both repositories use the same version number for the same product behaviour, so 0.1.9 holds only this fix; issues #45 and #46 wait for 0.1.10. |
