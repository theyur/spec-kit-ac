# Plan: guard-backslash-escape (issue #39)

Spec: GitHub issue theyur/spec-kit-ac#39, saved verbatim at `.claude/plans/guard-backslash-escape.spec.md`.

## Requirements (from the issue)

- **R1** A backslash in a Glob `pattern` / Grep `glob` is judged in both readings: as a separator (today) and as an
  escape (backslash removed). Deny if either reading reaches an isolated folder (`StepDefinitions`, `Support`).
- **R2** The same holds for the AC folder's own name in the by-name rule (`**/App.Acceptance\Tests/**`).
- **R3** The same holds for `search_roots()` (leading literal folders of the pattern/glob).
- **R4** The split of a Grep glob into parts and the negated-part skip (`simple_glob` on the `\`-folded text) are
  checked; the existing ALLOW `!tests\App.AcceptanceTests\**` stays allowed.
- **R5** DENY cases for the issue's patterns: Glob `**/Step\Definitions/*.cs`, Grep glob `**/Step\Definitions/*.cs`,
  Glob `**/S\upport/*.cs`.
- **R6** WORKFLOW §6's sentence on `\` ("matches Windows only …") is corrected.
- Process (repo rules, not the issue): CHANGELOG `[Unreleased]`, DESIGN decision row, TRACKER entry; full suite passes.

## Evidence (observed)

- `path_text()` (`src/speckit_ac/payload/hooks/guard.py:312`) turns every `\` into `/` and folds `/./`.
- `pattern_reaches_isolated()` (`guard.py:490`) runs `glob_parts(path_text(pattern), grep)`; each positive part is
  brace-expanded and checked with `ISOLATED_GLOB_SEGMENT` and the AC-name segment rule. Only the separator reading
  exists today.
- `glob_parts()` (`guard.py:296`) decides negation with `simple_glob(text)`; `simple_glob` treats `\` as non-simple,
  but it is called on folded text, so a glob that has only `\` beyond the simple set counts as simple (DESIGN
  2026-12-07: "once `\` is folded").
- `search_roots()` (`guard.py:461`) splits the raw pattern on `[\s\ufeff,]+`, decides `simple` on
  `path_text(pattern)`, iterates `parts if simple else [pattern] + parts` (`guard.py:477`) and builds literal folders
  from `item.replace("\\", "/")` — separator reading only.
- The text rule (`isolated_text` on `path_text(text)` of every input string, `guard.py:595`) and the shell rules use
  path_text too.
- ripgrep (critic rounds 1–2, from `crates/globset/src/glob.rs`, `crates/ignore/src/gitignore.rs`): `--glob` is built
  with `backslash_escape(true)` on every platform; `\X` is a literal `X` for any `X`, so `\{ \} \, \[ \]` are literals
  the guard's `brace_marks`/`GLOB_CLASS` read as structure; inside a `[...]` class `\` is a plain member
  (`[\^]` = class of `\` and `^`); `parse_star` consumes the char after `**` when `std::path::is_separator` holds,
  which on Windows is true for `\` — so on Windows `**\X` is `**/X`.
- Two readings do not always see the same brace/class structure (`[\]{]`, `[\^]`), so each reading is brace-expanded
  on its own, and patterns mixing `\` with classes are not judged (Design 1).
- Existing tests: `tests/test_guard.py` main-agent block (≈ lines 414–568) holds the by-name cases, incl. ALLOW
  `!tests\App.AcceptanceTests\**`, `Program.cs !tests\App.AcceptanceTests\**` (+ comma), DENY `**\SUPPORT\*.cs`, and
  DENY `!\{x,**/StepDefinitions/{*.cs}`. Message test at `tests/test_guard.py:708-711`. `test_glob_parts`,
  `test_simple_glob` unit-test the helpers.

## Design

1. **Fail closed where the tokenizers disagree.** For the main agent a Glob `pattern` / Grep `glob` is denied
   outright, with its own message ("A `\` next to `{`, `}`, `[`, `]`, `,` or whitespace, or a `\` in a pattern with a
   `[...]` class, is not judged by the guard: write the folder separator as `/`."), when it has:
   - a `\` directly before `{`, `}`, `[`, `]`, `,` or whitespace (incl. U+FEFF) — ripgrep reads these as literals,
     the guard as structure (review-1 F1); this also closes TRACKER step 23 open item 1 (`Program.cs\ !…`);
   - a `\` anywhere together with a `[` or `]` anywhere — inside a class `\` is a member for ripgrep, so deleting or
     folding it can move the class end (`[\^]` → `[^]`, review-2 F2; `[\]{]`, review-1 F4);
   - a NUL character (the marker below).
   With these excluded, every reading below has the same brace and class structure as ripgrep. Cost: a Windows-style
   glob with braces or a class (`src\{a,b}\*.cs`, `src\x\[A-Z]*.cs`) is denied; the message names the workaround.
   Checked in `main()` before the by-name rule, so the by-name message stays as it is (review-2 F6).
2. **Split once, read four times.** Backslashes are replaced by a marker (`\0`). The split (`glob_parts`,
   `simple_glob`, the `search_roots` split, whole value included) runs on the marked text exactly as on the folded
   text today: same parts, same negation (R4 — the documented rule is unchanged). Each part (and the whole value where
   it counts) is read four ways, each brace-expanded and checked on its own:
   - **separator**: every marker → `/` (= today's `path_text`);
   - **ripgrep on Windows** (review-2 F1): a marker right after `**` → `/`; marker+marker → `/` (an escaped `\` is a literal
     for globset, which acts as a separator only directly before `**`, via the raw previous char; reading it as `/`
     everywhere covers that and only over-denies elsewhere); marker+char → that char; a trailing marker dropped;
   - **escape**: every marker deleted (ripgrep elsewhere; `\\` over-read as nothing: over-deny only);
   - **Claude Code prefix** (review-3 F1): for an absolute Glob pattern Claude Code searches from the text before the
     first `*?[{`, cut at its last `/` or `\`, and passes only the rest to ripgrep (mirrored `utils/glob.ts`). So:
     the head (up to and including that last separator) has every marker → `/`; the tail gets the Windows reading.
     Applied to every pattern, not only absolute ones (a superset: the guard does not rely on Claude Code's
     absolute-path test).
   "Right after `**`" in the Windows reading is judged on the characters as written: a marker preceded by two `*`
   (escaped or not) becomes `/`, so `\**\X` and `**\X` both give `/X` there (review-3 F1, example B).
   `/./` folded after each. `\*`, `\?` become wildcards in the escape readings (ripgrep: literals): over-deny only.
3. `pattern_reaches_isolated` and `search_roots` share the marker and one `glob_readings` helper.
   The escape reading is the non-Windows platform reading (deferred target, kept so the rule is not Windows-only);
   on the Windows target it reaches nothing the Windows reading does not, though it adds over-denies (a `\\` inside
   a name not before `**`); only a unit test pins it.

## Assumptions

| # | Assumption | Confidence | Consequence if wrong | Validation |
|---|---|---|---|---|
| 1 | Claude Code passes a relative Glob/Grep pattern to ripgrep/globset unchanged and splits an absolute Glob pattern at the last separator before the first wildcard; globset reads `\X` as `X`, except that on Windows a raw `\` right after `**`, or an escaped `\\` right before `**`, is a separator | 0.85 | A reading missed → under-deny for that spelling | Critic rounds 1–3 read the globset sources and a mirror of an older `utils/glob.ts`; the issue's live check for `\D` on Windows. No live check of the new rows (TRACKER open item) |
| 2 | Denying the cases of Design 1 is acceptable (rare in real globs; `/` works instead) | 0.8 | Spurious denies of Windows-style globs with braces/classes | Own message with the workaround; WORKFLOW documents it; **user to confirm** (DESIGN row marked so) |
| 3 | Outside Design 1, the split and the negation of parts are identical to today's | 0.9 | A part negated for the guard but positive for Claude Code | The marker splits exactly where `/` splits (critic rounds 1–2 confirmed) |
| 4 | The text rule and shell rules stay on `path_text`. Bash's own escape (`cat …/Step\Definitions/A.cs`) is a known limit outside this issue | 0.8 | A Bash escape reach stays open | WORKFLOW §6 "Still not blocked" and TRACKER (review-1 F5) |
| 5 | A DESIGN row and a TRACKER "Step 24 (no step spec)" like step 23 | 0.75 | Docs drift, low impact | Step 23 precedent |
| 6 | Four readings are enough: the only mixed positions are `**\` and `\\**` (globset on Windows) and the absolute-pattern split (Claude Code) | 0.75 | Another mixed position → under-deny | Reviews 2–3 traced `parse_star` and `extractGlobBaseDirectory`; WORKFLOW does not claim completeness; TRACKER open item (live check) |

No blocking assumption (none < 0.7 with high consequence).

## Steps

1. **`guard.py`: helpers** (near `path_text`):
   - `UNJUDGED_ESCAPE = re.compile(r"\\[{},\s\ufeff]|\0")` and `unjudged_escape(text)`: that regex, or
     (`"\\" in text` and (`"[" in text` or `"]" in text`)) — Design 1;
   - `mark_escapes(text) = text.replace("\\", "\0")`;
   - `windows_reading(marked)`: the scan of Design 2 (`**` judged on the characters);
   - `prefix_reading(marked)`: head before the first `*?[{` up to its last `/` or marker, markers → `/`; tail →
     `windows_reading`. With no `*?[{`, the head is the whole text up to its last `/` or marker (dirname, as Claude
     Code does) and the tail the rest (review-4 F1);
   - `glob_readings(marked)` → unique of [separator, Windows, escape, prefix], each `path_text`-folded.
   (`[` and `]` are not regex members: the class rule covers every `\` with a class, review-3 F2.)
   Docstrings state the readings and why Design 1 is denied. Fix the comment above `glob_segment` ("path_text
   folded" → "each reading of `\`, see glob_readings") (review-1 F7). (R1)
2. **`pattern_reaches_isolated()`**: iterate `glob_parts(mark_escapes(pattern), grep)`; for each positive part, for
   each reading in `glob_readings(part)`, run the existing brace-expansion (`None` → True) and segment checks (inner
   body moved to a helper `reading_reaches(text, ac_segment)`). Negated parts still skipped. Docstring updated.
   (R1, R2, R4)
3. **`search_roots()`**: `marked = mark_escapes(pattern)`; `simple = grep and simple_glob(marked)` (equal to today's
   `simple_glob(path_text(pattern))`); `parts = re.split(r"[\s\ufeff,]+", marked)`; iterate `parts if simple else
   [marked] + parts` (whole value from the marked text too, review-2 F5); `!` handled as today; for each reading in
   `glob_readings(item)` take the leading literal segments (stop at `*?[{`) and append a root. Docstring updated. (R3)
4. **`main()`**: for Grep/Glob, before the by-name rule, `if unjudged_escape(<pattern or glob>): raise Deny(<Design 1
   message>)`. Main agent only (the AC roles keep their own allowlists). (Design 1, review-2 F6)
5. **Leave unchanged**: `path_text()` itself, the text rule, shell rules, `glob_parts`/`simple_glob` semantics. (A4)
6. **Tests (`tests/test_guard.py`)**, main-agent by-name block, under `# issue 39: \ read as a separator and as an
   escape`:
   - DENY Glob `**/Step\Definitions/*.cs`; DENY Grep glob `**/Step\Definitions/*.cs`; DENY Glob `**/S\upport/*.cs` (R5);
   - absolute patterns (review-3 F1): DENY Glob `{root}\tests\App.Acceptance{Tes\ts}/**` and Glob
     `{root}\tests\Step{Defin\itions,x}/*.cs` (only the prefix reading reaches them); DENY Glob
     `{root}\**\Step\Definitions/*.cs` (prefix reading; the "`**` on the characters" rule is pinned by the
     `windows_reading` unit test); ALLOW Glob `{root}\src\**\*.cs`;
   - only the Windows reading (review-4 F1): DENY Glob `Sup\port\\**/*.cs` and DENY Glob
     `tests/App.Acceptance\Tests\\**` (`\\` then `**`: globset on Windows sees the raw `\` as a separator);
   - DENY Glob `**\Step\Definitions/*.cs`, DENY Grep glob `*.md,**\S\upport/*.cs`, DENY Glob
     `src/**\App.Acceptance\Tests/**` — the Windows and prefix readings reach them (review-2 F1);
   - DENY Glob `**/App.Acceptance\Tests/**` and Grep glob `*.md **/App.Acceptance\Tests/**` (R2);
   - DENY Grep glob `*.cs,**/Step\Definitions/**` (second part of a simple glob) (R1, R4);
   - `search_roots` only: DENY Glob `tests/App.Acceptance\Tests/x/../*.cs`; DENY Grep glob
     `Program.cs tests/App.Acceptance\Tests/x/../*.cs` (a part of a simple glob; escape and Windows readings, review-1 F3); DENY Glob
     `tests/App.Acceptance\Tests/x y/../*.cs` (whole value, review-2 F5); DENY Glob
     `tests\App.AcceptanceTests\x\..\*.cs` (separator reading of roots, review-2 F4);
   - DENY Glob `tests/App.AcceptanceTests/Step\Definitions/*.cs` (allowed today; review-1 F2);
   - Design 1, one row per member, each asserting the Design 1 message (review-2 F3): `a\{b}`, `a\}`, `src\[ab]*.cs`,
     `a\]`, `a\,b`, Grep `Program.cs\ !tests/App.AcceptanceTests/**` (space), `a\<TAB>b`, `a\<LF>b`, `a\<U+FEFF>b`,
     `a<NUL>b`; the class rule without an adjacent `\`: `**/{[\^],Step\Definitions}/{[z],*.cs}` (review-2 F2) and
     `src\x\[A-Z]*.cs`; the round-1 example `*{\{,/*/}{x\},StepDefinitions}/*.cs`;
   - by-name message unchanged: `**/StepDefinitions/**` does not get the Design 1 text (review-2 F6);
   - ALLOW Grep `pattern` `\[Binding\]` with glob `*.cs` (Design 1 judges the glob, not the regex; review-3 F3);
   - ALLOW kept: existing `!tests\App.AcceptanceTests\**`, `Program.cs !tests\App.AcceptanceTests\**` (+ comma); DENY
     kept `**\SUPPORT\*.cs`; add ALLOW Grep glob `*.cs !**/Step\Definitions/**` (negated part), ALLOW Glob
     `src\App\*.cs`, ALLOW Glob `**\*.cs`, ALLOW Glob `tests\App.AcceptanceTests\Features\*.feature` (R4);
   - unit tests: `prefix_reading` of `C:` + marker + `tests` + marker + `App.Acceptance{Tes` + marker + `ts}/**` gives
     `C:/tests/App.Acceptance{Tests}/**`; `windows_reading` of marker + `**` + marker + `X` gives `**/X`;
     `glob_readings(mark_escapes(r"**/Step\\Definitions"))` contains `**/StepDefinitions` (escape reading only);
     `glob_readings(mark_escapes(r"**\Step\Definitions/*.cs"))` contains `**/Step/Definitions/*.cs`,
     `**/StepDefinitions/*.cs` and `**StepDefinitions/*.cs`; `windows_reading` of `a` + two markers + `b` gives `a/b`,
     a trailing marker is dropped; `/./` folded in each reading; `simple_glob(mark_escapes(x)) ==
     simple_glob(path_text(x))` for the existing `test_simple_glob` inputs; `unjudged_escape` hits `"a\x00b"`, misses
     the two characters `\` `0` (`r"a\0b"`), misses `r"a\b"`, `r"a\*"`, `r"a\\b"`.
7. **Prove the tests pin the change** (scratchpad `guard_old.py` = current guard, and mutants of the new guard, all
   outside the repo): (a) against `guard_old.py` record the exact list of new DENY rows that are already DENY today
   (expected few: `tests\App.AcceptanceTests\x\..\*.cs`, possibly some Design 1 rows) — every other new DENY row must
   be ALLOW there; (b) each mutant fails at least one case: (i) drop the escape reading — killed by the unit test only (equivalent on the Windows target, Design 3);
   (ii) drop the Windows reading — breaks `Sup\port\\**/*.cs`; (ii-b) drop the prefix reading — breaks the absolute rows;
   (iii) drop the separator reading in `search_roots` only — recorded as equivalent (the prefix reading gives the
   same leading folders, review-4 F1); (iv) drop the escape reading in `search_roots` only — recorded as equivalent on the Windows target;
   (v) take the whole value from the raw text in `search_roots`; (vi) decide `simple` on the raw glob — breaks ALLOW
   `!tests\App.AcceptanceTests\**`; (vii) drop the separator reading in the by-name rule — breaks `**\SUPPORT\*.cs`;
   (viii) remove each `unjudged_escape` member in turn (`{`, `}`, `,`, `\s`, `\ufeff`, NUL, the class rule).
8. **Docs**:
   - WORKFLOW §6: replace the "`\` is folded to `/`, which matches Windows only …" sentence with: a `\` is read four
     ways — as a separator, as ripgrep does on Windows (a separator after `**` and an escaped `\\` before `**`, else an escape), as an escape
     everywhere, and as Claude Code splits an absolute pattern (separators before the first wildcard's folder) —
     and the pattern is denied if any reading reaches the folders (traced from sources, not checked live); a `\` before `{`, `}`, `[`, `]`, `,` or
     whitespace, or a `\` in a pattern with a `[...]` class, is denied outright (use `/`); the split into parts and
     the negated-part rule still use `\` as folded. Search-root bullet: leading literal folders in each reading.
     "Still not blocked": a Bash command that escapes a letter of a folder name (`cat <ac>/Step\Definitions/A.cs`).
     (R6, A4)
   - DESIGN: new row 2026-12-19 "Fix (GitHub issue #39)": the readings for the by-name rule and the search roots;
     negation unchanged; the outright deny of Design 1 marked "proposed in this fix, pending the user's confirmation"
     (review-2 F6).
   - CHANGELOG `[Unreleased]` → Fixed: the issue's patterns (and the `**\` forms) now denied; Design 1 deny.
   - TRACKER: "Step 24 (guard fix for GitHub issue #39; no step spec)": cause, fix, closes step 23 open item 1, open
     items (Bash escape; no live Claude Code check of the new rows, esp. `**\`; Design 1 pending confirmation; not
     released). (A5, review-1 F7)
9. **Verify**: `uv run pytest -q --tb=short tests/test_guard.py`, then the full suite; report counts. Do not commit.

## Review dispositions

### Round 1 (`guard-backslash-escape.review-1.md`, REVISE)

- F1 BLOCKER — ACCEPTED (closed): Design 1 denies a `\` before `{}[],` or whitespace (and NUL); rows in step 6;
  mutant (viii).
- F2 MINOR — ACCEPTED: step 7(a) no longer expects that row to be denied today.
- F3 MINOR — ACCEPTED: Grep row `Program.cs tests/App.Acceptance\Tests/x/../*.cs`.
- F4 MINOR — ACCEPTED: evidence corrected; each reading expanded on its own; `\` with a class denied (round 2).
- F5 MINOR — ACCEPTED: A4 reworded; Bash escape in WORKFLOW "Still not blocked" and TRACKER.
- F6 MINOR — ACCEPTED: one marker and one readings helper for both rules; NUL denied, so no collision.
- F7 MINOR — ACCEPTED: `glob_segment` comment fixed; TRACKER notes no live check.

### Round 2 (`guard-backslash-escape.review-2.md`, REVISE)

- F1 BLOCKER — ACCEPTED: third reading "ripgrep on Windows" (`**\` separator, else escape) in Design 2 / step 1;
  rows and mutant (ii); WORKFLOW wording; Assumptions 1 and 6.
- F2 BLOCKER — ACCEPTED (closed): any `\` in a pattern with `[` or `]` is denied outright (Design 1); the critic's
  example as a row; mutant (viii).
- F3 MINOR — ACCEPTED: one row per Design 1 member; unambiguous NUL unit test; per-member mutants.
- F4 MINOR — ACCEPTED: row `tests\App.AcceptanceTests\x\..\*.cs`; mutant (iii).
- F5 MINOR — ACCEPTED: whole value from the marked text (step 3); row `tests/App.Acceptance\Tests/x y/../*.cs`;
  mutant (v).
- F6 MINOR — ACCEPTED: Design 1 has its own message, checked before the by-name rule; message rows; DESIGN row marked
  pending the user's confirmation.

### Round 3 (`guard-backslash-escape.review-3.md`, REVISE — BLOCKER left; user asked for round 4)

Applied after the user asked for a 4th critic round:
- F1 BLOCKER — ACCEPTED (closed): a fourth reading "Claude Code prefix": the text before the first `*?[{`,
  cut at its last `\` or `/`, has every `\` as `/`; the rest gets the Windows reading. Applied to every pattern, not
  only absolute ones (a superset; the guard cannot rely on Claude Code's absolute-path test). Rows: example A
  (`{root}\tests\App.Acceptance{Tes\ts}/**`) and example B (`{root}\**\Step\Definitions/*.cs`); Design 2 states that
  "right after `**`" is judged on the characters. Assumptions 1 and 6 reworded; a live Windows check stays a TRACKER
  open item.
- F2 MINOR — ACCEPTED: drop `[` and `]` from the regex (the class rule covers them); keep the escape reading
  (the non-Windows platform reading, deferred by v1-target memory) pinned by a unit test; mutants (i)/(iv) recorded as
  equivalent on the Windows target for real reaches (Design 3).
- F3 MINOR — ACCEPTED: ALLOW Grep `pattern` `\[Binding\]`, glob `*.cs`.

### Round 4 (`guard-backslash-escape.review-4.md`, REVISE — no BLOCKER)

- F1 MAJOR — ACCEPTED: rows `Sup\port\\**/*.cs` and `tests/App.Acceptance\Tests\\**` (Windows reading only) kill
  mutant (ii); mutant (iii) recorded as equivalent; `prefix_reading` defined for a pattern with no wildcard
  (dirname); row labels corrected (prefix reading for row B; `**`-on-characters pinned by the unit test).
- F2 MINOR — ACCEPTED: WORKFLOW sentence says "four ways".

### Round 5 (`guard-backslash-escape.review-5.md`, APPROVE)

- F1 MINOR — ACCEPTED: Design 2, Assumptions 1 and 6, and the step 8 WORKFLOW sentence name `\\` before `**` as a
  separator position (globset raw `prev`), not "a separator in a Windows path".
- F2 MINOR — ACCEPTED: Design 3 says the escape reading reaches nothing more on Windows but adds over-denies; mutants
  (i)/(iv) equivalent for real reaches only; stale row label fixed.
