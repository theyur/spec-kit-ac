# Step 17 — Critic model and effort chosen at `/speckit-ac-init`

**Status:** done (2026-12-03; spec-approved 2026-12-03, `/spec-implement` with 2 plan-critic rounds; A05 passed, run by the user; developed elsewhere and brought in by step 16) · **Tracker row:** 17 · **Milestone:** `v0.1.5` · **Source of truth:** `docs/DESIGN.md`

## Goal

`/speckit-ac-critic` always starts the critic sub-agent on Fable at high effort. A project cannot choose
another model or effort, and cannot run the critic on the main agent's model. When Fable is not available,
the command stops. After this step:

1. `/speckit-ac-init` (setup mode) asks once which critic to use: Fable / high (the default, as today),
   another model and effort, or the main agent's model;
2. the answer is stored in `.workflow/config.json` under a new optional key `critic`;
3. `/speckit-ac-critic` launches the critic with the configured model and effort, or with neither for the
   main agent's model. When the configured model is not available, the command still stops and reports. It
   never reviews in the critic's place;
4. an existing config without the key keeps today's behaviour (Fable / high), with no migration.

The 0.1.5 release is not part of this step. The tests-analyze scope is step 18.

## Context (inspected 2026-12-03)

- **The critic command.** `speckit.ac.critic.md:67–71` launches the critic with
  `subagent_type: "general-purpose"`, `model: "fable"`, `effort: "high"`, `run_in_background: false`. On a
  failed launch it says (`:74–75`) "stop and report the error; never review in its place". Rule `:257`: "The
  critic is only ever the Fable model at high effort". The frontmatter description (`:2`) says "a Fable
  sub-agent". Stages `spec`, `plan` and `tasks` also run without a config (`:29–32`): then the folder comes
  from the input or `.specify/feature.json`.
- **The config.** `aclib.validate_config()` (`aclib.py:148–188`) and the guard's own copy,
  `guard.load_config()` (`guard.py:123–163`), check schema 1: `schemaVersion` must equal `1` (`aclib.py:151`,
  `guard.py:129`), every key in `STRING_KEYS`, `LIST_KEYS` and `ENUM_KEYS` must be present, and other keys are
  ignored. CONFIG.md `:62` says "every key is present". A broken config blocks every tool call (guard exit 2)
  and fails every script (exit 1). `deploy.py` validates through `aclib.validate_config()` too (`:254`, `:452`,
  `:681`, `:1018`), so `install`, `upgrade` and `doctor` see the same rules.
- **Init.** `init_config.py` builds the config from flags (`:113–127`) and validates it with the root before
  writing (`:130`). It never overwrites a config. The init command asks its questions in setup step 2
  (`speckit.ac.init.md:46–74`), shows one summary in step 3 (`:75–80`) and runs `init_config.py` in step 4
  (`:81–85`). Verify mode (`:98–102`) reads and shows the config and runs `init_verify.py`; it asks nothing.
- **The Agent tool.** In Claude Code as used in this session, the Agent tool's `model` accepts `sonnet`,
  `opus`, `haiku` and `fable`, and its `effort` accepts `low`, `medium`, `high`, `xhigh` and `max`. Leaving both
  out runs the sub-agent on the main agent's model and its usual effort.
- **Tests.** `test_critic_rules` (`test_commands.py:292–304`) pins `` `model: "fable"` `` and
  `` `effort: "high"` ``. `test_invalid_config_blocks_everything` (`test_guard.py:466–503`) and
  `test_config_test_framework_invalid` (`test_scripts.py:80–87`) are the patterns for invalid configs.
- **Docs.** The choice is a backlog item in the tracker (2026-11-08, "not scheduled"), which this step
  schedules. `tests/e2e/RUNBOOK.md:89` asks to note "whether it ran on Fable".

## Decisions to approve

1. **An optional key in schema 1, not schema 2.** A `schemaVersion` 2 would make every existing config
   invalid, and the guard would block every tool call in those projects until the config is edited by hand.
   `critic` is the only optional key; its absence means Fable / high. Other unknown keys stay ignored, as
   today.
2. **Shape of the key.**
   - `"critic": {"model": "fable", "effort": "high"}`: a sub-agent on that model and effort. Both keys are
     required.
   - `"critic": {"model": "inherit"}`: the main agent's model (the word Claude Code uses for agent files). No
     `effort` key is allowed; the command passes neither `model` nor `effort`.
   - Anything else is invalid: `null`, a string, a list, an empty object, a missing or empty `model`, a
     missing `effort` for a named model, an `effort` with `inherit`, an extra key, a value in another case
     (`"Fable"`).
