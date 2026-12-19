# Your first feature

Start in a C# project where you have [installed the extension](../README.md#install)
and completed `/speckit-ac-init smoke`. Run slash commands in interactive Claude
Code from the project root. Start each step yourself after reviewing the last one.

## 1. Specify the rule

Run `/speckit-specify` with a short description of the feature. Use
`/speckit-clarify` to resolve ambiguities. For example, the
[Shop Pricing sample](../tests/e2e/sample) has a discount threshold.
Specify whether a subtotal equal to the threshold qualifies.

> Apply a 10% discount when the subtotal is at least 100.00.

## 2. Review the examples twice

Run `/speckit-ac-translate`. Check the proposed `acceptance.md` against the
rule. Ask for any missing cases before approving the source lock.

| Subtotal | Expected total | What it checks |
| ---: | ---: | --- |
| 99.00 | 99.00 | Below the threshold |
| 100.00 | 90.00 | Exactly at the threshold |
| 110.00 | 99.00 | Above the threshold |

Run `/speckit-ac-translate` again. An isolated agent translates the locked
criteria into Gherkin. Review the generated scenarios, resolve reported
issues and approve the feature lock. If a scenario changes the meaning of
the rule, [correct the source and translate again](WORKFLOW.md#5-locks).

## 3. Implement and test

Run `/speckit-plan`, `/speckit-tasks` and `/speckit-implement` in order.
Get the unit tests passing. Then run these commands separately.

1. `/speckit-ac-tests-write` exports the public API and asks the isolated
   writer to bind the reviewed scenarios to it. Review `writer-report.md`.
2. `/speckit-ac-tests-analyze` runs the tests against the implementation.
   Read `ac-results.md` and, for failures, `judge-report.md`.

If the code uses `subtotal > 100`, the middle case returns 100.00 instead of
90.00. The other two cases still pass. An `IMPLEMENTATION_FAULT` verdict
points to the code. Fix the comparison to include equality, then rerun
`/speckit-ac-tests-analyze` without changing the locked expectation.

## 4. Check for regressions

Run `/speckit-ac-tests-analyze full` before finishing the feature. Check
`Scope: full` in `ac-results.md` and review the results for every feature.
The default run targets the current feature. It expands to all features
when `acTestFilter` is missing or a writer report since the last full run
records cross-feature changes. A missing report or missing cross-feature
section also triggers a full run. See [multi-feature behavior](WORKFLOW.md#4-multi-feature-model).

## Python probe in v0.1.6 and v0.1.7

If installation reports that Python could not start, run
`uv run --no-project python -I --version` in the project root. If it prints
a version together with a warning about `--no-project`, the release may
misread the warning as a failed probe. Include the uv and Python versions
in a [sanitized bug report](../CONTRIBUTING.md). Keep local paths private.
