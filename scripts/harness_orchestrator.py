#!/usr/bin/env python3
"""
harness_orchestrator.py — OpenHarness For Codex Core Orchestrator

This is the brain of the entire OpenHarness For Codex. It:
  1. Reads project requirements from mission.md
  2. Calls the local Agent CLI (or any AI Agent) to perform development tasks
  3. Drives harness_service.py to start local services
  4. Calls harness_eval.py for external validation
  5. Feeds validation results back to Agent to drive the next iteration
  6. Records each iteration report and updates heartbeat/progress

Usage:
  python3 harness_orchestrator.py /workspace --setup          # Initialize heartbeat/progress
  python3 harness_orchestrator.py /workspace --run            # Execute a full development cycle
  python3 harness_orchestrator.py /workspace --run --loop 3  # Execute 3 consecutive iterations

Environment Requirements:
  - Local Agent CLI installed (`codex` command available)
  - Python 3.9+

Agent Call Convention:
  This script calls the `codex` command via subprocess and passes the prompt via stdin.
  If you use another Agent CLI (e.g., aider, cursor CLI),
  please modify the run_codex() function call accordingly.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()


# ─────────────────────────────────────────────
# Utility Functions
# ─────────────────────────────────────────────

def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def read_file(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def write_file(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def run_script(script_name: str, workspace: Path, extra_args: list = None) -> tuple[int, str]:
    """Run Harness sub-script, return (exit_code, stdout)"""
    cmd = [sys.executable, str(SCRIPT_DIR / script_name), str(workspace)]
    if extra_args:
        cmd += extra_args
    result = subprocess.run(cmd, capture_output=True, text=True)
    output = result.stdout + result.stderr
    return result.returncode, output


def run_codex(prompt: str, workspace: Path, timeout: int = 300) -> tuple[bool, str]:
    """
    Call the local Agent CLI to perform development tasks.

    Agent CLI invocation:
      codex --approval-mode full-auto -q "<prompt>"

    --approval-mode full-auto  lets Agent automatically perform all file operations without manual confirmation
    -q                         quiet mode, reduces interactive prompts

    If your Agent version does not support these parameters, please refer to:
      https://github.com/openai/codex
    and modify the cmd list below accordingly.
    """
    print(f"\n{'─'*60}")
    print(f"[AGENT] Calling Agent CLI")
    print(f"[AGENT] Working directory: {workspace / 'project_src'}")
    print(f"[AGENT] Prompt length: {len(prompt)} characters")
    print(f"{'─'*60}")

    # Write prompt to a temporary file to avoid command line length limits
    prompt_file = workspace / "logs" / "_codex_prompt.txt"
    prompt_file.parent.mkdir(exist_ok=True)
    write_file(prompt_file, prompt)

    # ── Call Agent ──
    # If your codex supports reading prompt from a file, use:
    #   cmd = ["codex", "--approval-mode", "full-auto", "--file", str(prompt_file)]
    # Otherwise, use stdin method:
    cmd = ["codex", "--approval-mode", "full-auto", "-q", prompt]

    try:
        result = subprocess.run(
            cmd,
            cwd=str(workspace / "project_src"),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = result.stdout + result.stderr
        success = result.returncode == 0

        # Save Agent output log
        log_path = workspace / "logs" / f"codex_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        write_file(log_path, f"=== PROMPT ===\n{prompt}\n\n=== OUTPUT ===\n{output}")

        print(f"[AGENT] Exit code: {result.returncode}")
        print(f"[AGENT] Output log: {log_path}")
        if not success:
            print(f"[AGENT] ⚠️ Agent returned non-zero exit code, continuing with validation")
        return success, output

    except FileNotFoundError:
        msg = "[AGENT] ❌ `codex` command not found! Please ensure Agent CLI is installed and in PATH."
        print(msg)
        return False, msg
    except subprocess.TimeoutExpired:
        msg = f"[AGENT] ❌ Execution timed out ({timeout} seconds)"
        print(msg)
        return False, msg
    except Exception as e:
        msg = f"[AGENT] ❌ Call exception: {e}"
        print(msg)
        return False, msg


# ─────────────────────────────────────────────
# Heartbeat / Progress Initialization
# ─────────────────────────────────────────────

def setup_workspace(workspace: Path):
    """Generate initial heartbeat.md and progress.md"""
    mission_name = "[Not specified]"
    mission_path = workspace / "mission.md"
    if mission_path.exists():
        m = re.search(r"\*\*Name\*\*：`(.+?)`", mission_path.read_text(encoding="utf-8"))
        if m:
            mission_name = m.group(1)

    heartbeat_content = f"""# Heartbeat | Heartbeat Status

