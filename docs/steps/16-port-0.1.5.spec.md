# Step 16 — Bring in 0.1.5 and release it; the last release here

**Status:** done (2026-12-04; released as [v0.1.5](https://github.com/theyur/spec-kit-ac/releases/tag/v0.1.5); amendments A1–A3 by the user after plan review 1, A4 after plan review 3) · **Tracker row:** 16 · **Source of truth:** `docs/DESIGN.md`

## Goal

Development of spec-kit-ac moved to a successor repository after v0.1.4. It is private and is not named in this
repository. There it reached **0.1.5**, and this step brings 0.1.5 back here once, then releases it.

After this step:

1. `master` holds the 0.1.5 product code (`src/`), and the tests for it;
2. the specs and plans of steps 17, 18 and 21 are here, with their tracker rows. These are the steps that change the
   product. Steps 16, 19, 20 and 22–24 of the successor are not brought in: 16 and 24 are its own branch and release
   flow, 19 and 22 its mutation-testing tooling, 20 and 23 tests only. Their tests do come in;
3. `v0.1.5` is released from `master`, with this repository's own release workflow, as 0.1.4 was (step 15);
4. this repository is frozen at 0.1.5: no `.dev0` follows, and the README and the changelog say that development
   has moved on.

This step's number, 16, is free here. In the successor, 16 is a different step that does not come in.

## Context (inspected 2026-12-04)

- **Here:** `master` at `ae27836` (the post-release PR of 0.1.4): `0.1.5.dev0`, an empty `## [Unreleased]`, steps
  0–15 in the tracker. Workflows: `ci.yml` and `release.yml` (tag on `master`), `sonar.yml`. `LICENSE` (MIT),
  `license` fields in `pyproject.toml` and `extension.yml`, `sonar-project.properties`, and a coverage config for
  Sonar in `pyproject.toml`.
- **Successor at its first commit** = this repository's `v0.1.4`, except for removals made there: no `LICENSE`,
  no `license` fields, no Sonar workflow or properties, its own URLs. In `src/`, `tools/` and `tests/` the only
  differences are the `license: MIT` line in `extension.yml` and its assertion in `tests/test_commands.py`, plus
  `tests/test_release.py`.
- **Successor `v0.1.5`, compared with its first commit:**
  - `src/`: `deploy.py`; the payload README; the commands `speckit.ac.critic.md`, `speckit.ac.init.md` and
    `speckit.ac.tests-analyze.md`; `extension.yml`; `hooks/guard.py`; the scripts `aclib.py`, `init_config.py`,
    `init_verify.py` and `summarize_trx.py`; a new `scripts/ac_scope.py`;
  - `tests/`: `acproject.py`, `e2e/RUNBOOK.md`, `e2e/check_stage.py`, and the test files for commands, deploy,
    e2e tools, guard, init, init e2e and scripts; a new `test_scope.py`. Also `test_release.py` (its own release
    flow) and a new `test_mutate.py` (its mutation tool);
  - `tools/mutate.py` (new), `docs/CONFIG.md`, `docs/WORKFLOW.md`, `README.md`, `docs/DESIGN.md`, `CHANGELOG.md`,
    the version files, `uv.lock`, its workflows, and a `[tool.uv] required-version` pin used by its CI.
- **Scanned:** no file in `src/`, in `tests/` (except `test_release.py` and `test_mutate.py`), `docs/CONFIG.md` or
  `docs/WORKFLOW.md` contains the successor's name, organization, accounts or branch names. The step docs and the
  changelog do: its branch name, pull-request and issue numbers, and run IDs.

## Decisions to approve

1. **Product code is copied whole.** `src/` comes from successor `v0.1.5`, which brings steps 17 and 18 (critic
   model, current-feature test runs) and step 21 (the stricter guard). `extension.yml` then gets its `license: MIT`
   line back, and its version becomes `0.1.5`.
2. **Tests are copied whole, except two.**
   - Every file under `tests/` comes from successor `v0.1.5`, which brings the tests of steps 20 and 23 too. The
     `license: MIT` assertion in `test_commands.py` is put back.
   - **A1:** the successor's issue numbers in two docstrings are removed: `(#N)` in `test_commands.py`
     (`S17-R04 (#N):`) and `(#M)` in `test_scope.py` (`Step 18 (#M):`). Here those numbers name other issues.
   - Not copied: `test_mutate.py` (the tool stays out, decision 3), and `test_release.py`. This repository's
     `test_release.py` stays as it is, because it pins this repository's own workflows.
3. **The mutation tool stays out:** `tools/mutate.py`, `test_mutate.py`, the mutation workflow and the uv pin.
   It is development tooling for the successor's CI. This repository's CI and Sonar stay unchanged.
4. **Docs:**
   - `docs/CONFIG.md` and `docs/WORKFLOW.md` are copied whole.
   - `README.md` and `docs/DESIGN.md` get their sections for steps 17, 18 and 21 by hand. That includes the decision
     log rows for those steps, with the successor's PR and issue numbers removed. Nothing about its branch flow,
     Copilot or mutation testing comes in.
5. **Changelog:** `## [0.1.5] - <date>` takes the successor's `[0.1.5]` section without its three release-flow
   bullets (its two branches, re-run). The `(#N)` / `(#M)` references are removed: those are issue numbers in the
   successor, and here they name other issues. The `[Unreleased]` section and its link are removed.
6. **Step docs:** the specs, plans and plan reviews of steps 17, 18 and 21 are copied. In them, the successor's
   branch names, PR and issue numbers and run IDs are replaced by neutral text ("the integration branch", "the
   step's PR") or removed. **A3:** acceptance checks and plan steps that used the successor's mutation tool or CI
   job (step 21: S21-A03, S21-A04 and their plan lines) stay, marked "verified where the step was developed, with a
   mutation tool that did not come here". The tracker gets rows 16, 17, 18 and 21. The rows for 17, 18 and 21 say "done
   elsewhere, brought in by step 16". A note says which successor steps did not come in.
7. **One PR, then the release (the step 15 flow):** release PR `release/v0.1.5` into `master`, with the code, the
   docs, version `0.1.5`, the dated changelog, the README pin `@v0.1.5` and the frozen note. After the merge, tag
   `v0.1.5` on `master` and push it. This repository's release workflow publishes.
8. **Frozen:** no `.dev0` PR, so the version on `master` stays `0.1.5`. The README status line reads "v0.1.5
   released; this is the last release in this repository". README text that only fits an active repository (the
   "current `master` (unreleased changes)" install line, "`master` moves to the next `.dev0`", Copilot review
   requests) and the changelog preamble's `.dev0` / `[Unreleased]` sentence say instead that the repository is
   frozen at 0.1.5. **A4:** the same goes for `docs/DESIGN.md` §9: its `.dev0` version rule and its Copilot
   review sentence say the repository is frozen at 0.1.5. Sonar and CI stay as they are. GitHub repository settings (for example, archiving) are the
   user's call.
   **A2:** after the release, one **closing docs-only PR** marks tracker row 16 and this spec done, with the merge
   SHA, the tag and the release run. It changes no code and no version: `master` moves past the tag by
   documentation only.
9. **GitHub here:** gh switches to this repository's account only for this step, then back. A milestone `v0.1.5`
   is created for the release PR. Each push, the tag, and creating the milestone need the user's OK in chat.

## Requirements

- **S16-R01** `src/` equals successor `v0.1.5`, except the `license: MIT` line and the version (`0.1.5`) in
  `extension.yml`.
- **S16-R02** `tests/` equals successor `v0.1.5`, except: no `test_mutate.py`; `test_release.py` is unchanged; the
  license assertion in `test_commands.py` is restored; `(#N)` and `(#M)` are removed (A1).
- **S16-R03** `docs/CONFIG.md` and `docs/WORKFLOW.md` equal successor `v0.1.5`.
- **S16-R04** `README.md` and `docs/DESIGN.md`: decision 4. `README.md`: decision 8 and the `@v0.1.5` pin.
- **S16-R05** `CHANGELOG.md`: decision 5; the link `[0.1.5]: …/releases/tag/v0.1.5`; the preamble per decision 8.
- **S16-R06** Version `0.1.5` in `pyproject.toml` and `extension.yml`; `uv.lock` regenerated (`uv lock`).
  `pyproject.toml` otherwise unchanged (license, Sonar coverage config).
- **S16-R07** The step docs and tracker rows of decision 6, and this spec.
- **S16-R08** **Clean-content scan.** No changed or added file contains the successor's organization or repository
  name or its abbreviation, account names, its corporate e-mail domain, the successor's branch names, its issue or PR numbers, commit SHAs or run IDs. No file contains a local absolute path.
- **S16-R09** pytest passes on CPython 3.14 and 3.11; `tools/release_check.py check v0.1.5` exits 0.
- **S16-R10** After the merge, with the user's OK: tag `v0.1.5` on `master`, then push it. The release run passes,
  and the release has the wheel, the sdist and the `[0.1.5]` notes. `uvx --isolated --from
  git+https://github.com/theyur/spec-kit-ac@v0.1.5 speckit-ac --version` prints `0.1.5`.
- **S16-R11** The closing docs-only PR of A2: tracker row 16 done (Verified: the release checks; Commit: the
  release PR's merge SHA and the tag), this spec's status done. With the user's OK, as every push.

## Acceptance checks

| ID | Check | Covers |
|---|---|---|
| S16-A01 | `diff -r` of `src/`, `tests/`, `docs/CONFIG.md` and `docs/WORKFLOW.md` against successor `v0.1.5` shows only the exceptions of R01–R03 (A1 included) | R01–R03 |
| S16-A02 | pytest on 3.14 and 3.11 passes; `release_check.py check v0.1.5` passes; the notes are the `[0.1.5]` section without release-flow bullets and without `#N`/`#M` | R05, R06, R09 |
| S16-A03 | The scan of R08 finds nothing (the list of patterns is run in the session, not committed) | R08 |
| S16-A04 | The release PR's checks pass (CI, Sonar, CodeQL if enabled) | R01–R08 |
| S16-A05 | Release `v0.1.5` exists with the two artifacts; `uvx` prints `0.1.5` | R10 |
| S16-A06 | The closing PR changes only the tracker and this spec; after it, `pyproject.toml` still says `0.1.5` | R11 |

## Out of scope

- The mutation tool and its CI (decision 3); the successor's branch and release flow.
- Any change to the code beyond successor `v0.1.5`.
- Repository settings: archiving, branch protection, description.
- A post-release `.dev0` (decision 8); the closing PR (A2) is documentation only.

## Risks

| # | Risk | Mitigation |
|---|---|---|
| 1 | Successor content leaks in through a step doc or the changelog | R08 scan before every commit; step docs are rewritten (decision 6) |
| 2 | Sonar flags new code (quality gate) | The release PR's Sonar result is read before merging. Issues are fixed in this PR, or the user accepts them |
| 3 | A copied test depends on something that is not here (the mutation tool, the successor's workflows) | The full suite runs before the PR (R09); a test like that would fail there |
| 4 | Pushing as the wrong gh account | gh is switched for this step only and checked with `gh auth status` before each push |
