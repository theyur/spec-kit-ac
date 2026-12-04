# Plan review 2 — step 16 (plan-critic)

Verdict: **REVISE** (1 BLOCKER, 1 MAJOR, 3 MINOR).

## Requirement coverage

Every requirement is mapped: R01–R11, decision 9 and checks A01–A06.

All round-1 findings are resolved in the plan text:
- B1 by step 3, R02 and A01;
- M1 in scope, though the fix introduced a new problem (B1 below);
- M2 by the header and step 10;
- M3 by step 8 (A3);
- M4 by A2 and steps 11–12;
- m1 by step 6, and m2 by step 7.

The freeze edits are compatible with `tests/test_release.py`. `test_readme_pins_the_newest_release` (`:183-186`)
needs only the exact install line. `test_changelog_has_the_newest_release_and_its_notes` (`:174-180`) still passes
once `[Unreleased]` is gone, and again after the closing PR (the version stays 0.1.5). The step order is sound.

## Findings

- **BLOCKER B1.** The step 16 plan and reviews break R08, and the plan doesn't say what happens to them.
  - The tracker links each step's plan, and earlier plans are tracked, so these files will be committed.
  - Step 9 writes the successor's abbreviation as a regex, and then says the pattern list lives only in the
    scratchpad. That contradicts A03.
  - `review-1.md` quotes the abbreviation and the successor's integration branch.

  The plan must say whether these files are committed and how they are cleaned, and remove the concrete patterns
  from its own text.
- **MAJOR M1.** Steps 11 and 12 push with the wrong gh account. Step 10 switches gh back, and steps 11–12 push the
  tag and a branch without switching to this repository's account or checking `gh auth status` (risk 4, decision
  9).
- **MINOR m1.** Step 6 brings in a step 20 decision-log row that decision 4 doesn't list. The reason is sound, but it
  goes beyond the approved spec.
- **MINOR m2.** Step 11's status "in progress (released after …)" isn't in the tracker's status list
  (`TRACKER.md:13`); use `implementing`. The same applies to step 8.
- **MINOR m3.** The new changelog link `[0.1.5]: …/releases/tag/v0.1.5` breaks the pattern of compare links for
  0.1.1–0.1.4. R05 prescribes it, so the plan follows the spec; this is noted for the user.
