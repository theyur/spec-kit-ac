# Step 18 — tests-analyze runs only the current feature by default; `full` runs every feature

**Status:** done (2026-12-03; the user asked to draft and implement it in one request; `/spec-implement` with 2 plan-critic rounds; A05 passed, run by the user; developed elsewhere and brought in by step 16) · **Tracker row:** 18 · **Milestone:** `v0.1.5` · **Source of truth:** `docs/DESIGN.md`

## Goal

`/speckit-ac-tests-analyze` always runs `acTestCommand` over the whole AC project. In a project with many
features, most of every write → analyze → fix loop is spent on regression tests of other features. The only
workaround is a hand edit of the committed `acTestCommand`, and then `ac-results.md` reports "regression:
passed 0, failed 0", which reads like a clean regression run. After this step:

1. without `full`, `/speckit-ac-tests-analyze` runs only the current feature's tests, through a per-runner
   filter that `/speckit-ac-init` writes into the config. `full` runs every feature, as today;
2. the run records its scope. A current-feature run says "regression not run" and never shows zero counts;
3. the command switches to `full` when the writer changed other features' code, and warns when the
   current spec names another feature;
4. every report names the last full run of the current feature and warns when there has been none since the
   latest writer run;
5. a config without the new key keeps today's behaviour: every run is full.

