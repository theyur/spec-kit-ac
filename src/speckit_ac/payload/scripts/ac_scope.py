"""The scope of a /speckit-ac-tests-analyze run, and the feature's last full run (docs/WORKFLOW.md §4, step 18).

Usage: ac_scope.py plan [--feature …] [--full] --analyze-dir <specs/NNN-x/ac/runs/run-NNN/analyze-K>
       ac_scope.py last-full [--feature …]

plan prints JSON {scope, reasons, warnings, command} and writes it to <analyze-dir>/ac-scope.json, which
summarize_trx.py checks its --scope against. The scope is `full` when --full is given, when the config has no
acTestFilter, or when a writer report since the feature's latest full run (every run's, without one) lists
cross-feature changes, has no such section or is missing (fail safe); otherwise `current`, and the command is
acTestCommand plus acTestFilter for the feature's tag. In a current run, a warning (never a switch) when the
feature's spec.md names another feature by its tag, its folder name or as "feature NNN". --analyze-dir must be the
active judge run's analyze folder (new_analyze.py prints it).

last-full prints the latest full run of the feature (`run-NNN/analyze-K`, date) from the `Scope:` / `Date:` lines of
its ac-results.md files; a file without a `Scope:` line was written before step 18, when every run was full. A
WARNING line follows when no full run lies in the latest run-NNN (the latest writer run).
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aclib  # noqa: E402

SECTION = "## cross-feature changes"
NONE = re.compile(r"^none\.?$", re.IGNORECASE)
TABLE_HEADER = re.compile(r"^\|\s*file\s*\|\s*change\s*\|\s*reason\s*\|$", re.IGNORECASE)
TABLE_SEPARATOR = re.compile(r"^\|[\s:|-]*-[\s:|-]*\|?$")
SCOPE_LINE = re.compile(r"^Scope: (current|full)\b")
DATE_LINE = re.compile(r"^Date: (\S+)")
HEADER_LINES = 5


def cross_feature_changes(text: str):
    """True if the writer report's Cross-feature changes section lists anything, None if it has no such section."""
    lines, inside, found = [], False, False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            inside = line.lower() == SECTION
            found = found or inside
            continue
        if inside and line and not NONE.match(line) and not TABLE_HEADER.match(line) \
                and not TABLE_SEPARATOR.match(line):
            lines.append(line)
    return bool(lines) if found else None


def named_features(spec: str, feature, others) -> list[str]:
    """The other features spec.md names by tag (F001), folder name (001-alpha) or as "feature 001"."""
    named = []
    for other in others:
        name = other.dir.split("/", 1)[1]
        if other.dir == feature.dir:
            continue
        forms = (rf"(?<![\w-]){re.escape(other.tag)}(?![\w-])", rf"(?<![\w-]){re.escape(name)}(?![\w-])",
                 rf"(?i:\bfeature)\s+{re.escape(other.number)}(?![\w-])")
        if any(re.search(form, spec) for form in forms):
            named.append(f"{other.tag} ({name})")
    return named


def expected_analyze(root: Path, feature) -> str:
    marker = aclib.read_marker(root)
    if marker.get("role") != aclib.JUDGE or marker.get("feature") != feature.dir or not marker.get("analyze"):
        raise aclib.AcError(f"the active run is not an analyze run of {feature.dir}: run new_analyze.py first")
    return f"{feature.paths()['runsDir']}/{marker['run']}/{marker['analyze']}"


