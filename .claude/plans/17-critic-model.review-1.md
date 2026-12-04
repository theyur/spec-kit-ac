# Plan review 1 — step 17 (plan-critic)

**Verdict:** REVISE

## Requirement coverage

| Req | Plan step | Status |
|---|---|---|
| R01 | 1, 2 | Covered. Membership in a string tuple excludes bools, ints and lists. The exact key-set check rejects extra keys. The `"critic" in cfg` check refuses `null`. Matching is case-sensitive. |
| R02 | 1 (helper), 6 (tests) | Partly covered: `init_config.py` does not use the helper (finding 1). |
| R03 | 3 | Covered. The inherit-plus-effort refusal is in `build()`, after the "never overwritten" check in `main()` (`init_config.py:146–149`), so no config is written. |
| R04 | 4 | Covered. |
| R05 | 5 | Covered. Stage `features` already launches "as in step 1 of the loop" (`speckit.ac.critic.md:130`). |
| R06 | 6 | Covered. The guard assertion is weaker than it could be (finding 3). |
| R07 | 6 | Partly covered: no unknown-effort case (finding 2). |
| R08 | 6 | Covered. |
| R09 | 6 | Covered. `test_deploy.valid_config()` returns `acproject.CONFIG` (`test_deploy.py:733–736`). |
| R10 | 7, 11 | Covered. |
| A01–A06 | 9, 10, 6, 6, 12, 11 | Covered. |

Verified against the repo:

- The line references for `aclib`, `guard`, `deploy` and `init_config` are correct.
- `config_args()` builds a Namespace.
- `test_critic_rules` pins the launch text (`test_commands.py:297`).
- `task_message.py` resolves only the placeholders it needs (`:54–58`), so a dict-valued `critic` key is harmless there.
- The guard's launch checks ignore `model` and `effort` (`guard.py:343–348`).
- `test_scripts_and_subcommands_exist` requires each flag to appear as a quoted literal in the script source (`test_commands.py:149–152`).

Not verified (the critic stopped early): whether `tests/e2e/check_stage.py` and `tests/test_e2e_tools.py:29` compare config key sets. Assumption 1 and step 9 cover this.

## Findings

1. **MAJOR — step 3 does not meet R02 and adds a third copy of the default.**
   - The spec (`:89–90`) says `init_config.py` and the tests use the effective-setting helper.
   - Step 3 hard-codes the argparse default `fable` and the literal `e or "high"`.
   - The default then lives in three places, so a later change to it can miss init.
2. **MINOR — step 6 (`test_init.py`) leaves out the unknown-effort case** that R07 lists ("an unknown model or effort fails (argparse choices)").
3. **MINOR — step 6 (`test_guard.py`) asserts only "AC guard error" for invalid `critic` forms.**
   - A crash in `check_critic` on a non-dict would still block, and the test would still pass.
   - The test should also assert that `critic` is in the reason.

The critic's overall view: the guard/aclib parity approach works, the edge-case handling is correct, existing tests and callers are acknowledged, and nothing conflicts with DESIGN.md.
