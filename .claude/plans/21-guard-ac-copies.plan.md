# Plan — Step 21: the guard hides every copy of the AC folder's step definitions from the main agent

Spec: `docs/steps/21-guard-ac-copies.spec.md`, approved by the user on 2026-12-04. Amendments A1 (pattern prefix,
both roots) and A2 (the near-name R07 row, text rule kept) were approved by the user while planning and are
recorded in the spec.

## Facts inspected (2026-12-04, on the base commit)

- **`guard.py`, the G2 rule.**
  - G2 for the main agent is `:379–417`.
  - The shell cwd rule (`:392–396`) compares `norm(self.cwd)` with `norm(join(root, ac))`, using equality or
    `startswith`.
  - The folder check (`:410–417`) uses `project_rel` and skips paths outside `self.root`.
  - `norm()` (`:65`) is `realpath` + `normcase` + `/`, so it lower-cases on Windows only. `fold()` (`:70`) does
    the same for relative paths. `self.ac` is `fold(acProjectDir)`.
  - `isolated_text` (`:286`) has no left boundary. `MyApp.AcceptanceTests/StepDefinitions` matches it, so a
    `Read` there is denied today (scratch check; A2 keeps this).
- **Allowed today** (scratch checks, 2026-12-04):
  - every row of the spec's Context table;
  - `Glob` with `path` `<root>/tests` and pattern `App.AcceptanceTests/**/*.cs`;
  - `Grep` with `path` `<root>/tests` and glob `App.AcceptanceTests/**`;
  - `Glob` `**/StepDefinitions/**` from the repo root. This one stays a limit under A1.
- **`tests/test_guard.py`.**
  - Table rows take a project-relative `cwd`. `run_case` builds `str(project / cwd)`, so an absolute cwd string
    passes through unchanged.
  - The module project has `WT` (a worktree with its own config) and `BARE` (an empty folder under
    `.claude/worktrees/`).
  - `{outside}` is the parent of the temp folder.
  - Existing main-agent rows on the AC folder (`:146–151`) are denies.
  - Step 20's rows carry guard line comments (`# :416`, `# :395`, `# :403, :404 (pattern)`, …).
- **Elsewhere.**
  - No other code mirrors G2. `aclib.may_change` mirrors only the write rules.
  - The mutation tool (verified where the step was developed, with a mutation tool that did not come here) diffs commits and refuses a mapped file that has uncommitted changes.

## Assumptions

| # | Assumption | Confidence | Consequence if wrong | Validation |
|---|---|---|---|---|
| 1 | Comparing segments with `.lower()` is right on every OS (`norm` lower-cases only on Windows) | 0.9 | A copy spelled in another case is missed on POSIX | v1.0 runs on Windows only (DESIGN §2); both sides are lower-cased anyway |
| 2 | `norm()` of a path that does not exist returns it normalised | 0.95 | Outside-clone rows crash | Step 20 rows already use outside paths that do not exist |
| 3 | No existing allow row searches inside a folder named like the AC folder | 0.85 | An existing case flips to DENY | Critic round 1 found none; the full table runs in step 6, and a flip stops the step |
| 4 | Claude Code's `Grep` passes `glob` to ripgrep as **one** glob (no split on whitespace or commas), and `Glob` `pattern` is relative to its root | 0.7 | A multi-glob string such as `"*.md App.AcceptanceTests/**"` would stop at its first segment and be allowed | Cannot be checked from guard tests. Open, recorded in the tracker notes (critic finding 3) |

## Steps

1. **Helpers** (S21-R01) in `Guard`, all taking a normalised absolute path (`norm()` output) and written as plain
   loops:
   - In `__init__`: `self.ac_name = self.ac.split("/")[-1].lower()`.
   - `copy_parts(full)` → `[p.lower() for p in full.split("/") if p]`.
   - `is_copy(full)`: the last part equals `ac_name`.
   - `in_copy(full)`: some part equals `ac_name`.
   - `in_isolated(full)`: for `i in range(len(parts) - 1)`, part `i` equals `ac_name` and part `i + 1` is
     `stepdefinitions` or `support`. The bound means a path that ends at the copy does not raise (finding 13).
2. **Input values** (round-1 finding 12, fail closed; scope narrowed in round 2, finding 6):
   `def text_value(self, key)` serves only the search inputs of `Grep`/`Glob` (`path`, `pattern`, `glob`).
   - It returns `None` when the key is missing, the value is `None`, or the value is a string of whitespace.
   - It returns the string itself otherwise.
   - Any other type raises `ValueError` (a guard error, exit 2).

   The step 4 path loop keeps today's handling: a value that is not a string is skipped. So other tools' inputs
   change in no way beyond the spec.
