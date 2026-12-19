# Review 1: guard-backslash-escape (plan-critic, model fable, effort high)

## Verdict: REVISE

One BLOCKER, no MAJOR, six MINOR. Guard decisions hand-traced from `guard.py`; ripgrep behaviour from its sources
(`crates/globset/src/glob.rs`, `crates/ignore/src/gitignore.rs`).

## Confirmed plan claims

- All referenced symbols exist at the cited lines.
- The marker does not change which parts count as negated (`glob_parts` splits on whitespace/commas only; NUL is not
  whitespace and not in `simple_glob`'s set; moving the `/./` fold after the split cannot create/remove a leading `!`).
- Mutants (iii) and (iv) of Step 6 break the rows named.
- No realistic new over-deny found (`src\App\*.cs`, `tests\App.AcceptanceTests\Features\*.feature` stay allowed).
- ripgrep's `--glob` uses the escape reading on every platform (`gitignore.rs`: `.backslash_escape(true)`); supports A1.

## Findings

**F1 [BLOCKER]** The "deleting every backslash is a superset" claim is false when `\` escapes a glob metacharacter.
ripgrep makes `\{`, `\}`, `\,`, `\[` literal; the guard's `brace_marks` (`guard.py:221-231`) still counts them as
structure after deletion/folding, so expansions differ. Example `*{\{,/*/}{x\},StepDefinitions}/*.cs`: ripgrep has
expansion `*/*/StepDefinitions/*.cs` (reaches the step definitions); the guard in both readings gets
`*StepDefinitions/*.cs` (no whole segment) → ALLOW today and after the plan. Same with the AC name. `\[` is a second
route (fake `GLOB_CLASS` swallows `{`, `,`, `}`, `/`). Not the documented wildcard limit. Plan must close it or
document it (WORKFLOW "Still not blocked", TRACKER open item) and soften Step 1 docstring / Step 7 wording; add a row
with `\` before `{`, `}`, `,` or `[`.

**F2 [MINOR]** Step 6(a): the current guard does NOT deny `tests/App.AcceptanceTests/Step\Definitions/*.cs` (separator
root `.../step/definitions` is neither a copy nor isolated; by-name rule sees literal `/Step/`). Drop the "all but".

**F3 [MINOR]** No row pins the escape reading for a part of a simple Grep glob in `search_roots`; add e.g.
`Program.cs tests/App.Acceptance\Tests/x/../*.cs`.

**F4 [MINOR]** Evidence bullet "both readings see the same `{`, `,`, `}`, `[` positions" is false: `[\]{]` → separator
`[/]{]` (class then `{`), escape `[]{]` (one class). Each reading must be brace-expanded on its own. Inside a class
ripgrep treats `\` as a plain member.

**F5 [MINOR]** A5's reason is wrong for Bash: there `\` is an escape; `cat tests/App.AcceptanceTests/Step\Definitions/A.cs`
is allowed today and after the plan. Out of the issue's scope, but record it as a known limit / TRACKER open item.

**F6 [MINOR]** Two mechanisms (NUL marker in `pattern_reaches_isolated`, direct replace in `search_roots`): a raw NUL
is a backslash for one rule and a literal for the other. Taste; say why, or unify.

**F7 [MINOR]** Stale text: comment above `glob_segment` says "(path_text folded)" (`guard.py:204`). TRACKER entry
should state "no live check in Claude Code for the new rows", as step 23 did.