3. **Closed value lists.** `model` is one of `fable`, `opus`, `sonnet`, `haiku` or `inherit`; `effort` is one
   of `low`, `medium`, `high`, `xhigh` or `max`: the values the Agent tool accepts (Context). A typo then fails
   at config load with a clear message, not at the first critic launch. The cost: a model alias that Claude
   Code adds later needs a patch release. *Alternative (not recommended):* any lowercase token for `model`, so
   a new alias works by hand edit, and a typo only shows when the launch fails and the command stops.
4. **The guard checks the key too.** The guard does not use `critic`, but it keeps one rule set with
   `aclib` (CONFIG.md "Rules checked by the guard and the scripts"). An invalid `critic` therefore blocks every
   tool call, like any other broken key, and the user fixes it by hand.
5. **Init asks once, in setup mode, and always writes the key.** The question comes after "Extra spec
   inputs", with three options: Fable / high (default), another model and effort, the main agent's model. For
   "another", ask the model and then the effort, each from its list. `init_config.py` always writes `critic`,
   so the setting is visible in the config. Verify mode does not ask. It shows the setting, and "Fable / high
   (default)" when the key is absent. The value changes by hand, like every other config value.
6. **The critic command reads the key from the config.** It already reads `python` from
   `.workflow/config.json`, and `ac_feature.py` has validated the config in the same step. With no config
   (stages `spec`, `plan`, `tasks`), the critic is Fable / high. No new script.
7. **The finish report names the critic** (model and effort, or "main agent's model"), so the user sees
   which model reviewed. The critic prompt template and its hard rules do not change.

## Requirements

### Config

- **S17-R01** `aclib.validate_config()` and `guard.load_config()` accept a config without `critic` and with
  each valid form of decision 2, and refuse every invalid form of decisions 2 and 3. The message names the key
  `critic` and the allowed values. Validation does not add or change the key. Both modules define the two value
  lists once each (the guard stays standalone), with the same values.
- **S17-R02** `aclib` gets a helper that returns the effective setting for a validated config: `critic` when
  present, otherwise `{"model": "fable", "effort": "high"}`. `init_config.py` and the tests use it.

### Init

- **S17-R03** `init_config.py` gets `--critic-model` (choices: the model list, default `fable`) and
  `--critic-effort` (choices: the effort list). For a named model, the effort defaults to `high`. With
  `inherit`, an `--critic-effort` is refused with a message, and the key is written as
  `{"model": "inherit"}`. The key is always written, after `testFramework`.
- **S17-R04** `speckit.ac.init.md`:
  - setup step 2: the critic question of decision 5, with the default marked, one sentence on what the
    critic is (an independent reviewer started by `/speckit-ac-critic`), and one sentence that the main agent's
    model reviews with the author's own model, so it is less independent;
  - setup step 3: the summary has a "Critic" line (model / effort, or "main agent's model") marked as default or
    chosen;
  - setup step 4: `--critic-model <model>` and, for a named model, `--critic-effort <effort>`;
  - verify step 1: the critic setting, with "Fable / high (default)" when the key is absent;
  - the report's config values include the critic setting.

### Critic command

- **S17-R05** `speckit.ac.critic.md`:
  - loop step 1 launches the critic with `model` and `effort` from the effective setting: `critic` from
    `.workflow/config.json`, or Fable / high when the key or the config is absent. With `inherit` it passes
    neither key. `subagent_type` and `run_in_background` do not change;
  - the failed-launch rule stays: stop and report the error, never review in its place. The text names the
    configured model as the one that was not available;
  - the rule at `:257` becomes "the critic is only ever the configured model (default Fable / high), launched as
    a sub-agent", followed by the existing "Never review in its place…";
  - the frontmatter description no longer says "a Fable sub-agent" (for example "a critic sub-agent");
  - the finish report names the critic (decision 7);
  - stage `features` launches as in loop step 1, so it uses the same setting.

### Tests

- **S17-R06** Config validation, in both the scripts (`ac_feature.py` exit 1, message names `critic`) and the
  guard (every call blocked):
  - valid: no key; `{"model": "fable", "effort": "high"}`; `{"model": "opus", "effort": "max"}`;
    `{"model": "inherit"}`;
  - invalid: `null`; `"fable"`; `[]`; `{}`; `{"model": ""}`; `{"model": "gpt", "effort": "high"}`;
    `{"model": "Fable", "effort": "high"}`; `{"model": "fable"}`; `{"model": "fable", "effort": "extreme"}`;
    `{"model": "inherit", "effort": "high"}`; `{"model": "fable", "effort": "high", "x": 1}`;
  - a test that the guard's and `aclib`'s value lists are equal.
