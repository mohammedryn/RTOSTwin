"""Compile and run the eight existing host C suites using explicit source lists."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tools/legacy_test_manifest.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layout", choices=("auto", "before", "after"), default="auto")
    parser.add_argument("--cc", default=os.environ.get("CC", "gcc"))
    parser.add_argument("--output-dir", type=Path, default=ROOT / "build/legacy-tests")
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    layout = args.layout
    if layout == "auto":
        layout = "after" if (ROOT / "sdk/compat/v1").is_dir() else "before"
    paths = manifest["layouts"][layout]
    compiler = shutil.which(args.cc)
    if compiler is None:
        parser.error(f"C compiler not found: {args.cc}. Set CC or pass --cc.")
    args.output_dir = args.output_dir.resolve()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for suite in manifest["tests"]:
        sources = [str(ROOT / s.format(**paths)) for s in suite["sources"]]
        includes = [str(ROOT / s.format(**paths)) for s in suite["includes"]]
        executable = args.output_dir / ("test_" + suite["name"] + (".exe" if os.name == "nt" else ""))
        command = [compiler, "-std=c99", "-Wall", "-Wextra", "-Werror", "-UNDEBUG"]
        command += sources + [arg for p in includes for arg in ("-I", p)] + ["-o", str(executable)]
        built = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, errors="replace")
        output = built.stdout + built.stderr
        ran = None
        if built.returncode == 0:
            ran = subprocess.run([str(executable)], cwd=ROOT, capture_output=True, text=True, errors="replace")
            output += ran.stdout + ran.stderr
        passed = built.returncode == 0 and ran is not None and ran.returncode == 0
        (args.output_dir / (suite["name"] + ".log")).write_text(output, encoding="utf-8")
        results.append({"name": suite["name"], "command": command, "compile_exit": built.returncode,
                        "run_exit": ran.returncode if ran is not None else None, "passed": passed})
        print(f"{'PASS' if passed else 'FAIL'} legacy_{suite['name']}")
        if not passed:
            print(output)
    version = subprocess.run([compiler, "--version"], capture_output=True, text=True, check=True).stdout.splitlines()[0]
    report = {"schema_version": 1, "layout": layout, "compiler": version, "tests": results}
    (args.output_dir / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    passed_count = sum(x["passed"] for x in results)
    print(f"{passed_count}/{len(results)} legacy C suites passed ({layout} layout)")
    baseline = {"crc", "framer", "encoder", "profiler", "measurement", "snapshot", "disabled", "lifecycle"}
    names = {r["name"] for r in results}
    return 0 if passed_count == len(results) and baseline <= names and len(names) == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
