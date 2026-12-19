# Review 5: guard-backslash-escape (plan-critic, model fable, effort high)

## Verdict: APPROVE

No BLOCKER, no MAJOR; two MINOR wording findings, fixable during implementation. Hand-traced; globset re-read from
`crates/globset/src/glob.rs`, `crates/ignore/src/gitignore.rs`; Claude Code from the same third-party mirror of an
older `utils/glob.ts` (not 2.1.345).

Round 4: all resolved — the Windows-only rows `Sup\port\\**/*.cs` and `tests/App.Acceptance\Tests\\**` are correct
(globset `parse_star` tests the raw `prev` char with `is_separator`) and are ALLOW today; mutant (ii) killed; mutant
(iii) truly equivalent; `prefix_reading` with no wildcard equals the separator reading (matches the mirror's
dirname/basename); row labels match the traces; WORKFLOW "four ways" fixed.

## Findings

**F1 [MINOR]** The reason for reading `\\` as `/` is wrong or missing: Design 2 calls it "an escaped `\`, a separator
in a Windows path" — in globset an escaped `\` is a literal that acts as a separator only directly before `**` (raw
`prev`). Assumption 1 and Assumption 6 omit this third mixed position; the step 8 WORKFLOW sentence ("a separator
after `**`, else an escape") does not explain why `Sup\port\\**/*.cs` is denied.

**F2 [MINOR]** Design 3 / step 7 call the escape reading "equivalent" on Windows, but the unit test
(`**/Step\\Definitions` → `**/StepDefinitions`, escape only) shows it makes extra (over-deny) decisions; mutants (i)/(iv)
are equivalent for real reaches only. The label "escape reading of a part" on the `Program.cs tests/App.Acceptance\Tests/x/../*.cs`
row is stale (the Windows reading decides it too).

Checked sound: no under-deny; the only raw-`\` separator positions in globset are after `**` and `\\` before `**`, both
in the Windows reading; gitignore layer adds no missed reading; negation unchanged; existing rows hold (:427, :454,
:512, :537, :539); new ALLOW rows hold; step 7(a)/(b) gates pass as written; the NUL row is denied by Design 1 before
`norm()`.
