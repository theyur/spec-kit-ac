# Review 2: guard-backslash-escape (plan-critic, model fable, effort high)

## Verdict: REVISE

Two BLOCKERs, four MINOR. Hand-traced, not run; ripgrep from `crates/globset/src/glob.rs`, `crates/ignore/src/gitignore.rs`.

Round 1: F1 resolved for `\{ \} \, \[ \]`; F2, F3, F5, F7 resolved; F4 partly (see F2 below); F6 resolved. Negation of
Grep parts unchanged (NUL not in `simple_glob`'s set; `\ `/`\,` now denied).

## Findings

**F1 [BLOCKER]** On Windows ripgrep's `parse_star` consumes the char after `**` with `std::path::is_separator`, which
is true for `\`; so `**\X` is `**/X`, while every other `\` is an escape. Glob `**\Step\Definitions/*.cs` → ripgrep on
Windows `**/StepDefinitions/*.cs`; guard separator reading `**/Step/Definitions/*.cs`, escape reading
`**StepDefinitions/*.cs` (name after `*`, no segment) → ALLOW. Same for `**\S\upport/*.cs`, `**\App.Acceptance\Tests/**`,
Grep glob, `/**\` mid-pattern. Assumption 1 false for that position. Need a reading where `\` after `**` is a separator
and the rest escapes, a row, and WORKFLOW wording.

**F2 [BLOCKER]** Escaped-structure rule incomplete: ripgrep's `parse_class` has no backslash arm; `[\^]` is a class of
`\` and `^`. Deleting gives `[^]`, which `GLOB_CLASS` reads as a negated class starting with `]`, running to the next
`]`. Glob `**/{[\^],Step\Definitions}/{[z],*.cs}`: ripgrep has `**/StepDefinitions/*.cs`; guard escape reading swallows
`,StepDefinitions}/{[z]`; separator reading has `Step/Definitions` → ALLOW. Close (a `\` in a class) or document
truthfully, and add a row.

**F3 [MINOR]** `ESCAPED_STRUCTURE` members not pinned individually (`\}`, `\]`, U+FEFF, tab, newline; NUL unit only);
mutant (v) removes the whole check. Unit text `a\0` ambiguous (NUL must hit, `\`+`0` must miss).

**F4 [MINOR]** No row/mutant pins the separator reading inside `search_roots` (e.g. `tests\App.AcceptanceTests\x\..\*.cs`).

**F5 [MINOR]** Step 3 must take the whole value from the marked text too (`[pattern] + parts`); row e.g. Glob
`tests/App.Acceptance\Tests/x y/../*.cs`.

**F6 [MINOR]** The "use `/`" hint appended to every by-name deny is wrong for `**/StepDefinitions/**`; for
`src\[ab]\*.cs` the main text (selects step definitions) is untrue; no test asserts the hint. The outright deny is the
plan's choice, not the issue's: the DESIGN row should not present it as agreed until the user confirms.

Checked sound: no realistic new over-deny from the escape reading; regex valid for any run length; mutants (i), (ii),
(iii), (v) fail the named rows; `\* \? \. \/ \\ \!` only over-deny. Outside scope: globset POSIX classes
(`[[:alpha:]]`) vs `GLOB_CLASS`; no reach found, no backslash involved.
