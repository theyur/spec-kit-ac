# Review 3: guard-backslash-escape (plan-critic, model fable, effort high)

## Verdict: REVISE

One BLOCKER, two MINOR. Guard decisions hand-traced; ripgrep from `crates/globset/src/glob.rs`,
`crates/ignore/src/gitignore.rs`; the Claude Code side of F1 from a third-party mirror of an older `utils/glob.ts`
(https://tangled.org/oppi.li/claude-code/blob/main/utils/glob.ts), not a live check on 2.1.345.

Round 1 F1–F7 resolved. Round 2 F1 resolved for relative patterns only (F1 below); F2–F6 resolved (F3 leaves two dead
regex members, F2 below).

## Findings

**F1 [BLOCKER]** An absolute Glob pattern on Windows has a fourth reading. Per the mirrored `utils/glob.ts`, for an
absolute pattern Claude Code takes the text before the first `*?[{`, cuts it at the last `/` or `sep` (`\` on
Windows), searches from the left side and passes only the rest to `rg --glob`. So every `\` before the cut is a
separator, every `\` after it a ripgrep escape — a mixed position outside globset (contradicts Assumptions 1 and 6).
- Example A: Glob `<root>\tests\App.Acceptance{Tes\ts}/**`. Claude Code: folder `<root>\tests`, glob
  `App.Acceptance{Tes\ts}/**` → ripgrep `App.AcceptanceTests/**`, lists the AC folder. Design 1 silent; separator
  reading `…/App.AcceptanceTes/ts/**`; escape/Windows readings `…testsApp.AcceptanceTests/**` (name not a whole
  segment); `search_roots` gives `…/tests`; text rule and path loop silent → ALLOW.
- Example B: Glob `<root>\**\Step\Definitions/*.cs`: the plan does not say whether the marker after `\**` is "right
  after `**`" (a scan following globset tokens says no → ALLOW). No row with `\**\`.
- Close A or document it (WORKFLOW "Still not blocked", TRACKER), without claiming three readings are complete; pin B
  with a row and state that "right after `**`" is judged on the characters.

**F2 [MINOR]** Mutants that step 6 rows cannot kill: (iv) escape reading in `search_roots` only, and (i) escape
reading everywhere — the Windows reading covers every row (only the unit test fails); (viii) for `[` and `]` — the
class rule catches `src\[ab]*.cs` and `a\]` with the same message (dead regex members). Add a `\\` row or drop the
redundant parts.

**F3 [MINOR]** No row pins that Design 1 judges the Grep `glob`, not the Grep regex `pattern`; add ALLOW Grep
`pattern` `\[Binding\]` with glob `*.cs`.

Checked sound: Design 1 regex valid; placement in `main()` right; existing ALLOW rows :512, :537, :539 and DENY :454
hold; negation unchanged; for relative patterns the Windows reading covers globset on Windows (`**\X`, `/**\X`,
`{**\X,…}`, `x\\**/y`, `x\\**`, `**\\X`, `a**\b` traced); no new over-deny on `src\App\*.cs`, `**\*.cs`,
`src\**\*.{cs,ts}`, `<abs root>\src\**\*.cs`, `tests\App.AcceptanceTests\Features\*.feature`.
