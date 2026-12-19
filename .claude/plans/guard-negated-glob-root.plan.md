# Plan: guard-negated-glob-root (issue #38)

Spec: GitHub issue theyur/spec-kit-ac#38, saved verbatim at
`.claude/plans/guard-negated-glob-root.spec.md`.

## Requirements (from the issue)

- **R1** A main-agent `Grep` with a simple glob whose literal first part is followed by a negated AC-folder part
  (`Program.cs !tests/App.AcceptanceTests/**`, and with a comma) is allowed.
- **R2** Behaviour stays as strict for everything else: a `Glob` pattern and a non-simple `Grep` glob still count as
  a whole; positive AC-folder parts are still denied.
- **R3** Consistent with DESIGN 2026-12-07 and WORKFLOW §6: a negated part of a simple Grep glob adds no search root.
- **R4** Out of scope: excluding an isolated folder by full path (`*.cs !tests/App.AcceptanceTests/Support/**`) stays
  denied (separate text rule).
- **R5** Tests cover the allow cases and deny cases (positive AC parts, non-simple globs, paths with spaces); full
  suite passes.
- **R6** Users get it via `speckit-ac upgrade` after release → CHANGELOG `[Unreleased]` entry.

## Evidence (observed)

- `Guard.search_roots()` (`src/speckit_ac/payload/hooks/guard.py:461`) iterates `[pattern] + re.split(...)`: the
  whole unsplit value is always a candidate root. For `Program.cs !tests/App.AcceptanceTests/**` the whole value's
  leading literal segments are `Program.cs !tests`, `App.AcceptanceTests` → a root named after the AC folder.
- Caller `guard.py:601`: each root is checked with `is_copy(root) or in_isolated(root)`.
- `simple_glob()` (`guard.py:274`) and `glob_parts()` (`guard.py:296`): for a simple glob, Claude Code and the guard
  split alike, so the parts are exactly the globs Claude Code uses; the whole value is never itself a glob.
- The text rule (`isolated_text` over all input strings, `guard.py:590`) is independent of `search_roots` and is what
  still denies R4's case.
- A prepared fix exists as local commit `6fed39d` on `fix/guard-negated-glob-root` (one parent: `f0bc9de`, the
  base of this worktree), changing `guard.py`, `tests/test_guard.py`, `CHANGELOG.md`.

## Assumptions

