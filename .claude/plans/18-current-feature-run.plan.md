# Plan — step 18: current-feature run by default, `full` for every feature

Spec: `docs/steps/18-current-feature-run.spec.md`. A work branch from the integration branch, after step 17's
merge. Row 17's Commit cell is already filled, so the tracker needs no back-fill.

## Assumptions

| # | Assumption | Confidence | Consequence if wrong | Validation |
|---|---|---|---|---|
| 1 | Reqnroll 3.3.4 emits a feature-level tag as a category on every generated test: xUnit `Trait("Category", …)`, NUnit `Category`, MSTest `TestCategory` | 0.85 | The filter selects nothing; check [8] and A04 fail | A04: real dotnet, all 7 pairs (step 13) |
| 2 | VSTest `--filter Category=F999` works for xUnit v2/v3 (mtp-off) and NUnit; `TestCategory=F999` for MSTest | 0.85 | Wrong filter for a pair | A04 |
| 3 | xUnit v3 on MTP takes `--filter-trait Category=F999` after `dotnet test --project …` (.NET 10 SDK) | 0.75 | Wrong syntax for xunit3/mtp | A04; on failure try the `--filter-trait "Category=F999"` and `-- --filter-trait …` forms, then stop and report |
| 4 | The NUnit and MSTest MTP runners accept the VSTest filter syntax through `--filter` (VSTest bridge) | 0.7 | Wrong syntax for nunit/mtp or mstest/mtp | A04; on failure, try the `--treenode-filter` form for MSTest, otherwise stop and report |
| 5 | Every real AC result carries an `F<digits>` class-name segment, because Reqnroll's namespace follows `Features/FNNN/` | 0.9 | In a current run, a `?` result (no segment, a shared scenario name) fails the summary | Existing summarize logic; init check [7] already shows `@F999` tags from real runs. Documented in CONFIG.md as the reason for the failure |
| 6 | The writer report's `## Cross-feature changes` section is "None." or a table | 0.9 | Wrong switch decision | `ac-test-writer.md` report format. An unreadable section (heading missing) counts as **changes present**: fail safe toward `full` |
| 7 | Adding a `[warn]` line to doctor breaks no test | 0.9 | Test failures | `tests/test_deploy_real.py:139` counts warns only with no config; run the suite |
| 8 | The main agent may read `writer-report.md`; the guard allows it | 0.9 | `ac_scope.py` is blocked | The script reads it, not the agent. tests-write already shows the report to the user |

No assumption is blocking: the low-confidence ones (3, 4) are settled by A04 before the docs fix the values.

## Steps

1. **Config key (S18-R01, R02).**
   - `aclib.py`: `TEST_FILTER_RULE = "key acTestFilter must be a non-empty string containing {tag}"`.
     `validate_config` checks the key when present, after `critic`.
   - New `ac_test_command(cfg, analyze_dir, tag=None)`: it fills `{acProject}` and `{analyzeDir}`. With a
     tag it appends `" " + acTestFilter.replace("{tag}", tag)`. With a tag and no key it raises
     `AcError("… no acTestFilter …")`.
   - `guard.py`: `check_test_filter(value)` with the same message, called in `load_config`, plus the parity
     comment.
2. **Recipes (S18-R03).** `init_config.py`:
   - `filter` in every `RECIPES` entry (spec decision 2): `VSTEST_FILTER = "--filter Category={tag}"`;
     mstest/vstest `--filter TestCategory={tag}`; xunit3/mtp `--filter-trait Category={tag}`; nunit/mtp
     `--filter Category={tag}`; mstest/mtp `--filter TestCategory={tag}`;
   - `build()` writes `"acTestFilter": rec["filter"]` right after `acTestCommand`;
   - the docstring names the filter.
