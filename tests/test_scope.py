"""Step 18: the optional acTestFilter key, ac_test_command, summarize_trx --scope and ac_scope.py."""

import importlib.util
import json
import re
import sys

import pytest

from acproject import AC, CONFIG, FILTER_INVALID, FILTER_VALID, PAYLOAD, make_project, run_script, write

S1 = "specs/001-alpha"
FILTER = "--filter Category={tag}"
RUN = f"{S1}/ac/runs/run-001"
NONE_REPORT = "# Writer report — F001 / run-001\n## Build\nsuccess\n## Cross-feature changes\n\nNone.\n\n## Missing packages\nNone.\n"
DATE = re.compile(r"^Date: \d{4}-\d{2}-\d{2}$", re.MULTILINE)


def ok(result):
    assert result.returncode == 0, result.stderr
    return result.stdout


def failed(result, code=1, text=""):
    assert result.returncode == code, f"expected exit {code}, got {result.returncode}\n{result.stdout}{result.stderr}"
    assert text in result.stdout + result.stderr, result.stdout + result.stderr
    return result.stderr


@pytest.fixture
def aclib(monkeypatch):
    """The payload's aclib as a module (no bytecode: a __pycache__ in the payload would be shipped)."""
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    spec = importlib.util.spec_from_file_location("aclib_step18", PAYLOAD / "scripts" / "aclib.py")
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "aclib_step18", module)  # dataclasses look their module up there
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def ac_scope(monkeypatch, aclib):
    """Load the tracked scope module so coverage records the tested payload code."""
    monkeypatch.syspath_prepend(str(PAYLOAD / "scripts"))
    monkeypatch.setitem(sys.modules, "aclib", aclib)
    spec = importlib.util.spec_from_file_location("ac_scope_in_process", PAYLOAD / "scripts" / "ac_scope.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def project_with(tmp_path, **extra):
    return make_project(tmp_path / "p", config={**CONFIG, **extra}).resolve()


# ---- S18-R01 / R10: config -----------------------------------------------------------------------------------------

@pytest.mark.parametrize("value", [v for _, v in FILTER_VALID] + ["absent"], ids=[i for i, _ in FILTER_VALID] + ["absent"])
def test_config_test_filter_valid(tmp_path, value):
    project = make_project(tmp_path / "p", config=dict(CONFIG) if value == "absent" else {**CONFIG, "acTestFilter": value})
    ok(run_script(project, "ac_feature.py"))


@pytest.mark.parametrize("value", [v for _, v in FILTER_INVALID], ids=[i for i, _ in FILTER_INVALID])
def test_config_test_filter_invalid(tmp_path, value):
    project = project_with(tmp_path, acTestFilter=value)
    failed(run_script(project, "ac_feature.py"), 1, "key acTestFilter must be a non-empty string containing {tag}")


# ---- S18-R02 / R11: ac_test_command ------------------------------------------------------------------------------

def test_ac_test_command(aclib):
    cfg = {**CONFIG, "acTestFilter": FILTER}
    base = f"dotnet test --project {AC}/App.AcceptanceTests.csproj --no-build --results-directory out/a"
    assert aclib.ac_test_command(cfg, "out/a") == base
    assert aclib.ac_test_command(cfg, "out/a", "F003") == base + " --filter Category=F003"
    with pytest.raises(aclib.AcError, match="no acTestFilter"):
        aclib.ac_test_command(dict(CONFIG), "out/a", "F003")
    assert aclib.ac_test_command(dict(CONFIG), "out/a") == base


# ---- S18-R08 / R15: summarize_trx --scope --------------------------------------------------------------------------

def trx(rows):
    """rows: (id, test name, outcome, class name)."""
    results = "".join(f'<UnitTestResult testId="{i}" testName="{n}" outcome="{o}" />' for i, n, o, _ in rows)
    tests = "".join(f'<UnitTest id="{i}"><TestMethod className="{c}" /></UnitTest>' for i, _, _, c in rows)
    return ('<?xml version="1.0" encoding="utf-8"?>\n<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/'
            f'TeamTest/2010"><Results>{results}</Results><TestDefinitions>{tests}</TestDefinitions></TestRun>\n')


F001_ROWS = [("1", "Login succeeds", "Passed", "App.AcceptanceTests.Features.F001.LoginFeature"),
             ("2", "Login fails", "Failed", "App.AcceptanceTests.Features.F001.LoginFeature")]
F002_ROW = [("3", "Other", "Failed", "App.AcceptanceTests.Features.F002.OtherFeature")]


@pytest.fixture
def scoped(tmp_path):
    project = make_project(tmp_path / "p").resolve()
    write(project / AC / "Features/F001/Login.feature",
          "@F001\nFeature: Login\n\n@AC-001\nScenario: Login succeeds\n\n@AC-002\nScenario: Login fails\n")
    write(project / AC / "Features/F002/Other.feature", "@F002\nFeature: Other\n\n@AC-001\nScenario: Other\n")
    write(project / "current.trx", trx(F001_ROWS))
    write(project / "mixed.trx", trx(F001_ROWS + F002_ROW))
    return project


def test_summarize_current_scope(scoped):
    out = ok(run_script(scoped, "summarize_trx.py", "current.trx", "a.md", "--current", "F001", "--scope", "current"))
    assert "current F001: passed 1, failed 1, pending 0, skipped 0; regression: not run" in out
    md = (scoped / "a.md").read_text(encoding="utf-8")
    assert md.startswith("# AC results\n\nScope: current feature F001 only (regression not run)\nDate: ")
    assert DATE.search(md)
    regression = md.split("## Regression (other features)")[1]
    assert "Not run: this was a current-feature run" in regression and "/speckit-ac-tests-analyze full" in regression
    assert "Total:" not in regression and "passed: 0" not in regression


def test_summarize_current_scope_refuses_other_features(scoped):
    failed(run_script(scoped, "summarize_trx.py", "mixed.trx", "a.md", "--current", "F001", "--scope", "current"), 1,
           "acTestFilter selected other features")
    assert not (scoped / "a.md").exists()


def test_summarize_full_scope_unchanged_but_for_the_header(scoped):
    out = ok(run_script(scoped, "summarize_trx.py", "mixed.trx", "full.md", "--current", "F001", "--scope", "full"))
    ok(run_script(scoped, "summarize_trx.py", "mixed.trx", "default.md", "--current", "F001"))
    assert "regression: passed 0, failed 1" in out
    full = (scoped / "full.md").read_text(encoding="utf-8")
    default = (scoped / "default.md").read_text(encoding="utf-8")
    assert DATE.sub("", full) == DATE.sub("", default)  # the two runs may fall on either side of midnight
    lines = full.splitlines()
    assert lines[2] == "Scope: full (every feature)" and DATE.match(lines[3]) and lines[4] == ""
    assert "| F002 | Other | @F002 @AC-001 | failed |" in full


def test_summarize_current_scope_needs_current(scoped):
    failed(run_script(scoped, "summarize_trx.py", "current.trx", "a.md", "--scope", "current"), 1,
           "--scope current needs --current")


@pytest.mark.parametrize("recorded,given,good", [("current", "current", True), ("current", "full", False),
                                                 ("full", "current", False), ("full", "full", True)])
def test_summarize_checks_the_recorded_scope(scoped, recorded, given, good):
    folder = scoped / "analyze"
    write(folder / "ac-results.trx", trx(F001_ROWS))
    write(folder / "ac-scope.json", json.dumps({"scope": recorded}))
    result = run_script(scoped, "summarize_trx.py", "analyze/ac-results.trx", "analyze/ac-results.md", "--current",
                        "F001", "--scope", given)
    if good:
        ok(result)
    else:
        failed(result, 1, f"records scope {recorded}, not --scope {given}")


def test_summarize_refuses_an_unreadable_scope_file(scoped):
    write(scoped / "analyze/ac-results.trx", trx(F001_ROWS))
    write(scoped / "analyze/ac-scope.json", "{not json")
    failed(run_script(scoped, "summarize_trx.py", "analyze/ac-results.trx", "analyze/a.md", "--current", "F001"), 1,
           "unreadable")


# ---- S18-R06 / R13: ac_scope.py plan --------------------------------------------------------------------------------

def analyze(project, report=NONE_REPORT, run=RUN):
    if report is not None:
        write(project / run / "writer-report.md", report)
    else:
        (project / run).mkdir(parents=True, exist_ok=True)
    out = ok(run_script(project, "new_analyze.py"))
    return out.splitlines()[0]


def plan(project, folder, *extra):
    result = run_script(project, "ac_scope.py", "plan", *extra, "--analyze-dir", folder)
    return json.loads(ok(result)) if result.returncode == 0 else result


def plan_in_process(ac_scope, project, folder, *, full=False):
    cfg = ac_scope.aclib.load_config(project)
    feature = ac_scope.aclib.resolve_feature(project, None, cfg)
    return ac_scope.plan(project, cfg, feature, full, folder)


def test_plan_current_with_the_filter(tmp_path, aclib):
    project = project_with(tmp_path, acTestFilter=FILTER)
    folder = analyze(project)
    result = plan(project, folder)
    cfg = {**CONFIG, "acTestFilter": FILTER}
    assert result["scope"] == "current" and result["warnings"] == []
    assert result["command"] == aclib.ac_test_command(cfg, folder, "F001")
    assert result["command"].endswith(f"--results-directory {folder} --filter Category=F001")
    assert json.loads((project / folder / "ac-scope.json").read_text(encoding="utf-8")) == result


def test_plan_full_requested(tmp_path, aclib, ac_scope):
    project = project_with(tmp_path, acTestFilter=FILTER)
    folder = analyze(project)
    result = plan_in_process(ac_scope, project, folder, full=True)
    assert result["scope"] == "full" and result["reasons"] == ["full requested"]
    assert result["command"] == aclib.ac_test_command(CONFIG, folder)
    write(project / S1 / "spec.md", "# Spec\n\nChanges the rule of F002.\n")
    result = plan_in_process(ac_scope, project, folder, full=True)
    assert result["warnings"] == []
    assert plan(project, folder, "--full") == result


def test_plan_without_the_key_is_full(tmp_path, ac_scope):
    project = make_project(tmp_path / "p").resolve()
    folder = analyze(project)
    result = plan_in_process(ac_scope, project, folder)
    assert result["scope"] == "full" and "no acTestFilter" in result["reasons"][0]
    assert "--filter" not in result["command"]


@pytest.mark.parametrize("section,scope,reason", [
    ("## Cross-feature changes\n\nNone.\n\n", "current", None),
    ("## Cross-feature changes\nnone\n", "current", None),
    ("## Cross-feature changes\n| File | Change | Reason |\n|---|---|---|\n\n", "current", None),
    ("## Cross-feature changes\n| File | Change | Reason |\n|---|---|---|\n| Support/Shared/Ctx.cs | rename | API |\n",
     "full", "lists cross-feature changes"),
    ("## Build\nsuccess\n", "full", "has no Cross-feature changes section"),
])
def test_plan_reads_the_cross_feature_changes(tmp_path, ac_scope, section, scope, reason):
    project = project_with(tmp_path, acTestFilter=FILTER)
    folder = analyze(project, f"# Writer report — F001 / run-001\n{section}## Missing packages\nNone.\n")
    result = plan_in_process(ac_scope, project, folder)
    assert result["scope"] == scope, result
    if reason:
        assert any(reason in r and "run-001" in r for r in result["reasons"]), result


@pytest.mark.parametrize("spec,named", [("Changes the rule of F002.", True), ("See 002-beta for the old rule.", True),
                                        ("Previously 100.00, Feature 002.", True),
                                        ("Our own tag F001, folder 001-alpha, feature 001.", False),
                                        ("F0021, 002-betamax, feature 0021, FR-002.", False)])
def test_plan_warns_when_the_spec_names_another_feature(tmp_path, ac_scope, spec, named):
    project = project_with(tmp_path, acTestFilter=FILTER)
    write(project / S1 / "spec.md", f"# Spec\n\n{spec}\n")
    folder = analyze(project)
    result = plan_in_process(ac_scope, project, folder)
    assert result["scope"] == "current"
    assert bool(result["warnings"]) is named
    if named:
        assert "F002 (002-beta)" in result["warnings"][0] and "full" in result["warnings"][0]


def test_plan_needs_a_writer_report(tmp_path):
    project = project_with(tmp_path, acTestFilter=FILTER)
    folder = analyze(project, report=None)
    failed(plan(project, folder), 1, "no writer report")


@pytest.mark.parametrize("given", ["other", "absolute-other", "missing marker"])
def test_plan_needs_the_active_analyze_folder(tmp_path, ac_scope, given):
    project = project_with(tmp_path, acTestFilter=FILTER)
    folder = analyze(project)
    write(project / RUN / "analyze-9/.keep", "")
    if given == "missing marker":
        (project / ".workflow/active-run.json").unlink()
        failed(plan(project, folder), 1, "No active run")
        with pytest.raises(ac_scope.aclib.AcError, match="No active run"):
            plan_in_process(ac_scope, project, folder)
        return
    wrong = f"{RUN}/analyze-9" if given == "other" else str(project / RUN / "analyze-9")
    failed(plan(project, wrong), 1, "must be the active analyze folder")
    with pytest.raises(ac_scope.aclib.AcError, match="must be the active analyze folder"):
        plan_in_process(ac_scope, project, wrong)
    assert not (project / RUN / "analyze-9/ac-scope.json").exists()


def test_plan_accepts_the_absolute_active_folder_and_stores_it_relative(tmp_path):
    project = project_with(tmp_path, acTestFilter=FILTER)
    folder = analyze(project)
    result = plan(project, str(project / folder))
    assert str(project) not in result["command"] and f"--results-directory {folder} " in result["command"]


# ---- S18-R07 / R14: ac_scope.py last-full ---------------------------------------------------------------------------

def results(project, run, analyze_name, header):
    write(project / f"{S1}/ac/runs/{run}/{analyze_name}/ac-results.md", f"# AC results\n\n{header}## Current feature\n")


def last_full(project):
    return ok(run_script(project, "ac_scope.py", "last-full")).splitlines()


def test_last_full_without_runs(tmp_path):
    lines = last_full(make_project(tmp_path / "p"))
    assert lines[0] == "last full run of F001: none" and lines[1].startswith("WARNING: no full run yet")


def test_last_full_in_the_latest_run(tmp_path):
    project = make_project(tmp_path / "p")
    results(project, "run-001", "analyze-1", "Scope: full (every feature)\nDate: 2026-12-01\n\n")
    results(project, "run-002", "analyze-1", "Scope: full (every feature)\nDate: 2026-12-02\n\n")
    results(project, "run-002", "analyze-2", "Scope: current feature F001 only (regression not run)\nDate: 2026-12-03\n\n")
    assert last_full(project) == ["last full run of F001: run-002/analyze-1 (2026-12-02)"]


def test_last_full_only_in_an_older_run(tmp_path, ac_scope):
    project = make_project(tmp_path / "p")
    results(project, "run-001", "analyze-1", "Scope: full (every feature)\nDate: 2026-12-01\n\n")
    results(project, "run-002", "analyze-1", "Scope: current feature F001 only (regression not run)\nDate: 2026-12-03\n\n")
    cfg = ac_scope.aclib.load_config(project)
    feature = ac_scope.aclib.resolve_feature(project, None, cfg)
    lines = ac_scope.last_full(project, feature)
    assert lines[0] == "last full run of F001: run-001/analyze-1 (2026-12-01)"
    assert lines[1].startswith("WARNING: no full run since the latest writer run (run-002)")


def test_last_full_counts_a_legacy_file_and_never_a_current_run(tmp_path):
    project = make_project(tmp_path / "p")
    results(project, "run-001", "analyze-1", "")  # written before step 18: no Scope line
    results(project, "run-001", "analyze-2", "Scope: current feature F001 only (regression not run)\nDate: 2026-12-03\n\n")
    assert last_full(project) == ["last full run of F001: run-001/analyze-1 (date not recorded)"]
    (project / f"{S1}/ac/runs/run-001/analyze-1/ac-results.md").unlink()
    lines = last_full(project)
    assert lines[0] == "last full run of F001: none" and lines[1].startswith("WARNING: no full run yet")


def test_plan_warns_on_the_e2e_sample_spec(tmp_path):
    """The sample's second feature changes the first one's rule ("feature 001"): the run warns to use `full`."""
    sample = PAYLOAD.parents[2] / "tests/e2e/specs/002-raise-discount-threshold/spec.md"
    s2 = "specs/002-raise-discount-threshold"
    project = make_project(tmp_path / "p", config={**CONFIG, "acTestFilter": FILTER},
                           features=("001-order-discount", "002-raise-discount-threshold"), current=s2).resolve()
    write(project / s2 / "spec.md", sample.read_text(encoding="utf-8"))
    folder = analyze(project, run=f"{s2}/ac/runs/run-001")
    result = plan(project, folder)
    assert result["scope"] == "current" and "F001 (001-order-discount)" in result["warnings"][0]


def finished(project, run, scope):
    """A summarized analyze run in `run` with that scope."""
    header = "Scope: full (every feature)" if scope == "full" else "Scope: current feature F001 only (regression not run)"
    write(project / f"{S1}/ac/runs/{run}/analyze-1/ac-results.md", f"# AC results\n\n{header}\nDate: 2026-12-03\n\n")


CHANGED = NONE_REPORT.replace("\nNone.\n\n## Missing", "\n| Support/Shared/Ctx.cs | rename | API |\n\n## Missing")


@pytest.mark.parametrize("history,scope,reason", [
    ([("run-001", CHANGED, None)], "full", "run-001"),  # changes, never analyzed, then a second writer run
    ([("run-001", CHANGED, "current")], "full", "run-001"),  # changes, only a current run since
    ([("run-001", CHANGED, "full")], "current", None),  # changes, a full run tested them
    ([("run-001", None, "full")], "current", None),  # an old run without a report, a full run since
    ([("run-001", None, None)], "full", "run-001 is missing"),  # an old run without a report, unchecked
])
def test_plan_checks_every_writer_run_since_the_last_full_run(tmp_path, ac_scope, history, scope, reason):
    """Local review: a second tests-write (run-002, no changes) must not hide run-001's cross-feature changes."""
    project = project_with(tmp_path, acTestFilter=FILTER)
    for run, report, analyzed in history:
        (project / f"{S1}/ac/runs/{run}").mkdir(parents=True)
        if report is not None:
            write(project / f"{S1}/ac/runs/{run}/writer-report.md", report)
        if analyzed:
            finished(project, run, analyzed)
    folder = analyze(project, run=f"{S1}/ac/runs/run-002")
    result = plan_in_process(ac_scope, project, folder)
    assert result["scope"] == scope, result
    if reason:
        assert any(reason in r and "no full run followed it" in r for r in result["reasons"]), result
    else:
        assert result["reasons"] == ["only F001's tests (acTestFilter)"]
