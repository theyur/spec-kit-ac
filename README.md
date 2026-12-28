# spec-kit-ac

**Independent acceptance tests for C# projects using GitHub Spec Kit and interactive Claude Code.**

An agent that implements a feature can repeat the same mistake in its tests.
With spec-kit-ac, you review and lock the acceptance criteria and Gherkin
scenarios before implementation. A separate Claude Code agent writes Reqnroll
step definitions from the specification and exported public API, without
reading the implementation. The tests run against the real code. An isolated
judge investigates failures.

[Install](#install) · [First feature](docs/QUICKSTART.md) · [Supported stack](#supported-stack) · [Contribute](CONTRIBUTING.md)

[![Windows pytest](https://github.com/theyur/spec-kit-ac/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/theyur/spec-kit-ac/actions/workflows/ci.yml)
[Stable release v0.1.8](https://github.com/theyur/spec-kit-ac/releases/tag/v0.1.8) · [MIT license](LICENSE)

<details>
<summary>See the workflow and both human review points</summary>

```mermaid
flowchart TD
    A["Specify and clarify<br/>Draft acceptance criteria"]
    B["Human review<br/>Lock criteria and samples"]
    C["Isolated translation to Gherkin"]
    D["Human review<br/>Lock feature files"]
    E["Plan, implement and unit test<br/>Export the public API"]
    F["Isolated writer binds scenarios"]
    G["Isolated judge classifies failures"]
    A --> B --> C --> D --> E --> F
    F --> R["Run tests against real code"]
    R -->|On failure| G
```

</details>

The guard blocks disallowed tool calls and fails closed on errors. The guard
does not provide an OS sandbox or protect against malicious agents or
untrusted code. See [known limits](docs/WORKFLOW.md#6-known-limits).

## Supported stack

**C# is the only supported language** for the application and its acceptance tests.
Use GitHub Spec Kit with interactive Claude Code on Windows.

| Component | Requirement or verification |
|---|---|
| GitHub Spec Kit | 1.0.2 is the manifest minimum. The 2026-11-08 deploy tests verified that version. |
| Claude Code | Interactive sessions. The 2026-11-08 Shop Pricing live run used Claude Code 2.1.318. |
| Application and tests | C#/.NET with Reqnroll and Gherkin. Use the SDK required by your solution. The sample targets .NET 10. |
| VSTest | xUnit v2, xUnit v3, NUnit or MSTest. |
| Microsoft.Testing.Platform | xUnit v3, NUnit or MSTest. |
| Host and runtime | Windows, PowerShell 7, Git and uv. Python 3.11+ runs the extension. |

Setup passed for all seven framework and runner combinations on 2026-11-08.
[Verification record](docs/steps/TRACKER.md) · [Live sample results](docs/steps/07-e2e-sample.results.md)

Codex, headless Claude Code, Linux and macOS are outside the supported workflow.

## Project prerequisites

Initialize Spec Kit with the Claude integration and PowerShell scripts
(`--integration claude --script ps`). Use a Git repository with `CLAUDE.md`
and a .NET solution (`.sln` or `.slnx`). During setup, `/speckit-ac-init` detects your test runner
and asks which projects expose the public API you want to test.

## Install

Install the stable release with [uv](https://docs.astral.sh/uv/) in PowerShell.

```powershell
uv tool install speckit-ac --from git+https://github.com/theyur/spec-kit-ac@v0.1.8
```

Run the installer from the root of your Spec Kit project, where `.specify/` lives.

```powershell
speckit-ac install
```

The installer adds the extension, three agents, guard hooks, skills and a
`CLAUDE.md` section. It records deployed files in `.workflow/deploy.json`.

1. Start a new interactive Claude Code session in the project and run `/speckit-ac-init`.
2. Start another fresh session so the hooks and skills reload. Run `/speckit-ac-init smoke`.
3. Run `speckit-ac doctor` in PowerShell. Review the generated files and commit them
   so teammates receive the same setup.

[Work through your first feature](docs/QUICKSTART.md) or see the
[installation troubleshooting note](docs/QUICKSTART.md#python-probe-in-v016-and-later).

To change versions, repeat the uv command with `--reinstall` and the desired
release tag. Run `speckit-ac upgrade` in each project and restart Claude Code.

## Commands

| Command | What it does |
|---|---|
| `speckit-ac install` | Check prerequisites, add the spec-kit extension, deploy the Claude-side files |
| `speckit-ac uninstall` | Undo the deploy (keeping user-modified files), remove the extension |
| `speckit-ac upgrade` | Re-add the extension and redeploy |
| `speckit-ac doctor` | Check deployed files, skills, guard registration and the Python command without writing files |
| `/speckit-ac-init` | Detect project settings, create the acceptance test project and verify setup |
| `/speckit-ac-translate` | Draft and lock `acceptance.md`, then translate it to `.feature` files |
| `/speckit-ac-tests-write` | Write step definitions in isolation |
| `/speckit-ac-tests-analyze` | Test the current feature and judge failures. Add `full` to run every feature |
| `/speckit-ac-critic` | Critic review of spec, plan, tasks, AC or features |

## Documentation

- [First feature](docs/QUICKSTART.md) walks through a pricing rule and a boundary case.
- [Workflow](docs/WORKFLOW.md) explains isolation, locks and automatic full runs.
- [Configuration](docs/CONFIG.md) describes project settings.
- [Design decisions](docs/DESIGN.md) and the [implementation tracker](docs/steps/TRACKER.md) record project history.

## PR flow

See [Contributing](CONTRIBUTING.md) for local setup, tests and review.

- Pull requests go against `master`, which is protected: the checks `test (3.11)`, `test (3.14)`
  (pytest on Windows), `SonarCloud Code Analysis` and `CodeQL` must pass.
- **Contributing from a fork?** Open one PR against `master` and push updates to the same branch.
  The maintainer reviews your changes and opens a second PR with credit to you. Only that PR
  merges. See [how fork contributions work](docs/FORK-VALIDATION.md) for checks and updates.
- Releases: after `master` carries a final version and a dated `CHANGELOG.md` section, a `vX.Y.Z` tag
  triggers the release workflow, which checks the versions, runs the tests, builds and publishes the
  GitHub Release.

## License

[MIT](LICENSE).
