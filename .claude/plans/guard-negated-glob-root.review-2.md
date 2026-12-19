# Critic review round 2 (plan-critic, Fable, high effort) — verdict: REVISE

- [MAJOR] F1 — Step 2 (keep the whole value when the raw glob has any `\`) keeps the bug for the Windows spelling
  `Program.cs !tests\App.AcceptanceTests\**` (and the comma form): denied through the whole value. DESIGN 263 / WORKFLOW
  §6 define "simple" as "once `\` is folded"; tests L511-512 allow `!tests\App.AcceptanceTests\**` on purpose. The
  round-1 doubt is narrower: `\` directly before whitespace or a comma.
- [MAJOR] F2 — Assumption 3 becomes false: step 2 adds a second meaning of "simple" that DESIGN does not state;
  CLAUDE.md says stop and ask on a conflict with DESIGN; the spec names the prepared commit as the fix.
- [MINOR] F3 — Step 4(a): the spec-row-1 ALLOW case passes on the old guard; the expectation is wrong for it.
- [MINOR] F4 — Step 4(b) does not list the mutants that matter (raw vs folded test; drop whole for Glob; drop whole
  for non-simple Grep).
- [MINOR] F5 — Step 5's safety clause cannot fail by construction (model splits like `search_roots`); it is a
  consistency check, not evidence. Real support for Assumption 2: the 0.1.6 negation skip already depends on the same
  split. No live Claude Code check (PR 29 had one); may be declined.
