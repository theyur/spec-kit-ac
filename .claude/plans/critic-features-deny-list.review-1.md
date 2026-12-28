# Plan review, round 1: critic-features-deny-list (issue #44)

## Independent reading of spec

I wrote this list before I opened the plan.

1. The `features` item-7 deny list in `speckit.ac.critic.md` must name `plan.md`, `research.md`, `data-model.md`, `contracts/`, `tasks.md` and `CLAUDE.md`. These are the same artifacts as in the `ac` list.
2. A test in `tests/test_commands.py` must pin both lists. If either list later loses a name, the test must fail.
3. Implied: the stage-specific endings stay different (`golden samples` for `ac`, `feature files` for `features`). The `ac` list does not change.
4. Implied: this is a prompt-only change. The spec says the prompt wording is the only control, and it does not ask for guard changes.

## Requirement coverage

| Req | Plan step | Status |
|---|---|---|
| 1 | Step 2 | Covered. The insertion point and order give the `ac` sentence with the `feature files` ending. |
| 2 | Step 1 | Covered. Both stages are checked against one full sentence, so a name dropped from either list fails the test. |
| 3 | Steps 1 and 2 | Covered. The test varies only the ending. |
| 4 | Assumption 1, "Out of scope" | Covered. |

No requirement is unmapped.

**Claims checked against the repo**

- `src/speckit_ac/payload/commands/speckit.ac.critic.md` line 63 has the full `ac` list. Line 148 has the short `features` list. The plan quotes both correctly.
- Both item-7 blocks are in `text` fences and start with the strings the plan names. The `features` fence is indented by three spaces. Each deny sentence is on one line, so the planned extraction is feasible.
- `tests/test_commands.py` line 336 is the only check on these lists, and it stops at `plan.md`. Replacing it loses nothing, because the new test checks a longer sentence in both blocks.
- The new test would fail for `features` and pass for `ac` before step 2, as the plan says.
- `docs/WORKFLOW.md` lines 401-402 limit the prompt-rule note to stage `ac`, as the plan says.
- The six names match the "Never" lists in `docs/DESIGN.md` line 66 and `docs/WORKFLOW.md` line 123.
- Tracker rows 23 and 24 are issue fixes with no step spec. Row 26 is the next free number. Assumption 3 holds.
- `CHANGELOG.md` has an empty `[Unreleased]` section, so the planned `### Fixed` entry fits.
- I found no conflict with `CLAUDE.md` or a DESIGN decision.
- Not checked: the milestones and content of issues #45 and #46. They are on GitHub, not in the repo.

## Findings

1. **[MINOR] Step 3, `docs/DESIGN.md` §7: the planned wording points to a list that is not there.**
   - The plan wants the `features` bullet to say it has "the same no-reading list as `ac`".
   - The `ac` bullet (lines 97-100) contains no such list. It names the allowed reference material and says "no code reading".
   - The six names are in DESIGN §4 (line 66), and that section is about the AC subagents, not the critic.
   - A reader of DESIGN could take the new text to mean only "no code reading". That is the same gap this issue closes in the prompt.
   - This affects documentation only. It does not affect the fix or the test.

## Verdict: APPROVE

There are no BLOCKER or MAJOR findings. The one MINOR may be declined.
