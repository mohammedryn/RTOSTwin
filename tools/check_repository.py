"""Verify migration coverage, immutable evidence and active repository paths."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "evidence/portable-sdk/migration/inventory.json"
C_TOKENS = re.compile(r'''(?P<comment>/\*[\s\S]*?\*/|//[^\n]*)|(?P<literal>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|(?P<token>\S)''')


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def c_body_digest(data: bytes) -> str:
    text = data.decode("utf-8-sig").replace("\r\n", "\n")
    text = re.sub(r"(?m)^[ \t]*#[ \t]*include[^\n]*(?:\n|$)", "", text)
    tokens = [m.group() for m in C_TOKENS.finditer(text) if m.lastgroup != "comment"]
    return digest("\0".join(tokens).encode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--migration-freeze", action="store_true", help="also require P0 include-only C changes and unchanged bridge algorithms")
    parser.add_argument("--graph", action="store_true", help="verify the local refreshed AST graph when available")
    args = parser.parse_args()
    errors = []

    def require(condition, message):
        if not condition:
            errors.append(message)

    inventory = json.loads(RECORD.read_text(encoding="utf-8"))
    rows = inventory["files"]
    old_paths = [r["old"] for r in rows]
    require(len(rows) == 394 and len(set(old_paths)) == 394, "Original 394-file inventory is incomplete or contains duplicates")
    require(digest("\n".join(sorted(old_paths)).encode()) == inventory.get("baseline_paths_sha256"), "Original inventory path digest changed")
    immutable_count = 0
    code_count = 0
    for row in rows:
        old, new, action = row["old"], row["new"], row["action"]
        p = (ROOT / new).resolve()
        require(p.is_relative_to(ROOT), f"Destination escapes repository: {new}")
        if action == "untrack-generated":
            continue
        require(p.is_file(), f"Missing migrated file: {old} -> {new}")
        if not p.is_file():
            continue
        immutable = old.startswith(("evidence/", "archive/", "PRD/", "vnv_final/PRD/", "roles/", "artifacts/", "docs/reports/"))
        immutable |= new.startswith("archive/") or old in ("agent/core/wire_format.h", "docs/wire_format_spec.md")
        immutable |= old.startswith("vnv_final/docs/") and new.startswith("docs/reports/")
        if immutable:
            immutable_count += 1
            require(digest(p.read_bytes()) == row["sha256"], f"Historical/contract bytes changed: {new}")
        if action in ("move", "deduplicate") and old != "docs/wire_format_spec.md":
            require(not (ROOT / old).is_file(), f"Retired tracked source still exists: {old}")
        if args.migration_freeze and "c_body_sha256" in row:
            code_count += 1
            require(c_body_digest(p.read_bytes()) == row["c_body_sha256"], f"C behavior changed during P0: {new}")
        if args.migration_freeze and old.startswith("vnv_final/bridge/") and old.endswith(".py") and not old.endswith(("manual_integration_demo.py", "mock_device.py")):
            require(digest(p.read_bytes()) == row["sha256"], f"Bridge behavior changed during P0: {new}")
    if args.migration_freeze:
        require(code_count == inventory.get("active_c_file_count") and code_count > 0, "Missing C behavior-preservation hashes")
    for row in inventory.get("archive_copies", []):
        p = ROOT / row["new"]
        require(p.is_file() and digest(p.read_bytes()) == row["sha256"], f"Original document copy changed: {row['new']}")

    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    require(not any(p.startswith("artifacts/") and p.endswith((".o", ".exe", ".pyc")) for p in tracked), "Generated validation output is still tracked")
    headers = [p for folder in ("sdk", "protocol", "agent") if (ROOT / folder).exists() for p in (ROOT / folder).rglob("wire_format.h")]
    require(headers == [ROOT / "protocol/v1/wire_format.h"], "Expected exactly one active v1 header")
    manifest = json.loads((ROOT / "tools/legacy_test_manifest.json").read_text(encoding="utf-8"))
    expected_names = {"crc", "framer", "encoder", "profiler", "measurement", "snapshot", "disabled", "lifecycle"}
    names = {x["name"] for x in manifest["tests"]}
    require(expected_names <= names and len(names) == len(manifest["tests"]), "Missing/duplicate native baseline suites")
    include_dirs = set()
    for suite in manifest["tests"]:
        for field in ("sources", "includes"):
            for pattern in suite[field]:
                p = ROOT / pattern.format(**manifest["layouts"]["after"])
                require(p.exists(), f"Missing {field} path: {p.relative_to(ROOT)}")
                if field == "includes": include_dirs.add(p)
    include_dirs.add(ROOT / "sdk/compat/v1")
    include_dirs.add(ROOT / "sdk/src")  # Modern target's private include root.
    external_headers = {"FreeRTOS.h", "task.h", "queue.h", "stm32f4xx_hal.h", "SEGGER_RTT.h"}
    code_files = [p for name in ("sdk", "tests/legacy_c", "examples/legacy") for p in (ROOT / name).rglob("*") if p.suffix in (".c", ".h")]
    for p in code_files:
        for include in re.findall(r'^\s*#\s*include\s*"([^"]+)"', p.read_text(encoding="utf-8"), flags=re.M):
            require(include in external_headers or any((d / include).is_file() for d in {p.parent, *include_dirs}), f"Broken C include in {p.relative_to(ROOT)}: {include}")

    active_docs = [ROOT / p for p in ("README.md", "AGENTS.md", "docs/quick_start.md", "docs/repository_layout.md", "docs/wire_format_spec.md", "docs/PORTABLE_SDK_HANDOFF.md", "sdk/compat/v1/README.md", "examples/legacy/README.md", "integrations/metrics/README.md", "docs/superpowers/plans/2026-11-09-repository-cleanup.md")]
    active_docs += list((ROOT / "docs/guides").glob("*.md")) + list((ROOT / "docs/architecture").glob("*.md"))
    link_count = 0
    for p in active_docs:
        require(p.is_file(), f"Missing active documentation: {p.relative_to(ROOT)}")
        if not p.is_file(): continue
        for target in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', p.read_text(encoding="utf-8")):
            target = target.strip().split(' "')[0].strip("<>")
            if not target or target.startswith("#") or urlsplit(target).scheme: continue
            link_count += 1
            destination = (p.parent / unquote(target.split("#")[0])).resolve()
            require(destination.is_relative_to(ROOT) and destination.exists(), f"Broken active link: {p.relative_to(ROOT)} -> {target}")

    patterns = ("vnv_final/", "vnv_final\\", "digitaltwin-main", "agent/core/wire_format.h")
    active_text = code_files + list((ROOT / "host/bridge").rglob("*.py")) + list((ROOT / ".github/workflows").glob("*.yml")) + list((ROOT / "tools/stm32").glob("*.ps1"))
    for p in active_text:
        text = p.read_text(encoding="utf-8")
        for pattern in patterns:
            require(pattern not in text, f"Obsolete active reference in {p.relative_to(ROOT)}: {pattern}")
    spec = (ROOT / "docs/protocol/v1.md").read_text(encoding="utf-8")
    fixtures = json.loads((ROOT / "protocol/v1/fixtures/golden.json").read_text(encoding="utf-8"))
    require([v["hex"] for v in fixtures["vectors"]] == re.findall(r'- Full packet: `([0-9a-f ]+)`', spec), "Golden vectors no longer match the frozen original specification")
    require([v["accepted"] for v in fixtures["vectors"]] == [True, True, False], "Golden vector acceptance changed")
    dashboard = ROOT / "integrations/metrics/grafana/provisioning/dashboards/rtostwin_dashboard.json"
    require(len(list((ROOT / "integrations/metrics").rglob("rtostwin_dashboard.json"))) == 1, "Duplicate active dashboard")
    json.loads(dashboard.read_text(encoding="utf-8"))
    compose = (ROOT / "integrations/metrics/compose.yml").read_text(encoding="utf-8")
    for source in re.findall(r'- (\./[^:\n]+):', compose):
        require((ROOT / "integrations/metrics" / source).exists(), f"Broken Compose mount: {source}")
    if args.graph:
        graph_path = ROOT / "graphify-out/graph.json"
        require(graph_path.is_file(), "Refreshed graph is missing")
        if graph_path.is_file():
            graph = json.loads(graph_path.read_text(encoding="utf-8"))
            sources = set()
            for node in graph["nodes"]:
                source = node.get("source_file", "").replace("\\", "/")
                if not source:
                    continue
                sources.add(source)
                require((ROOT / source).is_file(), f"Stale graph source: {source}")
                require(not source.startswith(("archive/", "docs/learning/", "vnv_final/", "rtos_twin_learning/", "artifacts/", "tmp/")), f"Excluded graph source: {source}")
            require({"sdk/compat/v1/rtostwin.c", "host/bridge/main.py"}.issubset(sources), "Graph lacks current MCU/bridge entry points")
            print(f"Checked {len(graph['nodes'])} graph nodes across {len(sources)} current source paths.")
    print(f"Checked {len(rows)} original paths, {immutable_count} immutable files, {link_count} active links and {len(manifest['tests'])} native source lists.")
    if args.migration_freeze: print(f"Checked include-only C preservation for {code_count} active C/header files and unchanged bridge algorithms.")
    for error in errors: print("FAIL: " + error, file=sys.stderr)
    if errors:
        print(f"Repository check failed: {len(errors)} issue(s).", file=sys.stderr)
        return 1
    print("Repository checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
