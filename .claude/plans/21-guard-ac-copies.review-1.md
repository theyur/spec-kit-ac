# Plan review — step 21, round 1 (plan-critic)

Verdict: **REVISE**. Without A1 the design follows the spec. With A1 as written it is not sound.

## Requirement coverage

R01–R09 and A01–A05 are mapped.
- **Facts:** checked and accurate. Small slip: `norm` is at `:65` and `fold` at `:70`.
- **Assumption 3:** holds. No existing main allow row searches inside a folder named like the AC folder.
- **R08:** has gaps (findings 5–7).

## Findings

### A1 only

1. **BLOCKER.** The extended root *replaces* the `path`/cwd root instead of adding to it. That loosens today's own-folder deny:
   - `Glob` with `path` = `<AC>` and `pattern` `Features/*/../../StepDefinitions/*` is rooted at `<AC>/Features`, so it is allowed;
   - so is `Grep` with `path` = `<AC>` and `glob: "Features/**"`.

   Fix: deny when **either** root is a copy or isolated, and add a DENY row for `path` = copy with `Features/**`.
2. **MAJOR.** The stop set leaves out `{`. `tests` + `App.AcceptanceTests/{StepDefinitions,Support}/**` bypasses the check. Add `{` (and so `}`) and a brace DENY row.
3. **MINOR.** Assumption 4's check is circular. One case is unverified: Grep may split a multi-pattern `glob` on whitespace or commas. Record it as open.
4. **MINOR.** A1 adds false positives that the plan does not name: `Glob tests/App.AcceptanceTests/*.csproj` and `…/**/*.feature` from the root. Name them in the CHANGELOG and WORKFLOW, and add an ALLOW row for `tests/App.AcceptanceTests/Features/**`.

### With and without A1

5. **MAJOR.** The new checks absorb the kept text-rule layers at `:388` (write path text) and at the Glob join (`:404`). Step 20's pinning rows no longer kill those mutants. Only near-names and symlinks still tell the layers apart, and `--base` will not show it. Name these lines and record them as equivalent, or drop the join (that would be an amendment).
6. **MAJOR.** No main-agent ALLOW row has a non-search tool's `path` outside a copy, so the `and`→`or` mutant of `in_isolated(full) or (key == "path" and is_copy(full))` survives. Add e.g. `mcp__fs__list_directory` with `path` `{root}/src`, expected ALLOW.
7. **MAJOR.** The shell rule's "inside one" half is not pinned: every shell row uses a cwd *equal to* a copy. Add a DENY row with cwd `{AC}/Features` and `cat ../Support/Shared/Ctx.cs`.
8. **MAJOR.** The temporary local commit for A03 conflicts with "Commit only when the user asks". Ask first. Also, `reset --soft` leaves the change staged.
9. **MINOR.** A2 changes a user-approved R07 row. Ask the user, or add a left boundary to `isolated_text` (a decision-5 amendment).
10. **MINOR.** If the AC folder's last segment is a common name (`tests/Specs`), it folds to `specs`, so `Grep path=specs` is denied. Record this as an observation.
11. **MINOR.** Step 20's line-number comments (`# :416`, `# :395`, `# :403, :404`) go stale once these lines change.
12. **MINOR.** A non-string `path` quietly falls back to the cwd. That is fail-open, and it leaves an `and`→`or` mutant nothing can kill. Raise instead, or pre-record the mutant.
13. **MINOR.** `in_isolated` needs the bound `i + 1 < len(parts)`. Without it, `Read` of `<copy>` raises `IndexError`.