3. **Summary scope (S18-R08).** `summarize_trx.py`:
   - `--scope` (choices `current`, `full`, default `full`); `current` without `--current` raises AcError;
   - header lines after `# AC results`: `Scope: …` and `Date: <date.today().isoformat()>`;
   - with `current`: any result whose feature ≠ current raises AcError naming up to 5 of them
     (`acTestFilter selected results of other features: …`). The regression section is the fixed "Not run"
     text, and the printed scopes line ends `regression: not run`. The totals line counts only current;
   - `--only-current` with `current` is accepted and changes nothing;
   - when `ac-scope.json` lies beside the TRX (same folder), a `--scope` that differs from its `scope` raises
     AcError ("ac-scope.json records scope X"); an unreadable file raises too. Without the file (init_verify,
     the e2e sample test) `--scope` is trusted (review 1, MINOR-3);
   - the date comes from a module-level `today()` helper, so tests can patch it or drop the `Date:` line
     (review 1, MINOR-6);
   - the docstring is updated.
4. **Scope script (S18-R06, R07).** New `ac_scope.py`:
   - `plan`: resolve the feature and load the config. Latest `run-NNN` (`aclib.numbered`): missing →
     AcError. `writer-report.md` missing → AcError. Then `cross_feature_changes(text)`: the lines between
     `## Cross-feature changes` and the next `## `. Blank and whitespace-only lines are dropped, and so are
     the table header row (`| File | Change | Reason |`, any case), separator rows (`|---|…`) and a line that
     is "None." (case-insensitive, trailing period optional). Anything left means changes, reason "the latest
     writer report (run-NNN) lists cross-feature changes". A missing heading also means `full`, reason "the
     latest writer report (run-NNN) has no Cross-feature changes section" (assumption 6, fail safe);
   - other-feature mentions: for every feature in `aclib.all_features` except the current one, a
     word-boundary match of its tag (`\bF003\b`, case-sensitive) or its folder name in `spec.md`;
   - scope and reasons per decision 3. The order is `--full` → "full requested", then no key → "no
     acTestFilter in .workflow/config.json: every run is full", then cross-feature changes;
   - JSON output (`indent=2`) with `scope`, `reasons`, `warnings` and `command`
     (`aclib.ac_test_command(cfg, analyze_dir, tag if scope == "current" else None)`). `--analyze-dir` is
     required for `plan` and must be an existing folder. `plan` also writes the same JSON to
     `<analyze-dir>/ac-scope.json`, so the analyze folder records the scope (item 4 of the request; review 1, MINOR-3);
   - `last-full`: every `runs/run-*/analyze-*/ac-results.md` of the feature, in numeric run and analyze
     order. The header is parsed by `^Scope: (current|full)` and `^Date: (\S+)` in the first 5 lines. No
     `Scope:` → full, legacy. It prints `last full run: run-NNN/analyze-K (YYYY-MM-DD)`, or
     `(date not recorded)` for a legacy one, or `last full run: none`. If no full run lies in the latest
     `run-NNN`, it adds `WARNING: no full run since the latest writer run (run-NNN): run
     /speckit-ac-tests-analyze full before the feature is done`. With no runs at all, the second line reads
     `WARNING: no full run yet …`;
   - stdlib only; `aclib.run_main`.
5. **Init verify (S18-R04).** `init_verify.py`:
   - an `OTHER_TAG = "F998"` fixture: `Features/F998/other.feature` holds `@F998\nFeature: speckit-ac init
     check (other feature)\n\n@AC-901\nScenario: Other feature\n  Given a step nobody has bound\n  When it
     is doubled\n  Then the result is 4\n`;
   - F998 goes into `feature_paths`-like `other_paths` and into `temp_paths()`, and it is written in
     `write_temp_files`. The feature lock of F999 covers `Features/F999/` only, so F998 does not change check
     [3]; the existing init_verify tests confirm it;
   - check [7] also requires `"| F998 |"` in the regression section (the fixture ran);
   - new `filtered_run()` [8], run only when [7] passed (it needs a working unfiltered run first; after a
     failed [7] there is no [8] line). Without `acTestFilter` it adds `SKIP [8] feature filter: no
     acTestFilter in the config (every analyze run is full)`. Otherwise it runs
     `shlex.split(aclib.ac_test_command(cfg, f"{RESULTS}/filtered", TAG))`. It needs the TRX, then
     `summarize_trx.py <trx> <md> --current F999 --scope current` with exit 0;
   - message `PASS [8] acTestFilter selects only F999 (… result(s))`, FAIL with the summary tail;
   - `config_command` stays for the other commands. [7] uses `ac_test_command` too, so there is one builder.
