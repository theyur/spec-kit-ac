# Plan — step 16: bring in 0.1.5 and release it; the last release here

Spec: `docs/steps/16-port-0.1.5.spec.md` (amendments A1–A4). Work branch `claude/port-0.1.5` from `origin/master`
(`ae27836`), in a worktree of this repository; it is pushed as `release/v0.1.5` (decision 7, step 10). Source: the successor's `v0.1.5` tag, exported read-only to the session scratchpad
(`<scratchpad>/port/succ015`). Its first commit is exported to `<scratchpad>/port/succ-import`, and this repository's
`v0.1.4` to `<scratchpad>/port/p014`. Nothing is written into the successor's checkout.

## Facts inspected (2026-12-04)

- `diff -r p014 succ-import` (this repository's `v0.1.4` against the successor's first commit), in `src/`, `tests/`
  and `tools/`: only `extension.yml` (`license: MIT` removed there), `tests/test_commands.py` (its assertion,
  `:94`) and `tests/test_release.py` differ. `docs/CONFIG.md` and `docs/WORKFLOW.md` are equal.
- `master` against `v0.1.4`: only the post-release files differ (version, changelog, tracker, step 15 spec).
- Successor `v0.1.5` against its first commit, without step docs:
  - `src/`: `deploy.py`, payload `README.md`, `commands/speckit.ac.{critic,init,tests-analyze}.md`,
    `extension.yml`, `hooks/guard.py`, `scripts/{aclib,init_config,init_verify,summarize_trx}.py`, and the new
    `scripts/ac_scope.py`;
  - `tests/`: `acproject.py`, `e2e/RUNBOOK.md`, `e2e/check_stage.py`, `test_{commands,deploy,e2e_tools,guard,init,
    init_e2e,scripts}.py`, the new `test_scope.py`, the new `test_mutate.py`, `test_release.py`;
  - `tools/mutate.py` (new); `docs/CONFIG.md`, `docs/WORKFLOW.md`, README, DESIGN, CHANGELOG, versions, `uv.lock`;
    workflows; `pyproject.toml` (`[tool.uv] required-version`).
- `mutate` is referenced only by `tests/test_mutate.py` and `tests/test_release.py` (grep over `tests/` and `src/`);
  `src/` has no `# mutate: skip` pragma.
- Steps 20 and 23 changed no file under `src/` (`git show --stat` of their commits): step 20 changed
  `tests/test_guard.py`, `docs/WORKFLOW.md` and one DESIGN decision-log row; step 23 changed `tests/test_init.py`
  and `tests/test_scripts.py`. Step 21 changed `guard.py`, `test_guard.py`, `WORKFLOW.md`, CHANGELOG and one
  DESIGN row; its DESIGN row starts "(user, closes step 20's limit)".
- README product changes since the import: only "the critic's model" in the "Everything else … is detected or
  asked once" sentence, plus the status line and the pin. The rest is the successor's flow (its branches,
  Copilot, mutation, uv pin).
- DESIGN product changes: §7 command table rows for tests-analyze and critic; §7 "Critic model (step 17)" bullet;
  §8 tests-analyze bullet; decision-log rows 17, 18, 20, 21. The rest is the successor's flow (§9 releases, PR
  gates, `tools/` sentence, rows 16, 19, 22, 24).
- This repository's `tests/test_release.py` (unchanged by this step) pins: the changelog has the newest release
  and its notes; the README pins the newest dated version; the workflows `ci.yml`, `release.yml`, `sonar.yml`;
  the tag-on-master check.
- Tracker columns are the same in both: `# | Step | Status | Spec | Plan | Verified | Commit`. The successor's
  "Notes and open items" has a bullet per step; those of 17, 18 and 21 come in (decision 6).

## Assumptions