## System Status
| Field | Value |
|------|-----|
| Mission Name | `{mission_name}` |
| Current Status | `idle` |
| Last Execution Time | `{now_str()}` |
| Last Execution Result | `Not executed` |
| Total Executions | `0` |
| Consecutive Failures | `0` |

## Current Progress
| Field | Value |
|------|-----|
| Current Step | `Step 1 (Requirement Analysis)` |
| Current Iteration | `0` |
| Completed Steps | `None` |
| Block Reason | `None` |

## Current Execution Summary
```
[Execution summary will appear after first run]
```

## Exception Records
| Time | Step | Exception Description | Handling Method |
|------|------|----------|----------|
| - | - | No exceptions | - |
"""

    progress_content = f"""# Progress Log | Progress Log

## Mission Overview
| Field | Value |
|------|-----|
| Mission Name | `{mission_name}` |
| Start Time | `{now_str()}` |
| Target Iterations | `3` |
| Current Iteration | `0` |

## Cumulative Statistics
| Metric | Value |
|------|-----|
| Total Executions | `0` |
| Success Count | `0` |
| Failure Count | `0` |

## Execution History
"""

    write_file(workspace / "heartbeat.md", heartbeat_content)
    write_file(workspace / "progress.md", progress_content)
    print(f"[SETUP] ✅ heartbeat.md and progress.md have been initialized")
    print(f"[SETUP] Please ensure mission.md is completed, then run:")
    print(f"  python3 harness_orchestrator.py {workspace} --run")


# ─────────────────────────────────────────────
# Prompt Builders
# ─────────────────────────────────────────────

def build_step1_prompt(workspace: Path) -> str:
    """Step 1: Requirement Analysis and Technical Solution Generation"""
    mission = read_file(workspace / "mission.md")
    return f"""You are a senior full-stack architect designing a technical solution for a new project.

Please carefully read the following project requirements document (mission.md), then complete the following tasks:

=== Project Requirements ===
{mission}
=== END ===

Please generate a tech_spec.md file in the current directory's parent reports/ subdirectory, containing:

1. **Technology Selection**: frontend framework, backend framework, database (if needed), third-party APIs
2. **Project Directory Structure**: list all files and directories to be created
3. **Core API Interface Definitions**: path, method, request parameters, response format for each interface
4. **Key Data Flows**: describe the main functional data flows in text
5. **Dependency List**: frontend package.json dependencies, backend requirements.txt dependencies

File path: ../reports/tech_spec.md

Please output the file content directly without extra explanation.
"""


def build_step2_prompt(workspace: Path) -> str:
    """Step 2: Initial Code Generation"""
    tech_spec = read_file(workspace / "reports" / "tech_spec.md")
    mission = read_file(workspace / "mission.md")
    return f"""You are a senior full-stack engineer. Based on the following technical solution, generate complete project code in the current directory (project_src).

=== Technical Solution ===
{tech_spec}
=== END ===

=== Project Requirements ===
{mission}
=== END ===

Requirements:
1. Create all necessary files and directories in the current directory (project_src)
2. Each file must contain complete, runnable code without TODOs or placeholders
3. Frontend code must include complete UI components and styles
4. Backend code must include complete API routes and business logic
5. If environment variables are needed, create a .env.example file
6. Create README.md with local startup instructions

Please create files directly without extra explanation.
"""


def build_step5_prompt(workspace: Path, eval_report: str, iteration: int) -> str:
    """Step 5: Iterative Fixes/Optimizations Based on Validation Results"""
    tech_spec = read_file(workspace / "reports" / "tech_spec.md")
    # Read the latest iteration report
    prev_report = ""
    prev_path = workspace / "reports" / f"iteration_{iteration-1}.md"
    if prev_path.exists():
        prev_report = read_file(prev_path)

    return f"""You are a senior full-stack engineer performing iteration {iteration} optimization on the project.

=== External Validation Report ===
{eval_report}
=== END ===

=== Previous Iteration Report ===
{prev_report if prev_report else "(First iteration, no previous report)"}
=== END ===

=== Technical Solution Reference ===
{tech_spec[:2000]}...
=== END ===

Please fix and optimize the code in the project_src directory based on the issues in the validation report:

1. **Priority Fixes**: all errors causing service startup failure or HTTP 500 errors
2. **Secondary Fixes**: validation items marked as ❌ in the report
3. **Optimizations**: if all checks pass, perform the following improvements:
   - Enhance UI visual effects and user experience
   - Add error handling and edge case handling
   - Optimize code structure and readability
   - Add appropriate loading states and user feedback

After modifications, write an iteration report in ../reports/iteration_{iteration}.md including:
- Files modified this round
- Issues fixed
- Optimizations made
- The last line must be: **Validation Conclusion: PASS** or **Validation Conclusion: FAIL (Reason: ...)**

Please modify files directly without extra explanation.
"""


# ─────────────────────────────────────────────
# Main Execution Loop
# ─────────────────────────────────────────────

def run_loop(workspace: Path, target_iterations: int):
    """Execute full development iteration loop"""

    print(f"\n{'='*65}")
    print(f"  OpenHarness For Codex — Starting Execution")
    print(f"  Target Iterations: {target_iterations}")
    print(f"  Time: {now_str()}")
    print(f"{'='*65}\n")

    # ── Step 0: Boot Check ──
    code, output = run_script("harness_boot.py", workspace)
    print(output)
    if code != 0:
        print("[ORCH] ❌ Workspace not ready, please initialize first")
        sys.exit(1)

    # Read current status
    hb_content = read_file(workspace / "heartbeat.md")
    status_m = re.search(r"\| Current Status \| `(.+?)`", hb_content)
    step_m = re.search(r"\| Current Step \| `(.+?)`", hb_content)
    iter_m = re.search(r"\| Current Iteration \| `(.+?)`", hb_content)

    current_status = status_m.group(1) if status_m else "idle"
    current_step = step_m.group(1) if step_m else "Step 1 (Requirement Analysis)"
    current_iteration = int(iter_m.group(1)) if iter_m and iter_m.group(1).isdigit() else 0

    if current_status == "mission_complete":
        print("[ORCH] 🎉 Project completed, no further execution needed")
        return
    if current_status == "blocked":
        print("[ORCH] 🔒 Task blocked, please intervene manually and rerun")
        return

    # ── Step 1: Requirement Analysis (only first time) ──
    if current_iteration == 0 and "Step 1" in current_step:
        print("\n[ORCH] ▶ Step 1: Requirement Analysis and Technical Solution Generation")
        run_script("harness_heartbeat.py", workspace, ["start"])

        prompt = build_step1_prompt(workspace)
        success, output = run_codex(prompt, workspace)

        if (workspace / "reports" / "tech_spec.md").exists():
            run_script("harness_heartbeat.py", workspace,
                       ["done", "--step", "Step 1", "--summary", "Technical solution generated"])
            print("[ORCH] ✅ Step 1 completed: tech_spec.md generated")
        else:
            run_script("harness_heartbeat.py", workspace,
                       ["fail", "--step", "Step 1", "--error", "tech_spec.md not generated"])
            print("[ORCH] ❌ Step 1 failed: tech_spec.md not generated, please check Agent output")
            return

        # ── Step 2: Initial Code Generation ──
        print("\n[ORCH] ▶ Step 2: Initial Code Generation")
        prompt = build_step2_prompt(workspace)
        success, output = run_codex(prompt, workspace)
        run_script("harness_heartbeat.py", workspace,
                   ["done", "--step", "Step 2", "--summary", "Initial code generated"])
        current_iteration = 1
        run_script("harness_heartbeat.py", workspace,
                   ["next_iteration", "--iteration", "1"])

    # ── Iteration Loop (Step 3 → Step 4 → Step 5 → Loop) ──
    while current_iteration <= target_iterations:
        print(f"\n{'─'*65}")
        print(f"[ORCH] 🔁 Starting iteration {current_iteration}")
        print(f"{'─'*65}")

        # Step 3: Start Service
        print("\n[ORCH] ▶ Step 3: Start Local Service")
        run_script("harness_heartbeat.py", workspace, ["start"])
        svc_code, svc_output = run_script("harness_service.py", workspace, ["start"])
        print(svc_output)

        # Extract URL and port from service state
        service_state_path = workspace / ".harness_service.json"
        service_url = "http://localhost:3000"
        service_port = 3000
        if service_state_path.exists():
            svc_state = json.loads(service_state_path.read_text(encoding="utf-8"))
            service_url = svc_state.get("url", service_url)
            service_port = svc_state.get("port", service_port)

        # Step 4: External Validation
        print(f"\n[ORCH] ▶ Step 4: External Validation (Service: {service_url})")
        time.sleep(3)  # Wait for service stabilization
        eval_code, eval_output = run_script(
            "harness_eval.py", workspace,
            ["--url", service_url, "--min-iterations", str(max(0, current_iteration - 1))]
        )
        print(eval_output)

        # Read validation report
        eval_report_path = workspace / "logs" / "eval_report.json"
        eval_report_text = eval_output
        if eval_report_path.exists():
            eval_data = json.loads(eval_report_path.read_text(encoding="utf-8"))
            grade = eval_data.get("summary", {}).get("grade", "F")
        else:
            grade = "F"

        print(f"[ORCH] Validation grade: {grade}")

        # Step 5: Iterative Fixes/Optimizations
        print(f"\n[ORCH] ▶ Step 5: Iteration {current_iteration} Fixes/Optimizations")
        prompt = build_step5_prompt(workspace, eval_report_text, current_iteration)
        success, codex_output = run_codex(prompt, workspace)

        # Stop service (for next restart)
        run_script("harness_service.py", workspace, ["stop"])

        # Record iteration completion
        run_script("harness_heartbeat.py", workspace,
                   ["done", "--step", f"Step 5 (Iteration {current_iteration})",
                    "--summary", f"Iteration {current_iteration} completed, validation grade: {grade}"])

        # Check if target reached
        if current_iteration >= target_iterations:
            # Final validation
            print(f"\n[ORCH] ▶ Final Validation (After iteration {current_iteration})")
            run_script("harness_service.py", workspace, ["start"])
            time.sleep(5)
            final_eval_code, final_eval_output = run_script(
                "harness_eval.py", workspace,
                ["--url", service_url, "--min-iterations", str(target_iterations)]
            )
            print(final_eval_output)
            run_script("harness_service.py", workspace, ["stop"])

            if final_eval_code == 0:
                print("\n[ORCH] 🎉 All iterations completed, validation passed! Starting packaging...")
                _package_deliverable(workspace)
                run_script("harness_heartbeat.py", workspace, ["mission_complete"])
            else:
                print(f"\n[ORCH] ⚠️ Completed {target_iterations} iterations, but final validation not fully passed")
                print("[ORCH] You may continue running --run --loop N for more iterations or check manually")
                run_script("harness_heartbeat.py", workspace,
                           ["done", "--step", "Final", "--summary", "Iterations completed but validation incomplete"])
            break

        # Proceed to next iteration
        current_iteration += 1
        run_script("harness_heartbeat.py", workspace,
                   ["next_iteration", "--iteration", str(current_iteration)])

    print(f"\n{'='*65}")
    print(f"  Execution finished | Time: {now_str()}")
    print(f"{'='*65}\n")


def _package_deliverable(workspace: Path):
    """Package the final deliverable"""
    deliverables_dir = workspace / "deliverables"
    deliverables_dir.mkdir(exist_ok=True)
    zip_name = f"final_project_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
    zip_path = deliverables_dir / zip_name

    import zipfile
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for src_file in (workspace / "project_src").rglob("*"):
            if src_file.is_file() and "node_modules" not in str(src_file) and "__pycache__" not in str(src_file):
                zf.write(src_file, src_file.relative_to(workspace))
        for report_file in (workspace / "reports").rglob("*.md"):
            zf.write(report_file, report_file.relative_to(workspace))

    print(f"[ORCH] 📦 Deliverable package generated: {zip_path}")


# ─────────────────────────────────────────────
# CLI Entry Point
# ─────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="OpenHarness For Codex Core Orchestrator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Initialize workspace
  python3 harness_orchestrator.py /my/workspace --setup

  # Run a full development cycle (3 iterations)
  python3 harness_orchestrator.py /my/workspace --run

  # Run 5 iterations
  python3 harness_orchestrator.py /my/workspace --run --loop 5
        """
    )
    parser.add_argument("workspace", help="Path to workspace directory")
    parser.add_argument("--setup", action="store_true", help="Initialize heartbeat/progress files")
    parser.add_argument("--run", action="store_true", help="Execute development loop")
    parser.add_argument("--loop", type=int, default=3, help="Target iteration count (default 3)")
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()

    if args.setup:
        setup_workspace(workspace)
    elif args.run:
        run_loop(workspace, args.loop)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()