# guard: Grep glob that excludes the AC folder is denied when its first part has no wildcard

## Summary

The guard wrongly denies a main-agent `Grep` that explicitly **excludes** the AC folder, when the first part of the `glob` has no wildcard. It blocks too much: no step definitions are exposed.

## Versions and environment

- speckit-ac 0.1.6 and current `master` (`f0bc9de`, 0.1.7.dev0); introduced in #29
- Reproduced on Windows

## Steps to reproduce

In a project whose AC folder is `tests/App.AcceptanceTests`, the main agent calls `Grep` from the repo root with one of these globs:

| `glob` | Expected | Actual |
|---|---|---|
| `*.cs !tests/App.AcceptanceTests/**` | allowed | allowed |
| `Program.cs !tests/App.AcceptanceTests/**` | allowed | **denied** |
| `Program.cs,!tests/App.AcceptanceTests/**` | allowed | **denied** |

The denial message is "Main agent must not look at AC step definitions (isolation rule)."

## Expected behavior

The search is allowed. By the 2026-12-07 decision in `docs/DESIGN.md` and by `docs/WORKFLOW.md` §6, a negated part of a simple `Grep` glob adds no search root.

## Cause

`Guard.search_roots()` in `src/speckit_ac/payload/hooks/guard.py` evaluates the whole unsplit glob as well as its parts. `Program.cs !tests/App.AcceptanceTests/**` read as one path has the leading folders `Program.cs !tests` and `App.AcceptanceTests`, so the excluded AC folder is taken for a search root. With `*.cs` first, the wildcard stops that scan, which hides the problem.

## Fix

Prepared on the branch `fix/guard-negated-glob-root` (local for now, not pushed yet):

- For a simple `Grep` glob, only the split parts are evaluated. `Glob` patterns and `Grep` globs that are not simple still count as a whole, so they stay as strict as before.
- New guard cases cover the two globs above (allow), and positive AC-folder globs, non-simple globs and paths with spaces (deny).
- The full test suite passes: 1595 passed, 11 skipped.

Old and new guard were also compared on 60,000 generated `Grep` inputs: 1,536 went from denied to allowed, none from allowed to denied, and none gave new access to hidden files.

## Not part of this issue

Excluding an isolated folder by its full path (`*.cs !tests/App.AcceptanceTests/Support/**`) is still denied. That is a separate, documented text rule.

Existing projects get the fix with `speckit-ac upgrade` after the release.