| # | Assumption | Confidence | Consequence if wrong | Validation |
|---|---|---|---|---|
| 1 | The copied tests pass here without the mutation tool and the successor's workflows | 0.9 | A test fails, the copy must be cut | Full suite before the PR (step 8); grep showed `mutate` only in two excluded files |
| 2 | Step 20's DESIGN row is not needed: `WORKFLOW.md` (copied whole) carries its text, and step 21's row can drop its reference to step 20 | 0.85 | A reader misses step 20's decision | Round 2 m1: decision 4 lists rows 17, 18 and 21 only; the tracker note names step 20 among the steps not brought in |
| 3 | This repository's Sonar quality gate may flag the new code, but it does not block a self-merge | 0.6 | The PR waits for fixes | Read the Sonar result on the PR (A04); fix in this PR or ask the user |
| 4 | `uv lock` here, without the successor's uv pin, changes only the project's version line in `uv.lock` | 0.85 | A wider lock change | `git diff uv.lock` after `uv lock` |
| 5 | `release_check.py` is unchanged between `v0.1.4` and successor `v0.1.5` | 0.95 | `tools/` would need the copy too | `diff` of `tools/release_check.py` (step 1) |

## Steps

1. **Check `tools/`.** `diff p014/tools/release_check.py succ015/tools/release_check.py` must be empty (assumption
   5). `tools/mutate.py` is not copied (S16-R03 scope, decision 3).
2. **Copy `src/` (S16-R01).** Replace `src/` with `succ015/src/` (delete and copy, so `ac_scope.py` is added and no
   file is left over). Then in `extension.yml`: put back `  license: MIT` at the line it had in `v0.1.4`, and set
   `version: "0.1.5"`.
3. **Copy `tests/` (S16-R02).** Replace `tests/` with `succ015/tests/`, then restore this repository's
   `tests/test_release.py` from `master` and delete `tests/test_mutate.py`. Put back the
   `assert re.search(r"^  license: MIT$", manifest, re.MULTILINE)` line in `test_commands.py`, at its `v0.1.4`
   place (after the version assertion, `:94`). A1: remove ` (#N)` from the docstring `S17-R04 (#N):` in
   `test_commands.py` and ` (#M)` from `Step 18 (#M):` in `test_scope.py`. These are the only two successor numbers in `tests/`:
   the added lines of `diff -r p014/tests succ015/tests`, plus the new files, were grepped for `#\d+`, SHAs and run
   IDs.
4. **Copy docs (S16-R03).** `docs/CONFIG.md` and `docs/WORKFLOW.md` from `succ015`.
5. **Versions (S16-R06).** `pyproject.toml` `version = "0.1.5"` (nothing else changes there); `uv lock`; check the
   lock diff is the version line only.
