# Plan review 1 — step 18 (plan-critic)

Verdict: **REVISE** (1 MAJOR, 6 MINOR, no BLOCKER).

- MAJOR-1: step 7 puts the AC test command and filter into init setup step 3's summary, which is shown before
  `init_config.py` runs; the agent has no source for the filter then (init_detect does not expose the recipe).
  Fix: name it in the Report section (config values printed by init_config), or have init_detect output it.
- MINOR-1: `cross_feature_changes` must drop blank / whitespace-only lines, or "None." forces `full` every time.
- MINOR-2: a missing `## Cross-feature changes` heading → changes: not in decision 3, no test, no reason text.
- MINOR-3: the agent copies `scope` into `--scope` by hand; a filtered run summarised with `--scope full` reads
  as a full run and fools `last-full`. Suggest: `plan` writes the scope into `<analyze>`, summarize refuses a
  different `--scope`; or record as an accepted risk.
- MINOR-4: whether [8] runs after a failed [7]; `test_verify_cleans_up_after_failures` expects one FAIL [7].
- MINOR-5: `tests/e2e/check_stage.py` / `tests/test_e2e_sample.py` read `ac-results.md`; check their reaction
  to the header and a current-scope run (superseded-002 needs F001 results).
- MINOR-6: `Date: date.today()` makes an exact-output test flaky across midnight.