This reverses the 2026-11-08 decision "tests-analyze always runs all features' tests" (DESIGN §7,
decision log; WORKFLOW §4: "a per-feature test filter would need the runner and its filter syntax; not in
v1.0"). Init knows the runner, so the filter can now come from the same recipe table as the TRX option.

## Context (inspected 2026-12-03)

- **The command.** `speckit.ac.tests-analyze.md`. The arguments are one feature and `--current`, and
  anything else stops (`:14–16`). Step 7 runs `acTestCommand` with `{acProject}` and `{analyzeDir}` filled in.
  Step 8 runs `summarize_trx.py … --current <tag> [--only-current]`, and stops when every result passed.
  Step 11 is the report. Step 3 verifies every feature's locks. Step 4 requires the latest run's
  `writer-report.md`.
- **Summary.** `summarize_trx.py` places each result in a feature by an `F<digits>` class-name segment
  (Reqnroll's namespace follows `Features/FNNN/`), otherwise by its scenario name. It fails when the TRX has
  no result, or none of `--current`. With `--current` it writes "## Current feature (FNNN)" and
  "## Regression (other features)" and prints `current …; regression …` counts. A filtered TRX therefore
  gives a regression section with zero counts today.
- **Config.** `aclib.validate_config()` and the guard's `load_config()` check schema 1. Other keys are
  ignored, and `critic` is the one optional key (step 17). Step 17's parity rule applies: the guard checks
  every key aclib checks.
- **Init.** `init_config.py` `RECIPES[(framework, runner)]` holds the packages, the properties and the TRX
  option, verified for real per pair (`tests/test_init_e2e.py`, opt-in `SPECKIT_AC_DOTNET_E2E=1`, all 7
  pairs). The runner is not stored in the config. `init_verify.py` check [7] runs `acTestCommand` on the
  temporary feature F999 and checks `summarize_trx.py --current F999`.
- **Feature tag.** `check_features.py` already fails a feature file whose Feature line lacks `@FNNN`, or
  carries another `@F` tag (item 7 of the request is already met). Reqnroll turns a feature-level tag into a test
  category on every scenario: an xUnit `Trait("Category", …)`, an NUnit `Category`, an MSTest
  `TestCategory`.
- **Writer report.** `ac-test-writer.md` writes a `## Cross-feature changes` table (`| File | Change |
  Reason |`) or "None.". The judge feeds back the regression `TEST_FAULT`s listed there.
- **Run folders.** `new_analyze.py` creates `runs/run-NNN/analyze-K/` in the latest writer run. So "since
  the latest writer run" means an `analyze-K` in the latest `run-NNN`.
- **Doctor.** `deploy.py` `c_config()` validates the config and prints one `ok` line.

## Decisions to approve

1. **Argument `full`.** The words are `<feature>`, `full` and `--current`, in any order, each at most once.
   `full` runs every feature. `--current` keeps its meaning (the judge sees only the current feature) and
   combines with `full`. Without `full`, `--current` changes nothing, because only current results exist.
   Anything else still stops and asks.
2. **Optional key `acTestFilter`.** It is a string appended to `acTestCommand` with one space, after
   `{tag}` is replaced by the current feature's tag (`F003`). It must be a non-empty string that contains
   `{tag}`. Its absence means every run is full (decision 5). Init
   always writes it, from a new `filter` entry per recipe:

   | Pair | `acTestFilter` |
   |---|---|
   | xunit2 / vstest, xunit3 / vstest, nunit / vstest | `--filter Category={tag}` |
   | mstest / vstest | `--filter TestCategory={tag}` |
   | xunit3 / mtp | `--filter-trait Category={tag}` |
   | nunit / mtp | `--filter Category={tag}` |
   | mstest / mtp | `--filter TestCategory={tag}` |

   Every value is verified for real in each pair's init e2e run (A04). The table is fixed only once A04
   passes. A pair whose filter fails there gets the syntax that passes, or the plan stops and reports.
3. **One deterministic script decides the scope.** The new script `ac_scope.py` has two subcommands:
   - `plan [--feature …] [--full] --analyze-dir <dir>` prints the scope (`current` or `full`), the reasons,
     the warnings and the exact test command. The command no longer builds `acTestCommand` itself;
   - `last-full [--feature …]` prints the gate line (decision 6).

   The scope is `full` when `--full` is given, when the config has no `acTestFilter`, or when the latest
   writer report's `Cross-feature changes` section lists anything but "None.", or the report has no such
   section (fail safe). The last case is a switch,
   with no override: the writer changed other features' code, so their tests must run. Every writer run since the
   feature's latest full run is checked (every run, when there is none), not only the latest: a second
   `/speckit-ac-tests-write` before any analyze must not hide the first one's changes (local review). Otherwise the scope
   is `current`.
4. **Warning for a spec that names other features.** In a current run, `plan` warns, without switching, when the current
   feature's `spec.md` names another existing feature, by its tag (`F001`), its folder name
   (`001-name`) or as "feature 001" (any case; the e2e sample's second spec uses this form). A `SUPERSEDED` result only shows up in a full run. The warning names those features and
   says to run `full`. It is a heuristic: a spec that changes an earlier feature's behaviour without naming
   it gets no warning.
5. **Honest summary.** `summarize_trx.py` gets `--scope current|full` (default `full`, so existing calls,
   init_verify included, are unchanged). `current` needs `--current`. `ac-results.md` gets a `Scope:` line
   under its title: `Scope: current feature FNNN only (regression not run)` or
   `Scope: full (every feature)`. It also gets a `Date: YYYY-MM-DD` line (local date). With `current`:
   - the regression section reads "Not run: this was a current-feature run. Run `/speckit-ac-tests-analyze
     full` for the regression.", with no counts and no table;
   - the printed line reads `…; regression: not run`;
   - a result of any other feature fails the summary (exit 1, `acTestFilter` selected other features). The
     filter is then wrong, and a run that is not what it claims is never written;
   - `ac_scope.py plan` also writes its JSON to `<analyze>/ac-scope.json`. When that file lies beside the TRX,
     a `--scope` that differs from it fails the summary, so a filtered run can never be recorded as full.

   The feature-level tag check stays in `check_features.py`, and "no result of the current feature" still
   fails.
6. **Gate line.** `ac_scope.py last-full` reads `Scope:` and `Date:` from every `ac-results.md` of the
   feature. It names the latest full run (`run-NNN/analyze-K`, date). An `ac-results.md` with no `Scope:`
   line (written before this step) counts as full with no date, because every run was full then. When no
   full run lies in the latest `run-NNN`, it prints a warning line: "no full run since the latest writer
   run (run-NNN): run `/speckit-ac-tests-analyze full` before the feature is done". The command shows the
   line in both of its reports: all passed, and the judge's results.
7. **Init check.** `init_verify.py` adds a second temporary feature, F998: one unbound scenario in
   `Features/F998/`, with no spec folder. Check [7] then requires F998 results in the unfiltered run.
   A new check [8] runs `acTestCommand` plus `acTestFilter` for F999 into its own results folder and needs
   `summarize_trx.py --current F999 --scope current` to pass. That proves at least one F999 result and no
   other feature's result. Without `acTestFilter`, [8] is a SKIP, and the line says every run is then full.
8. **Existing installs.** A config without `acTestFilter` stays valid, and every run stays full. `doctor`
   adds a `warn` line naming the key and CONFIG.md, without failing. To get the short loop, the user adds
   the key from the CONFIG.md table outside Claude Code and runs `/speckit-ac-init` to verify (check [8]).

## Requirements

### Config

- **S18-R01** `aclib.validate_config()` and `guard.load_config()` accept a config without `acTestFilter`,
  and with a non-empty string that contains `{tag}`. Anything else is refused with one message naming the
  key: a non-string, an empty string, or a string without `{tag}`. The guard blocks every call, and the
  scripts exit 1.
- **S18-R02** `aclib.ac_test_command(cfg, analyze_dir, tag=None)` returns `acTestCommand` with
  `{acProject}` and `{analyzeDir}` filled in. With a `tag` it also appends `acTestFilter`, with `{tag}`
  filled in; asking for a tag when the key is absent is an error. `ac_scope.py` and `init_verify.py` both
  use it.

### Init

- **S18-R03** `init_config.py`: every recipe has a `filter`. `build()` writes `acTestFilter` after
  `acTestCommand`, with the decision 2 values.
- **S18-R04** `init_verify.py`: F998 and checks [7] and [8] as in decision 7. F998 goes into
  `temp_paths()`, so it is removed and is covered by the "already exist" refusal and the leftover check.
  The leftover check keeps its number [9].
- **S18-R05** `speckit.ac.init.md`: the report names `acTestFilter`, or says that it is absent and every
  analyze run is full. Verify mode shows it with the config and reports check [8] like the others. The setup
  summary is unchanged, because the filter is only known once `init_config.py` has written the config.

### Scope script and summary

- **S18-R06** `ac_scope.py plan`, as in decisions 3 and 4. It prints JSON with the keys `scope`, `reasons`
  (list), `warnings` (list) and `command`. Its errors: no writer report in the latest run, or no run at all.
  Both exit 1.
- **S18-R07** `ac_scope.py last-full`, as in decision 6. It prints one line, plus the warning line when
  that applies, and exits 0 also when the feature has no full run at all. The warning then reads "no full
  run yet".
- **S18-R08** `summarize_trx.py --scope`, as in decision 5.

### Command

- **S18-R09** `speckit.ac.tests-analyze.md`:
  - the argument hint is `[feature: NNN | FNNN | NNN-name] [full] [--current]`;
  - the input section follows decision 1;
  - the description says "the current feature's acceptance tests (every feature's with `full`)";
  - after `new_analyze.py`, `ac_scope.py plan <feature-arg> [--full] --analyze-dir <analyze>`. Its failure
    is a stop that runs `changed_files.py clear` first. The reasons and warnings are shown to the user;
  - step 7 runs the printed `command` exactly, never `acTestCommand` by hand;
  - step 8 adds `--scope <scope>`;
  - both reports show the scope, and in a current-feature run "regression: not run". Both end with the
    `ac_scope.py last-full` line;
  - the rule "Never read … step definitions" still holds: the scope script reads only the writer report.

### Tests

- **S18-R10** Config: the valid and invalid values of R01, in aclib and in the guard (every call blocked,
  reason names `acTestFilter`).
- **S18-R11** `ac_test_command`: without and with a tag, the key absent with a tag (error), `{tag}`
  replaced, `{acProject}` and `{analyzeDir}` replaced.
- **S18-R12** `init_config.py`: every recipe writes its filter (one test per pair from `RECIPES`, values
  equal to the decision 2 table).
- **S18-R13** `ac_scope.py plan`:
  - current with the key;
  - `--full`;
  - no key → full with that reason;
  - cross-feature changes listed → full with that reason. "None." and an empty table count as none;
  - spec naming another feature by tag or folder → a warning, scope unchanged. The feature's own tag gives
    no warning;
  - no writer report → exit 1;
  - the printed command equals `ac_test_command`.
- **S18-R14** `ac_scope.py last-full`:
  - no analyze folder → "no full run yet";
  - a full run in the latest run → no warning;
  - only an older run full → the warning names the latest run;
  - a legacy `ac-results.md` without `Scope:` counts as full;
  - a current run is never named.
- **S18-R15** `summarize_trx.py`:
  - `--scope current` writes the `Scope:` line and the "Not run" regression text, with no zero counts;
  - it prints `regression: not run`;
  - it fails on another feature's result;
  - `--scope full` output equals today's, plus the `Scope:` and `Date:` lines;
  - `--scope current` without `--current` fails.
- **S18-R16** `init_verify.py` with fake dotnet results (the pattern of the existing init tests): [8]
  passes on an F999-only TRX, fails when it holds an F998 result or no F999 result, and is a SKIP without the
  key. F998 is in `temp_paths()`.
- **S18-R17** Command text (`test_commands.py`): the hint, `full` in the input section, `ac_scope.py plan`
  before the test run, the step 7 "printed command" rule, `--scope`, the `last-full` line in both reports,
  and the init summary.
- **S18-R18** `doctor`: a config without `acTestFilter` gives the `warn` line and no FAIL. With the key,
  there is no warn line.

### Docs

- **S18-R19**
  - `docs/CONFIG.md`: the row (optional, `{tag}`, absent → full), the per-pair table, the rule, and the key
    in the example;
  - `docs/DESIGN.md`: §6 row ("current feature by default, `full` for every feature"), a §7 bullet, and a
    decision-log entry dated on approval that notes the reversed 2026-11-08 decision;
  - `docs/WORKFLOW.md` §4: the short loop vs the full run, when `full` is switched on, the gate line, and
    the out-of-date "not in v1.0" sentence replaced;
  - `README.md`, only where it says that analyze runs every feature;
  - `CHANGELOG.md` `[Unreleased]`: Added, Changed (default scope), Upgrade (add the key by hand from
    CONFIG.md);
  - `tests/e2e/RUNBOOK.md`: the analyze stage names `full` where the sample needs the regression (the
    contradicting second feature);
  - `docs/steps/TRACKER.md`: row 18 and its notes. No consumer-project name anywhere.

## Acceptance checks

| ID | Check | Covers |
|---|---|---|
| S18-A01 | `uv run pytest -q --tb=short` passes on CPython 3.14 and 3.11 | all |
| S18-A02 | The R10–R16 and R18 tests pass. Each of these mutations fails at least one test: `plan` ignoring cross-feature changes; `plan` ignoring a missing key; `summarize_trx` accepting another feature's result in a current run; `summarize_trx` printing regression counts in a current run; `last-full` counting a current run; the guard skipping the `acTestFilter` check | R01–R08 |
| S18-A03 | The R17 tests pass | R05, R09 |
| S18-A04 | `SPECKIT_AC_DOTNET_E2E=1 uv run pytest tests/test_init_e2e.py` passes for all 7 pairs and the host runs, with check [8] PASS in each (real dotnet, real filter) | R03, R04, decision 2 |
| S18-A05 | Manual, by the user, in `<e2e-sample>` after `speckit-ac upgrade` from this branch, with `acTestFilter` added for its pair: `/speckit-ac-tests-analyze` on the second feature runs only its tests ("regression: not run", gate warning); `/speckit-ac-tests-analyze full` runs both features and finds the planted conflict as before. Result in the tracker notes | R09, decisions 1, 5, 6 |
| S18-A06 | CONFIG, DESIGN, WORKFLOW, README, changelog, runbook and tracker entries exist. No local absolute path and no consumer-project name in any changed file | R19 |

## Out of scope

- The 0.1.5 release.
- `speckit-ac upgrade` adding `acTestFilter` to an existing config. The runner is not in the config, and
  the config is the user's file.
- A filter by AC id, by scenario, or by a list of features.
- An override that keeps a current-feature run despite cross-feature changes.
- Reading the spec for changed earlier AC beyond feature tags and folder names (decision 4).
- Changes to the judge: in a current run it sees only current results, and `SUPERSEDED` needs regression
  results, which a current run does not have.
- Changing which locks step 3 verifies.

## Risks

| # | Risk | Mitigation |
|---|---|---|
| 1 | A runner's filter syntax is wrong, or selects nothing or too much | Decision 2 is verified for real per pair (A04). At run time, a wrong filter fails the summary instead of passing as a short run (decision 5), and init check [8] catches it per project |
| 2 | A feature is marked done on a current-only result, and a regression is missed | The gate line in every report (decision 6), the forced `full` after cross-feature changes (decision 3), and the spec warning (decision 4) |
| 3 | A future Reqnroll changes how tags become categories | Init check [8] fails in that project, and A04 in this repo's opt-in run |
| 4 | `Date:` and `Scope:` lines change a committed file's format | Both are new header lines. The judge reads the results, not the header. Legacy files without them count as full (decision 6) |
