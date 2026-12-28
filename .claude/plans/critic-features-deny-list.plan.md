# Plan: critic-features-deny-list (issue #44, for 0.1.8)

Spec: GitHub issue theyur/spec-kit-ac#44, saved verbatim at `.claude/plans/critic-features-deny-list.spec.md`.

## Requirements (from the issue's "Expected")

- **R1** The `features` deny list in `speckit.ac.critic.md` names the same solution artifacts as the `ac` list:
  `plan.md`, `research.md`, `data-model.md`, `contracts/`, `tasks.md`, `CLAUDE.md`.
- **R2** A test in `tests/test_commands.py` pins both lists so they can't drift apart.

## Evidence (observed)

- `src/speckit_ac/payload/commands/speckit.ac.critic.md`: item 7 of stage `ac` (line 63) has the full list; item 7 of
  "Stage features (report-only)" has only `source code, unit tests, plan.md, CLAUDE.md`. Both end with "or anything
  under the AC test project other than the <golden samples | feature files> listed above".
- `tests/test_commands.py`, `test_critic_rules`: `content.count("Do NOT read source code, unit tests, plan.md") == 2`
  is the only check on these lists; it stops at `plan.md`, so it passes with the gap.
- `docs/WORKFLOW.md:401` says the critic's "no code reading" rule is prompt-only "in stage `ac`"; it applies to
  `features` too. `docs/DESIGN.md` §7 states the reading limit for `ac` only.
- The same six names are the "Never" list of DESIGN §4 and WORKFLOW §2.

## Assumptions

| # | Assumption | Confidence | Consequence if wrong | Validation |
|---|---|---|---|---|
| 1 | Prompt-only change; the guard stays as is | 0.95 | Scope creep into #45 | #45 (enforcement) is on milestone v0.1.9 |
| 2 | The `ac` list's extra sentence "Judge only against the reference material." is not wanted in `features` | 0.8 | Slightly weaker prompt | "Expected" names only the artifacts |
| 3 | A tracker row without a step spec is right | 0.85 | Process gap, low impact | Rows 23 and 24 are issue fixes with no spec |

No blocking assumption, so no question to the user.

## Steps

1. **(R2)** `tests/test_commands.py`: replace the `count(...) == 2` line in `test_critic_rules` with a new test
   `test_critic_ac_stages_read_no_solution_artifact`. It takes each stage's item-7 block (the `text` fence that
   starts with `7. Acceptance criteria rules:` / `7. Feature fidelity:`) and asserts that each contains the full
   sentence `Do NOT read source code, unit tests, plan.md, research.md, data-model.md, contracts/, tasks.md,
   CLAUDE.md, or anything under the AC test project other than the {golden samples | feature files} listed above.`
   Run it first: it must fail for `features` and pass for `ac`.
2. **(R1)** `speckit.ac.critic.md`, stage `features` item 7: add `research.md, data-model.md, contracts/, tasks.md`
   between `plan.md` and `CLAUDE.md`, in the `ac` order. The new test passes.
3. **(R1, docs)** `docs/WORKFLOW.md:401`: "in stage `ac`" → "in stages `ac` and `features`". `docs/DESIGN.md` §7,
   `features` bullet: say that neither AC stage may read source code, tests or the "Never"
   files of §4, naming them (prompt rule). No decision-log row: no new decision.
4. **(R1)** `CHANGELOG.md` `[Unreleased]` → `### Fixed` entry; `docs/steps/TRACKER.md` row 26 with status, plan link and
   verification result, plus a short note under "Notes and open items". Commit column left as `not committed`.
5. Verify: `uv run pytest -q --tb=short tests/test_commands.py`, then the full suite.

## Out of scope

- Guard enforcement and git output (#45); what `spec`, `plan` and `tasks` stages may read (#46).
- `quickstart.md` and `checklists/` are in neither list, nor in the "Never" list of DESIGN §4. Reported, not changed.
- Release of 0.1.8, commit, PR.

## Review dispositions

Round 1 (APPROVE):

- F1 [MINOR] ACCEPTED: step 3 now names the files in DESIGN §7 instead of pointing to a list the `ac` bullet lacks.
