"""Tests for the payload workflow scripts, each run as an installed script in a temp project."""

import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from acproject import (AC, CONFIG, CRITIC_INVALID, CRITIC_VALID, EXTENSION, FEATURE_FOLDERS, PAYLOAD, feature_setup, feature_tag,
                       make_project, run_script, write)

S1, S2 = "specs/001-alpha", "specs/002-beta"


@pytest.fixture
def project(tmp_path):
    return make_project(tmp_path / "proj").resolve()


def ok(result):
    assert result.returncode == 0, result.stderr
    return result.stdout


def failed(result, code=1, text=""):
    assert result.returncode == code, f"expected exit {code}, got {result.returncode}\n{result.stdout}{result.stderr}"
    assert text in result.stdout + result.stderr
    return result.stderr


# ---- ac_feature.py / feature resolution ------------------------------------------------------------------------

@pytest.mark.parametrize("arg", [None, "F001", "001", "f001", "001-alpha", "specs/001-alpha", "specs\\001-alpha\\",
                                 "ABSOLUTE"])
def test_feature_forms(project, arg):
    args = [] if arg is None else ["--feature", str(project / S1) if arg == "ABSOLUTE" else arg]
    paths = json.loads(ok(run_script(project, "ac_feature.py", *args)))
    assert paths["featureDir"] == S1 and paths["tag"] == "F001"
    assert paths["featuresDir"] == f"{AC}/Features/F001"
    assert paths["sourcesLock"] == f"{S1}/ac/sources.lock"


def test_feature_other(project):
    paths = json.loads(ok(run_script(project, "ac_feature.py", "--feature", "F002")))
    assert paths["featureDir"] == S2 and paths["stepDefinitionsDir"] == f"{AC}/StepDefinitions/F002"


@pytest.mark.parametrize("case", FEATURE_FOLDERS, ids=[c[0] for c in FEATURE_FOLDERS])
def test_feature_folder_rules(project, case):
    _, folder, setup, valid = case
    feature_setup(project, setup)
    result = run_script(project, "ac_feature.py", "--feature", folder)
    if valid:
        paths = json.loads(ok(result))
        assert paths["featureDir"] == folder and paths["tag"] == feature_tag(folder)
    else:
        failed(result, 1, "FAIL")


@pytest.mark.parametrize("setup, arg, text", [
    (None, "01", "at least 3 digits"),
    (None, "specs/login", "does not start with a feature number"),
    (None, "003", "No feature folder"),
    (None, "specs/003-gamma", "not found"),
    ("no-feature-json", None, "No current feature"),
    ("no-config", "001", "config.json not found"),
])
def test_feature_errors(project, setup, arg, text):
    if setup == "no-feature-json":
        (project / ".specify/feature.json").unlink()
    elif setup == "no-config":
        (project / ".workflow/config.json").unlink()
    failed(run_script(project, "ac_feature.py", *(["--feature", arg] if arg else [])), 1, text)


@pytest.mark.parametrize("config", [
    {k: v for k, v in CONFIG.items() if k != "testFramework"},
    {**CONFIG, "testFramework": "xunit"},
], ids=["missing", "unknown"])
def test_config_test_framework_invalid(project, config):
    write(project / ".workflow/config.json", json.dumps(config))
    failed(run_script(project, "ac_feature.py"), 1, "testFramework")


@pytest.mark.parametrize("critic", [v for _, v in CRITIC_VALID], ids=[i for i, _ in CRITIC_VALID])
def test_config_critic_valid(project, critic):
    """S17-R06: each valid form of the optional `critic` key loads; validation leaves it as it is."""
    write(project / ".workflow/config.json", json.dumps({**CONFIG, "critic": critic}))
    assert json.loads(ok(run_script(project, "ac_feature.py")))["featureDir"]


@pytest.mark.parametrize("critic", [v for _, v in CRITIC_INVALID], ids=[i for i, _ in CRITIC_INVALID])
def test_config_critic_invalid(project, critic):
    write(project / ".workflow/config.json", json.dumps({**CONFIG, "critic": critic}))
    failed(run_script(project, "ac_feature.py"), 1, 'key critic must be {"model": <fable|opus|sonnet|haiku>')


def test_feature_all(project):
    write(project / "specs/010-gamma/spec.md")
    write(project / "specs/README.md")  # files under specs/ are not features
    listing = json.loads(ok(run_script(project, "ac_feature.py", "--all")))
    assert listing == [{"featureDir": S1, "tag": "F001"}, {"featureDir": S2, "tag": "F002"},
                       {"featureDir": "specs/010-gamma", "tag": "F010"}]


def test_feature_all_empty(tmp_path):
    project = make_project(tmp_path / "empty", features=()).resolve()
    assert json.loads(ok(run_script(project, "ac_feature.py", "--all"))) == []


def test_feature_all_with_feature_is_usage_error(project):
    failed(run_script(project, "ac_feature.py", "--all", "--feature", "F001"), 2, "not allowed with")


@pytest.mark.parametrize("case", [c for c in FEATURE_FOLDERS if not c[3] and c[2]], ids=lambda c: c[0])
def test_feature_all_bad_folder(project, case):
    feature_setup(project, case[2])
    failed(run_script(project, "ac_feature.py", "--all"), 1, "FAIL")


def test_spec_inputs_overlapping_protected_folders_fail(project):
    write(project / ".workflow/config.json", json.dumps({**CONFIG, "specInputs": ["tests"]}))
    failed(run_script(project, "ac_feature.py"), 1, "overlaps tests/App.AcceptanceTests")


@pytest.mark.parametrize("change, message", [
    ({"refsDir": "src/refs"}, "refsDir src/refs overlaps the implementation folder src"),
    ({"refsDir": AC}, f"refsDir {AC} overlaps {AC}"),
    ({"acSurfaceProjects": ["../../other/Secret.csproj"]}, "key acSurfaceProjects must be a project-relative path"),
    ({"solution": "C:/elsewhere/App.slnx"}, "key solution must be a project-relative path"),
    ({"acProject": "src/App.Core/App.Core.csproj"}, "must be a .csproj directly inside acProjectDir"),
    ({"acRefBuildCommand": "dotnet build src/App.Core/App.Core.csproj"}, "acRefBuildCommand must be exactly"),
    ({"acProjectDir": "src/App.Core", "acProject": "src/App.Core/App.Core.csproj",
      "acRefBuildCommand": "dotnet build src/App.Core/App.Core.csproj -p:AcRefMode=true -nologo -v q"},
     "acProjectDir src/App.Core overlaps src"),
])
def test_unsafe_config_paths_fail(project, change, message):
    """Copilot on HT PR 16: export_refs.py deletes refsDir; dotnet must never get a path outside the checkout."""
    write(project / ".workflow/config.json", json.dumps({**CONFIG, **change}))
    failed(run_script(project, "ac_feature.py"), 1, message)


@pytest.mark.parametrize("spec_input, folder", [("src/App.Core", "src"), ("lib/Core/notes.md", "lib/Core"),
                                                ("lib", "lib/Core")])
def test_spec_inputs_overlapping_the_code_fail(project, spec_input, folder):
    """Copilot on HT PR 16: a hand-edited config must not hand the AC subagents an implementation folder."""
    write(project / "lib/Core/Core.csproj", "<Project />\n")
    write(project / ".workflow/config.json", json.dumps({**CONFIG, "specInputs": [spec_input]}))
    failed(run_script(project, "ac_feature.py"), 1, f"overlaps the implementation folder {folder}")


@pytest.mark.parametrize("script, args", [
    ("ac_lock.py", ["lock", "sources"]), ("ac_lock.py", ["verify", "sources"]),
    ("ac_lock.py", ["confirm-spec", "sources"]), ("ac_lock.py", ["unlock", "sources"]),
    ("check_features.py", []), ("clear_generated.py", ["steps"]), ("record_skips.py", ["translate-001", "AC-002"]),
    ("new_run.py", ["write"]), ("new_analyze.py", []),
])
def test_scripts_print_the_resolved_feature(project, script, args):
    """S02-R06: every per-feature script names the feature folder and tag it acted on."""
    items(project, 1, 2)
    ok(run_script(project, "ac_lock.py", "lock", "sources"))
    write(project / AC / "Features/F001/Login.feature", GOOD)
    write(project / S1 / "ac/runs/translate-001/translation-report.md", REPORT)
    ok(run_script(project, "new_run.py", "write"))
    if script in ("new_run.py", "new_analyze.py"):
        end_run(project)
    out = ok(run_script(project, script, *args))
    assert f"{S1} (F001)" in out


def test_script_outside_an_install_fails(project):
    # -B: no __pycache__ inside the payload (it would be shipped and installed with it).
    result = subprocess.run([sys.executable, "-I", "-B", str(PAYLOAD / "scripts" / "ac_feature.py")], cwd=project,
                            capture_output=True, text=True)
    failed(result, 1, "is not installed under")


# ---- ac_lock.py --------------------------------------------------------------------------------------------------

def test_sources_lock_verify_and_drift(project):
    write(project / AC / "Samples/F001/in.bin", "sample")
    out = ok(run_script(project, "ac_lock.py", "lock", "sources"))
    assert "Locked 3 sources file(s)" in out  # acceptance.md, .gitkeep, in.bin
    lock = json.loads((project / S1 / "ac/sources.lock").read_text(encoding="utf-8"))
    assert lock["group"] == "sources" and lock["feature"] == S1 and lock["spec"]["path"] == f"{S1}/spec.md"
    assert f"{AC}/Samples/F001/in.bin" in lock["files"] and f"{S1}/acceptance.md" in lock["files"]
    ok(run_script(project, "ac_lock.py", "verify", "sources"))

    write(project / S1 / "spec.md", "changed spec\n")
    failed(run_script(project, "ac_lock.py", "verify", "sources"), 3, "SPEC DRIFT")
    ok(run_script(project, "ac_lock.py", "confirm-spec", "sources"))
    ok(run_script(project, "ac_lock.py", "verify", "sources"))

    write(project / AC / "Samples/F001/in.bin", "other")
    write(project / AC / "Samples/F001/new.bin", "new")
    (project / S1 / "acceptance.md").unlink()
    failed(run_script(project, "ac_lock.py", "verify", "sources"), 1, "not found")
    write(project / S1 / "acceptance.md", "edited\n")
    err = failed(run_script(project, "ac_lock.py", "verify", "sources"), 1)
    assert f"added: {AC}/Samples/F001/new.bin" in err and f"changed: {AC}/Samples/F001/in.bin" in err
    assert f"changed: {S1}/acceptance.md" in err
    failed(run_script(project, "ac_lock.py", "confirm-spec", "sources"), 1, "differ from the lock")

    ok(run_script(project, "ac_lock.py", "unlock", "sources"))
    assert not (project / S1 / "ac/sources.lock").exists()
    failed(run_script(project, "ac_lock.py", "verify", "sources"), 1, "not locked")


def test_spec_drift_ignored_for_other_features(project):
    ok(run_script(project, "ac_lock.py", "lock", "sources"))
    write(project / S2 / "spec.md", "002 changed\n")
    ok(run_script(project, "ac_lock.py", "verify", "sources"))


def test_features_lock(project):
    items(project)  # no acceptance items: coverage is tested in test_features_lock_needs_coverage
    failed(run_script(project, "ac_lock.py", "lock", "features"), 1, "no .feature file")
    write(project / AC / "Features/F001/A.feature", "@F001\nFeature: A\n")
    ok(run_script(project, "ac_lock.py", "lock", "features"))
    lock = json.loads((project / S1 / "ac/features.lock").read_text(encoding="utf-8"))
    assert "spec" not in lock and f"{AC}/Features/F001/A.feature" in lock["files"]
    ok(run_script(project, "ac_lock.py", "verify", "features"))
    write(project / AC / "Features/F002/B.feature", "@F002\nFeature: B\n")  # another feature: not part of the lock
    ok(run_script(project, "ac_lock.py", "verify", "features"))
    (project / AC / "Features/F001/A.feature").unlink()
    failed(run_script(project, "ac_lock.py", "verify", "features"), 1, "no .feature file")
    failed(run_script(project, "ac_lock.py", "confirm-spec", "features"), 1, "sources only")


def test_lock_usage_error(project):
    assert run_script(project, "ac_lock.py", "lock", "everything").returncode == 2  # argparse


# ---- new_run.py / new_analyze.py -------------------------------------------------------------------------------

def end_run(project):
    """The run is over, as after `changed_files.py check`: a new run script may start (option B, step 8)."""
    ok(run_script(project, "changed_files.py", "clear"))


