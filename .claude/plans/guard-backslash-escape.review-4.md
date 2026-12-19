# Review 4: guard-backslash-escape (plan-critic, model fable, effort high)

## Verdict: REVISE

One MAJOR, one MINOR, both in steps 6–8. No under-deny and no broken requirement traced; Design 1–3 and steps 1–5
need no change. Hand-traced; globset and Claude Code `utils/glob.ts` from the sources named in reviews 1–3.

Round 3: F1 resolved (prefix reading mirrors `extractGlobBaseDirectory`; example A denied by the prefix reading only,
example B by prefix and Windows readings); F2 resolved (class rule covers `[`/`]`); F3 resolved.

## Findings

**F1 [MAJOR]** With the prefix reading, mutant (ii) survives and (iii) is equivalent, so the step 7(b) gate cannot
pass as written.
- When the text before the first wildcard has no `\`, `prefix_reading` equals the Windows reading — true for the three
  rows labelled "only the Windows reading reaches them" and for row B; the `glob_readings` unit test also still passes.
- The Windows entry is not redundant: `Sup\port\\**/*.cs` — globset on Windows: `\\` literal `\`, then `parse_star`
  sees the raw previous `\` as a separator → `Support/**/*.cs`. Separator `Sup/port//**/*.cs`, escape
  `Support**/*.cs`, prefix `Sup/port//**/*.cs`: none hits. Same for `tests/App.Acceptance\Tests\\**` (AC name,
  search_roots). Not pinned.
- Mutant (iii) (drop separator reading in `search_roots`) is equivalent for patterns with a wildcard (prefix gives the
  same leading folders). Step 1 does not say what `prefix_reading` returns with no `*?[{` (Claude Code: dirname/basename).
- Row B's label ("`**` judged on the characters") is wrong: the prefix reading denies it alone; only the
  `windows_reading` unit test pins that rule.

**F2 [MINOR]** Step 8 WORKFLOW sentence says "read three ways" and lists four.

Checked sound: no under-deny (traced `**\\X`, `x\\**\y`, `Sup{p}ort\\**`, `Support{\\**/x}`, `x\/**/y`,
`C:\p\{tests}/App.Acceptance\Tests/**`, `\tests\App.Acceptance{Tes\ts}/**`); prefix reading on relative patterns adds
no real over-deny; "`**` on the characters" a pure over-read; regex valid; NUL row denied by rule before `norm()`;
mutants (ii-b), (v), (vi), (vii), (viii) killed; (i) killed by the unit test; existing rows :427, :454, :512, :537,
:539 hold; CI is Windows only (`.github/workflows/ci.yml:47`).