6. **README and DESIGN (S16-R04).**
   - README: status "**Status: v0.1.5 released; this is the last release in this repository**" with the existing
     changelog link and the rest of the paragraph; the pin `@v0.1.5`; "the critic's model" added to the
     "Everything else" sentence. Freeze text (decision 8): the "Or the current `master` (unreleased changes)"
     install block goes, replaced by one sentence that `master` is frozen at 0.1.5 and gets no further changes;
     in the PR-flow section, "Then `master` moves to the next `.dev0` version" and the Copilot review sentence
     are replaced by "This repository is frozen at 0.1.5; no further releases or `.dev0` versions follow."
     `test_release.py` reads only the pin line, so this is safe (checked at `:183-190`).
   - DESIGN: the two §7 table rows, the §7 "Critic model (step 17)" bullet, the §8 tests-analyze bullet, the pin
     `@v0.1.5` in §9, and decision-log rows 17, 18 and 21 (decision 4; no row for step 20). In the rows, "GitHub
     issue #N/#M for 0.1.5" becomes "for 0.1.5", and step 21's "(user, closes step 20's limit)" becomes "(user)".
     Nothing else of the successor's DESIGN comes in.
   - DESIGN §9 freeze text (A4): the version rule ("after a release, the first change on `master` moves it to the
     next `.dev0` …") and the "user requests Copilot reviews" sentence say instead that the repository is frozen
     at 0.1.5.
7. **Changelog (S16-R05).** The preamble's sentence "After a release, `master` carries the next `.dev0` version
   and an `## [Unreleased]` section until the next release." becomes "0.1.5 is the last release in this
   repository." Replace `## [Unreleased]` / `_Nothing yet._` with the successor's `[0.1.5]` section, dated today
   (2026-12-04, the day this PR is opened):
   - remove its three release-flow bullets (the CI branches, where releases come from, the re-run branch);
   - remove " (#M)" twice, and any "#N";
   - replace the `[Unreleased]` link definition with `[0.1.5]: https://github.com/theyur/spec-kit-ac/releases/tag/v0.1.5`.
8. **Step docs and tracker (S16-R07).**
   - Copy `docs/steps/{17-critic-model,18-current-feature-run,21-guard-ac-copies}.spec.md` and
     `.claude/plans/{17,18,21}-*.{plan,review-*}.md`.
   - Clean each: the successor's branch names (its integration and release branches, its work branches), PR and
     issue numbers (`#N`, `#M`, `PR #N`, `[#N](...)`), commit SHAs of the successor, run IDs and the successor's
     repository URL. Replace with neutral text ("the integration branch", "the step's PR", "the base commit") or
     drop the clause. A script in the scratchpad lists each match before and after; the edits are reviewed by
     hand, not by a blind regex.
   - A3, mutation-tool checks: in the step 21 spec, S21-A03 and S21-A04, and the plan lines that run
     `tools/mutate.py` or read the PR's `mutation` job, keep their substance and say "verified where the step was
     developed, with a mutation tool that did not come here". The successor's base SHA, its branch names and run
     IDs are removed. Step 17 and 18 docs are checked for the same pattern; they predate the tool.
   - Tracker: rows 16, 17, 18 and 21 in step order. Rows 17, 18 and 21 come from the successor with Status "done
     (elsewhere; brought in by step 16)", the Verified cell cleaned the same way, and Commit "step 16". Row 16 is
     this step. In "Notes and open items", the successor's bullets for steps 17, 18 and 21 (cleaned), and a
     bullet for step 16 that names the successor steps not brought in (16, 19, 20, 22, 23, 24: branch and release
     flow, mutation tooling, tests only, whose tests did come in).
   - The spec's status: `implementing` in the release PR, done in the closing PR (step 12).
9. **Checks (S16-R08, S16-R09).**
   - pytest on 3.14 and 3.11 (`uv run --python 3.11 --isolated`);
   - `uv run python tools/release_check.py check v0.1.5`, and `notes 0.1.5` compared with the section;
   - A01: `diff -r` of `src/`, `tests/`, `docs/CONFIG.md` and `docs/WORKFLOW.md` against `succ015`, showing only
     the exceptions;
   - the R08 scan over every changed or added file (`git diff --name-only origin/master` plus untracked), and over
     the copied DESIGN rows, changelog section and tests alike, and over this step's own spec, plan and reviews.
     Pattern categories (the concrete patterns live only in the scratchpad script, never in a committed file,
     A03): the successor's organization and repository names and its abbreviation, account names, the corporate
     e-mail domain, the successor's branch names, issue and PR references and hex SHAs and run IDs in added lines,
     and local absolute paths. Every hit is listed and judged; hits that are this repository's own (for example
     its own issue numbers in older text) are named as such.
10. **Stop and report** (spec-implement never commits or pushes). After the user's OK: commit, `gh auth switch` to
    this repository's account and check it (`gh auth status`); gh stays on that account through step 12 and is
    checked again before every push. Push the work branch as `release/v0.1.5`
    (`git push -u origin claude/port-0.1.5:release/v0.1.5`), create milestone `v0.1.5`, open the release PR
    `release/v0.1.5` → `master`, read CI and Sonar.
