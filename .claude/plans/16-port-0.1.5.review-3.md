# Plan review 3 — step 16 (plan-critic)

Verdict: **REVISE** (1 BLOCKER, 1 MINOR).

## Requirement coverage

R01–R11, decision 9 and checks A01–A06 are all mapped. Round-2 findings:
- B1: partly resolved. The spec and review 1 are clean, and the concrete patterns are gone. The plan still had
  one leak (new B1).
- M1, m1 and m2: resolved.
- m3: declined, with an acceptable reason.

The freeze edits are safe for `tests/test_release.py:174-186`, and the README and CHANGELOG targets exist.

## Findings

- **BLOCKER B1.** The plan named its scratchpad export folders after the successor's abbreviation, 9 times
  (`:5`, `:10`, `:52`, `:54`, `:57`, `:62`, `:64`, `:107`). The plan is committed, so this is a leak, and a
  word-boundary scan would miss one of the two names. Use neutral names.
- **MINOR m1.** DESIGN §9 will contradict the freeze. `docs/DESIGN.md:173-174` says `master` moves to the next
  `.dev0` after a release, and `:179` says the user requests Copilot reviews. Decision 8 covers only the README and
  the changelog, so this is a spec gap to raise with the user.
