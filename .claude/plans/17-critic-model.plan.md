# Plan — Step 17: critic model and effort chosen at `/speckit-ac-init`

Spec: `docs/steps/17-critic-model.spec.md` (approved by the user on 2026-12-03 by asking to run `/spec-implement`).

## Facts inspected (2026-12-03)

- `aclib.validate_config()` (`aclib.py:148`) and `guard.load_config()` (`guard.py:123`) check required keys from
  `STRING_KEYS`, `LIST_KEYS`, `ENUM_KEYS` (`aclib.py:20–23`, `guard.py:41–44`); unknown keys are ignored. Neither
  rejects extra keys, so an existing config with no `critic` stays valid if the check runs only when the key is
  present.
- `deploy.py` (`:254`, `:452`, `:681`, `:1018`) validates through `aclib.validate_config()`; `doctor`,
  `install`, `upgrade` therefore inherit the new rule with no code change.
- `init_config.build(args, root)` reads `args.<attr>` directly (`init_config.py:97–130`); the test helper
  `config_args()` (`tests/test_init.py:269`) builds an `argparse.Namespace`, so it must get the two new
  attributes.
- `tests/acproject.CONFIG` (`acproject.py:15–29`) has no `critic`: it is a 0.1.4-shaped config used by the
  guard, script and deploy tests, including `test_doctor_config_ok_and_blocks` (`test_deploy.py:796`).
- `test_critic_rules` (`test_commands.py:292`) pins `` `model: "fable"` `` and `` `effort: "high"` ``;
  `test_init_rules` (`:260`) pins init text.
