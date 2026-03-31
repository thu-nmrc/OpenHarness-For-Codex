#!/usr/bin/env python3
"""
harness_heartbeat.py — State Machine Management

For Agent to call at each key node, updating the status fields in heartbeat.md.

Usage:
  python3 harness_heartbeat.py /workspace start
  python3 harness_heartbeat.py /workspace done --step "Step 2" --summary "Code generated"
  python3 harness_heartbeat.py /workspace fail --step "Step 3" --error "Port occupied"
  python3 harness_heartbeat.py /workspace next_iteration --iteration 2
  python3 harness_heartbeat.py /workspace blocked --reason "3 consecutive compilation failures"
  python3 harness_heartbeat.py /workspace mission_complete
"""

import argparse
import re
from datetime import datetime
from pathlib import Path


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _write(path: Path, content: str):
    path.write_text(content, encoding="utf-8")


def _set(content: str, field: str, value: str) -> str:
    pattern = rf"(\| {re.escape(field)} \| )`[^`]*`"
    new, n = re.subn(pattern, rf"\1`{value}`", content)
    if n == 0:
        print(f"[HB WARN] Field not found, unable to update: {field}")
    return new


def _append_progress(workspace: Path, result: str, step: str, summary: str):
    pp = workspace / "progress.md"
    content = _read(pp)

    runs = re.findall(r"### Run #(\d+)", content)
    run_num = (int(runs[-1]) + 1) if runs else 1

    # Update statistics
    def _inc(pattern, content):
        m = re.search(pattern, content)
        val = int(m.group(1)) + 1 if m else 1
        return re.sub(pattern, lambda x: x.group(0).replace(m.group(1), str(val)), content)

    content = _inc(r"\| Total Runs \| `(\d+)`", content)
    if result == "Success":
        content = _inc(r"\| Success Count \| `(\d+)`", content)
    else:
        content = _inc(r"\| Failure Count \| `(\d+)`", content)

    record = f"\n### Run #{run_num:03d} — {now_str()}\n| Step | `{step}` |\n| Result | `{result}` |\n| Summary | `{summary}` |\n\n---\n"
    content = content.replace("## Execution History\n", "## Execution History\n" + record)
    _write(pp, content)


def cmd_start(ws, args):
    hb = ws / "heartbeat.md"
    c = _read(hb)
    c = _set(c, "Current Status", "running")
    c = _set(c, "Last Execution Time", now_str())
    m = re.search(r"\| Total Runs \| `(\d+)`", c)
    total = int(m.group(1)) + 1 if m else 1
    c = _set(c, "Total Runs", str(total))
    _write(hb, c)
    print(f"[HB] ▶ Status → running | {now_str()}")


def cmd_done(ws, args):
    hb = ws / "heartbeat.md"
    c = _read(hb)
    c = _set(c, "Current Status", "completed")
    c = _set(c, "Consecutive Failures", "0")
    if args.step:
        c = _set(c, "Current Step", args.step)
    _write(hb, c)
    _append_progress(ws, "Success", args.step or "unknown", args.summary or "")
    print(f"[HB] ✅ Status → completed | Step: {args.step}")


def cmd_fail(ws, args):
    hb = ws / "heartbeat.md"
    c = _read(hb)
    m = re.search(r"\| Consecutive Failures \| `(\d+)`", c)
    fails = int(m.group(1)) + 1 if m else 1
    c = _set(c, "Current Status", "failed")
    c = _set(c, "Consecutive Failures", str(fails))
    # Append error record
    new_row = f"| {now_str()} | {args.step or 'unknown'} | {args.error or ''} | Pending Fix |"
    c = c.replace("| - | - | No errors | - |", new_row, 1)
    _write(hb, c)
    _append_progress(ws, "Failure", args.step or "unknown", args.error or "")
    print(f"[HB] ❌ Status → failed | Consecutive Failures: {fails} | Error: {args.error}")
    if fails >= 3:
        c = _set(c, "Current Status", "blocked")
        _write(hb, c)
        print("[HB] 🚨 3 consecutive failures → Automatically marked as blocked, please Agent intervene manually")


def cmd_next_iteration(ws, args):
    hb = ws / "heartbeat.md"
    c = _read(hb)
    c = _set(c, "Current Iteration", str(args.iteration))
    c = _set(c, "Current Step", "Step 3")
    c = _set(c, "Current Status", "idle")
    c = _set(c, "Consecutive Failures", "0")
    _write(hb, c)
    print(f"[HB] 🔁 Entering iteration {args.iteration}, step reset to Step 3")


def cmd_blocked(ws, args):
    hb = ws / "heartbeat.md"
    c = _read(hb)
    c = _set(c, "Current Status", "blocked")
    c = _set(c, "Block Reason", args.reason or "Not specified")
    _write(hb, c)
    print(f"[HB] 🔒 Status → blocked | Reason: {args.reason}")


def cmd_mission_complete(ws, args):
    hb = ws / "heartbeat.md"
    c = _read(hb)
    c = _set(c, "Current Status", "mission_complete")
    _write(hb, c)
    print("[HB] 🎉 Status → mission_complete | Project development completed!")


def main():
    p = argparse.ArgumentParser(description="OpenHarness For Codex State Machine")
    p.add_argument("workspace")
    sub = p.add_subparsers(dest="command")

    sub.add_parser("start")

    pd = sub.add_parser("done")
    pd.add_argument("--step", default="")
    pd.add_argument("--summary", default="")

    pf = sub.add_parser("fail")
    pf.add_argument("--step", default="")
    pf.add_argument("--error", default="")

    pi = sub.add_parser("next_iteration")
    pi.add_argument("--iteration", type=int, default=1)

    pb = sub.add_parser("blocked")
    pb.add_argument("--reason", default="")

    sub.add_parser("mission_complete")

    args = p.parse_args()
    ws = Path(args.workspace).resolve()

    dispatch = {
        "start": cmd_start, "done": cmd_done, "fail": cmd_fail,
        "next_iteration": cmd_next_iteration, "blocked": cmd_blocked,
        "mission_complete": cmd_mission_complete,
    }
    if args.command in dispatch:
        dispatch[args.command](ws, args)
    else:
        p.print_help()


if __name__ == "__main__":
    main()