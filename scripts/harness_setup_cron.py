#!/usr/bin/env python3
"""
harness_setup_cron.py — Scheduler Configuration Reader

Functionality:
  Reads cron_config.md and outputs parameters directly usable by the schedule tool.

Usage:
  python3 harness_setup_cron.py /path/to/workspace
"""

import argparse
import re
from pathlib import Path


def parse_cron_config(workspace: Path) -> dict:
    config_path = workspace / "cron_config.md"
    if not config_path.exists():
        return {}
    content = config_path.read_text(encoding="utf-8")

    def _field(name):
        m = re.search(rf"\| `{re.escape(name)}` \| (.+?) \|", content)
        return m.group(1).strip() if m else None

    schedule_type = _field("schedule_type") or "interval"
    interval = _field("interval_seconds") or "300"
    repeat = _field("repeat") or "true"

    prompt_m = re.search(r"```\n(.*?)```", content, re.DOTALL)
    prompt = prompt_m.group(1).strip() if prompt_m else ""

    return {
        "type": schedule_type,
        "interval": int(interval),
        "repeat": repeat.lower() == "true",
        "prompt": prompt,
    }


def main():
    parser = argparse.ArgumentParser(description="Read Agent scheduler configuration")
    parser.add_argument("workspace", help="Path to workspace directory")
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()

    config = parse_cron_config(workspace)
    print("=== Agent Scheduler Configuration ===")
    for k, v in config.items():
        if k != "prompt":
            print(f"  {k}: {v}")
    print(f"\n  prompt:\n{config.get('prompt', '')}")


if __name__ == "__main__":
    main()