def marker(project):
    return json.loads((project / ".workflow/active-run.json").read_text(encoding="utf-8"))


def test_runs_and_markers(project):
    failed(run_script(project, "new_analyze.py"), 1, "no run folder")
    assert ok(run_script(project, "new_run.py", "translate")).splitlines()[0] == f"{S1}/ac/runs/translate-001"
    assert marker(project) == {"role": "ac-feature-translator", "feature": S1, "tag": "F001", "run": "translate-001",
                               "analyze": None}
    failed(run_script(project, "new_run.py", "translate"), 1,
           f"An AC run is still active (ac-feature-translator translate-001 of {S1}")  # option B: never replaced
    assert not (project / S1 / "ac/runs/translate-002").exists()  # refused before any folder is created
    end_run(project)
    assert ok(run_script(project, "new_run.py", "translate")).startswith(f"{S1}/ac/runs/translate-002")

    end_run(project)
    assert ok(run_script(project, "new_run.py", "write")).startswith(f"{S1}/ac/runs/run-001")
    assert marker(project)["role"] == "ac-test-writer" and marker(project)["run"] == "run-001"
    end_run(project)
    assert ok(run_script(project, "new_analyze.py")).startswith(f"{S1}/ac/runs/run-001/analyze-1")
    assert marker(project) == {"role": "ac-test-fail-judge", "feature": S1, "tag": "F001", "run": "run-001",
                               "analyze": "analyze-1"}
    end_run(project)
    assert ok(run_script(project, "new_analyze.py")).startswith(f"{S1}/ac/runs/run-001/analyze-2")

    write(project / S1 / "ac/runs/run-001/analyze-2/writer-feedback.md", "fix the table\n")
    end_run(project)
    ok(run_script(project, "new_run.py", "write"))
    assert (project / S1 / "ac/runs/run-002/input-feedback.md").read_text(encoding="utf-8") == "fix the table\n"

    # numbering is per feature
    end_run(project)
    assert ok(run_script(project, "new_run.py", "write", "--feature", "002")).startswith(f"{S2}/ac/runs/run-001")
    assert marker(project)["feature"] == S2 and marker(project)["tag"] == "F002"


@pytest.mark.parametrize("content, needle", [
    (json.dumps({"role": "ac-test-writer", "feature": S1, "tag": "F001", "run": "run-007", "analyze": None}),
     f"(ac-test-writer run-007 of {S1}; .workflow/active-run.json)"),
    (json.dumps({"role": "ac-test-writer", "feature": "specs/999-speckit-ac-smoke", "tag": "F999", "run": "run-001",
                 "analyze": None, "smoke": True}), "`smoke_test.py end <role>`"),
    ("{broken", "(unreadable marker;"),
])
def test_run_scripts_refuse_an_active_run(project, content, needle):
    """Step 8, option B (user): a run script never replaces another run's marker; a background subagent may still be
    working on it. The message says how to end the run once nothing is running."""
    write(project / ".workflow/active-run.json", content)
    for args in (["new_run.py", "translate"], ["new_run.py", "write"], ["new_analyze.py"]):
        result = run_script(project, *args)
        failed(result, 1, "An AC run is still active")
        assert needle in result.stderr
    assert not (project / S1 / "ac/runs").exists()  # nothing created
    assert (project / ".workflow/active-run.json").read_text(encoding="utf-8") == content


def test_write_run_without_feedback(project):
    ok(run_script(project, "new_run.py", "write"))
    end_run(project)
    ok(run_script(project, "new_analyze.py"))
    end_run(project)
    ok(run_script(project, "new_run.py", "write"))
    assert not (project / S1 / "ac/runs/run-002/input-feedback.md").exists()


# ---- changed_files.py ------------------------------------------------------------------------------------------

@pytest.fixture
def git_project(project):
    if shutil.which("git") is None:
        pytest.skip("git not available")
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)
    return project


def test_changed_files_allowlist(git_project):
    p = git_project
    marker = p / ".workflow/active-run.json"
    ok(run_script(p, "new_run.py", "write"))
    failed(run_script(p, "changed_files.py", "check", "ac-test-writer"), 1, "no snapshot")
    assert marker.is_file()  # a usage error keeps the active run
    ok(run_script(p, "changed_files.py", "snapshot"))
    write(p / AC / "StepDefinitions/F002/Fix.cs")
    write(p / AC / "Support/Shared/Ctx.cs")
    write(p / S1 / "ac/runs/run-001/writer-report.md")
    write(p / AC / "bin/Debug/x.dll")
    write(p / AC / "obj-ref/x.cs")
    write(p / ".workflow/guard.log")
    out = ok(run_script(p, "changed_files.py", "check", "ac-test-writer"))
    assert "OUTSIDE" not in out and "bin/Debug" not in out and "guard.log" not in out
    assert not marker.exists()  # the run is over

    ok(run_script(p, "new_run.py", "write"))  # run-002, created before the snapshot
    ok(run_script(p, "changed_files.py", "snapshot"))
    write(p / "src/App.Core/Leak.cs")
    write(p / AC / "Bindings/x.cs")  # not a build folder: must be seen
    write(p / S1 / "ac/runs/run-003/writer-report.md")  # another run's report
    result = run_script(p, "changed_files.py", "check", "ac-test-writer")
    failed(result, 1, "isolation breach, 3 file(s)")
    breaches = {line.split(": ", 1)[1].split()[0] for line in result.stdout.splitlines() if "OUTSIDE ALLOWLIST" in line}
    assert breaches == {"src/App.Core/Leak.cs", f"{AC}/Bindings/x.cs", f"{S1}/ac/runs/run-003/writer-report.md"}
    assert not marker.exists()  # deleted on a breach too

    ok(run_script(p, "new_run.py", "write"))
    failed(run_script(p, "changed_files.py", "check", "ac-test-fail-judge"), 1, "active run is for ac-test-writer")
    assert marker.is_file()


def test_changed_files_clear_ends_a_run_without_a_subagent(project):
    """Copilot on HT PR 16: tests-analyze stopping before the judge (all passed) must not leave its marker behind."""
    marker = project / ".workflow/active-run.json"
    assert "No active run" in ok(run_script(project, "changed_files.py", "clear"))
    ok(run_script(project, "new_run.py", "write"))  # tests-analyze needs a writer run first
    end_run(project)
    ok(run_script(project, "new_analyze.py"))
    assert marker.is_file()
    assert "Active run ended" in ok(run_script(project, "changed_files.py", "clear")) and not marker.exists()
    write(marker, json.dumps({"smoke": True, "role": "ac-test-writer"}))
    failed(run_script(project, "changed_files.py", "clear"), 1, "smoke-test marker")
    assert marker.is_file()  # smoke_test.py end owns it


def test_changed_files_feature_files_and_ignored_folders(git_project):
    p = git_project
    write(p / ".gitignore", "artifacts/\nspecs/*/ac/runs/\n")
    ok(run_script(p, "new_run.py", "write"))
    ok(run_script(p, "changed_files.py", "snapshot"))
    write(p / AC / "StepDefinitions/F001/Extra.feature")
    write(p / S2 / "ac/runs/run-001/writer-report.md")  # git-ignored, another feature
    write(p / "artifacts/refs/api/App.Core.cs")  # git-ignored refs
    result = run_script(p, "changed_files.py", "check", "ac-test-writer")
    failed(result, 1, "isolation breach, 3 file(s)")
    breaches = {line.split(": ", 1)[1].split()[0] for line in result.stdout.splitlines() if "OUTSIDE ALLOWLIST" in line}
    assert breaches == {f"{AC}/StepDefinitions/F001/Extra.feature", f"{S2}/ac/runs/run-001/writer-report.md",
                        "artifacts/refs/api/App.Core.cs"}


def test_changed_files_translator(git_project):
    p = git_project
    ok(run_script(p, "new_run.py", "translate"))
    ok(run_script(p, "changed_files.py", "snapshot"))
    write(p / AC / "Features/F001/A.feature")
    write(p / S1 / "ac/runs/translate-001/translation-report.md")
    ok(run_script(p, "changed_files.py", "check", "ac-feature-translator"))
    ok(run_script(p, "new_run.py", "translate"))
    ok(run_script(p, "changed_files.py", "snapshot"))
    write(p / AC / "Features/F002/B.feature")
    write(p / AC / "Features/F001/Steps.cs")
    result = run_script(p, "changed_files.py", "check", "ac-feature-translator")
    failed(result, 1, "isolation breach, 2 file(s)")
    assert f"{AC}/Features/F002/B.feature   <-- OUTSIDE ALLOWLIST" in result.stdout
    assert f"{AC}/Features/F001/Steps.cs   <-- OUTSIDE ALLOWLIST" in result.stdout


# ---- check_features.py -----------------------------------------------------------------------------------------

GOOD = """@F001
Feature: Login

  Background:
    Given a user "ann"

  @AC-001
  Scenario: Login succeeds
    When "ann" logs in with "pw"
    Then the login succeeds

  @AC-002
  Scenario Outline: Login fails
    When "ann" logs in with "<pw>"
    Then the login fails
    Examples:
      | pw |
      | x  |
"""


def items(project, *numbers, feature=S1):
    """Replace the feature's acceptance.md with the items AC-00<n> (the fixture has AC-001..005)."""
    write(project / feature / "acceptance.md",
          "# acceptance.md\n\n" + "".join(f"### AC-00{n} (FR-001) item {n}\n\n" for n in numbers))


def check(project, text, name="Login.feature"):
    items(project, 1, 2)
    write(project / AC / "Features/F001" / name, text)
    return run_script(project, "check_features.py")


def test_check_features_ok(project):
    assert "OK: 2 scenario(s) in 1 feature file(s)" in ok(check(project, GOOD))


def test_check_features_other_f_tags_are_not_feature_tags(project):
    text = GOOD.replace("@F001\n", "@F001 @Fixture\n").replace("  @AC-002", "  @AC-002 @Fast")
    assert "OK: 2 scenario(s)" in ok(check(project, text))


@pytest.mark.parametrize("text, problem", [
    (GOOD.replace("@F001\n", ""), "must carry the feature tag @F001"),
    (GOOD.replace("@F001\n", "@F001 @F002\n"), "must carry the feature tag @F001"),
    (GOOD.replace("  @AC-002", "  @AC-002 @F002"), "carries another feature's tag @F002"),
    (GOOD.replace("@AC-002", "@AC-001"), "@AC-001 is used by 2 scenarios"),
    (GOOD.replace("  @AC-002\n", ""), "needs exactly one @AC- tag"),
    (GOOD.replace('    When "ann" logs in with "pw"\n', ""), "needs a When and a Then"),
    (GOOD.replace("    Then the login succeeds", "    Thn the login succeeds"), "not a Gherkin step"),
    # Copilot on HT PR 16: every tag traces to a reviewed item of the feature's acceptance.md
    (GOOD.replace("@AC-002", "@AC-not-an-id"), "@AC-not-an-id is not an AC id"),
    (GOOD.replace("@AC-002", "@AC-999"), "@AC-999 is not an item of specs/001-alpha/acceptance.md"),
])
def test_check_features_problems(project, text, problem):
    failed(check(project, text), 1, problem)


ISSUES = "# Translation report\n\n## Issues\n\n| AC id | Kind |\n|---|---|\n{rows}\n## Notes\n| AC-004 | note |\n"


def translation(project, run, *ids):
    rows = "".join(f"| {i} | gap |\n" for i in ids)
    write(project / S1 / f"ac/runs/{run}/translation-report.md", ISSUES.format(rows=rows))


def test_check_features_every_item_needs_a_scenario_or_an_issue(project):
    """Copilot on HT PR 16: an acceptance item the translator dropped silently fails the check."""
    items(project, 1, 2, 3, 4)
    write(project / AC / "Features/F001/Login.feature", GOOD)
    failed(run_script(project, "check_features.py"), 1,
           "no scenario for AC-003, AC-004 of specs/001-alpha/acceptance.md, and not in the Issues table of a "
           "translation report")
    translation(project, "translate-001", "AC-003", "AC-004")
    assert "no scenario, in the Issues table: AC-003, AC-004" in ok(run_script(project, "check_features.py"))
    translation(project, "translate-002", "AC-003")  # only the latest run counts; Notes rows are not issues
    failed(run_script(project, "check_features.py"), 1,
           "no scenario for AC-004 of specs/001-alpha/acceptance.md, and not in the Issues table of "
           "specs/001-alpha/ac/runs/translate-002/translation-report.md")


def test_check_features_needs_files(project):
    items(project, 1, 2, feature=S2)
    write(project / AC / "Features/F002/B.feature", GOOD.replace("@F001", "@F002"))
    failed(run_script(project, "check_features.py"), 1, "no .feature file")
    assert "OK" in ok(run_script(project, "check_features.py", "--feature", "002"))