3. **Search roots** (S21-R02, A1): `def search_roots(self)` for `Grep` and `Glob`:
   - `base = norm(os.path.join(self.cwd, path))` when `text_value("path")` is set, else `norm(self.cwd)`.
   - The extended root takes `pattern` (Glob) or `glob` (Grep) from `text_value`, swaps `\` for `/`, and keeps its
     leading segments up to the first one that holds any of `*?[{`. Then
     `norm(os.path.join(base, *literal))`, or `base` when there are none.
   - It returns both roots. `main()` denies with the G2 message when `is_copy(r) or in_isolated(r)` for either root
     (finding 1: **both**, never a replacement).
4. **Paths** (S21-R03): replace the folder loop (`:410–417`).
   - Check `file_path` and `notebook_path`, and `path` when the tool is not `Grep`/`Glob` (step 3 covers those).
     Each value that is a non-blank string is resolved as `full = norm(os.path.join(self.cwd, value))`.
   - Deny if `in_isolated(full)`, or if the key is `path` and `is_copy(full)`.
   - The old `project_rel`/`under(rel, self.isolated)` check goes away. The own AC folder is a copy, so in-root
     behaviour does not change.
5. **Shell cwd** (S21-R04): `:392–396` uses `self.in_copy(norm(self.cwd))`. The text rule, shell rule 2 and the
   launch exemption stay as they are (decision 5).
6. **Tests** (S21-R06, R07, R08) in `tests/test_guard.py`:
   - Add a module constant `OUTSIDE_AC = (Path(tempfile.gettempdir()).resolve().parent / "clone" / AC).as_posix()`.
     It is used as an absolute cwd, and `{outside}/clone/{AC}` is used in inputs.
   - **DENY rows** (each expects the G2 message, not a guard error):
     - **Copies by `path`:**
       - `Grep` with `path` = the outside copy, also with `glob: "StepDefinitions/**"`;
       - `Grep` with `path` = `{root}/{WT}/{AC}`, and with `path` = `{root}/{BARE}/{AC}`;
       - `Grep` with `path` = `{root}/{AC}`, run with cwd `WT`;
       - `Glob` with `path` = the outside copy, with `**/*.cs` and with `**/StepDefinitions/**`.
     - **No `path`, so the search runs in the cwd:**
       - `Grep` with no `path`, and `Glob` `**/*.cs`, each with cwd `AC` and with cwd `OUTSIDE_AC`;
       - `Grep` with `path` `"  "` (blank) and cwd `AC`.
     - **Relative paths, decided only by the helper:**
       - `Grep` with `path` `Support`, cwd `OUTSIDE_AC` (an isolated folder as the last two parts);
       - `Read` of `StepDefinitions/F001/A.cs` and of `Support/Shared/Ctx.cs`, cwd `OUTSIDE_AC`.
     - **Another tool's `path`:** `mcp__fs__list_directory` with `path` = the outside copy.
     - **Shell, cwd inside a copy:**
       - `Bash` `cat StepDefinitions/A.cs` and `cat Support/x.cs` with cwd `OUTSIDE_AC`;
       - `Bash` `cat ../Support/Shared/Ctx.cs` with cwd `{AC}/Features` and with cwd `OUTSIDE_AC/Features`.
         The cwd is strictly inside a copy (finding 7).
     - **A1 (the pattern walks in):**
       - `Glob` with `path` `{root}/tests`, pattern `App.AcceptanceTests/**/*.cs`;
       - `Glob` with `path` `{root}`, pattern `tests/App.AcceptanceTests/**`;
       - `Glob` with `path` `{root}/tests`, pattern `App.AcceptanceTests/{StepDefinitions,Support}/**` (finding 2);
       - the same with `App.AcceptanceTests/StepDefinition?/**` and with `App.AcceptanceTests/[S]tepDefinitions/**`,
         so each stop character is pinned (round 2, finding 2);
       - `Grep` with `path` `{root}/tests`, glob `App.AcceptanceTests/**`;
       - `Glob` with `path` = `{root}/{AC}`, pattern `Features/**`;
       - `Grep` with `path` = `{root}/{AC}`, glob `Features/**`. These two pin "both roots" (finding 1).
   - **ALLOW rows:**
     - **Searches rooted above a copy:** `Grep` with `path` `{root}`, `{root}/tests` and `{outside}/clone`.
     - **Inside a copy, outside its isolated folders:**
       - `Grep` with `path` = the outside copy's `Features`;
       - `Read` of the outside copy's `Samples/F001/a.md`;
       - `Glob` `*.feature` with cwd `{AC}/Features`;
       - `Bash` `dotnet build App.AcceptanceTests.csproj -nologo -v q` with cwd `OUTSIDE_AC`.
     - **Near names:** `Grep` with `path` `{root}/src/MyApp.AcceptanceTests` (A2); `Grep` with `path`
       `{root}/src/Support`; `Read` of `{root}/src/Support/a.cs`.
     - **Another tool's `path`:** `mcp__fs__list_directory` with `path` `{root}/src` (finding 6).
     - **Documented limits:**
       - `Glob` `**/*.cs` from cwd `{root}` (the whole repo);
       - `Glob` from `{root}` with pattern `tests/App.AcceptanceTests/Features/**`. The literal prefix stops at
         `Features`, not at the copy (finding 4).
   - **A separate test:** `Grep` with a non-string `path` (`5`) is denied as a guard error (step 2).
   - **Step 20's comments** (finding 11): in the row comments **and** in the docstrings, such as the allow-log
     test's "guard.py:553", replace the guard line numbers with the rule each test pins, for example
     `# search root`, `# shell cwd rule`, `# Glob join`, "the allow log in main()".
   - **The other-layout test** (round 2, finding 1): add a call that only the text rule decides, and keep the
     existing two. A main-agent `mcp__docs__search` with `{"query": "qa/Shop.Specs/StepDefinitions"}` has no path
     key and no search root, so only `isolated_text` denies it. That pins the `[-1]` index again under A1.
7. **Verify:**
   - Narrow run: `uv run pytest -q --tb=short tests/test_guard.py`. Then the full suite on 3.14 and 3.11, the 3.11
     one in the scratchpad venv (A01, A02). An existing case that flips stops the step.
   - **A03, without committing in the repository** (round-1 finding 8): `git clone` the checkout into the session
     scratchpad, copy the changed files over, and commit there (a throwaway clone).
   - In the clone, run the mutation tool against the base commit with `--list` first and record the count (round
     2, findings 4 and 5: an explicit base, not the clone's copy of the integration branch). Verified where the step was developed, with a mutation tool that did not come here.
   - Then run it with `--max <count>` so none is cut by `DIFF_MAX`. Triage the survivors per R08.
8. **Absorbed layers** (round-1 finding 5, round-2 findings 1 and 7): the new checks catch some calls before the
   unchanged layers do. Those layers are the text rule (`isolated_text`), the write-path text and the Glob join,
   and mutants on them can survive without `--base` showing it.
   - So, after A03, the clone runs the **whole guard**: `--full --only src/speckit_ac/payload/hooks/guard.py`
     (about 50 min, in the background).
   - Each survivor on an unchanged line gets one of two outcomes. It gets a test, if only a call that this step
     must keep deciding there can kill it. Otherwise it goes on the accepted list with its reason, for example
     "only a near-name or a symlink tells it apart" (A2: no freezing of the over-match). Survivors are named by
     their code, not by line number.
   - The five accepted equivalents of step 20 are expected among them unchanged. Delete the clone afterwards.
9. **Docs** (S21-R09):
   - **`docs/WORKFLOW.md` §6:** replace step 20's two sentences with the new rule:
     - every folder named like the AC folder;
     - the search roots (`path` or the cwd, plus the pattern's leading literal folders);
     - the shell cwd rule;
     - paths resolved against the cwd.

     Then say what this changes: from the repo root, `Glob tests/<ac>/*.csproj` or `…/**/*.feature` is now denied
     (finding 4). Then the limits that stay:
     - Bash variables, globs, a recursive `grep` from above;
     - a search rooted above the AC folder whose pattern has `*`, `?`, `[` or `{` in or before the AC folder's
       segment (`**/StepDefinitions/**`, `App.Acceptance*/StepDefinitions/**`; round 2, finding 3);
     - write content;
     - a multi-pattern Grep `glob` (assumption 4).
   - **`docs/DESIGN.md`:** a decision-log entry.
   - **`CHANGELOG.md`** `[Unreleased]` → `### Changed`: "The guard now hides the step definitions and `Support/` of
     every folder named like the AC project folder (a clone, a worktree) from the main agent's searches and paths,
     also for a search with no `path` (it runs in the current folder) or with a pattern that leads into such a
     folder. Main-agent searches inside such a folder, such as `Glob tests/<ac>/*.csproj`, are now blocked."
10. **Tracker:**
    - Row 21: status, links and the verified numbers.
    - Notes: A1 and A2; the text rule's missing left boundary; the common-name collision (an AC folder named like
      `specs`, finding 10); assumption 4; the accepted mutants from step 8; step 20's open item 1 closed.
    - A05 path scan.
11. **On the PR** (A04): the CI mutation job runs the changed guard lines, and its survivors match A03 (verified where the step was developed, with a mutation tool that did not come here).

## Review dispositions

Round 1 (`21-guard-ac-copies.review-1.md`, REVISE, 1 BLOCKER):

1. BLOCKER, A1 replaced the root — ACCEPTED: both roots are checked (step 3); two rows pin it (step 6).
2. MAJOR, `{` not a stop character — ACCEPTED: `*?[{` (step 3); a brace row.
3. MINOR, assumption 4 circular — ACCEPTED: marked open, recorded in the tracker and WORKFLOW limits.
4. MINOR, A1 false positives unnamed — ACCEPTED: named in WORKFLOW and CHANGELOG (step 9); `Features/**` ALLOW row.
5. MAJOR, redundant layers `:388` and the Glob join — ACCEPTED: step 8 checks their mutants and records the
   unkillable ones as accepted. Dropping them would conflict with decision 5.
6. MAJOR, no ALLOW row for a non-search `path` — ACCEPTED: `mcp__fs__list_directory` `{root}/src` (step 6).
7. MAJOR, "inside a copy" cwd not pinned — ACCEPTED: rows with cwd `{AC}/Features` and `OUTSIDE_AC/Features`.
8. MAJOR, temporary commit — ACCEPTED: a throwaway clone in the scratchpad; nothing committed in the repository.
9. MINOR, A2 needs the user — ACCEPTED: asked; the user chose to keep the text rule (spec amendments).
10. MINOR, common-name collision — ACCEPTED: a tracker observation.
11. MINOR, stale line comments — ACCEPTED: comments name rules, not lines (step 6).
12. MINOR, non-string `path` fails open — ACCEPTED: `text_value` raises (step 2); a guard-error test.
13. MINOR, `in_isolated` bound — ACCEPTED: `range(len(parts) - 1)` (step 1).

Round 2 (`21-guard-ac-copies.review-2.md`, REVISE, no BLOCKER):

1. MAJOR, the text rule's `[-1]` loses its only killer under A1 — ACCEPTED: a text-rule-only call in the
   other-layout test (step 6). Absorbed layers are found by a full guard run on the clone, not by a hand list
   (step 8), which also covers the unverified "other rows".
2. MINOR, `?` and `[` not pinned — ACCEPTED: two DENY rows (step 6).
3. MINOR, limit wording too narrow — ACCEPTED: step 9 wording.
4. MINOR, the clone's copy of the integration branch — ACCEPTED: an explicit base commit (step 7).
5. MINOR, `DIFF_MAX` — ACCEPTED: `--list` first, then `--max <count>` (step 7).
6. MINOR, `text_value` scope — ACCEPTED: the raise is limited to the search tools' inputs; the path loop skips
   non-strings as today (steps 2 and 4).
7. MINOR, step 8 has no mechanism and stale lines — ACCEPTED: a full guard run; survivors are named by their code.
8. MINOR, the docstring line reference — ACCEPTED (step 6).
9. MINOR, the `*/StepDefinitions/**` ALLOW row freezes a bypass — ACCEPTED: row dropped; the limit stays in the
   docs only.

Round 3 (`21-guard-ac-copies.review-3.md`, APPROVE):

1. MINOR, A03 recorded before step 8's tests — ACCEPTED: after step 8, re-run against the base commit in the clone; that
   run is the recorded A03 list.
2. MINOR, WORKFLOW `:290` sentence — ACCEPTED: step 9 rewrites "a main-agent `Grep` over the whole repo is blocked
   only if its `path` points into the AC folders" together with step 20's sentences.
3. MINOR, multi-pattern Grep `glob` — ACCEPTED: `search_roots` also takes each part of `glob` split on whitespace
   and commas (the whole string stays a candidate too, so this only adds roots); rows `"*.md App.AcceptanceTests/**"`
   and `"*.md,App.AcceptanceTests/**"` from `tests` → DENY. Assumption 4 is then about `pattern` only.
