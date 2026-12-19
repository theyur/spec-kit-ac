# Critic review round 1 (plan-critic, Fable, high effort) — verdict: REVISE

## Findings

- [MAJOR] F1 — "simple" in `search_roots` is wider than `simple_glob` promises: L471 calls
  `simple_glob(path_text(pattern))`, which folds `\` first, so the backslash test never fires. Concrete flip:
  `Program.cs\ !tests/App.AcceptanceTests/**` (also `\,`): old guard denies via the whole-value root, new guard allows.
  If Claude Code's tokenizer keeps `\ ` / `\,` together (escapes as atoms), ripgrep gets one positive glob. Step 21
  kept the whole value as the fail-closed backstop for this doubt; the plan removes it without saying so.
- [MAJOR] F2 — Step 4's pass criterion is false (counter-example `tests/App.AcceptanceTests/x y/../*.cs` flips with
  the AC reference in a positive part) and old-vs-new cannot show a flip is safe; needs an independent model of
  Claude Code's split, and must compare full `Guard.main()` decisions.
- [MAJOR] F3 — No test pins the changed branch: the commit's deny cases are all decided by
  `pattern_reaches_isolated()` before `search_roots()`. Need an input only `search_roots` can deny (positive part
  normalising to the AC folder, e.g. `Program.cs tests/App.AcceptanceTests/Features/../*.cs`), plus proof the new
  ALLOW rows fail on `f0bc9de` and a mutation check.
- [MINOR] F4 — Assumption 4: PR 29 is recorded in TRACKER (row 22); raise the tracker choice with the user.
- [MINOR] F5 — Spec row 1 (`*.cs !tests/App.AcceptanceTests/**`, allowed) has no case.
- [MINOR] F6 — Step 1 does not list the test cases it brings in.