def test_features_lock_needs_coverage(project):
    """An item without a scenario is locked only after the user chose to skip it (record_skips.py)."""
    items(project, 1, 2, 3)
    write(project / AC / "Features/F001/Login.feature", GOOD)
    failed(run_script(project, "ac_lock.py", "lock", "features"), 1,
           "have no scenario for AC-003 of specs/001-alpha/acceptance.md. Lock only after the user chose to skip "
           "them (record_skips.py <translate-NNN> <AC ids>)")
    translation(project, "translate-001", "AC-003")
    ok(run_script(project, "record_skips.py", "translate-001", "AC-003"))
    ok(run_script(project, "ac_lock.py", "lock", "features"))
    translation(project, "translate-002", "AC-003")  # a newer translation needs its own skip decision
    failed(run_script(project, "ac_lock.py", "lock", "features"), 1, "(record_skips.py translate-002 <AC ids>)")
    write(project / S1 / "ac/runs/translate-002/skipped.json", '{"AC-003": true}\n')
    failed(run_script(project, "ac_lock.py", "lock", "features"), 1, "is not a list of AC ids")
    ok(run_script(project, "record_skips.py", "translate-002", "AC-003"))
    ok(run_script(project, "ac_lock.py", "lock", "features"))


# ---- clear_generated.py ----------------------------------------------------------------------------------------

def test_clear_features(project):
    write(project / AC / "Features/F001/sub/A.feature")
    write(project / AC / "Features/F002/B.feature")
    assert "Removed 1 file(s)" in ok(run_script(project, "clear_generated.py", "features"))
    assert (project / AC / "Features/F001/.gitkeep").exists() and not (project / AC / "Features/F001/sub").exists()
    assert (project / AC / "Features/F002/B.feature").exists()
    write(project / S1 / "ac/features.lock", "{}")
    failed(run_script(project, "clear_generated.py", "features"), 1, "locked")


def test_clear_steps(project):
    for path in ("StepDefinitions/F001/A.cs", "Support/F001/Ctx.cs", "Support/Shared/Shared.cs",
                 "StepDefinitions/F002/B.cs", "Support/F002/C.cs"):
        write(project / AC / path, "secret code\n")
    result = run_script(project, "clear_generated.py", "steps")
    assert "Removed 2 file(s)" in ok(result) and "secret" not in result.stdout + result.stderr
    assert not (project / AC / "StepDefinitions/F001/A.cs").exists() and not (project / AC / "Support/F001/Ctx.cs").exists()
    for path in ("Support/Shared/Shared.cs", "StepDefinitions/F002/B.cs", "Support/F002/C.cs",
                 "StepDefinitions/F001/.gitkeep"):
        assert (project / AC / path).exists(), path


# ---- record_skips.py / extract_feedback.py ---------------------------------------------------------------------

REPORT = """# Translation report

## Issues

| AC id | Kind | Problem |
|---|---|---|
| AC-002 | ambiguous | which unit? |
| AC-004 | missing value | no literal |

## Notes
| AC-009 | not an issue |
"""


def test_record_skips(project):
    write(project / S1 / "ac/runs/translate-001/translation-report.md", REPORT)
    ok(run_script(project, "record_skips.py", "translate-001", "AC-004", "AC-002"))
    skipped = project / S1 / "ac/runs/translate-001/skipped.json"
    assert json.loads(skipped.read_text(encoding="utf-8")) == ["AC-002", "AC-004"]
    failed(run_script(project, "record_skips.py", "translate-001", "AC-009"), 1, "not in the report's Issues table")
    failed(run_script(project, "record_skips.py", "run-001", "AC-002"), 1, "translate-NNN")
    failed(run_script(project, "record_skips.py", "translate-001/../x", "AC-002"), 1, "translate-NNN")
    failed(run_script(project, "record_skips.py", "translate-001", "AC-002", "--feature", "002"), 1, "not found")


def test_extract_feedback(project, tmp_path):
    report, out = tmp_path / "judge-report.md", tmp_path / "writer-feedback.md"
    write(report, "x\n<!-- WRITER-FEEDBACK:BEGIN -->\n  Use the table.\n<!-- WRITER-FEEDBACK:END -->\ny\n")
    ok(run_script(project, "extract_feedback.py", str(report), str(out)))
    assert out.read_text(encoding="utf-8") == "Use the table.\n"
    write(report, "no markers\n")
    ok(run_script(project, "extract_feedback.py", str(report), str(out)))
    assert out.read_text(encoding="utf-8").startswith("No feedback")


# ---- summarize_trx.py ------------------------------------------------------------------------------------------

TRX = """<?xml version="1.0" encoding="utf-8"?>
<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010">
  <Results>
    <UnitTestResult testId="1" testName="Login succeeds" outcome="Passed" duration="00:00:00.01" />
    <UnitTestResult testId="2" testName="Login fails(x)" outcome="Failed" duration="00:00:00.02">
      <Output>
        <ErrorInfo>
          <Message>Expected 1 but was 2</Message>
          <StackTrace>   at Steps.Then() in {ac}/StepDefinitions/F001/LoginSteps.cs:line 12
   at App.Core.Login.Run() in {root}/src/App.Core/Login.cs:line 40
   at App.Core.Login.Inner() in {root}/src/App.Core/Login.cs:line 50</StackTrace>
        </ErrorInfo>
      </Output>
    </UnitTestResult>
    <UnitTestResult testId="3" testName="Shared name" outcome="Failed" duration="00:00:00.03" />
    <UnitTestResult testId="4" testName="Shared name" outcome="Passed" duration="00:00:00.04" />
    <UnitTestResult testId="5" testName="Only in beta" outcome="Failed" duration="00:00:00.05">
      <Output><ErrorInfo><Message>No matching step definition found. MissingStepDefinitionException</Message></ErrorInfo></Output>
    </UnitTestResult>
  </Results>
  <TestDefinitions>
    <UnitTest id="1"><TestMethod className="App.AcceptanceTests.Features.F001.LoginFeature" name="LoginSucceeds" /></UnitTest>
    <UnitTest id="2"><TestMethod className="App.AcceptanceTests.Features.F001.LoginFeature" name="LoginFails" /></UnitTest>
    <UnitTest id="3"><TestMethod className="App.AcceptanceTests.Features.F002.OtherFeature" name="SharedName" /></UnitTest>
    <UnitTest id="4"><TestMethod className="App.AcceptanceTests.OtherFeature" name="SharedName" /></UnitTest>
    <UnitTest id="5"><TestMethod className="App.AcceptanceTests.BetaFeature" name="OnlyInBeta" /></UnitTest>
  </TestDefinitions>
</TestRun>
"""


@pytest.fixture
def trx_project(project):
    write(project / AC / "Features/F001/Login.feature",
          "@F001\nFeature: Login\n\n@AC-001\nScenario: Login succeeds\n\n@AC-002\nScenario Outline: Login fails\n\n"
          "@AC-003\nScenario: Shared name\n")
    write(project / AC / "Features/F002/Other.feature",
          "@F002\nFeature: Other\n\n@AC-001\nScenario: Shared name\n\n@AC-002\nScenario: Only in beta\n")
    trx = project / "ac-results.trx"
    write(trx, TRX.replace("{ac}", str(project / AC)).replace("{root}", str(project)))
    return project


def test_summarize_trx_without_results_fails(trx_project):
    """Copilot on HT PR 16: zero results must never read as "every test passed"."""
    p = trx_project
    write(p / "empty.trx", '<?xml version="1.0"?><TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/'
                           '2010"><Results /></TestRun>')
    failed(run_script(p, "summarize_trx.py", "empty.trx", "ac-results.md"), 1, "no test results")
    failed(run_script(p, "summarize_trx.py", "ac-results.trx", "ac-results.md", "--current", "F003"), 1,
           "no result of the current feature F003")
    assert not (p / "ac-results.md").exists()


def test_summarize_trx(trx_project):
    p = trx_project
    out = ok(run_script(p, "summarize_trx.py", "ac-results.trx", "ac-results.md"))
    assert "5 test(s), passed 2, failed 2, pending 1, skipped 0" in out
    md = (p / "ac-results.md").read_text(encoding="utf-8")
    assert "| F001 | Login succeeds | @F001 @AC-001 | passed |" in md
    assert "| F002 | Shared name | @F002 @AC-001 | failed |" in md  # namespace segment wins
    assert "| ? | Shared name | (ambiguous: F001, F002) | passed |" in md  # no segment, two features
    assert "| F002 | Only in beta | @F002 @AC-002 | pending |" in md  # no segment, one feature
    assert "## F001/AC-002 Login fails(x) — failed" in md
    assert "LoginSteps.cs:line 12" in md and "Login.cs" not in md and md.count("[non-AC frame(s) hidden]") == 1
    assert f"in {AC}/StepDefinitions/F001/LoginSteps.cs:line 12" in md  # S12-R06: repo-relative


def test_summarize_trx_nunit_test_names(project):
    """NUnit names tests after the generated method, not the scenario title (found in step 5's real runs): the
    match ignores case, spaces and punctuation, and an outline row takes the longest matching title."""
    write(project / AC / "Features/F001/Calc.feature",
          "@F001\nFeature: Calc\n\n@AC-001\nScenario: Doubling\n\n@AC-002\nScenario Outline: Doubling other numbers\n\n"
          "@AC-003\nScenario: Unbound step\n")
    rows = [("1", "Doubling", "Passed"), ("2", 'DoublingOtherNumbers("3","6","1",null)', "Passed"),
            ("3", "UnboundStep", "Passed")]
    results = "".join(f'<UnitTestResult testId="{i}" testName="{n.replace(chr(34), "&quot;")}" outcome="{o}" />'
                      for i, n, o in rows)
    tests = "".join(f'<UnitTest id="{i}"><TestMethod className="App.AcceptanceTests.Features.F001.CalcFeature" /></UnitTest>'
                    for i, _, _ in rows)
    write(project / "ac-results.trx", '<?xml version="1.0" encoding="utf-8"?>\n<TestRun xmlns="http://microsoft.com/'
          f'schemas/VisualStudio/TeamTest/2010"><Results>{results}</Results><TestDefinitions>{tests}</TestDefinitions>'
          "</TestRun>\n")
    ok(run_script(project, "summarize_trx.py", "ac-results.trx", "ac-results.md"))
    md = (project / "ac-results.md").read_text(encoding="utf-8")
    assert "| F001 | Doubling | @F001 @AC-001 | passed |" in md
    assert '| F001 | DoublingOtherNumbers("3","6","1",null) | @F001 @AC-002 | passed |' in md
    assert "| F001 | UnboundStep | @F001 @AC-003 | passed |" in md


def test_summarize_trx_current(trx_project):
    p = trx_project
    ok(run_script(p, "summarize_trx.py", "ac-results.trx", "ac-results.md", "--current", "F002"))
    md = (p / "ac-results.md").read_text(encoding="utf-8")
    current, regression = md.split("## Regression (other features)")
    assert "## Current feature (F002)" in current and "Only in beta" in current and "Login succeeds" not in current
    assert "Login succeeds" in regression and "### F001/AC-002 Login fails(x) — failed" in regression
    failed(run_script(p, "summarize_trx.py", "ac-results.trx", "x.md", "--current", "beta"), 1, "feature tag")


# ---- summarize_trx.py: no absolute local paths (step 12, #18) ------------------------------------------------------