def plan(root: Path, cfg: dict, feature, full: bool, analyze_dir: str) -> dict:
    expected = expected_analyze(root, feature)
    given = Path(analyze_dir)
    given = given if given.is_absolute() else root / given
    try:
        relative = aclib.rel_posix(root, given)
    except ValueError:
        relative = None
    if relative != expected or not given.is_dir():
        raise aclib.AcError(f"--analyze-dir must be the active analyze folder {expected}: {analyze_dir}")
    runs = aclib.numbered(feature.path(root, "runsDir"), "run-")
    if not runs:
        raise aclib.AcError(f"no run folder in {feature.paths()['runsDir']}. Run /speckit-ac-tests-write first.")
    if not (runs[-1] / "writer-report.md").is_file():
        raise aclib.AcError(f"no writer report in {aclib.rel_posix(root, runs[-1])}. Run /speckit-ac-tests-write first.")
    reasons, warnings = [], []
    if full:
        reasons.append("full requested")
    if "acTestFilter" not in cfg:
        reasons.append(f"no acTestFilter in {aclib.CONFIG}: every run is full")
    # Every writer run since the latest full run: its cross-feature changes are in the code and no full run tested them.
    latest = full_runs(runs)
    unchecked = runs[runs.index(latest[-1][0]) + 1:] if latest else runs
    for run in unchecked:
        report = run / "writer-report.md"
        changes = cross_feature_changes(report.read_text(encoding="utf-8")) if report.is_file() else None
        if changes is None:
            reasons.append(f"the writer report of {run.name} is missing or has no Cross-feature changes section, and "
                           "no full run followed it")
        elif changes:
            reasons.append(f"the writer report of {run.name} lists cross-feature changes, and no full run followed it")
    scope = "full" if reasons else "current"
    if scope == "current":
        reasons.append(f"only {feature.tag}'s tests (acTestFilter)")
        spec = feature.path(root, "spec")
        named = named_features(spec.read_text(encoding="utf-8"), feature, aclib.all_features(root, cfg)) \
            if spec.is_file() else []
        if named:  # a full run shows SUPERSEDED results by itself: warn only when the regression does not run
            warnings.append(f"spec.md names {', '.join(named)}: a SUPERSEDED result shows up only in a full run; run "
                            "/speckit-ac-tests-analyze full if this feature changes their behaviour")
    command = aclib.ac_test_command(cfg, expected, feature.tag if scope == "current" else None)
    result = {"scope": scope, "reasons": reasons, "warnings": warnings, "command": command}
    aclib.write_text(root / expected / "ac-scope.json", json.dumps(result, indent=2) + "\n")
    return result


def read_header(path: Path):
    """(scope, date) from an ac-results.md: no Scope line → full (written before step 18), date None."""
    scope, date = "full", None
    for line in path.read_text(encoding="utf-8").splitlines()[:HEADER_LINES]:
        if match := SCOPE_LINE.match(line):
            scope = match[1]
        elif match := DATE_LINE.match(line):
            date = match[1]
    return scope, date


def full_runs(runs) -> list:
    """(run, analyze, date) of every full analyze run, oldest first."""
    full = []
    for run in runs:
        for analyze in aclib.numbered(run, "analyze-"):
            results = analyze / "ac-results.md"
            if results.is_file():
                scope, date = read_header(results)
                if scope == "full":
                    full.append((run, analyze, date))
    return full


def last_full(root: Path, feature) -> list[str]:
    runs = aclib.numbered(feature.path(root, "runsDir"), "run-")
    full = full_runs(runs)
    lines = []
    if full:
        run, analyze, date = full[-1]
        lines.append(f"last full run of {feature.tag}: {run.name}/{analyze.name} ({date or 'date not recorded'})")
    else:
        lines.append(f"last full run of {feature.tag}: none")
    if not runs or not full:
        lines.append(f"WARNING: no full run yet: run /speckit-ac-tests-analyze full before {feature.tag} is done")
    elif full[-1][0] != runs[-1]:
        lines.append(f"WARNING: no full run since the latest writer run ({runs[-1].name}): run "
                     f"/speckit-ac-tests-analyze full before {feature.tag} is done")
    return lines


def main():
    parser = argparse.ArgumentParser(description="The scope of a tests-analyze run, or the feature's last full run.")
    commands = parser.add_subparsers(dest="command", required=True)
    plan_parser = commands.add_parser("plan", help="decide the scope and print the test command")
    aclib.add_feature_arg(plan_parser)
    plan_parser.add_argument("--full", action="store_true", help="run every feature's tests")
    plan_parser.add_argument("--analyze-dir", required=True, help="the analyze folder new_analyze.py printed")
    last_parser = commands.add_parser("last-full", help="print the feature's latest full run")
    aclib.add_feature_arg(last_parser)
    args = parser.parse_args()
    root = aclib.root(__file__)
    cfg = aclib.load_config(root)
    feature = aclib.resolve_feature(root, args.feature, cfg)
    if args.command == "plan":
        print(json.dumps(plan(root, cfg, feature, args.full, args.analyze_dir), indent=2))
    else:
        print("\n".join(last_full(root, feature)))


if __name__ == "__main__":
    aclib.run_main(main)
