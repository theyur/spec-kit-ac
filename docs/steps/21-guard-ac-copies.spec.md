# Step 21 — The guard hides every copy of the AC folder's step definitions from the main agent

**Status:** done; A01–A05 pass, A03 and A04 verified where the step was developed, with a mutation tool that did not come here (developed elsewhere and brought in by step 16; spec-approved by the user 2026-12-04; amendments A1, A2 by the user while planning) · **Tracker row:** 21 · **Milestone:** `v0.1.5` (guard behaviour, CHANGELOG entry) ·
**Source of truth:** `docs/DESIGN.md`

## Goal

Step 20 documented a limit of the main agent's isolation rule (G2), and the user decided to close it in a later
step (2026-12-04, step 20 decision 2). After this step, the main agent cannot search the step definitions or
`Support/` of **any** copy of the AC folder through its tools. That covers the project's own AC folder, an
outside clone, a worktree under `.claude/worktrees/`, and the main checkout seen from a worktree session. It
can't search them with a `path`, without one (the search then runs in the cwd), or with a bare
`StepDefinitions/…` from a cwd inside the copy.

## Context (inspected 2026-12-04, on the base commit)

- **How G2 decides today** (`guard.py:379–417`, main agent only):
  1. **Text rule:** one input string (a write tool's path, any string of another tool, a shell command, or a
     Glob's `path`-or-cwd joined with its `pattern`) that contains `<ac name>/StepDefinitions` or
     `<ac name>/Support`, where `<ac name>` is the AC folder's last segment (`isolated_text`, `:286–287`).
  2. **Shell rules:** the cwd is inside the project's own AC folder and the command mentions
     `stepdefinitions`/`support` (`:392–396`); or the command names the AC folder and an isolated segment
     (`:398–400`).
  3. **Folder check:** for `file_path`, `notebook_path` and `path`, the project-relative path is in an isolated
     folder, or `path` equals the AC folder (`:410–417`). Paths outside `self.root` are skipped (`:413–414`).
     `self.root` is the main checkout, or the worktree under `.claude/worktrees/<x>` that holds the cwd and has
     its own config (`project_root`, `:79–90`).
- **Calls that are allowed today** (all checked by experiment on 2026-12-04):

  | Call (main agent) | Copy |
  |---|---|
  | `Grep` with `path` = the AC folder, also with `glob: "StepDefinitions/**"` | outside clone; worktree under `.claude/worktrees/` (seen from the main checkout); the main checkout (seen from a worktree session) |
  | `Glob` with `path` = the AC folder and `**/*.cs` or `**/StepDefinitions/**` | outside clone |
  | `Grep` with no `path`, or `Glob` `**/*.cs`, from a cwd inside the AC folder | outside clone **and the project's own AC folder** |
  | `Bash` `cat StepDefinitions/A.cs` from a cwd inside the AC folder | outside clone |

  The own-folder row was not in step 20's notes: a search with no `path` runs in the cwd, and the folder check
  looks only at a `path` key.
- **Calls that are denied today, and must stay denied:** every case in the `tests/test_guard.py` table; `Read`
  of a copy's step definition (text rule); `Glob` `StepDefinitions/**` in a copy (text rule on the join);
  `cd <copy> && cat StepDefinitions/…` (shell rule 2).
- **AC roles** (translator, writer, judge) are allowlists on project-relative paths. A path outside the root is
  denied by `rel()` (`:294–301`), so a copy outside the root is already closed to them. They are not changed.

## Amendments (user, 2026-12-04, while planning)

- **A1.** The search root of decision 2 has a second form. For `Glob`, it is also the folder `path` (or the cwd)
  joined with the **leading literal segments** of `pattern`: the segments before the first one that holds `*`,
  `?`, `[` or `{`. For `Grep`, the same applies to `glob`. The call is denied when **either** root is a copy or
  lies inside a copy's isolated folder. So `tests` + `App.AcceptanceTests/**` is denied. A pattern that starts
  with a wildcard (`**/StepDefinitions/**` from the repo root) stays a documented limit.
- **A2.** The text rule stays as it is (decision 5). Its missing left boundary means `MyApp.AcceptanceTests/
  StepDefinitions/…` is already denied today. R07's near-name row is therefore a search **rooted at**
  `src/MyApp.AcceptanceTests`, which must stay allowed.

## Decisions to approve

1. **What a copy of the AC folder is:** any folder whose last path segment equals the AC folder's last segment,
   ignoring case (`App.AcceptanceTests` for `tests/App.AcceptanceTests`), anywhere on disk. That is the same key
   the text rule already uses. Its isolated folders are `<copy>/StepDefinitions` and `<copy>/Support`.
   *Alternative:* match the whole `acProjectDir` as a path suffix (`…/tests/App.AcceptanceTests`). That gives
   fewer false positives, but it misses a copy that was copied somewhere else (`cp -r tests/App.AcceptanceTests
   /tmp/x`).
2. **The search root of `Grep` and `Glob`** is their `path`, resolved against the cwd, or the cwd when there is no
   `path`. The call is denied when the search root is a copy of the AC folder, or lies inside one of its isolated
   folders. This is today's own-folder rule ("a search rooted at the AC project folder itself"), applied to every
   copy and to the cwd. A search rooted **above** the AC folder (the repo root, `tests/`) stays allowed: this is
   the documented limit ("a main-agent `Grep` over the whole repo"), which is needed for normal work.
3. **Paths of the other tools** (`file_path`, `notebook_path`, and `path` of any tool) are resolved against the
   cwd and denied when they lie inside an isolated folder of any copy. That is today's folder check, no longer
   limited to the root. A write tool's path follows the same rule. Writes elsewhere outside the project stay none
   of the guard's business (`:379`).
4. **The shell cwd rule** applies to a cwd inside any copy: the command is denied when it mentions
   `stepdefinitions` or `support`, as today for the own folder. Other shell limits stay as they are and stay
   documented: a variable, a glob, and a recursive `grep` from above the AC folder.
5. **Only the main agent's G2 rule changes.** The text rule, the shell rule 2, the launch exemption, the AC
   roles, the write rules (G1/G3) and the config checks stay as they are.
6. **Behaviour change in the release notes.** A main-agent call that was allowed before can now be denied: a
   search inside any folder that has the AC folder's name. That goes in `CHANGELOG.md` (`[Unreleased]`,
   "Changed").