| # | Assumption | Confidence | Consequence if wrong | Validation |
|---|---|---|---|---|
| 1 | The prepared commit `6fed39d` is the intended fix and may be brought into this worktree (not committed) | 0.85 | Duplicate/divergent fix | Issue text names that branch as the prepared fix; diff reviewed |
| 2 | For a simple glob (once `\` is folded), Claude Code never uses the whole unsplit value as a glob | 0.85 | Dropping the whole value could under-deny | The 0.1.6 negation skip (DESIGN 2026-12-07, checked live in PR 29) already relies on the identical split. Residual: a `\` directly before a space/comma (`Program.cs\ !tests/App.AcceptanceTests/**`) — if Claude Code kept it as one token, it would only reach a folder literally named `Program.cs/ !tests/App.AcceptanceTests`, the same contrived class the 0.1.6 pattern-rule skip already allows; reported as a gap |
| 3 | No DESIGN.md / WORKFLOW.md change needed: DESIGN 2026-12-07 already states the rule; the code didn't meet it | 0.8 | Docs drift | Re-read DESIGN row 263 and WORKFLOW §6 |
| 4 | No TRACKER step needed (bug fix, not a numbered step) | 0.7 | Process gap, low impact | Commit history: PR #29/#35 fixes had no step file |
| 5 | Empty split parts (leading/trailing space or comma) yield root = base, harmless | 0.9 | Spurious deny only if base itself isolated, already denied | Read code |

## Steps

1. Bring the fix in without committing: `git cherry-pick -n 6fed39d` in this worktree. It adds to `NEW_CASES` in
   `tests/test_guard.py` (all main agent, `pattern: "x"`, from the repo root): ALLOW Grep
   `Program.cs !tests/App.AcceptanceTests/**`, ALLOW Grep `Program.cs,!tests/App.AcceptanceTests/**`; DENY Grep
   `Program.cs tests/App.AcceptanceTests/*.cs`, `Program.cs,tests/App.AcceptanceTests/*.cs`,
   `my tests/App.AcceptanceTests/*.cs`; DENY Glob `tests/App.AcceptanceTests/x y/../*.cs`; DENY Grep (not simple)
   `tests/App.AcceptanceTests/x y/../[HR]*.cs` and `Program.{cs,fs} !tests/App.AcceptanceTests/**`; plus the
   CHANGELOG entry and a `search_roots` docstring change. (R1, R2, R5, R6)
2. Keep the prepared commit's rule as is: "simple" is the documented one (DESIGN 263, WORKFLOW §6: once `\` is
   folded), and for a simple Grep glob only its parts count. No second meaning of "simple". Only polish the
   `search_roots` comment if it misstates this. (R1–R3; review-2 F1, F2)
3. Add test cases to `NEW_CASES` (R3–R6; review-1 F3, F5; review-2 F1):
   - ALLOW Grep `*.cs !tests/App.AcceptanceTests/**` (spec row 1) — skip if an equivalent exists;
   - ALLOW Grep `Program.cs !tests\App.AcceptanceTests\**` and `Program.cs,!tests\App.AcceptanceTests\**` (the
     Windows spelling of the issue's globs; simple once folded);
   - DENY Grep `Program.cs tests/App.AcceptanceTests/Features/../*.cs` and the comma version: a positive part of a
     simple glob whose root normalises to the AC folder, decided only by `search_roots` (the pattern rule does not
     fire: the AC name is followed by the literal `Features`);
   - DENY Grep `*.cs !tests/App.AcceptanceTests/Support/**` (R4, text rule) — skip if an equivalent exists.
4. Prove the tests pin the change, in scratchpad copies only (review-1 F3; review-2 F3, F4):
   (a) against the `f0bc9de` guard, the four issue-shaped ALLOW rows (`Program.cs …`, both slash spellings, space and
   comma) are denied; spec row 1 is allowed on both (regression anchor, expected to pass);
   (b) each mutant of the changed loop makes at least one case fail: drop all parts of a simple glob; keep the whole
   value always; test "simple" on the raw (unfolded) glob; drop the whole value for a Glob; drop it for a non-simple
   Grep glob.
5. Differential consistency check in the scratchpad (review-1 F2; review-2 F5): compare full `Guard.main()`
   decisions of `f0bc9de` and the new guard over generated Grep globs and Glob patterns. Expect no allow→deny and
   every deny→allow a Grep glob that is simple once folded. This is a consistency check, not proof of Assumption 2;
   Assumption 2's support is that the 0.1.6 negation skip (`glob_parts`, `pattern_reaches_isolated`) already depends
   on the same split, so this change adds no new trust in it. No live Claude Code check (declined, see dispositions).
6. Run `uv run pytest -q --tb=short`; report PASS counts or the failures. (R5)
7. Confirm the CHANGELOG `[Unreleased]` entry matches the change and mentions the Windows `\` spelling. (R6)
8. Do not commit. In the final report, ask the user whether to add a TRACKER entry (PR 29 has one, row 22).
   (review-1 F4)

## Review dispositions

### Round 1 (`guard-negated-glob-root.review-1.md`, REVISE)

- F1 MAJOR — first ACCEPTED (raw-simple test), then **DECLINED in round 2**: that test re-broke the issue for the
  Windows spelling and added an undocumented second meaning of "simple" (review-2 F1, F2). Reason: the documented rule
  (simple once folded) is the agreed design; the residual `\ ` case is a contrived folder name of the same class the
  0.1.6 negation skip already accepts. Recorded in Assumption 2 and reported to the user as a gap.
- F2 MAJOR — ACCEPTED: step 5 now compares full `Guard.main()` decisions instead of the false criterion (the
  independent-model clause was dropped in round 2, F5: it could not fail by construction).
- F3 MAJOR — ACCEPTED: step 3 adds `Program.cs tests/App.AcceptanceTests/Features/../*.cs` (+ comma), decided only by
  `search_roots`; step 4 adds the old-guard and mutation checks.
- F4 MINOR — ACCEPTED: step 8 asks the user about a TRACKER entry; Assumption 4 confidence kept at 0.7.
- F5 MINOR — ACCEPTED: step 3 adds spec row 1 as an ALLOW case.
- F6 MINOR — ACCEPTED: step 1 lists the cases the cherry-pick brings in.

### Round 2 (`guard-negated-glob-root.review-2.md`, REVISE)

- F1 MAJOR — ACCEPTED: step 2 reverts to the prepared commit's rule; step 3 adds ALLOW cases for the Windows spelling;
  the `Program.cs\ !…` DENY case is dropped.
- F2 MAJOR — ACCEPTED: no second meaning of "simple", so DESIGN/WORKFLOW stay true and Assumption 3 holds again.
- F3 MINOR — ACCEPTED: step 4(a) expects spec row 1 to pass on the old guard.
- F4 MINOR — ACCEPTED: step 4(b) lists the five mutants.
- F5 MINOR — ACCEPTED (reworded as a consistency check, Assumption 2's real support stated); the live Claude Code
  check is DECLINED: the change adds no new trust in the split beyond what PR 29 checked live.

### Round 3 (`guard-negated-glob-root.review-3.md`, APPROVE)

- M1 MINOR — ACCEPTED: both rows are added unconditionally (no "skip if equivalent").
- M2 MINOR — ACCEPTED: add DENY Grep `[a]*.md tests/App.AcceptanceTests/Features/../*.cs` and mutant 6
  (`[pattern] + parts` → `[pattern]`).
- M3 MINOR — ACCEPTED: round-1 F2 disposition corrected.
- M4 MINOR — ACCEPTED: CHANGELOG states the rule (a simple Grep glob is judged by its parts only).
- M5 MINOR — ACCEPTED: the final report tells the user that `fix/guard-negated-glob-root` lacks the new rows.
