# Plan review 1 — step 16 (plan-critic)

Verdict: **REVISE** (1 BLOCKER, 4 MAJOR, 2 MINOR).

## Requirement coverage

R01, R03, R05, R06, R09 covered. R02 covered as written, but in conflict with the leak rule (B1). R04 partial (goal 4
"development has moved on" unmapped, stale README text). R07 covered, with no rule for mutation-tool content in the
step 21 docs (M3). R08 partial: the scan misses issue and PR numbers, SHAs and the abbreviation of the successor
(M1). R10 covered, but the closing of step 16 is unresolved (M4). Decision 7's branch name is not mapped (M2).

Checked and correct:
- `release_check.py` needs no `[Unreleased]`;
- this repository's `test_release.py` pins only `ci.yml`, `release.yml` and `sonar.yml`, the README pin and the
  newest dated section;
- `mutate` appears only in the two excluded test files;
- `test_stdlib_only.py` scans `src/` only;
- the license assertion sits after the version line, at `tests/test_commands.py:94`;
- no copied test reads the README, DESIGN, CHANGELOG, the tracker or `.github`.

## Findings

- **BLOCKER B1.** Copied tests carry the successor's issue numbers:
  - `tests/test_commands.py:581` reads `"""S17-R04 (#N): …`;
  - `tests/test_scope.py:1` reads `"""Step 18 (#M): …`.

  Decision 5 drops these from the changelog for the same reason: here they name other issues. Because R02 and A01
  require byte equality, the fix needs a third spec exception.
- **MAJOR M1.** The R08 scan in step 9 is too narrow. It misses issue and PR numbers, successor SHAs, run IDs, and
  the successor's abbreviation, which its DESIGN uses in two phrases, and step 6 copies rows from that file by
  hand. The scan must cover the full leak list over every changed file.
- **MAJOR M2.** Decision 7 names the release branch `release/v0.1.5`, but the plan works on `claude/port-0.1.5` and
  never creates or pushes `release/v0.1.5`.
- **MAJOR M3.** The step 21 docs depend on the mutation tool, which will not come in:
  - spec S21-A03 (`tools/mutate.py` against the successor's integration branch), A04 (the PR's `mutation` job),
    `:110` and `:138`;
  - plan `:132-134`, `:197` and `:208`.

  Rewriting these as "the integration branch" leaves acceptance checks for a tool that doesn't exist here. The
  plan needs an explicit rule for them.
- **MAJOR M4.** How step 16 closes is left open:
  - "done after the tag" wording in the release PR claims a result before the tag exists;
  - a follow-up PR contradicts decision 8 and Out of scope;
  - the next-step-PR convention can't fill row 16's Commit cell, because there is no next step.

  The spec must decide this.
- **MINOR m1.** After the freeze, the README still says "Or the current `master` (unreleased changes)", that
  `master` moves to the next `.dev0`, and that Copilot reviews are requested. Goal 4 is mapped to no text.
- **MINOR m2.** The CHANGELOG preamble (`:5-6`) says `master` carries the next `.dev0` and an `[Unreleased]`
  section after a release. Neither will be true.
