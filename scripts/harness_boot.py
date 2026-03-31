#!/usr/bin/env python3
"""
harness_boot.py — Workspace Initialization & Status Check

Called by Agent at the start of each execution.
Outputs a structured status summary to help Agent quickly determine the next action.

Usage:
  python3 harness_boot.py /workspace [--init]
"""

import argparse
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
TEMPLATE_DIR = SCRIPT_DIR.parent / "templates"

REQUIRED_FILES = ["mission.md", "playbook.md", "heartbeat.md",
                  "progress.md", "eval_criteria.md", "cron_config.md"]
TEMPLATE_COPY_FILES = ["mission.md", "playbook.md", "eval_criteria.md",
                       "cron_config.md", "heartbeat.md"]
USER_FILL_FILES = ["mission.md"]


def init_workspace(workspace: Path):
    workspace.mkdir(parents=True, exist_ok=True)
    for sub in ["project_src", "reports", "deliverables", "logs", "scripts"]:
        (workspace / sub).mkdir(exist_ok=True)

    # Copy template files
    copied, skipped = [], []
    for fname in TEMPLATE_COPY_FILES:
        src = TEMPLATE_DIR / fname
        dst = workspace / fname
        if dst.exists():
            skipped.append(fname)
        elif src.exists():
            shutil.copy2(src, dst)
            copied.append(fname)

    # Copy script files to workspace/scripts/
    for script in SCRIPT_DIR.glob("*.py"):
        dst = workspace / "scripts" / script.name
        if not dst.exists():
            shutil.copy2(script, dst)

    # Generate initial progress.md
    _init_progress(workspace)

    print(f"[BOOT] ✅ Workspace initialized: {workspace}")
    print(f"[BOOT] Templates copied: {', '.join(copied)}")
    if skipped:
        print(f"[BOOT] Skipped (already exists): {', '.join(skipped)}")
    print()
    print("[BOOT] ⚡ Agent next steps:")
    print(f"  1. Open {workspace}/mission.md and fill in the project requirements under 'Mission Objective'")
    print(f"  2. Run: python3 {workspace}/scripts/harness_boot.py {workspace}")
    print(f"     After confirming output ✅ Workspace ready, start executing Step 1 in playbook.md")


def _init_progress(workspace: Path):
    p = workspace / "progress.md"
    if p.exists():
        return
    p.write_text("""# Progress Log | progress log

## Cumulative Statistics
| Metric | Value |
|--------|-------|
| Total Runs | `0` |
| Successes | `0` |
| Failures | `0` |

## Execution History
""", encoding="utf-8")


def _is_filled(path: Path) -> bool:
    if not path.exists():
        return False
    c = path.read_text(encoding="utf-8")
    return "[Fill in" not in c and "[Example:" not in c


def _read_heartbeat(workspace: Path) -> dict:
    hb = workspace / "heartbeat.md"
    if not hb.exists():
        return {"status": "no_heartbeat", "current_step": "Step 1",
                "iteration": "0", "consecutive_failures": 0, "total_runs": 0}
    c = hb.read_text(encoding="utf-8")

    def _g(pattern, default="unknown"):
        m = re.search(pattern, c)
        return m.group(1) if m else default

    fails_raw = _g(r"\| Consecutive Failures \| `(\d+)`", "0")
    runs_raw = _g(r"\| Total Executions \| `(\d+)`", "0")
    return {
        "status": _g(r"\| Current Status \| `(.+?)`", "idle"),
        "current_step": _g(r"\| Current Step \| `(.+?)`", "Step 1"),
        "iteration": _g(r"\| Current Iteration \| `(.+?)`", "0"),
        "consecutive_failures": int(fails_raw) if fails_raw.isdigit() else 0,
        "total_runs": int(runs_raw) if runs_raw.isdigit() else 0,
        "last_execution": _g(r"\| Last Execution Time \| `(.+?)`", "Not executed"),
    }


def _read_mission_name(workspace: Path) -> str:
    mp = workspace / "mission.md"
    if not mp.exists():
        return "[Undefined]"
    m = re.search(r"\*\*Name\*\*：`(.+?)`", mp.read_text(encoding="utf-8"))
    return m.group(1) if m else "[Not filled]"


def boot_report(workspace: Path) -> bool:
    issues = []

    # File integrity check
    for fname in REQUIRED_FILES:
        fp = workspace / fname
        if not fp.exists():
            issues.append(f"Missing file: {fname}")
        elif fname in USER_FILL_FILES and not _is_filled(fp):
            issues.append(f"File not filled (contains placeholders): {fname}")

    hb = _read_heartbeat(workspace)
    mission_name = _read_mission_name(workspace)
    ready = len(issues) == 0

    # ── Structured output (for Agent parsing) ──
    print("=" * 65)
    print("  OpenHarness For Codex | Boot Report")
    print(f"  Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 65)
    print(f"\n📋 Project: {mission_name}")
    print(f"📁 Workspace: {workspace}")
    print(f"\n── State Machine ──")
    print(f"  Current Status:     {hb['status']}")
    print(f"  Current Step:       {hb['current_step']}")
    print(f"  Current Iteration:  Round {hb['iteration']}")
    print(f"  Total Runs:         {hb['total_runs']}")
    print(f"  Consecutive Failures: {hb['consecutive_failures']}")
    print(f"  Last Execution:     {hb['last_execution']}")

    if issues:
        print(f"\n⚠️  Found {len(issues)} issues (Agent please resolve first):")
        for i in issues:
            print(f"  ✗ {i}")

    # Clear instructions for Agent's next actions
    print("\n── Agent Next Actions ──")
    if hb["status"] == "mission_complete":
        print("  🎉 Project completed! No further execution needed.")
    elif hb["status"] == "blocked":
        print("  🔒 Task is blocked, please intervene manually and reset status to idle.")
    elif hb["consecutive_failures"] >= 3:
        print("  🚨 3 consecutive failures, recommend manual inspection of logs/ before continuing.")
    elif not ready:
        print("  ✏️  Please resolve the above issues before proceeding.")
    else:
        step = hb["current_step"]
        print(f"  ▶ Workspace ready. Please continue executing {step} in playbook.md.")

    if ready:
        print("\n✅ Workspace ready, execution can begin.")
    else:
        print("\n❌ Workspace not ready, please resolve the above issues first.")
    print("=" * 65)
    return ready


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace")
    parser.add_argument("--init", action="store_true")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    if args.init:
        init_workspace(workspace)
    else:
        ready = boot_report(workspace)
        sys.exit(0 if ready else 1)


if __name__ == "__main__":
    main()