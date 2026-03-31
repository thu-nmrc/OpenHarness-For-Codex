#!/usr/bin/env python3
"""
harness_eval.py — External Evaluator

Called by Agent after each iteration to perform objective multi-dimensional validation.
Validation results are output as structured JSON, while printing an Agent-friendly summary report.

Usage:
  python3 harness_eval.py /workspace
  python3 harness_eval.py /workspace --url http://localhost:5173
  python3 harness_eval.py /workspace --iteration 2

Outputs:
  - Terminal: Human-readable validation summary
  - logs/eval_report.json: Structured validation results (for Agent parsing)
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ─── Individual Check Functions ─────────────────────────────────────────────

def check_code_files(workspace: Path) -> dict:
    src = workspace / "project_src"
    if not src.exists():
        return {"name": "Code File Integrity", "pass": False,
                "detail": "project_src directory does not exist",
                "fix_hint": "Have Agent generate project code under the project_src/ directory"}

    code_exts = {".py", ".js", ".ts", ".tsx", ".jsx", ".html", ".css", ".json"}
    files = [f for f in src.rglob("*")
             if f.is_file() and f.suffix in code_exts
             and "node_modules" not in str(f) and "__pycache__" not in str(f)]

    if not files:
        return {"name": "Code File Integrity", "pass": False,
                "detail": "project_src directory is empty, no code files found",
                "fix_hint": "Have Agent generate complete project code including frontend and backend files"}

    empty = [f.name for f in files if f.stat().st_size == 0]
    if empty:
        return {"name": "Code File Integrity", "pass": False,
                "detail": f"Empty files found: {', '.join(empty[:5])}",
                "fix_hint": f"Have Agent fill in the contents of the following empty files: {', '.join(empty[:5])}"}

    return {"name": "Code File Integrity", "pass": True,
            "detail": f"Total {len(files)} code files, all non-empty", "fix_hint": None}


def check_service_alive(url: str) -> dict:
    if not url:
        return {"name": "Service Alive (HTTP Probe)", "pass": False,
                "detail": "Service URL not provided",
                "fix_hint": "Start the service first by running harness_service.py start"}
    try:
        with urllib.request.urlopen(url, timeout=8) as resp:
            code = resp.status
            if code < 500:
                return {"name": "Service Alive (HTTP Probe)", "pass": True,
                        "detail": f"HTTP {code} — Service responded normally: {url}", "fix_hint": None}
            return {"name": "Service Alive (HTTP Probe)", "pass": False,
                    "detail": f"HTTP {code} — Service returned 5xx error",
                    "fix_hint": "Check logs/service.log for server errors and have Agent fix them"}
    except urllib.error.HTTPError as e:
        if e.code < 500:
            return {"name": "Service Alive (HTTP Probe)", "pass": True,
                    "detail": f"HTTP {e.code} — Service responded normally (non-5xx)", "fix_hint": None}
        return {"name": "Service Alive (HTTP Probe)", "pass": False,
                "detail": f"HTTP {e.code} error",
                "fix_hint": "Check logs/service.log for error details"}
    except Exception as e:
        return {"name": "Service Alive (HTTP Probe)", "pass": False,
                "detail": f"Connection failed: {type(e).__name__}: {e}",
                "fix_hint": "Service may not be started or port is incorrect, run harness_service.py status to check"}


def check_service_log(workspace: Path) -> dict:
    log_file = workspace / "logs" / "service.log"
    if not log_file.exists():
        return {"name": "Service Log Check", "pass": True,
                "detail": "Log file does not exist (service may not have started)", "fix_hint": None}

    content = log_file.read_text(encoding="utf-8", errors="ignore")
    fatal_patterns = [
        ("SyntaxError", "Python syntax error"),
        ("ModuleNotFoundError", "Missing Python dependency"),
        ("ImportError", "Python import error"),
        ("Error: Cannot find module", "Missing Node.js dependency"),
        ("EADDRINUSE", "Port already in use"),
        ("Traceback (most recent call last)", "Python runtime exception"),
        ("Failed to compile", "Frontend compilation failure"),
    ]

    found = []
    for pattern, desc in fatal_patterns:
        if pattern in content:
            lines = content.split("\n")
            for i, line in enumerate(lines):
                if pattern in line:
                    context = "\n".join(lines[max(0, i - 1):min(len(lines), i + 6)])
                    found.append({"pattern": pattern, "desc": desc, "context": context})
                    break

    if found:
        errors_summary = "; ".join(f["desc"] for f in found)
        fix_contexts = "\n---\n".join(f["context"] for f in found[:3])
        return {"name": "Service Log Check", "pass": False,
                "detail": f"Found {len(found)} critical errors: {errors_summary}",
                "fix_hint": f"Provide the following error information to Agent for fixing:\n{fix_contexts}",
                "error_contexts": [f["context"] for f in found]}

    return {"name": "Service Log Check", "pass": True,
            "detail": "No critical errors in logs", "fix_hint": None}


def check_iteration_report(workspace: Path, iteration: int) -> dict:
    if iteration <= 0:
        return {"name": "Iteration Report Check", "pass": True,
                "detail": "First iteration, no iteration report check needed", "fix_hint": None}

    report = workspace / "reports" / f"iteration_{iteration}.md"
    if not report.exists():
        return {"name": "Iteration Report Check", "pass": False,
                "detail": f"iteration_{iteration}.md does not exist",
                "fix_hint": "Agent should write the iteration report to reports/iteration_N.md after validation"}

    content = report.read_text(encoding="utf-8")
    if "PASS" not in content and "FAIL" not in content:
        return {"name": "Iteration Report Check", "pass": False,
                "detail": f"iteration_{iteration}.md exists but lacks PASS/FAIL conclusion",
                "fix_hint": "Agent should include 'Validation Conclusion: PASS' or 'Validation Conclusion: FAIL' as the last line of the iteration report"}

    conclusion = "PASS" if "PASS" in content else "FAIL"
    return {"name": "Iteration Report Check", "pass": True,
            "detail": f"iteration_{iteration}.md exists, conclusion: {conclusion}", "fix_hint": None}


def check_heartbeat(workspace: Path) -> dict:
    hb = workspace / "heartbeat.md"
    if not hb.exists():
        return {"name": "State Machine Health Check", "pass": False,
                "detail": "heartbeat.md does not exist",
                "fix_hint": "Run harness_boot.py --init to initialize the workspace"}

    content = hb.read_text(encoding="utf-8")
    status_m = re.search(r"\| Current Status \| `(.+?)`", content)
    fails_m = re.search(r"\| Consecutive Failures \| `(\d+)`", content)
    status = status_m.group(1) if status_m else "unknown"
    fails = int(fails_m.group(1)) if fails_m and fails_m.group(1).isdigit() else 0

    if status == "blocked":
        return {"name": "State Machine Health Check", "pass": False,
                "detail": f"Status is blocked, consecutive failures {fails}",
                "fix_hint": "Manually check logs/ directory, fix root cause and change heartbeat.md status back to idle"}
    if fails >= 3:
        return {"name": "State Machine Health Check", "pass": False,
                "detail": f"Consecutive failures {fails}, about to trigger blocked",
                "fix_hint": "Agent needs to change repair strategy, avoid repeating the same prompt"}

    return {"name": "State Machine Health Check", "pass": True,
            "detail": f"Status: {status}, consecutive failures: {fails}", "fix_hint": None}


# ─── Overall Grading ─────────────────────────────────────────────────

def compute_grade(checks: list) -> str:
    must_names = {"Code File Integrity", "Service Alive (HTTP Probe)", "Service Log Check", "State Machine Health Check"}
    must_pass = [c for c in checks if c["name"] in must_names]
    all_pass = all(c["pass"] for c in checks)
    must_all_pass = all(c["pass"] for c in must_pass)
    if all_pass:
        return "A"
    elif must_all_pass:
        return "B"
    elif sum(1 for c in must_pass if not c["pass"]) <= 1:
        return "C"
    else:
        return "F"


GRADE_ACTIONS = {
    "A": "All checks passed! If target iteration count is reached, package for delivery; otherwise, proceed with feature enhancement iterations.",
    "B": "Necessary checks passed with minor issues. Proceed to next iteration with optimization suggestions included in the prompt.",
    "C": "Some necessary checks failed. Immediately enter repair iteration, prompt must include fix_hint content.",
    "F": "Multiple necessary checks failed. Check for fundamental issues (missing dependencies, port conflicts), consider manual intervention.",
}


def run_eval(workspace: Path, url: str, iteration: int) -> dict:
    print(f"\n{'='*65}")
    print(f"  OpenHarness For Codex | External Evaluation Report")
    print(f"  Time: {now_str()} | Iteration: {iteration}")
    print(f"{'='*65}")

    checks = [
        check_code_files(workspace),
        check_service_alive(url),
        check_service_log(workspace),
        check_iteration_report(workspace, iteration),
        check_heartbeat(workspace),
    ]

    passed = sum(1 for c in checks if c["pass"])
    total = len(checks)
    grade = compute_grade(checks)

    print(f"\n── Check Results ({passed}/{total} passed) ──")
    for c in checks:
        icon = "✅" if c["pass"] else "❌"
        print(f"  {icon} {c['name']}")
        print(f"     → {c['detail']}")
        if not c["pass"] and c.get("fix_hint"):
            hint = c["fix_hint"]
            if len(hint) > 300:
                hint = hint[:300] + "...[see eval_report.json for details]"
            print(f"     💡 Fix Suggestion: {hint}")

    print(f"\n── Overall Grade: {grade} ──")
    print(f"  {GRADE_ACTIONS[grade]}")

    failed_checks = [c for c in checks if not c["pass"]]
    print(f"\n── Agent Next Steps ──")
    if grade == "A":
        print("  1. Write validation conclusion to reports/iteration_N.md (Conclusion: PASS)")
        print("  2. Run harness_heartbeat.py done to mark completion")
        print("  3. Check if target iteration count is reached to decide on further optimization or packaging for delivery")
    else:
        print("  1. Write validation conclusion to reports/iteration_N.md (Conclusion: FAIL, reason: ...)")
        print("  2. Run harness_heartbeat.py fail --error '...' to record failure")
        print("  3. Construct repair prompt focusing on the following issues:")
        for c in failed_checks:
            if c.get("fix_hint"):
                print(f"     - [{c['name']}] {c['fix_hint'][:150]}")
        print("  4. Call Codex to perform repair, then rerun harness_service.py start")

    print(f"\n{'='*65}\n")

    report = {
        "timestamp": now_str(),
        "iteration": iteration,
        "service_url": url,
        "summary": {"passed": passed, "total": total, "grade": grade,
                    "action": GRADE_ACTIONS[grade]},
        "checks": checks,
        "failed_checks": failed_checks,
    }
    log_dir = workspace / "logs"
    log_dir.mkdir(exist_ok=True)
    report_path = log_dir / "eval_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[EVAL] Full report saved: {report_path}")
    return report


def main():
    p = argparse.ArgumentParser(description="OpenHarness For Codex External Evaluator")
    p.add_argument("workspace")
    p.add_argument("--url", default="", help="Service URL (default read from .harness_service.json)")
    p.add_argument("--iteration", type=int, default=0)
    args = p.parse_args()
    workspace = Path(args.workspace).resolve()

    url = args.url
    if not url:
        state_file = workspace / ".harness_service.json"
        if state_file.exists():
            state = json.loads(state_file.read_text(encoding="utf-8"))
            url = state.get("url", "")

    report = run_eval(workspace, url, args.iteration)
    grade = report["summary"]["grade"]
    sys.exit(0 if grade in ("A", "B") else 1)


if __name__ == "__main__":
    main()
