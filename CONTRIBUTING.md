# Contributing to spec-kit-ac

For bug fixes and documentation changes, open a focused pull request.
For a larger change to the workflow or supported stack, consider opening an
issue first. Describe the use case and check the [design decisions](docs/DESIGN.md)
for context.

## Develop and verify

Fork the repository, branch from `master` and make a focused change. Use PowerShell 7
on Windows with Git and uv. The extension runtime is Python 3.11+ and uses the standard
library. From the repository root, run:

```powershell
uv sync --locked
uv run pytest -q --tb=short
```

If you need `--basetemp`, choose a new, dedicated directory on NTFS.
Pytest clears that directory before use.
Tests requiring a local `specify` installation or optional .NET tooling can skip.
To run the Shop Pricing fixture test with .NET, use a .NET 10-capable SDK, working
NuGet access and Spec Kit with the Claude integration:

```powershell
$env:SPECKIT_AC_DOTNET_E2E = "1"
uv run pytest -q --tb=short tests/test_e2e_sample.py
Remove-Item Env:SPECKIT_AC_DOTNET_E2E
```

The [sample runbook](tests/e2e/RUNBOOK.md) covers interactive verification. Report the
actual test commands and what ran. For behavior changes, update affected documentation
and include a focused regression check. AI assistance is welcome. Authors are responsible
for understanding and verifying their changes.

## Open a pull request

Target `master` and explain the user-visible problem, the change and the verification.

Keep your PR open and push corrections to the same branch. GitHub may ask
the maintainer to approve the Windows tests again after an update. Sonar
skips forks and CodeQL may be absent. You do not need a token.

The maintainer opens a [linked PR](docs/FORK-VALIDATION.md)
with your co-author credit. Both Windows tests, SonarCloud Code Analysis and
CodeQL must pass on that PR before it merges. After verifying the merge,
the maintainer links it on your original PR and closes it.

Use a minimal reproduction and sanitized `speckit-ac doctor` output for bug reports.
Remove secrets, personal information, local paths and proprietary source or specs.
Keep raw TRX files and `.workflow/guard.log` local. Do not post suspected
vulnerabilities or confidential diagnostics in public issues or PRs.
