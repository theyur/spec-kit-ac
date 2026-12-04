# Plan review — step 21, round 3 (plan-critic, final)

Verdict: **APPROVE**. No BLOCKER, no MAJOR.

## Requirement coverage

Every requirement maps to a step, and all round-2 fixes were checked against the code:
- **The text-rule-only call:** `mcp__docs__search` with a `query` field. Only `isolated_text` decides it, so the
  `[-1]`→`[-2]` mutant is killed.
- **Stop characters:** the `?` and `[` rows kill their mutants.
- **The diff base:** the base commit exists in the clone.
- **The tool options:** `--list`, `--max` and `--full --only` exist.
- **The `text_value` scope:** limited to Grep/Glob inputs; it only adds fail-closed cases.
- **Run cwd:** `run_guard` does not use the payload cwd as its process cwd, so `OUTSIDE_AC` is safe.

## Findings

1. **MINOR.** Step 8 may add tests after A03 without re-running `--base`. A04 must "match A03", so re-run
   `--base`, or record the final A03 list only after step 8.
2. **MINOR.** `docs/WORKFLOW.md:290` ("a whole-repo `Grep` is blocked only if its `path` points into the AC
   folders") becomes wrong under A1. Name it in step 9.
3. **MINOR, may be declined.** Claude Code's Grep may split `glob` on whitespace and on commas outside braces
   (unverified). Splitting the same way in `search_roots` and checking each part only adds roots, so it fails
   closed.