@pytest.fixture(scope="module")
def summarize_trx():
    previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location("summarize_trx", PAYLOAD / "scripts" / "summarize_trx.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


R = r"C:\Work\Repo"
WT = R + r"\.claude\worktrees\w1"
P = "/home/u/repo"
X = "[external path]"
WIN, POSIX, BOTH = (True,), (False,), (True, False)
# (input, roots, modes, expected): the S12-R07 table, plus the pinned limit (`First Last` keeps `Last`).
SCRUB = [
    (rf" in {R}\tests\App.AcceptanceTests\StepDefinitions\X.cs:line 42", [R], WIN,
     " in tests/App.AcceptanceTests/StepDefinitions/X.cs:line 42"),
    (" in c:/work/repo/tests/App.AcceptanceTests/StepDefinitions/X.cs:line 42", [R], WIN,
     " in tests/App.AcceptanceTests/StepDefinitions/X.cs:line 42"),
    (r" in C:\w\my repo\tests\X.cs:line 4", [r"C:\w\my repo"], WIN, " in tests/X.cs:line 4"),
    (rf" in {WT}\tests\X.cs:line 4", [WT], WIN, " in tests/X.cs:line 4"),
    (rf" in {R}\src\X.cs:line 4", [WT], WIN, f" in {X}:line 4"),
    (r" in S:\tests\X.cs:line 1", [r"C:\real\repo", "S:\\"], WIN, " in tests/X.cs:line 1"),
    (f"cwd is {R}", [R], WIN, "cwd is ."),
    (f"cwd is {R}.", [R], WIN, f"cwd is {X}."),
    (f"cwd is {R}\\", [R], WIN, "cwd is ."),
    (rf"{R}\a.cs;{R}\b.cs", [R], WIN, "a.cs;b.cs"),
    (f"{P}/a.cs,{P}/b.cs", [P], POSIX, "a.cs,b.cs"),
    (rf" in {R}\tests\My Steps\X.cs:line 4", [R], WIN, " in tests/My Steps/X.cs:line 4"),
    ("open C:/Users/u/x.json failed", [R], WIN, f"open {X} failed"),
    (rf"{R}\a.txt C:\Users\u\b.txt", [R], WIN, f"a.txt {X}"),
    (r"Could not find file 'C:\Users\First Last\AppData\x.json'.", [R], WIN, f"Could not find file '{X}'."),
    (r"'C:\Users\O'Brien\x.json'", [R], WIN, f"'{X}'"),
    (r"C:\Users\Anna Maria Rossi\src\x.cs failed", [R], WIN, f"{X} failed"),
    (r" in C:\Users\u\.nuget\packages\reqnroll\2.0.0\X.cs:line 9", [R], WIN, f" in {X}:line 9"),
    (r"\\server\share\x.cs", [R], WIN, X),
    (r'Expected pattern "^\\d+\\.\\d+$"', [R], WIN, r'Expected pattern "^\\d+\\.\\d+$"'),
    (r"| C:\a b\x.cs | failed |", [R], WIN, f"| {X} | failed |"),
    (r"in C:\x\y.txt.", [R], WIN, f"in {X}."),
    (f"{P}/tests/X.cs:line 3", [P], POSIX, "tests/X.cs:line 3"),
    ("/usr/share/dotnet/sdk/x", [P], POSIX, "/usr/share/dotnet/sdk/x"),
    ("GET /api/users/42 returned 404, GET /Users/42", [R], BOTH, None),
    ("see https://example.com/a/b and F001/AC-001", [R], BOTH, None),
    ("ratio 1:2 and Expected: 5", [R], BOTH, None),
    ("Expected S: 5", ["S:\\"], WIN, None),
    (r"HOME is C:\Users\First Last", [R], WIN, f"HOME is {X} Last"),  # documented limit, pinned on purpose
    ("| F001 | Login fails(x) | @F001 @AC-002 | failed | 00:00:00.02 |", [R], BOTH, None),
]


@pytest.mark.parametrize("text,roots,modes,expected", SCRUB, ids=[row[0][:40] for row in SCRUB])
def test_scrub_paths(summarize_trx, text, roots, modes, expected):
    for windows in modes:
        # POSIX rows run with the POSIX root; "both" rows keep the root, which never occurs in them.
        assert summarize_trx.scrub_paths(text, roots if windows or roots == [P] else [P], windows) == (
            text if expected is None else expected), f"windows={windows}"


SCRUB_TRX = """<?xml version="1.0" encoding="utf-8"?>
<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010">
  <Results>
    <UnitTestResult testId="2" testName="Login fails(x)" outcome="Failed" duration="00:00:00.02">
      <Output>
        <StdOut>cwd: {root}
profile C:\\Users\\First Last\\AppData\\y.json failed</StdOut>
        <ErrorInfo>
          <Message>Could not find file 'C:\\Users\\First Last\\AppData\\x.json'.</Message>
          <StackTrace>   at Steps.Then() in {upper}/StepDefinitions/F001/LoginSteps.cs:line 12
   at Steps.When() in {ac}\\StepDefinitions\\F001\\LoginSteps.cs:line 12
   at App.Core.Login.Run() in {root}\\src\\App.Core\\Login.cs:line 40</StackTrace>
        </ErrorInfo>
      </Output>
    </UnitTestResult>
  </Results>
  <TestDefinitions>
    <UnitTest id="2"><TestMethod className="App.AcceptanceTests.Features.F001.LoginFeature" name="LoginFails" /></UnitTest>
  </TestDefinitions>
</TestRun>
"""


def test_summarize_trx_scrubs_paths(trx_project, tmp_path):
    """S12-R07 (#18): run from another folder, so a frame cleaned before the AC-frame filter would resolve elsewhere
    and be hidden. Nothing of the root, the fake profile or any drive / UNC path reaches the committed file."""
    p = trx_project
    root = str(p)
    upper = (root[:-len(p.name)].upper() + p.name).replace("\\", "/") + "/" + AC  # the root part upper-cased
    write(p / "scrub.trx", SCRUB_TRX.replace("{root}", root).replace("{ac}", str(p / AC)).replace("{upper}", upper))
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    ok(run_script(p, "summarize_trx.py", str(p / "scrub.trx"), str(p / "scrub.md"), cwd=elsewhere))
    md = (p / "scrub.md").read_text(encoding="utf-8")
    folded = md.lower().replace("\\", "/")
    assert root.lower().replace("\\", "/") not in folded
    assert "first last" not in folded and "appdata" not in folded
    assert re.search(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]|\\\\\w", md) is None, md
    assert md.count(f"in {AC}/StepDefinitions/F001/LoginSteps.cs:line 12") == 2, md
    assert "[non-AC frame(s) hidden]" in md and "cwd: ." in md
    assert f"Could not find file '{X}'." in md and f"profile {X} failed" in md


# ---- export_refs.py (pure functions; the dotnet path runs in step 7) --------------------------------------------

@pytest.fixture(scope="module")
def export_refs():
    # No bytecode: a __pycache__ inside the payload would be shipped and installed with it.
    previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location("export_refs", PAYLOAD / "scripts" / "export_refs.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


LISTING = """using System;
using App.Core.Internal;

namespace App.Core
{
\tpublic class Api
\t{
\t\tpublic int Run(string input)
\t\t{
\t\t\tthrow null;
\t\t}
\t}
\t[Serializable]
\tinternal class Hidden
\t{
\t\tpublic void X()
\t\t{
\t\t\tthrow null;
\t\t}
\t}
}
namespace App.Core.Internal
{
\tinternal sealed class Only
\t{
\t}
}
"""


def test_public_only(export_refs):
    out = export_refs.public_only(LISTING)
    assert "public class Api" in out and "Hidden" not in out and "[Serializable]" not in out
    assert "namespace App.Core.Internal" not in out and "using App.Core.Internal;" not in out
    assert not [line for line in out.splitlines() if export_refs.NON_PUBLIC.match(line)]


# ---- step 13 (#15): members not visible outside the assembly, friend assemblies --------------------------------
# Members as ilspycmd 11.2 writes them in a reference assembly (tests/fixtures/ivt/ has the real listings).

def in_type(*members, kind="class"):
    body = "\n\n".join(members)
    return f"namespace App.Core\n{{\n\tpublic {kind} Api\n\t{{\n{body}\n\t}}\n}}\n"


def member(decl, attrs=()):
    """A member with a `throw null` body."""
    return "\n".join([f"\t\t{a}" for a in attrs] + [f"\t\t{decl}", "\t\t{", "\t\t\tthrow null;", "\t\t}"])


def prop(decl, *accessors, attrs=(), generated=True):
    """A property (or event, indexer) with block accessors, each with [CompilerGenerated] when generated."""
    lines = [f"\t\t{a}" for a in attrs] + [f"\t\t{decl}", "\t\t{"]
    for accessor in accessors:
        lines += (["\t\t\t[CompilerGenerated]"] if generated else []) + [
            f"\t\t\t{accessor}", "\t\t\t{", "\t\t\t\tthrow null;", "\t\t\t}"]
    return "\n".join(lines + ["\t\t}"])


def one(decl):
    return f"\t\t{decl}"


KEEP, KEEP2 = member("public void Keep()"), member("public int Other()")

STRIPPED = [
    ("method", member("internal void M()"), "class"),
    ("constructor", member("internal Api(int seed)"), "class"),
    ("field", one("internal int Field;"), "class"),
    ("const with its value", one("internal const int Max = 5;"), "class"),
    ("static readonly", one("internal static readonly string Ro;"), "class"),
    ("event", prop("internal event EventHandler? Changed", "add", "remove"), "class"),
    ("indexer", prop("internal int this[int i]", "get", generated=False), "class"),
    ("expression-bodied property", prop("internal int Expr", "get", generated=False), "class"),
    ("property with stacked attributes", prop("internal string? Multi", "get", "set", generated=False,
                                              attrs=('[Obsolete("old")]', "[JsonIgnore]")), "class"),
    ("method with an attribute", member("internal void Old()", attrs=('[Obsolete("old")]',)), "class"),
    ("internal virtual", member("internal virtual void V()"), "class"),
    ("generic with a constraint", member("internal T Gen<T>(T x) where T : class"), "class"),
    ("one-line internal abstract method", one("internal abstract void A();"), "abstract class"),
    ("one-line internal abstract property", one("internal abstract int P2 { get; }"), "abstract class"),
    ("one-line internal abstract indexer", one("internal abstract int this[int i] { get; }"), "abstract class"),
    ("internal abstract event", one("internal abstract event EventHandler E2;"), "abstract class"),
    ("interface default member", member("internal void Hidden()"), "interface"),
    ("interface one-line property", one("internal int Q2 { get; }"), "interface"),
    ("struct internal field", one("internal int F;"), "struct"),
    ("struct private field", one("private int H;"), "struct"),
    ("private protected method", member("private protected void Pp()"), "class"),
    ("auto-property", prop("internal int B", "get", "init"), "record"),
]


@pytest.mark.parametrize("name, hidden, kind", STRIPPED, ids=[s[0] for s in STRIPPED])
def test_visible_members_strips(export_refs, name, hidden, kind):
    out = export_refs.visible_members(in_type(KEEP, hidden, KEEP2, kind=kind))
    assert out == in_type(KEEP, KEEP2, kind=kind)
    assert export_refs.hidden_lines(out) == []


KEPT = [
    ("public", member("public void M()"), "class"),
    ("protected", member("protected void M()"), "class"),
    ("protected internal", member("protected internal void Pi()"), "class"),
    ("protected internal property", prop("protected internal int PiProp", "get"), "class"),
    ("interface member", one("void Shown();"), "interface"),
    ("interface one-line property", one("int Q1 { get; }"), "interface"),
    ("explicit implementation", member("void IInner.M()"), "class"),
    ("public abstract one-line property", one("public abstract int P3 { get; set; }"), "abstract class"),
    ("public extern property", one("public static extern int X { get; }"), "class"),
    ("public abstract event", one("public abstract event EventHandler E1;"), "abstract class"),
    ("const in a literal", one('public const string Hint = "internal use only";'), "class"),
]


@pytest.mark.parametrize("name, kept, kind", KEPT, ids=[k[0] for k in KEPT])
def test_visible_members_keeps(export_refs, name, kept, kind):
    listing = in_type(KEEP, kept, KEEP2, kind=kind)
    assert export_refs.visible_members(listing) == listing
    assert export_refs.hidden_lines(listing) == []


ACCESSORS = [
    (prop("public int Count", "get", "internal set"), prop("public int Count", "get")),
    (prop("public int X", "get", "internal init"), prop("public int X", "get")),
    (prop("public string Name", "get", "private protected set"), prop("public string Name", "get")),
    (prop("protected internal int PiProp", "get", "internal set"), prop("protected internal int PiProp", "get")),
    (one("public abstract int P1 { get; internal set; }"), one("public abstract int P1 { get; }")),
    (one("protected internal abstract int P4 { get; private protected set; }"),
     one("protected internal abstract int P4 { get; }")),
    (one("int Q { get; internal set; }"), one("int Q { get; }")),  # an interface member has no modifier
    (one('public abstract int this[string k = "x"] { get; internal set; }'),
     one('public abstract int this[string k = "x"] { get; }')),  # a literal before the list
]


@pytest.mark.parametrize("before, after", ACCESSORS)
def test_visible_members_strips_hidden_accessors(export_refs, before, after):
    out = export_refs.visible_members(in_type(KEEP, before))
    assert out == in_type(KEEP, after)
    assert export_refs.hidden_lines(out) == []


def test_visible_members_nested_public_type(export_refs):
    nested = "\n".join(["\t\tpublic class Nested", "\t\t{", "\t\t\tinternal Nested()", "\t\t\t{",
                        "\t\t\t\tthrow null;", "\t\t\t}", "", "\t\t\tpublic void Y()", "\t\t\t{", "\t\t\t\tthrow null;",
                        "\t\t\t}", "\t\t}"])
    out = export_refs.visible_members(in_type(nested))
    assert out == in_type("\n".join(["\t\tpublic class Nested", "\t\t{", "\t\t\tpublic void Y()", "\t\t\t{",
                                      "\t\t\t\tthrow null;", "\t\t\t}", "\t\t}"]))


def test_visible_members_enum_is_unchanged(export_refs):
    listing = "namespace App.Core\n{\n\tpublic enum E\n\t{\n\t\tA,\n\t\tB\n\t}\n}\n"
    assert export_refs.visible_members(listing) == listing


@pytest.mark.parametrize("members, expected", [
    ((one("internal int F;"), KEEP), (KEEP,)),                                       # first in the body
    ((KEEP, one("internal int F;")), (KEEP,)),                                       # last in the body
    ((KEEP, one("internal int F;"), member("internal void M()"), KEEP2), (KEEP, KEEP2)),  # two in a row
    ((one("internal int F;"),), ()),                                                 # the only member
])
def test_visible_members_blank_lines(export_refs, members, expected):
    out = export_refs.visible_members(in_type(*members))
    body = "\n\n".join(expected)
    assert out == ("namespace App.Core\n{\n\tpublic class Api\n\t{\n" + (body + "\n" if body else "") + "\t}\n}\n")


def test_visible_members_after_public_only_leaves_one_blank_line(export_refs):
    """The probe 1 shape: public_only() drops a nested internal type and leaves two blank lines; an internal field
    follows."""
    listing = "\n".join(["namespace App.Core", "{", "\tpublic class Api", "\t{", "\t\tpublic class Nested", "\t\t{",
                         "\t\t}", "", "\t\tinternal class InNested", "\t\t{", "\t\t\tpublic void Y()", "\t\t\t{",
                         "\t\t\t\tthrow null;", "\t\t\t}", "\t\t}", "", "\t\tinternal int Field;", "",
                         "\t\tpublic int Count;", "\t}", "}", ""])
    out = export_refs.visible_members(export_refs.public_only(listing))
    assert out == "\n".join(["namespace App.Core", "{", "\tpublic class Api", "\t{", "\t\tpublic class Nested",
                             "\t\t{", "\t\t}", "", "\t\tpublic int Count;", "\t}", "}", ""])


FRIEND_LINES = ['[assembly: AssemblyTitle("Lib")]',
                '[assembly: InternalsVisibleTo("A")]',
                '[assembly: System.Runtime.CompilerServices.InternalsVisibleTo("B, PublicKey=0024000004")]',
                '[assembly: InternalsVisibleToAttribute(" C ")]',
                '[assembly: global::System.Runtime.CompilerServices.InternalsVisibleTo("D")]',
                '[assembly: AssemblyDescription("uses InternalsVisibleTo")]']


def test_friends_and_their_lines(export_refs):
    listing = "\n".join(FRIEND_LINES) + "\n" + in_type(KEEP)
    assert export_refs.friends(listing) == ["A", "B", "C", "D"]
    out = export_refs.visible_members(listing)
    assert out == "\n".join([FRIEND_LINES[0], FRIEND_LINES[5]]) + "\n" + in_type(KEEP)


@pytest.mark.parametrize("line", ['[assembly:InternalsVisibleTo("A")]',
                                  '[assembly: InternalsVisibleTo("A", AllInternalsVisible = true)]',
                                  '[assembly: InternalsVisibleTo("A" + "B")]',
                                  '[ assembly : InternalsVisibleTo("A")]'])
def test_friends_unreadable_line(export_refs, line):
    with pytest.raises(ValueError, match=re.escape(line)):
        export_refs.friends(line + "\n" + in_type(KEEP))


def test_visible_members_leaves_unknown_shapes_for_the_backstops(export_refs):
    no_body = "\n".join(["\t\tinternal void M()", "\t\tpublic void N();"])
    commented = one("public int P { get; internal set; } // x")
    for shape, reported in [(no_body, "internal void M()"), (commented, "public int P { get; internal set; } // x")]:
        listing = in_type(KEEP, shape)
        assert export_refs.visible_members(listing) == listing
        assert export_refs.hidden_lines(listing) == [reported]


def test_visible_members_ignores_a_declaration_inside_a_verbatim_string(export_refs):
    const = "\n".join(['\t\tpublic const string S = @"a', "\t\tinternal int Fake;", 'b";'])
    listing = in_type(KEEP, const)
    assert export_refs.visible_members(listing) == listing
    assert export_refs.hidden_lines(listing) == ["internal int Fake;"]  # NON_PUBLIC reads lines as written


@pytest.mark.parametrize("line, hidden", [
    ("\t\tprivate int x;", True),
    ("\t\tinternal int x;", True),
    ("\t\tprivate protected void M()", True),
    ("\t\tpublic int P { get; internal set; }", True),
    ("\t\tpublic int P { get; private set; }", True),
    ("\t\tprotected internal void M()", False),
    ('\t\tpublic const string S = "internal";', False),
    ("\t\tpublic void M(); // private", False),
    ("\t\tpublic int @internal;", False),
    ("\t\tpublic Internal X;", False),
    ("\t\tpublic PrivateKey K;", False),
])
def test_hidden_lines(export_refs, line, hidden):
    assert export_refs.hidden_lines(in_type(line)) == ([line.strip()] if hidden else [])


FIXTURES = Path(__file__).resolve().parent / "fixtures" / "ivt"


def filtered_fixture(export_refs, name):
    listing = (FIXTURES / name).read_text(encoding="utf-8")
    out = export_refs.visible_members(export_refs.public_only(listing))
    assert export_refs.hidden_lines(out) == [] and "InternalsVisibleTo" not in out
    assert "\n\n\n" not in out and not re.search(r"\{\n[ \t]*\n", out) and not re.search(r"\n[ \t]*\n[ \t]*\}", out)
    return listing, out


def test_real_listing_members_and_friends(export_refs):
    """Probe 1 (source.cs.txt): every kind of internal member, three friends (csproj item, item with a key, .cs
    attribute with a key)."""
    listing, out = filtered_fixture(export_refs, "listing.cs.txt")
    assert export_refs.friends(listing) == ["Lib.Component", "Lib.UnitTests", "Lib.Other"]
    for kept in ["public Api()", "public int Count", "public string Name", "protected internal void Pi()",
                 "protected internal int PiProp", "public void Run()", "public class Nested", "public int X",
                 "void Shown();", "public abstract void B();", "protected Base()", "public int G;", "public R(int A)",
                 "EqualityContract", "public enum E"]:
        assert kept in out, kept
    for gone in ["Seed", "Field", "Max", " Ro;", "Changed", "this[int i]", "Expr", "Multi", "Old()", "Pp()", "V()",
                 "Gen<T>", "InNested", "Hidden()", "void A();", "int F;", "int H;", "S(int f)", "int B"]:
        assert gone not in out, gone


def test_real_listing_one_line_members(export_refs):
    """Probe 2 (source2.cs.txt): abstract, interface and extern properties, an indexer and events on one line."""
    listing, out = filtered_fixture(export_refs, "listing2.cs.txt")
    assert export_refs.friends(listing) == ["Lib.UnitTests"]
    for kept in ["public abstract int P1 { get; }", "public abstract int P3 { get; set; }",
                 "protected internal abstract int P4 { get; }", "public int Auto", "public abstract event EventHandler E1;",
                 "int Q1 { get; }", "int Q3", "event EventHandler E3;", "public static extern int X { get; }"]:
        assert kept in out, kept
    for gone in ["P2", "this[int i]", "E2", "Q2", "Q4"]:
        assert gone not in out, gone


EXE_FIXTURES = Path(__file__).resolve().parent / "fixtures" / "exe"
EXE_KEPT = {
    "worker": ["public static class Pricing", "public static long ToCents(decimal amount)",
               "public class Worker : BackgroundService", "public Worker(ILogger<Worker> logger)",
               "protected override Task ExecuteAsync(CancellationToken stoppingToken)"],
    "web": ["public class Program", "public Program()", "public static class Greeting",
            "public static string Hello(string name)",
            "public static IEndpointRouteBuilder MapGreeting(this IEndpointRouteBuilder routes)"],
}
# The worker's async state machine goes; the [AsyncStateMachine(typeof(<ExecuteAsync>d__2))] attribute on the kept
# method stays (it is an attribute line, not a declaration).
EXE_GONE = {"worker": ["class Program", "Main(", "struct <ExecuteAsync>d__", "Decimals"], "web": ["Main("]}


@pytest.mark.parametrize("kind", ["worker", "web"])
def test_real_exe_listings(export_refs, tmp_path, kind):
    """S14-R06 (#16): ilspycmd 11.2 listings of a worker and a web host (`Exe`) export like a library's. Own loader:
    the stripped state machine leaves a blank line inside Worker (out of scope), which filtered_fixture rejects."""
    listing = (EXE_FIXTURES / f"{kind}.listing.cs.txt").read_text(encoding="utf-8")
    assert "UserSecretsId" not in listing and not re.search(r"[A-Za-z]:[\\/]|\\\\", listing)
    assert export_refs.logic_lines(listing) == []
    dll = tmp_path / f"{kind}.dll"
    dll.write_bytes(b"MZ ReferenceAssemblyAttribute")  # the real DLLs do not name InternalsVisibleToAttribute either
    export_refs.check_friends(dll, listing, "App.AcceptanceTests", Path(f"src/{kind}/{kind}.csproj"))
    out = export_refs.visible_members(export_refs.public_only(listing))
    assert export_refs.hidden_lines(out) == []
    for kept in EXE_KEPT[kind]:
        assert kept in out, kept
    for gone in EXE_GONE[kind]:
        assert gone not in out, gone
    if kind == "web":  # .NET 10+ Web SDK makes the top-level Program public; only its constructor is left
        body = out[out.index("public class Program"):]
        body = body[:body.index("\n}\n")]
        assert re.findall(r"^\tpublic \w", body, re.M) == ["\tpublic P"]


def test_export_refs_has_no_source_scan(export_refs):
    """S13-A04: the export no longer stops on the text InternalsVisibleTo alone."""
    source = (PAYLOAD / "scripts" / "export_refs.py").read_text(encoding="utf-8")
    assert not hasattr(export_refs, "check_no_internals_visible_to")
    assert "InternalsVisibleTo puts internal" not in source


# HT slice 1: `[return: NotNullIfNotNull(...)]` on an internal type failed the export; keywords inside string
# literals and comments are not statements either.
LOGIC_MATCH = ["return x;", "\treturn;", "return cond ? a : b;", "if (x) throw null;", "foreach (var i in xs)",
               "await Task.Delay(1);", "switch (x)", "try", 'return "a"; // x', 'x = @"""a"" b"; return y;',
               "\t\t\treturn x;", "if (a)", 'string s = $"{a}"; while (b)', 'string r = """x"""; if (y)']
LOGIC_CLEAN = ['[return: NotNullIfNotNull("name")]', "\t[return: MaybeNull]", "[return : NotNull]",
               "public string? NormalizeName(string? name)", "throw null;", "\t\t\tthrow null;",
               'public const string Hint = "return the habit";', 'public const string P = @"if (a) ""b""";',
               "public const char C = '\"'; // return", "/* while (x) */ public int X;",
               'public const string E = "say \\"return\\" now";', 'public const string R = """if (x) "y" """;',
               'public const string I = $@"try {x}";']


@pytest.mark.parametrize("line", LOGIC_MATCH)
def test_logic_lines_match(export_refs, line):
    assert export_refs.logic_lines(f"namespace A\n{{\n{line}\n}}\n") == [line.strip()]


@pytest.mark.parametrize("line", LOGIC_CLEAN)
def test_logic_lines_clean(export_refs, line):
    assert export_refs.logic_lines(f"namespace A\n{{\n{line}\n}}\n") == []


def test_logic_lines_quote_the_original_line(export_refs):
    assert export_refs.logic_lines('\t\treturn "a"; // x\n') == ['return "a"; // x']


@pytest.mark.parametrize("line, code", [
    ('a = "x\\"y"; b', 'a = ""; b'),                # escaped quote
    ('a = @"x""y"; b', 'a = ""; b'),                # verbatim "" escape
    ('a = @"""x"" y"; b', 'a = ""; b'),             # verbatim that starts with an escaped quote, not a raw string
    ('a = "http://x"; b', 'a = ""; b'),             # // inside a string is string content
    ("c = '\\''; d", "c = ''; d"),                  # escaped char literal
    ('a = """x "q" y"""; b', 'a = ""; b'),          # raw string
    ('a = "unterminated return', 'a = ""'),         # an unterminated literal hides the rest of its line only
    ('a = ""; if (b) c = $"d"', 'a = ""; if (b) c = ""'),  # empty string, then code, then an interpolated string
    ('f(@x, "y")', 'f(@x, "")'),                     # @identifier is not a verbatim prefix
    ("x; // return", "x; "),
    ("/* if (a) */ x", "  x"),
])
def test_code_only(export_refs, line, code):
    assert export_refs.code_only(line) == code


# Issue #9: verbatim and raw strings and /* */ comments may span lines; their later lines are not code.
MULTILINE_CLEAN = [
    'public const string R = """\n\t\treturn x;\n\t\t""";\n',                # raw string, `return` on line 2
    'public const string V = @"a\nif (a) ""b""\nc";\n',                      # verbatim, `if (` on a later line
    'public const string I = $@"a {x}\nawait y\n";\n',                       # interpolated verbatim
    'public const string Q = """"\n"""\nwhile (x)\n"""";\n',                 # 4-quote raw holding a """ line
    '/* a\nwhile (x)\n*/ public int X;\n',                                   # block comment
]
MULTILINE_MATCH = [
    ('public const string R = """\n\tx\n\t""";\n\treturn y;\n', ["return y;"]),  # statement after a closed literal
    ('public const string V = @"a\nb";\nif (c)\n', ["if (c)"]),
    ("/* a\nb */ if (b)\n", ["b */ if (b)"]),                                  # statement after the closing */
]


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
@pytest.mark.parametrize("listing", MULTILINE_CLEAN)
def test_logic_lines_multiline_literals_are_not_code(export_refs, listing, newline):
    assert export_refs.logic_lines(f"namespace A\n{{\n{listing}}}\n".replace("\n", newline)) == []


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
@pytest.mark.parametrize("listing, expected", MULTILINE_MATCH)
def test_logic_lines_after_a_multiline_literal(export_refs, listing, expected, newline):
    assert export_refs.logic_lines(f"namespace A\n{{\n{listing}}}\n".replace("\n", newline)) == expected


@pytest.mark.parametrize("text, code", [
    ('a = @"x\ny\nz"; b', 'a = ""\n\n; b'),             # verbatim keeps its newlines
    ('a = """\nx\n"""; b', 'a = ""\n\n; b'),            # raw keeps its newlines
    ("/* x\ny */ b", " \n b"),                          # block comment keeps its newlines
    ('a = "x\nreturn y;', 'a = ""\nreturn y;'),         # a regular string ends at its line
    ("c = '\nreturn y;", "c = ''\nreturn y;"),          # a char literal ends at its line
    ('a = "x\\\nreturn y;', 'a = ""\nreturn y;'),       # a backslash does not escape the newline
    ("x; // a\nreturn y;", "x; \nreturn y;"),           # // ends at its line
    ('a = @"x\nreturn y;', 'a = ""\n'),                 # an unterminated verbatim hides the rest, newlines kept
])
def test_code_only_multiline(export_refs, text, code):
    assert export_refs.code_only(text) == code
    assert export_refs.code_only(text).count("\n") == text.count("\n")


def test_logic_lines_refuses_a_changed_line_count(export_refs, monkeypatch):
    monkeypatch.setattr(export_refs, "code_only", lambda text: text.replace("\n", ""))
    with pytest.raises(ValueError, match="line count"):
        export_refs.logic_lines("a\nb\n")


def pkg(pid, version=None, private="", implicit=False):
    return {"id": pid, "version": version, "privateAssets": private, "implicit": implicit}


def test_missing_packages(export_refs):
    missing = export_refs.missing_packages
    a = [pkg("Ef.Core", "10.0.15"), pkg("Di.Abstractions", "10.0.1")]
    assert missing([a], ["ef.core", "DI.ABSTRACTIONS"], False) == []                       # none missing, any case
    assert missing([a], ["Ef.Core"], False) == [("Di.Abstractions", "10.0.1")]             # with its version
    assert missing([[pkg("Sdk.Thing", "1.0", implicit=True), pkg("Ef.Design", "1.0", private="All ")]], [],
                   False) == []                                                            # implicit, PrivateAssets=all
    b = [pkg("di.abstractions", "10.0.15"), pkg("Other")]
    assert missing([a, b], ["Ef.Core"], False) == [("Di.Abstractions", "10.0.15"), ("Other", None)]  # highest, once
    assert missing([a, b], [], True) == [("Ef.Core", None), ("Di.Abstractions", None), ("Other", None)]  # CPM


REF_LISTING = """namespace App.Core
{
\tpublic class Api
\t{
\t\tpublic const string Hint = "return the habit";
\t\t[return: NotNull]
\t\tpublic string? Name(string? x)
\t\t{
\t\t\tthrow null;
\t\t}
\t}
}
"""


def fake_export_dotnet(export_refs, project, monkeypatch, surface=(), pins=(), cpm="", ac=(), listing=REF_LISTING,
                       ac_name="App.AcceptanceTests", dll="ReferenceAssemblyAttribute", missing_ref=None):
    """export_refs.main() in `project` with every dotnet call answered here; returns the recorded calls.
    `missing_ref`: a project file name whose reference assembly does not exist."""
    monkeypatch.setattr(export_refs, "ROOT", None)
    monkeypatch.setattr(export_refs.aclib, "root", lambda _: project)
    monkeypatch.chdir(project)
    ref = project / "obj/Debug/ref/App.Core.dll"
    write(ref, dll)
    calls = []

    def run(*args):
        calls.append(args)
        queries = args[4:]
        if args[1] == "msbuild" and "-getItem:PackageVersion" in queries:
            return json.dumps({"Properties": {"ManagePackageVersionsCentrally": cpm},
                               "Items": {"PackageReference": list(surface), "PackageVersion": list(pins)}})
        if args[1] == "msbuild" and "-p:AcRefMode=true" in queries:
            assert "-getProperty:AssemblyName" in queries
            return json.dumps({"Properties": {"AssemblyName": ac_name},
                               "Items": {"PackageReference": [{"Identity": i} for i in ac]}})
        if args[1] == "msbuild" and "-getItem:ProjectReference" in queries:
            return json.dumps({"Items": {"ProjectReference": []}})
        if args[1] == "msbuild" and "-getProperty:TargetRefPath" in queries:
            if missing_ref and str(args[2]).endswith(missing_ref):
                return json.dumps({"Properties": {"TargetRefPath": str(project / "obj/none/ref/X.dll")}})
            return json.dumps({"Properties": {"TargetRefPath": str(ref), "AssemblyName": "App.Core"}})
        if args[1] == "build":
            return ""
        if args[1:4] == ("tool", "run", "ilspycmd"):
            return listing
        raise AssertionError(f"unexpected dotnet call: {args}")
    monkeypatch.setattr(export_refs, "run", run)
    return calls


SURFACE_ITEMS = [{"Identity": "Microsoft.EntityFrameworkCore.SqlServer", "Version": "10.0.15"},
                 {"Identity": "Microsoft.Extensions.DependencyInjection.Abstractions", "Version": "10.0.15"},
                 {"Identity": "Microsoft.NET.ILLink.Tasks", "Version": "10.0.0", "IsImplicitlyDefined": "true"},
                 {"Identity": "Microsoft.EntityFrameworkCore.Design", "Version": "10.0.15", "PrivateAssets": "all"}]


def test_check_packages_stops_before_any_build_or_delete(export_refs, project, monkeypatch):
    """HT slice 1: the surface gained packages after /speckit-ac-init; ref mode lacked them."""
    keep = project / "artifacts/refs/keep.dll"
    write(keep, "x")
    calls = fake_export_dotnet(export_refs, project, monkeypatch, surface=SURFACE_ITEMS,
                               ac=["microsoft.entityframeworkcore.sqlserver", "Reqnroll.xUnit"])
    with pytest.raises(SystemExit) as error:
        export_refs.main()
    message = str(error.value.code)
    assert message.startswith("FAIL: the AC project lacks packages") and message.isascii()
    ac = CONFIG["acProject"]
    assert (f'  dotnet add "{ac}" package Microsoft.Extensions.DependencyInjection.Abstractions --version 10.0.15'
            in message.splitlines())
    assert "SqlServer" not in message and "ILLink" not in message and ".Design" not in message
    assert "then run the command again" in message
    assert not [c for c in calls if c[1] == "build"] and keep.is_file()
    ac_calls = [c for c in calls if c[2] == ac]
    assert len(ac_calls) == 1 and "-p:AcRefMode=true" in ac_calls[0] and "-getProperty:AssemblyName" in ac_calls[0]


@pytest.mark.parametrize("variant", ["props file", "property"])
def test_check_packages_cpm_gives_no_version(export_refs, project, monkeypatch, variant):
    if variant == "props file":
        write(project / "Directory.Packages.props", "<Project />")
        kwargs = {"surface": [{"Identity": "Lib.A", "Version": "1.2.3"}]}
    else:
        kwargs = {"surface": [{"Identity": "Lib.A"}], "pins": [{"Identity": "Lib.A", "Version": "1.2.3"}],
                  "cpm": "true"}
    fake_export_dotnet(export_refs, project, monkeypatch, **kwargs)
    with pytest.raises(SystemExit) as error:
        export_refs.main()
    assert f'  dotnet add "{CONFIG["acProject"]}" package Lib.A' in str(error.value.code).splitlines()


def test_main_runs_to_the_end_without_drift(export_refs, project, monkeypatch):
    calls = fake_export_dotnet(export_refs, project, monkeypatch, surface=SURFACE_ITEMS,
                               ac=["Microsoft.EntityFrameworkCore.SqlServer",
                                   "Microsoft.Extensions.DependencyInjection.Abstractions"])
    export_refs.main()
    api = project / "artifacts/refs/api/App.Core.cs"
    assert [c for c in calls if c[1] == "build"] and api.is_file()
    assert '[return: NotNull]' in api.read_text(encoding="utf-8")

    fake_export_dotnet(export_refs, project, monkeypatch, surface=SURFACE_ITEMS,
                       ac=["Microsoft.EntityFrameworkCore.SqlServer",
                           "Microsoft.Extensions.DependencyInjection.Abstractions"],
                       listing=REF_LISTING.replace("\t\t\tthrow null;", '\t\t\treturn "x"; // y'))
    with pytest.raises(SystemExit) as error:
        export_refs.main()
    assert "listing contains logic" in str(error.value.code)
    assert not (project / "artifacts/refs").exists()  # S13-R07: no DLL a check rejected stays
    assert '  return "x"; // y' in str(error.value.code).splitlines()


AC_DRIFT_FREE = ["Microsoft.EntityFrameworkCore.SqlServer", "Microsoft.Extensions.DependencyInjection.Abstractions"]
INTERNAL_LISTING = ('[assembly: InternalsVisibleTo("App.Core.Tests")]\n'
                    + REF_LISTING.replace("\tpublic class Api\n\t{\n",
                                          "\tpublic class Api\n\t{\n\t\tinternal int Seed;\n\n"
                                          "\t\tinternal void Hidden()\n\t\t{\n\t\t\tthrow null;\n\t\t}\n\n"))


def export_fails(export_refs, project, monkeypatch, **kwargs):
    """main() with the fake; returns the FAIL message, after checking that the refs folder is gone."""
    fake_export_dotnet(export_refs, project, monkeypatch, surface=SURFACE_ITEMS, ac=AC_DRIFT_FREE, **kwargs)
    with pytest.raises(SystemExit) as error:
        export_refs.main()
    assert not (project / "artifacts/refs").exists()
    return str(error.value.code)


def test_main_strips_internal_members_and_friend_lines(export_refs, project, monkeypatch):
    fake_export_dotnet(export_refs, project, monkeypatch, surface=SURFACE_ITEMS, ac=AC_DRIFT_FREE,
                       listing=INTERNAL_LISTING, dll="ReferenceAssemblyAttribute InternalsVisibleToAttribute")
    export_refs.main()
    api = (project / "artifacts/refs/api/App.Core.cs").read_text(encoding="utf-8")
    assert "public string? Name(string? x)" in api and "[return: NotNull]" in api
    assert "Seed" not in api and "Hidden" not in api and "InternalsVisibleTo" not in api


@pytest.mark.parametrize("friend", ["App.AcceptanceTests", "app.acceptancetests", "App.AcceptanceTests, PublicKey=00"])
def test_main_fails_when_a_friend_is_the_ac_assembly(export_refs, project, monkeypatch, friend):
    message = export_fails(export_refs, project, monkeypatch,
                           listing=f'[assembly: InternalsVisibleTo("{friend}")]\n' + REF_LISTING,
                           dll="ReferenceAssemblyAttribute InternalsVisibleToAttribute")
    assert message.startswith("FAIL: App.Core.dll grants InternalsVisibleTo to the AC assembly App.AcceptanceTests;")
    assert "Remove that friend from src/App.Core/App.Core.csproj" in message


def test_main_accepts_a_friend_that_only_starts_with_the_ac_name(export_refs, project, monkeypatch):
    fake_export_dotnet(export_refs, project, monkeypatch, surface=SURFACE_ITEMS, ac=AC_DRIFT_FREE,
                       listing='[assembly: InternalsVisibleTo("App.AcceptanceTests.Extra")]\n' + REF_LISTING,
                       dll="ReferenceAssemblyAttribute InternalsVisibleToAttribute")
    export_refs.main()
    assert (project / "artifacts/refs/api/App.Core.cs").is_file()


def test_main_fails_on_an_unreadable_friend_line(export_refs, project, monkeypatch):
    line = '[assembly: InternalsVisibleTo("A", AllInternalsVisible = true)]'
    message = export_fails(export_refs, project, monkeypatch, listing=line + "\n" + REF_LISTING)
    assert message.startswith("FAIL: cannot read a friend assembly line in the App.Core.dll listing:")
    assert f"  {line}" in message.splitlines()


def test_main_fails_when_the_dll_names_the_attribute_but_the_listing_shows_no_friend(export_refs, project, monkeypatch):
    message = export_fails(export_refs, project, monkeypatch,
                           dll="ReferenceAssemblyAttribute InternalsVisibleToAttribute")
    assert message.startswith("FAIL: App.Core.dll names InternalsVisibleToAttribute, but its listing shows no friend line")


def test_main_fails_when_a_hidden_word_is_left(export_refs, project, monkeypatch):
    left = "\t\tpublic int P { get; internal set; } // x"
    message = export_fails(export_refs, project, monkeypatch,
                           listing=REF_LISTING.replace("\tpublic class Api\n\t{\n", f"\tpublic class Api\n\t{{\n{left}\n"))
    assert message.startswith("FAIL: the App.Core.dll listing still declares non-public members or types:")
    assert f"  {left.strip()}" in message.splitlines()


def test_main_removes_refs_after_a_copy_failure(export_refs, project, monkeypatch):
    second = project / "src/App.Two/App.Two.csproj"
    monkeypatch.setattr(export_refs, "with_dependencies",
                        lambda projects: [project / "src/App.Core/App.Core.csproj", second])
    message = export_fails(export_refs, project, monkeypatch, missing_ref="App.Two.csproj")
    assert message.startswith("FAIL: no reference assembly for App.Two.csproj")


def test_main_removes_refs_after_an_unexpected_error(export_refs, project, monkeypatch):
    fake_export_dotnet(export_refs, project, monkeypatch, surface=SURFACE_ITEMS, ac=AC_DRIFT_FREE)

    def broken(listing):
        assert (project / "artifacts/refs/App.Core.dll").is_file()
        raise ValueError("boom")
    monkeypatch.setattr(export_refs, "logic_lines", broken)
    with pytest.raises(ValueError, match="boom"):
        export_refs.main()
    assert not (project / "artifacts/refs").exists()


def test_main_reports_a_refs_folder_it_cannot_remove(export_refs, project, monkeypatch):
    real = shutil.rmtree

    def locked(path, ignore_errors=False, **kwargs):
        if ignore_errors:
            return real(path, ignore_errors=True)
        raise OSError("locked")
    fake_export_dotnet(export_refs, project, monkeypatch, surface=SURFACE_ITEMS, ac=AC_DRIFT_FREE,
                       dll="ReferenceAssemblyAttribute InternalsVisibleToAttribute")
    monkeypatch.setattr(export_refs.shutil, "rmtree", locked)
    with pytest.raises(SystemExit) as error:
        export_refs.main()
    lines = str(error.value.code).splitlines()
    assert lines[0].startswith("FAIL: App.Core.dll names InternalsVisibleToAttribute")
    assert lines[-1] == "Also: could not remove artifacts/refs (locked); delete it before the ref-mode build."


def test_main_needs_the_ac_assembly_name(export_refs, project, monkeypatch):
    calls = fake_export_dotnet(export_refs, project, monkeypatch, surface=SURFACE_ITEMS, ac=AC_DRIFT_FREE,
                               ac_name=" ")
    with pytest.raises(SystemExit) as error:
        export_refs.main()
    assert str(error.value.code) == f"FAIL: cannot read the AssemblyName of {CONFIG['acProject']} (ref mode)"
    assert not [c for c in calls if c[1] == "build"]


def test_export_refs_needs_config(project):
    (project / ".workflow/config.json").unlink()
    failed(run_script(project, "export_refs.py"), 1, "config.json not found")


def test_installed_layout_has_every_script(project):
    names = sorted(p.name for p in (project / EXTENSION / "scripts").glob("*.py"))
    assert names == ["ac_feature.py", "ac_lock.py", "ac_scope.py", "aclib.py", "changed_files.py", "check_acceptance.py",
                     "check_features.py", "clear_generated.py", "export_refs.py", "extract_feedback.py",
                     "init_config.py", "init_detect.py", "init_scaffold.py", "init_verify.py", "new_analyze.py",
                     "new_run.py", "record_skips.py", "smoke_test.py", "summarize_trx.py", "task_message.py"]
    templates = sorted(p.relative_to(project / EXTENSION / "templates").as_posix()
                       for p in (project / EXTENSION / "templates").rglob("*") if p.is_file())
    assert templates == ["ac-project/AcceptanceTests.csproj.template", "ac-project/Directory.Build.props.template",
                         "ac-project/reqnroll.json", "ac-project/xunit.runner.json", "acceptance-template.md"]
    assert CONFIG["acProjectDir"] == AC


# ---- task_message.py ---------------------------------------------------------------------------------------------

R1 = f"{S1}/ac/runs"
BUILD_LINE = f"Allowed build command: {CONFIG['acRefBuildCommand']}"
EXPECTED_MESSAGES = {
    "ac-feature-translator": [
        f"Feature: {S1} (tag F001)", "Run: translate-001", f"Spec: {S1}/spec.md",
        "Constitution: .specify/memory/constitution.md", "Other spec inputs: docs/domain",
        f"Acceptance criteria: {S1}/acceptance.md", f"Golden samples: {AC}/Samples/F001/",
        f"Write feature files to: {AC}/Features/F001/", BUILD_LINE,
        f"Write your report to: {R1}/translate-001/translation-report.md"],
    "ac-test-writer": [
        f"Feature: {S1} (tag F001)", "Run: run-001", f"Spec: {S1}/spec.md",
        "Constitution: .specify/memory/constitution.md", "Other spec inputs: docs/domain",
        f"Acceptance criteria (context only): {S1}/acceptance.md", f"AC test project: {AC}/",
        f"Project file: {AC}/App.AcceptanceTests.csproj", "Test framework: xunit3",
        f"Feature files: {AC}/Features/F001/", f"Golden samples: {AC}/Samples/F001/",
        f"Write step definitions to: {AC}/StepDefinitions/F001/", f"Feature support: {AC}/Support/F001/",
        f"Shared support: {AC}/Support/Shared/", "Public API listings: artifacts/refs/api/", BUILD_LINE,
        f"Feedback to address: {R1}/run-001/input-feedback.md",
        f"Write your report to: {R1}/run-001/writer-report.md"],
    "ac-test-fail-judge": [
        f"Current feature: {S1} (tag F001)", "Run: run-001", "Analyze: analyze-1",
        f"Feature folders: {S1} (F001), {S2} (F002)", "Constitution: .specify/memory/constitution.md",
        "Other spec inputs: docs/domain", f"AC test project: {AC}/", "Public API listings: artifacts/refs/api/",
        f"Writer report: {R1}/run-001/writer-report.md", f"Test results: {R1}/run-001/analyze-1/ac-results.md",
        f"Write your report to: {R1}/run-001/analyze-1/judge-report.md"],
}


def start(project, role, feedback=False):
    """The run scripts a command runs before task_message.py."""
    if role == "ac-feature-translator":
        ok(run_script(project, "new_run.py", "translate", "--feature", "F001"))
        return
    ok(run_script(project, "new_run.py", "write", "--feature", "F001"))
    if feedback:
        write(project / R1 / "run-001/input-feedback.md")
    if role == "ac-test-fail-judge":
        end_run(project)  # the writer's run ended at its check
        ok(run_script(project, "new_analyze.py", "--feature", "F001"))


def marker_json(project):
    return json.loads((project / ".workflow/active-run.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("role", list(EXPECTED_MESSAGES))
def test_task_message(project, role):
    start(project, role, feedback=True)
    out = ok(run_script(project, "task_message.py", "--feature", "F001"))
    assert out.rstrip("\n").split("\n") == EXPECTED_MESSAGES[role]
    marker = marker_json(project)
    assert marker["taskMessage"] == "\n".join(EXPECTED_MESSAGES[role])
    assert marker["role"] == role and marker["feature"] == S1  # the rest of the marker is kept


@pytest.mark.parametrize("role", ["ac-feature-translator", "ac-test-writer"])
def test_task_message_drops_optional_lines(tmp_path, role):
    project = make_project(tmp_path / "proj", config={**CONFIG, "specInputs": []}).resolve()
    start(project, role)  # no input-feedback.md
    lines = ok(run_script(project, "task_message.py", "--feature", "F001")).rstrip("\n").split("\n")
    expected = [line for line in EXPECTED_MESSAGES[role]
                if not line.startswith(("Other spec inputs:", "Feedback to address:"))]
    assert lines == expected


def test_task_message_feature_list_is_lazy(project):
    """A stray folder under specs/ fails only the judge's message (the only one with <FEATURE_LIST>)."""
    write(project / "specs/notes/readme.md")
    start(project, "ac-test-writer")
    ok(run_script(project, "task_message.py", "--feature", "F001"))
    end_run(project)
    ok(run_script(project, "new_analyze.py", "--feature", "F001"))
    failed(run_script(project, "task_message.py", "--feature", "F001"), 1, "specs/notes")


def test_task_message_errors(project):
    failed(run_script(project, "task_message.py"), 1, "No active run")
    start(project, "ac-test-writer")
    failed(run_script(project, "task_message.py", "--feature", "F002"), 1, f"the active run is for {S1}")
    agent = project / EXTENSION / "agents/ac-test-writer.md"
    text = agent.read_text(encoding="utf-8")
    agent.write_text(text.replace("Test framework: <TEST_FRAMEWORK>", "Test framework: <TEST_RUNNER>"),
                     encoding="utf-8", newline="\n")
    failed(run_script(project, "task_message.py"), 1, "unknown placeholder <TEST_RUNNER>")
    agent.write_text(text.replace("## Your task message", "## Task"), encoding="utf-8", newline="\n")
    failed(run_script(project, "task_message.py"), 1, "no `## Your task message` section")
    agent.unlink()
    failed(run_script(project, "task_message.py"), 1, "agent file .specify/extensions/ac/agents/ac-test-writer.md")
    assert "taskMessage" not in marker_json(project)


# ---- check_acceptance.py ---------------------------------------------------------------------------------------

SPEC = """# Feature Specification: Alpha

<!-- a template comment with **FR-999**: not a requirement -->

## User Scenarios & Testing

### User Story 1 - Convert (Priority: P1)

**Acceptance Scenarios**:

1. **Given** a, **When** b, **Then** c
2. **Given** a, **When** d, **Then** e
3. **Given** a, **When** f, **Then** g

### Edge Cases

1. not a scenario

## Requirements

- **FR-001**: System MUST convert.
- **FR-002**: System MUST reject.
"""

ACCEPTANCE = """# Acceptance criteria: Alpha

## Coverage

| Requirement / scenario | AC items | Note |
|---|---|---|
| US1-AS3 | — | Not testable through the API: only visible in the CLI |

## Acceptance criteria

### AC-001 (FR-001; US1-AS1) Converts

- Given the amount 10.50 EUR
- When it is converted to USD
- Then the result is 11.34 USD

### AC-002 (FR-002, US1-AS2) Rejects

- **Given** the amount -1 EUR
- **When** it is converted to USD
- **Then** the error is "negative amount"
- Golden sample: `rates.json`
"""


@pytest.fixture
def acceptance(project):
    write(project / S1 / "spec.md", SPEC)
    write(project / S1 / "acceptance.md", ACCEPTANCE)
    write(project / AC / "Samples/F001/rates.json", "{}\n")
    return project


def check_acceptance(project):
    return run_script(project, "check_acceptance.py", "--feature", "F001")


def test_check_acceptance_passes(acceptance):
    out = ok(check_acceptance(acceptance))
    assert "OK: 2 item(s); 2 FR and 2 scenario(s) covered, 1 not testable" in out


@pytest.mark.parametrize("change, finding", [
    (("### AC-002 (FR-002, US1-AS2) Rejects", "### AC2 Rejects"), "line 17: item heading is not"),
    (("### AC-002 (FR-002, US1-AS2)", "### AC-001 (FR-002, US1-AS2)"), "AC-001: duplicate id"),
    (("### AC-002 (FR-002, US1-AS2)", "### AC-002 ()"), "AC-002: no references"),
    (("FR-002, US1-AS2", "FR-002, US1-AS9"), "AC-002: reference US1-AS9 is not in spec.md"),
    (("FR-002, US1-AS2", "FR-002, US1-AS2, FR-999"), "AC-002: reference FR-999 is not in spec.md"),
    (("- When it is converted to USD\n", ""), "AC-001: no `When` line"),
    (("- **Then** the error", "- **And** the error"), "AC-002: no `Then` line"),
    (("FR-002, US1-AS2", "US1-AS2"), "FR-002: not covered by any AC item"),
    (("FR-001; US1-AS1", "FR-001"), "US1-AS1: not covered by any AC item and not listed as not testable"),
    (("Not testable through the API: only visible in the CLI", "Not testable through the API:"),
     "US1-AS3: not covered"),
    (("`rates.json`", "`missing.json`"), "AC-002: golden sample missing.json not found"),
    (("`rates.json`", "`../secret.json`"), "AC-002: golden sample ../secret.json must be a file name"),
    (("## Acceptance criteria", "## Criteria"), "no `## Acceptance criteria` section"),
])
def test_check_acceptance_findings(acceptance, change, finding):
    write(acceptance / S1 / "acceptance.md", ACCEPTANCE.replace(*change))
    result = check_acceptance(acceptance)
    failed(result, 1, "problem(s) in specs/001-alpha/acceptance.md")
    assert finding in result.stdout


@pytest.mark.parametrize("heading", [
    "### AC-002 (FR-002, US1-AS2)",                       # no title
    "### AC-002(FR-002, US1-AS2)Rejects",                 # no spaces around the refs
    "### AC-002 (FR-002, US1-AS2)" + " " * 5000 + "Rejects (again)",  # long whitespace, parentheses in the title
])
def test_check_acceptance_item_heading_forms(acceptance, heading):
    write(acceptance / S1 / "acceptance.md", ACCEPTANCE.replace("### AC-002 (FR-002, US1-AS2) Rejects", heading))
    assert "OK: 2 item(s)" in ok(check_acceptance(acceptance))


def test_check_acceptance_fr_cannot_be_marked_not_testable(acceptance):
    text = ACCEPTANCE.replace("FR-002, US1-AS2", "US1-AS2").replace(
        "| US1-AS3 |", "| FR-002 | — | Not testable through the API: internal |\n| US1-AS3 |")
    write(acceptance / S1 / "acceptance.md", text)
    result = check_acceptance(acceptance)
    failed(result, 1)
    assert "FR-002: not covered by any AC item" in result.stdout


def test_check_acceptance_missing_files(acceptance):
    (acceptance / S1 / "acceptance.md").unlink()
    failed(check_acceptance(acceptance), 1, f"{S1}/acceptance.md not found")


def test_acceptance_template_passes_against_a_matching_spec(acceptance):
    """The shipped template is structurally valid (placeholders aside), so the drafting phase starts from a file
    the check understands."""
    template = (PAYLOAD / "templates/acceptance-template.md").read_text(encoding="utf-8")
    write(acceptance / S1 / "acceptance.md", template)
    out = ok(check_acceptance(acceptance))
    assert "OK: 2 item(s); 2 FR and 2 scenario(s) covered, 1 not testable" in out
    assert "Not testable through the API" in template and "cannot be marked" in template


# ---- summarize_trx.py --only-current ------------------------------------------------------------------------------

def test_summarize_trx_only_current(trx_project):
    p = trx_project
    out = ok(run_script(p, "summarize_trx.py", "ac-results.trx", "ac-results.md", "--current", "F002",
                        "--only-current"))
    assert "current F002: passed 0, failed 1, pending 1, skipped 0; regression: passed 2, failed 1" in out
    md = (p / "ac-results.md").read_text(encoding="utf-8")
    current, regression = md.split("## Regression (other features)")
    assert "Only in beta" in current
    assert "Login fails" not in regression and "Expected 1 but was 2" not in regression
    assert "Not part of this analysis (--current): 3 result(s) of other features" in regression
    assert "not passed: F001/AC-002." in regression
    failed(run_script(p, "summarize_trx.py", "ac-results.trx", "x.md", "--only-current"), 1, "needs --current")


# ---- Gate-script behaviour pinned by the mutation baseline (step 23) ----------------------------------------------
# At the end of the file on purpose: every mutant of a script runs this whole file with `pytest -x`, so tests here
# run only for mutants that nothing above has already killed (an earlier placement would slow every shard).

def once(text, old, new):
    """`text` with its only `old` replaced by `new` (fails if a fixture edit made `old` vanish or repeat)."""
    assert text.count(old) == 1, old
    return text.replace(old, new)


def test_changed_files_judge(git_project):
    """The judge may write only its own analysis's judge report."""
    p = git_project
    ok(run_script(p, "new_run.py", "write"))
    end_run(p)
    ok(run_script(p, "new_analyze.py"))  # analyze-1
    ok(run_script(p, "changed_files.py", "snapshot"))
    report = p / S1 / "ac/runs/run-001/analyze-1/judge-report.md"
    write(report)
    out = ok(run_script(p, "changed_files.py", "check", "ac-test-fail-judge"))
    assert f"added: {S1}/ac/runs/run-001/analyze-1/judge-report.md" in out.splitlines() and "OUTSIDE" not in out

    ok(run_script(p, "new_analyze.py"))  # analyze-2
    ok(run_script(p, "changed_files.py", "snapshot"))
    write(report, "rewritten by the next analysis\n")  # new content: the same text would keep its hash
    write(p / "src/App.Core/Leak.cs")
    result = run_script(p, "changed_files.py", "check", "ac-test-fail-judge")
    failed(result, 1, "isolation breach, 2 file(s)")
    assert f"changed: {S1}/ac/runs/run-001/analyze-1/judge-report.md   <-- OUTSIDE ALLOWLIST" in result.stdout


def test_changed_files_needs_git(project):
    """Without git the snapshot fails with the git error; it never writes a snapshot of nothing."""
    if shutil.which("git") is None:
        pytest.skip("git not available")
    if subprocess.run(["git", "rev-parse", "--git-dir"], cwd=project, capture_output=True).returncode == 0:
        pytest.skip("the temp folder is inside a git work tree")
    result = run_script(project, "changed_files.py", "snapshot")
    failed(result, 1, "FAIL: git ls-files")
    assert "failed" in result.stdout + result.stderr and "Snapshot of" not in result.stdout
    assert not list(project.rglob("ac-changed-files-snapshot.json"))


def test_changed_files_states(git_project):
    """A check prints each change with its state, and says so when nothing changed."""
    p = git_project
    old, new = AC + "/StepDefinitions/F001/Old.cs", AC + "/StepDefinitions/F001/New.cs"
    write(p / old)
    ok(run_script(p, "new_run.py", "write"))
    ok(run_script(p, "changed_files.py", "snapshot"))
    assert "No files changed" in ok(run_script(p, "changed_files.py", "check", "ac-test-writer")).splitlines()

    ok(run_script(p, "new_run.py", "write"))
    ok(run_script(p, "changed_files.py", "snapshot"))
    (p / old).unlink()
    write(p / new)
    lines = ok(run_script(p, "changed_files.py", "check", "ac-test-writer")).splitlines()
    assert f"removed: {old}" in lines and f"added: {new}" in lines and "No files changed" not in lines


@pytest.mark.parametrize("args", [["check", "ac-unknown"], ["check"], ["check", "ac-test-writer", "extra"],
                                  ["snapshot", "extra"], []])
def test_changed_files_usage(git_project, args):
    """Any other command line is a usage error, before the snapshot or the marker is looked at."""
    failed(run_script(git_project, "changed_files.py", *args), 1, "Usage: changed_files.py snapshot | check <")


def test_check_acceptance_section_bounds(acceptance):
    """A section runs from the line under its heading to the next `## ` heading."""
    empty = once(ACCEPTANCE, "## Acceptance criteria\n", "## Acceptance criteria\n## Notes\n")
    write(acceptance / S1 / "acceptance.md", empty)
    result = check_acceptance(acceptance)
    failed(result, 1)
    assert "no AC items" in result.stdout

    tight = once(ACCEPTANCE, "## Acceptance criteria\n\n### AC-001", "## Acceptance criteria\n### AC-001")
    write(acceptance / S1 / "acceptance.md", tight)
    assert "OK: 2 item(s); 2 FR and 2 scenario(s) covered, 1 not testable" in ok(check_acceptance(acceptance))


def test_check_acceptance_scenarios_need_their_heading(acceptance):
    """A story's numbered lines are scenarios only after its "Acceptance Scenarios" line."""
    story = "### User Story 2 - Report (Priority: P2)\n\n1. a numbered note, not a scenario\n\n### Edge Cases"
    write(acceptance / S1 / "spec.md", once(SPEC, "### Edge Cases", story))
    assert "OK: 2 item(s); 2 FR and 2 scenario(s) covered, 1 not testable" in ok(check_acceptance(acceptance))

    write(acceptance / S1 / "acceptance.md", once(ACCEPTANCE, "FR-002, US1-AS2", "FR-002, US1-AS2, US2-AS1"))
    result = check_acceptance(acceptance)
    failed(result, 1)
    assert "AC-002: reference US2-AS1 is not in spec.md" in result.stdout


def test_check_features_line_numbers(project):
    """A problem names its 1-based line."""
    text = once(GOOD, "    Then the login succeeds", "    Thn the login succeeds")  # line 10
    failed(check(project, text), 1, "Login.feature:10: not a Gherkin step")


@pytest.mark.parametrize("fence", ['"""', "```"])
def test_check_features_doc_strings(project, fence):
    """Text inside a doc string is not checked as steps; the lines after it are."""
    block = f'    When "ann" logs in with "pw"\n      {fence}\n      free text, not a step\n      {fence}\n'
    text = once(GOOD, '    When "ann" logs in with "pw"\n', block)
    assert "OK: 2 scenario(s)" in ok(check(project, text))
    failed(check(project, once(text, "    Then the login succeeds", "    Thn the login succeeds")), 1,
           "not a Gherkin step")


def test_check_features_rule(project):
    """`Rule:` ends the scenario before it; an Outline's `Examples:` table still belongs to its scenario."""
    ruled = once(GOOD, "    Then the login succeeds\n", "    Then the login succeeds\n\n  Rule: failures\n")
    assert "OK: 2 scenario(s)" in ok(check(project, ruled))
    stray = once(GOOD, "    Then the login succeeds\n", "    Then the login succeeds\n\n  Rule: failures\n    Given x\n")
    failed(check(project, stray), 1, "step outside a scenario")


def test_check_features_and_takes_the_step_before(project):
    """`And` takes the kind of the step directly before it."""
    text = once(GOOD, '    When "ann" logs in with "pw"\n', '    When "ann" logs in with "pw"\n    And "ann" waits\n')
    assert "OK: 2 scenario(s)" in ok(check(project, text))
    text = once(GOOD, '    When "ann" logs in with "pw"\n', '    Given "ann" exists\n    And "ann" waits\n')
    failed(check(project, text), 1, "needs a When and a Then step: Scenario: Login succeeds")


def test_check_features_background(project):
    """Background steps count for every scenario's When/Then check; without one, each scenario stands alone."""
    text = once(GOOD, '    Given a user "ann"\n', '    Given a user "ann"\n    When "ann" opens the app\n')
    text = once(text, '    When "ann" logs in with "pw"\n', "")
    assert "OK: 2 scenario(s)" in ok(check(project, text))
    plain = once(GOOD, '  Background:\n    Given a user "ann"\n\n', "")
    assert "OK: 2 scenario(s)" in ok(check(project, plain))
    failed(check(project, once(plain, '    When "ann" logs in with "pw"\n', "")), 1,
           "needs a When and a Then step: Scenario: Login succeeds")