11. **After the merge (S16-R10), with the user's OK:** tag `v0.1.5` (annotated, as earlier tags here) on the merge
    commit on `master`, check `gh auth status`, and push it. Then check the release run, the assets and notes,
    and `uvx … @v0.1.5 speckit-ac --version`. In the release PR, row 16's status is `implementing` (the tracker's
    status list, `TRACKER.md:13`); its Verified cell says the release follows the merge.
12. **Closing docs PR (S16-R11, A2), with the user's OK:** branch `chore/close-step-16` from `master`; tracker row
    16 done (Verified: R09 results, release run, assets, notes, `uvx`; Commit: the release PR and its merge SHA,
    tag `v0.1.5`); this spec's status done. Only those two files change (A06); `pyproject.toml` stays `0.1.5`. Check
    `gh auth status`, push, open the PR, read the checks; the user merges. Then gh switches back to the other
    account, and `gh auth status` confirms it.

## Review dispositions

### Round 1 (REVISE: 1 BLOCKER, 4 MAJOR, 2 MINOR)

- **B1** (successor issue numbers in two test docstrings): ACCEPTED. The user approved spec amendment A1. Step 3
  removes `(#N)` and `(#M)`; the diff of the tests was re-grepped and found no other successor number.
- **M1** (R08 scan too narrow): ACCEPTED. Step 9's patterns now cover the abbreviation, issue and PR references,
  SHAs, run IDs and paths, over every changed file including the hand-copied DESIGN rows, the changelog and the
  tests. R08 was widened to match.
- **M2** (release branch name): ACCEPTED. The work branch is pushed as `release/v0.1.5` (header, step 10).
- **M3** (step 21 docs name the mutation tool): ACCEPTED. The user chose amendment A3: keep the checks, marked
  "verified where the step was developed", with successor SHAs, branches and run IDs removed (step 8).
- **M4** (closing step 16 unresolved): ACCEPTED. The user chose amendment A2: a closing docs-only PR (new step 12,
  R11, A06). Row 16 stays in progress in the release PR (step 11).
- **m1** (stale README text): ACCEPTED. Freeze text replaces the master install block, the `.dev0` sentence and the
  Copilot sentence (step 6, decision 8 amended).
- **m2** (changelog preamble): ACCEPTED. Step 7 rewrites it (R05 amended).

### Round 2 (REVISE: 1 BLOCKER, 1 MAJOR, 3 MINOR)

- **B1** (this step's own plan and reviews break R08): ACCEPTED. The plan, its reviews and the spec are committed
  with the release PR, as for every step, so step 9 now scans them too. The concrete patterns are gone from the
  plan (only categories remain, A03). The spec, the plan and review 1 no longer name the successor's
  abbreviation, branch names or issue numbers.
- **M1** (gh account in steps 11–12): ACCEPTED. gh stays on this repository's account from step 10 through step 12.
  `gh auth status` is checked before every push, and gh switches back only at the end of step 12.
- **m1** (step 20 DESIGN row beyond decision 4): ACCEPTED. No step 20 row comes in. Step 21's row drops "closes
  step 20's limit" (step 6, assumption 2).
- **m2** (status values): ACCEPTED. `implementing` in the release PR, `done` in the closing PR (steps 8, 11).
- **m3** (changelog link style): DECLINED. R05 prescribes the `releases/tag` link; changing it would be a spec
  change for no functional gain. It is mentioned to the user in the report.

### Round 3 (REVISE: 1 BLOCKER, 1 MINOR)

- **B1** (export folder names carry the successor's abbreviation): ACCEPTED. The scratchpad folders were renamed
  to `succ015` and `succ-import`, and the plan now uses those names everywhere.
- **m1** (DESIGN §9 still describes `.dev0` and Copilot after the freeze): ACCEPTED. The user approved
  amendment A4, and step 6 now rewrites §9's version rule and Copilot sentence as freeze text.
