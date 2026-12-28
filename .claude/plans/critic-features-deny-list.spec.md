# critic: the features stage does not forbid research.md, data-model.md, contracts/ and tasks.md

Source: GitHub issue #44 (milestone v0.1.8), copied verbatim.

## Problem

`/speckit-ac-critic features` gives the critic a shorter "do not read" list than `/speckit-ac-critic ac`, even though both stages are meant to judge against the requirement alone.

`src/speckit_ac/payload/commands/speckit.ac.critic.md`:

- Stage `ac` (item 7): *Do NOT read source code, unit tests, plan.md, research.md, data-model.md, contracts/, tasks.md, CLAUDE.md, or anything under the AC test project other than the golden samples…*
- Stage `features` (item 7): *Do NOT read source code, unit tests, plan.md, CLAUDE.md, or anything under the AC test project other than the feature files…*

The `features` list leaves out `research.md`, `data-model.md`, `contracts/` and `tasks.md`.

## Why it matters

On a first pass these files don't exist yet (the flow puts the `features` review before `/speckit-plan`). WORKFLOW.md "After step 6" allows a re-translation (unlock `features`, `/speckit-ac-translate`, review) after `/speckit-implement`, though, and by then all of them exist. Nothing tells the critic to stay out of them, so a fidelity review can be swayed by the solution design. WORKFLOW §2 lists them as "Never" inputs for exactly that reason: they describe the solution, not the requirement.

This rule lives only in the prompt (DESIGN §7: the critic has main-agent permissions, and the guard does not limit it), so the prompt wording is the only control.

## Expected

The `features` deny list names the same solution artifacts as the `ac` list: `plan.md`, `research.md`, `data-model.md`, `contracts/`, `tasks.md`, `CLAUDE.md`. A test in `tests/test_commands.py` pins both lists so they can't drift apart again.