- `ac_feature.py` loads the config with `aclib.load_config()` → `validate_config`, so a broken `critic` makes it
  exit 1 (the critic command's first script call).
- The Agent tool's `model` enum in this Claude Code build: `sonnet`, `opus`, `haiku`, `fable`; `effort`:
  `low`, `medium`, `high`, `xhigh`, `max` (from this session's tool schema).

## Assumptions

| # | Assumption | Confidence | Consequence if wrong | Validation |
|---|---|---|---|---|
| 1 | No test or tool rejects unknown top-level config keys, so adding `critic` to written configs breaks nothing | 0.9 | Existing tests or doctor fail on the new key | Full test run (step 9) |
| 2 | Claude Code's Agent tool accepts `effort` and `model` as separate optional parameters, and omitting both runs on the main model | 0.85 | `inherit` launches would fail or run another model | Tool schema in this session; manual S17-A05 by the user |
| 3 | No test pins the exact critic or init command text beyond the asserted substrings | 0.8 | Text tests fail after the edit | Run `test_commands.py` after step 5 |
| 4 | Frontmatter `description` has no length limit enforced by tests or spec-kit for this change | 0.8 | Manifest/command test fails | `test_commands.py`, `test_package.py` |

No assumption is blocking (none below 0.7 with high consequence).

## Steps

1. **`aclib.py` — critic rule (S17-R01, R02).** Add `CRITIC_MODELS = ("fable", "opus", "sonnet", "haiku",
   "inherit")`, `CRITIC_EFFORTS = ("low", "medium", "high", "xhigh", "max")`, `DEFAULT_CRITIC = {"model":
   "fable", "effort": "high"}`. Add `_check_critic(value)`: valid iff `value` is a dict and either
   `value == {"model": "inherit"}` (exact keys) or its keys are exactly `{"model", "effort"}` with `model` in
   `CRITIC_MODELS` minus `inherit` and `effort` in `CRITIC_EFFORTS` (string type checked, so `True`/lists never
   match). Otherwise `AcError(f"{CONFIG}: key critic must be {{\"model\": <fable|opus|sonnet|haiku>, \"effort\":
   <low|medium|high|xhigh|max>}} or {{\"model\": \"inherit\"}}")` (built from the tuples). Call it in
   `validate_config()` after the enum loop, only when `"critic" in cfg`. Add `critic_setting(cfg) -> dict`:
   a copy of `cfg["critic"]` when present, else a copy of `DEFAULT_CRITIC`. Validation does not modify the key.
   Update the docstring ("schema 1, docs/CONFIG.md").
2. **`guard.py` — same rule, standalone (S17-R01, decision 4).** Same two tuples next to `ENUM_KEYS`, a
   `check_critic(value)` raising `ValueError` with the same message, called in `load_config()` after the enum
   loop when the key is present. No other guard change.
3. **`init_config.py` (S17-R02, R03).** Arguments `--critic-model` (choices `aclib.CRITIC_MODELS`, default
   `aclib.DEFAULT_CRITIC["model"]`) and `--critic-effort` (choices `aclib.CRITIC_EFFORTS`, default `None`). In
   `build()`: `inherit` with an effort → `AcError("--critic-effort is not allowed with --critic-model inherit
   (the critic then runs on the main agent's model and effort)")`, raised before anything is written; `inherit`
   → `{"model": "inherit"}`; otherwise `{"model": m, "effort": e or aclib.DEFAULT_CRITIC["effort"]}`. No other
   copy of the default exists; the tests compare with `aclib.critic_setting({})` / `DEFAULT_CRITIC`. Key `critic` written after `testFramework`. Usage docstring
   gets the two flags.
4. **`speckit.ac.init.md` (S17-R04).**
   - Setup step 2: a **Critic** bullet after "Extra spec inputs": always ask, three options (Fable / high
     default; another model and effort → ask model from `fable`, `opus`, `sonnet`, `haiku`, then effort from
     `low`, `medium`, `high`, `xhigh`, `max`; the main agent's model `inherit`, reviewing with the author's own
     model, so less independent), one sentence on what the critic is.
   - Step 3: the summary lists the critic (model / effort, or "main agent's model"), default or chosen.
   - Step 4: `--critic-model <model>` plus `--critic-effort <effort>` for a named model; none for `inherit`.
   - Verify step 1: show the critic setting; "Fable / high (default)" when the key is absent.
   - Report: the config values include the critic setting.
5. **`speckit.ac.critic.md` (S17-R05, decision 6, 7).**
   - New section `## Critic setting` after "User input": the three forms literally — key absent or no config →
     `model: "fable"`, `effort: "high"`; `{"model": "<model>", "effort": "<effort>"}` → those two values;
     `{"model": "inherit"}` → neither key (the critic runs on your own model). Read it from
     `.workflow/config.json` (already validated by `ac_feature.py`). Never pass another value.
   - Loop step 1: `model` and `effort` "from the critic setting (see "Critic setting"); for `inherit`, leave
     both out". Failed launch: "(for example, the configured model is not available), stop and report the error
     and the critic setting; never review in its place".
   - Rules: "The critic is only ever the configured model (see "Critic setting"; default Fable at high effort),
     launched as a sub-agent. Never review in its place, …" (rest unchanged).
   - Finish: a first bullet "the critic setting used (model and effort, or "the main agent's model")".
   - Frontmatter: "a critic sub-agent (Fable / high unless `.workflow/config.json` sets `critic`) writes …".
   - Stage `features` already launches "as in step 1 of the loop": no change.
6. **Tests (S17-R06–R09).**
   - `tests/acproject.py`: `CRITIC_VALID` and `CRITIC_INVALID` lists (id, value), shared by guard and script
     tests so the two implementations cannot drift (as `FEATURE_FOLDERS`).
   - `test_scripts.py`: `ac_feature.py` passes for each valid form and the absent key; fails with exit 1 and
     `critic` in stderr for each invalid form. Unit: `aclib.critic_setting()` for absent / named / inherit;
     validation leaves the value untouched.
   - `test_guard.py`: each invalid form blocks a main `Read` with "AC guard error" **and** `critic` in the reason
     (so a crash in the new check cannot pass); each valid form allows it.
     A test loads `guard.py` by path and asserts its two tuples equal `aclib`'s.
   - `test_init.py`: `config_args()` gets `critic_model="fable", critic_effort=None`; build cases of R07
     (default, opus/medium, sonnet → high, inherit, inherit+effort refused); a script run with
     `--critic-model inherit --critic-effort high` exits 1 and writes no config; an unknown model and an
     unknown effort each exit 2 (argparse choices) and write no config. Existing `test_config_per_recipe` also asserts `cfg["critic"] == DEFAULT_CRITIC`.
   - `test_commands.py`: update `test_critic_rules` (three forms in the setting section; launch refers to it;
     "never review in its place" kept; description has no "a Fable sub-agent"); new init-text test for the
     question, summary, flags and verify line.
   - `test_deploy.py`: `doctor` reports the config valid for the 0.1.4 config (assert `"critic" not in CONFIG`)
     and for `{"model": "inherit"}`, and FAILs for `{"model": "inherit", "effort": "high"}`.
7. **Docs (S17-R10).** CONFIG.md (row, rules, example), DESIGN.md (§6 row, §7 bullet, decision log),
   WORKFLOW.md (critic paragraph), CHANGELOG `[Unreleased]` "Added", RUNBOOK `:89`, tracker (row 17 status,
   notes, remove the 2026-11-08 backlog item).
8. **Narrow test runs** after steps 1–3 and 4–6: the touched test files.
9. **Full run** `uv run pytest -q --tb=short` on 3.14 and `uv run --python 3.11 pytest -q --tb=short` (A01).
10. **Mutation checks (A02)** in a scratch copy of the touched files, reverted after each: requiring `critic`;
    accepting `inherit` with an effort; accepting a named model without effort; accepting an unknown effort; the
    guard skipping the check; `init_config.py` not writing the key. Each must fail at least one test.
11. **A06 scan:** changed files contain no local absolute path and no consumer-project name.
12. Tracker update; A05 stays open for the user (manual, interactive).

## Review dispositions

Round 1 (`17-critic-model.review-1.md`, REVISE):

1. MAJOR, default copied into `init_config.py` — ACCEPTED: step 3 takes both defaults from
   `aclib.DEFAULT_CRITIC`; the tests compare with the helper.
2. MINOR, unknown effort untested — ACCEPTED: step 6 adds the unknown-effort script run (exit 2, no config).
3. MINOR, weak guard assertion — ACCEPTED: step 6 asserts `critic` in the guard's reason.

Round 2 (`17-critic-model.review-2.md`, APPROVE):

1. MINOR, flag placement in the init text — ACCEPTED: step 4 appends `--critic-model` / `--critic-effort` at the
   end of the existing `` `init_config.py --solution …`` invocation (`test_commands.py:272` looks it up).