## Requirements

### Guard (`src/speckit_ac/payload/hooks/guard.py`)

- **S21-R01** A helper decides, for a normalised absolute path, whether it is a copy of the AC folder (its last
  segment, case-folded, equals the AC folder's last segment), and whether it lies inside a copy's isolated folder
  (a segment equal to the AC name followed directly by `stepdefinitions` or `support`, ignoring case). It
  compares path segments, never substrings, so `MyApp.AcceptanceTests` is not `App.AcceptanceTests`.
- **S21-R02** Decision 2: for `Grep` and `Glob`, the search root (`path` resolved against the cwd, or the cwd)
  is denied with the G2 message when it is a copy, or inside a copy's isolated folder.
- **S21-R03** Decision 3: `file_path`, `notebook_path` and any `path` are resolved against the cwd and denied
  when they lie inside a copy's isolated folder, inside or outside the root.
- **S21-R04** Decision 4: the shell cwd rule uses "the cwd is a copy or inside one" instead of "inside the own
  AC folder".
- **S21-R05** The guard stays standard library only and fails closed. No new config key, so the schema stays 1.

### Tests (`tests/test_guard.py`)

- **S21-R06** One table row for each "allowed today" call of the Context table, now expected DENY with the G2
  message, not a guard error. Use an outside clone, an in-project worktree, and a worktree-session view of the
  main checkout. The own-folder rows use the default project.
- **S21-R07** Allow rows that guard against false positives, each ALLOW:
  - a `Grep` rooted at the project root, at `tests/`, and at a clone's root;
  - a `Grep` or `Read` in a copy's `Features/` or `Samples/`;
  - `dotnet build` from a cwd inside a copy;
  - a folder whose name only *contains* the AC name (`MyApp.AcceptanceTests/StepDefinitions/…`);
  - a folder named `Support` that is not inside a copy (`src/Support/…`).
- **S21-R08** Each new rule is pinned: removing it or changing its condition fails at least one test. A01 checks
  this by mutation (verified where the step was developed, with a mutation tool that did not come here).

### Docs

- **S21-R09**
  - `docs/WORKFLOW.md` §6: replace step 20's limit sentences with the new rule: every copy, the search root, the
    cwd. Keep the remaining limits: Bash variables, globs, a recursive `grep` from above; a search over the whole
    repo; write content.
  - `docs/DESIGN.md` decision log: an entry dated on approval.
  - `CHANGELOG.md` `[Unreleased]`: a "Changed" entry for decision 6.
  - `docs/steps/TRACKER.md`: row 21 and its notes. Step 20's open item 1 is marked closed by step 21.
  - No local absolute path and no consumer-project name in any changed file.

## Acceptance checks

| ID | Check | Covers |
|---|---|---|
| S21-A01 | `uv run pytest -q --tb=short` passes on CPython 3.14 and 3.11 | all |
| S21-A02 | Every "allowed today" call of the Context table is denied with the G2 message; every R07 call is allowed; every existing table case is unchanged | R01–R04, R06, R07 |
| S21-A03 | Local mutation run against the base commit (verified where the step was developed, with a mutation tool that did not come here): no surviving mutant on the changed guard lines, or each survivor triaged (a test added, or recorded as equivalent with its reason) | R08 |
| S21-A04 | On the PR, a CI mutation job runs the changed guard lines; its survivors match A03 (verified where the step was developed, with a mutation tool that did not come here) | R08 |
| S21-A05 | WORKFLOW, DESIGN, CHANGELOG and tracker entries exist; no local absolute path and no consumer-project name in any changed file | R09 |

## Out of scope

- Bash commands that reach step definitions without naming them (a variable, a glob, a recursive `grep` from
  above the AC folder), and a search over the whole repo. These stay documented limits (WORKFLOW §6).
- The AC roles' rules; the write rules G1/G3; the content of a write.
- Later work on the mutation tool, which stayed where the step was developed (step 20's open items 2 and 3).

## Risks

| # | Risk | Mitigation |
|---|---|---|
| 1 | False positives: a folder that has the AC folder's name but is no copy (a NuGet cache, a build output folder) | The match needs the exact last segment plus an isolated child, or a search rooted exactly at it. R07 allow rows cover the near names. Only the main agent is affected, and only for searches inside such a folder |
| 2 | A relative `path` or a missing cwd is resolved wrong, and a call is allowed or denied for the wrong reason | Resolve with `os.path.join(cwd, path)` and `norm()`, as `rel()` does already. Rows with relative paths in R06/R07 |
| 3 | The main agent loses a search it needs: the AC folder is a project it may edit (csproj, `reqnroll.json`) | Searches *inside* the AC folder are already denied for the own folder today. Reads and edits of its project files by path stay allowed (decision 3 only denies isolated folders) |