- **S17-R07** `init_config.py`: no critic flags write `{"model": "fable", "effort": "high"}`;
  `--critic-model opus --critic-effort medium` writes those; `--critic-model sonnet` writes effort `high`;
  `--critic-model inherit` writes `{"model": "inherit"}`; `--critic-model inherit --critic-effort high` fails and
  writes no config; an unknown model or effort fails (argparse choices).
- **S17-R08** Command text:
  - critic: the launch names the three forms (absent → Fable / high, named → its model and effort, `inherit` →
    neither) and the no-config default. `test_critic_rules` no longer pins a hard-coded `` `model: "fable"` ``
    launch but still finds "never review in its place". The description has no "Fable sub-agent";
  - init: the critic question in setup step 2, the summary line, the two flags in step 4, the verify-mode line.
- **S17-R09** Existing installs: a config fixture written by 0.1.4 (no `critic`) passes `validate_config`, the
  guard and `doctor` unchanged.

### Docs

- **S17-R10**
  - `docs/CONFIG.md`: the `critic` row (optional, default, forms), the rules (amend "every key is present" to
    "every key except `critic`"; the two value lists; the guard checks it too), the example with `critic`.
  - `docs/DESIGN.md`: §6 critic row ("model and effort from the config, default Fable / high"), a §7 bullet
    "Critic model" with decisions 2, 5 and 6, and a decision-log entry dated on approval.
  - `docs/WORKFLOW.md`: the critic paragraph names the setting and how to change it (edit the config, run
    `/speckit-ac-init` to verify).
  - `CHANGELOG.md` `[Unreleased]`: an "Added" entry; existing configs keep Fable / high, and `speckit-ac upgrade`
    brings the new command text.
  - `tests/e2e/RUNBOOK.md:89`: note which critic model ran, or that the configured model was unavailable.
  - `docs/steps/TRACKER.md`: row 17 and its notes; remove the 2026-11-08 backlog item.
  - Nothing in this spec, its plan or its notes names a consumer project or comes from one (these files travel to
    `<personal-repo>` with 0.1.5).

## Acceptance checks

| ID | Check | Covers |
|---|---|---|
| S17-A01 | `uv run pytest -q --tb=short` passes on CPython 3.14 and 3.11 | all |
| S17-A02 | The R06 and R07 tests pass. Each of these mutations fails at least one test: requiring `critic`; accepting `inherit` with an effort; accepting a named model without effort; accepting an unknown effort; the guard skipping the `critic` check; `init_config.py` not writing the key | R01–R03 |
| S17-A03 | The R08 tests pass | R04, R05 |
| S17-A04 | The R09 test passes: a 0.1.4 config is valid with no change | decision 1 |
| S17-A05 | Manual, by the user, in `<e2e-sample>` after `speckit-ac upgrade` from this branch: `/speckit-ac-critic spec` with `{"model": "inherit"}` starts the critic without `model` / `effort`; with `{"model": "sonnet", "effort": "low"}` it passes both; with no key it passes Fable / high. Result in the tracker notes | R05 |
| S17-A06 | CONFIG, DESIGN, WORKFLOW, changelog, runbook and tracker entries exist; the backlog item is gone. No local absolute path and no consumer-project name in any changed file | R10 |

## Out of scope

- The 0.1.5 release and the tests-analyze scope (step 18).
- A `critic` setting per stage, or per run through the command's arguments.
- An effort with `inherit` (the main agent's model with another effort).
- Full model IDs (`claude-opus-5-5`) or any value outside the Agent tool's aliases.
- Asking the critic question in verify mode, or a command that changes the config.
- The global `speckit-critic` skill this command was ported from (`~\.claude\skills\speckit-critic\`).
- Recording the model inside each critic report (the template stays as it is).

## Risks

| # | Risk | Mitigation |
|---|---|---|
| 1 | Claude Code adds or renames a model alias or effort level, and the closed lists refuse it | A patch release updates both lists (one place each, R01). The alternative in decision 3 is recorded |
| 2 | A hand edit breaks `critic`, and the guard then blocks every tool call, also edits to the config | The message names the key and the allowed values. The user edits the file outside Claude Code, as for any broken key (CONFIG.md) |
| 3 | With `inherit`, the critic runs on the same model as the author and is less independent | Fable / high stays the default; the init question says that `inherit` reviews with the author's model |
| 4 | The main agent misreads the config and launches the wrong model | The setting is shown in the finish report (decision 7); the command text names the three forms literally (R08) |
