# GitHub issue theyur/spec-kit-ac#39 (verbatim)

## guard: a backslash in a Glob/Grep pattern hides StepDefinitions or Support from the by-name rule

## Summary

A backslash inside a folder name in a `Glob` pattern or `Grep` glob hides that name from the guard. The main agent can then find and read step definitions by name, for example with `**/Step\Definitions/*.cs`.

## Versions and environment

- speckit-ac 0.1.6 and current `master` (`f0bc9de`, 0.1.7.dev0)
- Windows, Claude Code 2.1.345

## Steps to reproduce

The main agent searches from the repo root:

| Tool | Pattern | Expected | Actual |
|---|---|---|---|
| `Glob` | `**/StepDefinitions/*.cs` | denied | denied |
| `Glob` | `**/Step\Definitions/*.cs` | denied | **allowed** |
| `Grep` | `glob`: `**/Step\Definitions/*.cs` | denied | **allowed** |
| `Glob` | `**/S\upport/*.cs` | denied | **allowed** |

The two halves were checked separately:

- **Guard:** the decisions above come from temporary cases in `tests/test_guard.py`.
- **Search tools:** in a scratch folder with `a/StepDefinitions/x.cs`, both `Glob` and `Grep` with `**/Step\Definitions/*.cs` found the file. `Grep` with `**\StepDefinitions\*.cs` found nothing, so there `\` did not act as a separator. The `S\upport` form was checked against the guard only.

## Cause

`path_text()` in `src/speckit_ac/payload/hooks/guard.py` turns every `\` into `/`. `pattern_reaches_isolated()` therefore sees `Step/Definitions`, which is not an isolated folder name. The search tools read `\D` as an escaped `D`, so the pattern matches `StepDefinitions`.

`docs/WORKFLOW.md` §6 says that folding `\` to `/` "matches Windows only (on other systems Claude Code reads it as an escape)". The result above contradicts that for Windows.

## Impact

This is a gap in the by-name rule added in 0.1.6. It is similar to the limits already listed in WORKFLOW §6 under "Still not blocked" (such as `**/[S]upport/**`), but it is not listed there.

## Proposed fix

- Check both readings of `\` in a `Glob` pattern or `Grep` glob: as a separator (as now) and as an escape (backslash removed). Deny if either one reaches an isolated folder.
- Check whether the same applies to the AC folder's own name, to `search_roots()` and to how `simple_glob()` decides on negated parts, since it gets text with `\` already folded.
- Add DENY cases for the patterns above. Keep the existing ALLOW case `!tests\App.AcceptanceTests\**`.
- Correct the sentence in WORKFLOW §6.

No fix has been started. #38 changes the same area of the guard (`search_roots()`), so the two are best done one after the other.