6. **Command text (S18-R09).** `speckit.ac.tests-analyze.md`:
   - the description and hint are updated;
   - User input: the three words per decision 1;
   - Rules: `<full-arg>` is `--full` when the input has `full`;
   - step 5 is followed by a new step 5a. It runs `ac_scope.py plan <feature-arg> <full-arg> --analyze-dir
     <analyze>`; on failure it runs `changed_files.py clear` and stops. It shows the scope, the reasons and
     the warnings, and notes `scope` and `command`;
   - step 7 runs exactly the printed `command` ("never build it from `acTestCommand` yourself");
   - step 8 adds `--scope <scope>`. The all-passed stop also shows the scope and runs `ac_scope.py
     last-full <feature-arg>`, showing its output;
   - step 11 reports the scope (current run: "regression: not run") and ends with the `last-full` output;
   - "Report and stop" is unchanged.
7. **Init command (S18-R05).** `speckit.ac.init.md`: the **Report** section (which already lists the config
   values that `init_config.py` prints) names `acTestFilter` explicitly ("the feature filter `acTestFilter`,
   or that it is absent and every analyze run is full"), and one sentence says that check [8] proves the
   filter. The setup step 3 summary is not changed: the filter is not known before `init_config.py` runs
   (review 1, MAJOR-1). Verify-mode step 1 shows `acTestFilter` or "absent (every analyze run is full)".
8. **Doctor (S18-R18).** `deploy.py` `c_config()`: after the ok line, `if "acTestFilter" not in cfg:
   line("warn", "no acTestFilter in .workflow/config.json: every /speckit-ac-tests-analyze run is full; add it
   from spec-kit-ac's docs/CONFIG.md (outside Claude Code), then run /speckit-ac-init")`.
9. **Tests (S18-R10–R18).**
   - `tests/acproject.py`: `FILTER_VALID` and `FILTER_INVALID` lists (`None`, `""`, `"--filter x"`, `1`,
     `[]`). `CONFIG` stays without the key, as the legacy default;
   - `test_scripts.py`:
     - config valid/invalid via `ac_feature.py`;
     - `ac_test_command` (imported via `load`);
     - `summarize_trx --scope` (current OK with an F001-only TRX; current fails on the mixed `TRX`; full
       unchanged plus the header; current without `--current` fails; the printed `regression: not run`);
     - `ac_scope plan` (fixtures: run-001 with a writer report variant, spec text variants; "None." with blank
       lines, an empty table → current; a filled table, no heading → full with its reason; `ac-scope.json`
       written);
     - `summarize_trx` with an `ac-scope.json` that disagrees with `--scope` → exit 1;
     - `ac_scope last-full`;
   - `test_guard.py`: `test_invalid_test_filter_blocks_everything` and `test_valid_test_filter_allows`;
   - `test_init.py`:
     - `test_config_writes_the_feature_filter` parametrized over `RECIPES` against a literal expected
       table;
     - `test_filter_lists_match_the_guard`, a parity test of the message;
     - init_verify tests: F998 in `temp_paths`; [8] SKIP without the key; [8] PASS with a fake dotnet that
       writes an F999-only TRX for the filtered call and a mixed one for the unfiltered call; [8] FAIL on an
       F998 result; [8] FAIL with no F999 result;
     - update `test_verify_cleans_up_after_failures` for the F998 paths, and assert no "[8]" line after the
       failed [7];
   - `test_commands.py`: the hint, `full`, `ac_scope.py plan`, the printed-command rule, `--scope`, the two
     `last-full` mentions, the init summary;
   - `test_deploy.py`: doctor warns without the key and has no warn with it.
10. **Docs (S18-R19).**
    - CONFIG.md: the row, the "Commands per framework and runner" table row `acTestFilter`, the rule, the
      example key, and the note that a current run fails on other features' results;
    - DESIGN.md: §6 row; the §7 bullet "tests-analyze runs the current feature by default; `full` …"
      replaces lines 133–134; a decision-log entry, 2026-12-03, reversing 2026-11-08;
    - WORKFLOW.md §4: the bullet at `:244–248` is rewritten;
    - README: check `analyze` wording;
    - CHANGELOG `[Unreleased]`: Added (`full`, `acTestFilter`, `ac_scope.py`, init check [8], doctor
      warn), Changed (default scope, `ac-results.md` `Scope:` / `Date:`), Upgrade (add the key by hand);
    - RUNBOOK: the analyze stage (002 needs `full` for the SUPERSEDED regression);
    - `tests/e2e/check_stage.py` (review 1, MINOR-5): for `superseded-002`, an `ac-results.md` whose header says
      `Scope: current` fails with "run /speckit-ac-tests-analyze 002 full", like the existing `--only-current`
      check. `results_rows` already ignores the header lines (only 5-cell outcome rows count).
      `tests/test_e2e_sample.py` calls summarize_trx without `--scope` (full): unchanged;
    - tracker: row 18 and its notes.
11. **Verify.**
    - `uv run pytest -q --tb=short` on 3.14 and 3.11;
    - mutation checks for A02 (six, reverted each time);
    - A04: `SPECKIT_AC_DOTNET_E2E=1 uv run pytest tests/test_init_e2e.py -q`, in the background (minutes,
      network). If a pair's filter fails, fix its recipe per assumptions 3–4 and rerun that pair; if none
      works, stop and report;
    - grep the changed files for local absolute paths and consumer names (A06).
12. **Stop.** Report; A05 is the user's manual check. No commit.

## Review dispositions

### Round 1 (`18-current-feature-run.review-1.md`, REVISE)

| Finding | Disposition |
|---|---|
| MAJOR-1 filter in the pre-config summary | ACCEPTED: step 7 names it in the Report section and verify-mode step 1; spec R05 amended to match |
| MINOR-1 blank lines | ACCEPTED: step 4 drops blank lines explicitly; tested |
| MINOR-2 missing heading | ACCEPTED: reason string named in step 4, test in step 9; spec decision 3 amended |
| MINOR-3 hand-copied `--scope` | ACCEPTED: `plan` writes `ac-scope.json`, summarize refuses a different `--scope` (steps 3, 4, 9); spec decision 5 amended |
| MINOR-4 [8] after a failed [7] | ACCEPTED: [8] runs only after a passed [7]; the cleanup test asserts no [8] |
| MINOR-5 e2e readers | ACCEPTED: check_stage fails a current-scope 002 run with the `full` hint; test_e2e_sample unchanged (step 10) |
| MINOR-6 date flakiness | ACCEPTED: patchable `today()`; tests drop or pattern-match the `Date:` line |

### Round 2 (`18-current-feature-run.review-2.md`, APPROVE)

| Finding | Disposition |
|---|---|
| MINOR-1 file tables | ACCEPTED: CONFIG.md `analyze-K/` listing and the WORKFLOW.md role table get `ac-scope.json` (no AC role reads or writes it) |
| MINOR-2 absolute path in a committed file | ACCEPTED: `plan` resolves `--analyze-dir` and stores the project-relative POSIX path in `command` and the JSON |
| MINOR-3 wrong `--analyze-dir` fails open | ACCEPTED: `plan` requires the active marker (`aclib.read_marker`) for this feature and `--analyze-dir` equal to its `runsDir/<run>/<analyze>`; otherwise exit 1 |

Probe (scratchpad, real dotnet SDK 11.0.100, before implementation): every decision 2 filter selects only F999
and none of F998 in all 7 pairs. Assumptions 1–4 hold.
