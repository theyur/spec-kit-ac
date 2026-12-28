# Step 28 — Deny a `Grep` exclusion written with `\`, and release 0.1.9

**Status:** done (2026-12-28: released as v0.1.9, tag on `ea08255`); spec-approved (user, 2026-12-28) · **Tracker row:** 28 · **Milestone:** `v0.1.9` ·
**Source of truth:** `docs/DESIGN.md`

## Goal

Fix GitHub issue #50: the guard allows the main agent's `Grep` with `*.cs !tests\<ac name>\**`, but ripgrep reads the `\`
as an escape, so the exclusion matches nothing and the search reads the step definitions. The fix is already made and
released as 0.1.9 in the successor repository (step 16; private, not named here). This step brings it in and releases it
as **0.1.9**, so the same version number means the same product behaviour in both.

## Context (inspected 2026-12-28, `master` at `7e2b15a`)

- **Clean base:** the product code here equals the successor's 0.1.8. In `src/` only comments, the payload README's link,
  and the version and license lines differ.
- **What the successor changed from 0.1.8 to 0.1.9** in `src/` and `tests/`: `hooks/guard.py`, `tests/test_guard.py` and
  the version.
- **Trial port** in a scratch clone (three-way merge): three conflicts, each next to a comment that is worded
  differently here. Resolved, `guard.py` equals the successor's but for comments (ASTs equal), and `test_guard.py` passes
  (692 tests; 660 before).
- **Test pins:** the successor also has six assertions, one case and one test for the 0.1.6–0.1.7 glob rules that are not
  here. They kill mutants its mutation tool found. With them the file has 694 tests, which pass on the trial port.
- **Docs here that are wrong:** the 0.1.7 changelog says an exclusion with `\` separators is allowed, as if it worked.
  WORKFLOW §6 says the readings of `\` were not checked live; the Windows and absolute-pattern readings have been since.
- **Milestone `v0.1.9`** holds #50 and two open questions, #45 and #46, on what the critic may read.

## Decisions to approve

1. **The fix is taken as it is.** A `Grep` glob with a `\` in a part starting with `!` is denied, with the hint to write
   `/`: in any glob, inside a brace list too (`!{bin,src\obj}/**`), and whatever folder it names. So a harmless exclusion
   (`!**/Step\Definitions/**`, `!src\obj\**`) is denied as well. `Glob` patterns and the AC roles are not affected.
2. **0.1.9 holds only this fix.** #45 and #46 move to a new milestone `v0.1.10`: a critic change in 0.1.9 would make it
   differ from the successor's 0.1.9.
3. **The missing test pins come in too** (tests only).
4. **The 0.1.7 changelog entry gets a short correction** that points to 0.1.9. The rest of that section stays.
5. **One step, three PRs into `master`,** as before: the fix; the release (tag on its merge commit); the post-release
   `0.1.10.dev0`. The user merges them. Each push, the tag, and the issue and milestone changes wait for the user's OK.
6. **No plan document or critic round:** the change went through two critic rounds where it was made, and comes in
   unchanged.
7. **The successor stays unnamed:** no name, organization, account, URL, or issue, pull-request or run number of it in
   any file, commit or PR text.

## Requirements

### Fix PR (branch `claude/port-0.1.9`)

- **S28-R01** `hooks/guard.py` behaves as in the successor's 0.1.9; only comments may differ. Comments cite issue #50.
- **S28-R02** `tests/test_guard.py`: the four cases that expected ALLOW for a `\` in an excluded part expect DENY, the
  new cases and unit tests come in, and the pins of decision 3.
- **S28-R03** Docs: WORKFLOW §6 (the rule; what was checked live), a DESIGN decision-log row, `CHANGELOG.md`
  `[Unreleased]` (Fixed, and an upgrade note) and decision 4's correction.
- **S28-R04** Tracker row 28 and notes; this spec.

### Release PR (branch `release/v0.1.9`), tag, post-release PR

- **S28-R05** Version `0.1.9` in `pyproject.toml`, `extension.yml` and `uv.lock`; the dated `[0.1.9]` section with its
  compare link; `v0.1.9` in the README's release link and install line and in DESIGN's install line.
- **S28-R06** Annotated tag `v0.1.9` on the release PR's merge commit on `master`, pushed only after the PR is read as
  merged and the commit's version is `0.1.9`. The release run publishes the wheel, the sdist and the notes.
- **S28-R07** Post-release: `0.1.10.dev0`, an empty `[Unreleased]` with its link, tracker row 28 done.
- **S28-R08** #50 closed by the fix PR; #45 and #46 in milestone `v0.1.10`; milestone `v0.1.9` closed.

## Acceptance checks

| ID | Check | Covers |
|---|---|---|
| S28-A01 | The full suite passes on CPython 3.14 and 3.11, for the fix commit and for the release commit | R01, R02, R05 |
| S28-A02 | `guard.py` and the successor's 0.1.9 have equal ASTs, docstrings aside; no other file in `src/` changes except the version | R01 |
| S28-A03 | The guard run as a hook denies the two `\` globs of issue #50 with the hint, and allows both with `/` | R01 |
| S28-A04 | No added line names the successor, its organization, an account or a local path | decision 7 |
| S28-A05 | The checks on each PR pass, Sonar and coverage included | all |
| S28-A06 | The release run passes; the release has the two artifacts and the `[0.1.9]` section as notes; `uvx` from the tag prints `0.1.9` | R05, R06 |
| S28-A07 | `master` is at `0.1.10.dev0`; the milestones are as in R08 | R07, R08 |

## Out of scope

- Issues #45 and #46.
- The successor's CI, mutation tooling, and branch and release flow.
- A plain `*.cs` search from the repo root, which reads the same files (WORKFLOW §6, documented limit).
- Upgrading target projects.

## Risks

| # | Risk | Mitigation |
|---|---|---|
| 1 | A main agent that writes exclusions with `\` is stopped once and must retry | The message gives the `/` form; upgrade note |
| 2 | No mutation check exists here | The code equals the successor's, where every mutant of the changed lines was killed; the same tests come in |
| 3 | The release run fails after the tag push | The tag is never moved: run it again for the same tag, or release the next patch |
