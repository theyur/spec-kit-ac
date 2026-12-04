# Plan review — step 21, round 2 (plan-critic)

Verdict: **REVISE**. No BLOCKER. The critic stopped early at the main agent's request, and the points it could not
check are marked unverified.

## Requirement coverage

All requirements are mapped. The round-1 BLOCKER is fixed: both roots are checked, and two rows pin it. Round-1
dispositions 1–4, 6, 7, 9, 10 and 13 are correct. Disposition 5 is incomplete (finding 1), 8 leaves the diff base
unclear (finding 4), 11 has a small gap (finding 8), and 12 reaches further than round 1 asked (finding 6).

Traced by hand and killed by planned rows: the mutants of `is_copy`, `in_copy`, `in_isolated` (including the
`- 1` bound) and `ac_name`; the step 4 `and`/`or`; the both-roots `or`; the wildcard scan; and the step 5 `and`.
No existing case flips.

## Findings

1. **MAJOR.** Step 8 misses the text rule's `[-1]` index (`isolated_text`). Its only killer is the step 20
   other-layout `Grep` with `glob: "qa/Shop.Specs/StepDefinitions/**"`. Under A1 that call is denied by
   `in_isolated` on the extended root, so the mutant survives again, and `--base` will not show it. Add a call
   that only the text rule decides, such as an MCP tool with a non-path field naming it. Whether other step 20
   rows also lost their only killer is unverified.
2. **MINOR.** The stop characters `?` and `[` are not pinned. For example, `StepDefinition?` and
   `[S]tepDefinitions` would be allowed if they were missing from the set. Add a DENY row for each.
3. **MINOR.** The WORKFLOW limit wording is narrower than the real limit. The real limit is any of `*?[{` in or
   before the copy's segment, not only a pattern that starts with a wildcard.
4. **MINOR.** In the clone, the integration branch is this checkout's local copy of it. Pass the base commit
   explicitly.
5. **MINOR.** `DIFF_MAX = 60`. Run `--list` first and use `--max` if the count is over 60.
6. **MINOR.** `text_value`'s raise covers every tool's `file_path`/`notebook_path`/`path`. A non-string there
   becomes a guard error, and that is an unlisted behaviour change. Limit it to the search tools, or name it in
   the CHANGELOG.
7. **MINOR.** Step 8 does not say how the lines are selected, and its line numbers will go stale.
8. **MINOR.** The allow-log test's docstring cites `guard.py:553`.
9. **MINOR, may be declined.** The ALLOW row `*/StepDefinitions/**` freezes a known bypass and kills no mutant.
