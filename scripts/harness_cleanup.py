```python
#!/usr/bin/env python3
"""
harness_cleanup.py — Entropy control script

Functions:
  1. Compress old execution records in progress.md exceeding N entries
  2. Clean up expired log files
  3. Archive old iteration reports

Usage:
  python3 harness_cleanup.py /workspace [--max-runs 50]
"""

import argparse
import re
import shutil
from datetime import datetime
from pathlib import Path


def compress_progress(workspace: Path, max_runs: int):
    p = workspace / "progress.md"
    if not p.exists():
        return
    content = p.read_text(encoding="utf-8")
    runs = re.findall(r"(### Run #\d+.*?)(?=### Run #|\Z)", content, re.DOTALL)
    if len(runs) <= max_runs:
        print(f"[CLEANUP] Execution records {len(runs)} entries, not exceeding threshold {max_runs}")
        return
    archive_dir = workspace / "logs" / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive_path = archive_dir / f"progress_archive_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    old_runs = runs[:-max_runs]
    archive_path.write_text(
        f"# Progress Archive\n> Archive time: {datetime.now().isoformat()}\n\n" + "".join(old_runs),
        encoding="utf-8"
    )
    new_content = re.sub(r"(### Run #\d+.*?)(?=### Run #|\Z)", "", content, flags=re.DOTALL)
    new_content += "\n" + "".join(runs[-max_runs:])
    p.write_text(new_content, encoding="utf-8")
    print(f"[CLEANUP] Archived {len(old_runs)} old records → {archive_path}")


def clean_old_logs(workspace: Path, keep_days: int = 7):
    logs_dir = workspace / "logs"
    if not logs_dir.exists():
        return
    now = datetime.now().timestamp()
    cutoff = now - keep_days * 86400
    removed = [f for f in logs_dir.glob("*.log") if f.stat().st_mtime < cutoff]
    for f in removed:
        f.unlink()
    if removed:
        print(f"[CLEANUP] Deleted {len(removed)} expired logs")


def archive_old_reports(workspace: Path, keep_latest: int = 10):
    reports_dir = workspace / "reports"
    if not reports_dir.exists():
        return
    iter_reports = sorted(reports_dir.glob("iteration_*.md"))
    if len(iter_reports) <= keep_latest:
        return
    archive_dir = workspace / "logs" / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    for r in iter_reports[:-keep_latest]:
        shutil.move(str(r), str(archive_dir / r.name))
    print(f"[CLEANUP] Archived {len(iter_reports) - keep_latest} old iteration reports")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("workspace")
    p.add_argument("--max-runs", type=int, default=50)
    p.add_argument("--keep-days", type=int, default=7)
    p.add_argument("--keep-reports", type=int, default=10)
    args = p.parse_args()
    workspace = Path(args.workspace).resolve()
    print(f"[CLEANUP] Starting entropy control: {workspace}")
    compress_progress(workspace, args.max_runs)
    clean_old_logs(workspace, args.keep_days)
    archive_old_reports(workspace, args.keep_reports)
    print("[CLEANUP] Completed")


if __name__ == "__main__":
    main()
```