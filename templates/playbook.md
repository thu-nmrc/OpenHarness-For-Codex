# Playbook | Agent Execution Script

> This document is the complete operation manual for Agent (Requester + Verifier).  
> You (Agent) are the brain, Codex is the hand. You are responsible for thinking, judging, and directing; Codex is responsible for writing code.

---

## Step 1: In-depth Requirement Analysis & Technical Solution Design

**What you (Agent) need to do**:

1. Read the project goals and completion contract in `mission.md`.
2. Independently devise a technical solution without consulting the user, making decisions directly on:
   - Frontend framework (React / Vue / pure HTML)
   - Backend framework (FastAPI / Flask / Express / no backend)
   - Whether a database is needed (SQLite / none)
   - Third-party APIs (if needed)
   - Complete directory structure (precise to each filename)
   - Core API interface definitions (paths, methods, request/response formats)
3. Write the complete technical solution into `reports/tech_spec.md`.

**Completion criteria**: `reports/tech_spec.md` exists and contains complete content (including directory structure and API definitions).

**Failure handling**: If the requirements in `mission.md` are insufficient to make technical decisions, record the missing information as a to-do item in `heartbeat.md`, mark as `blocked`, and wait for user supplementation.

---

## Step 2: Build Initial Codex Prompt and Drive Code Generation

**What you (Agent) need to do**:

1. Based on `reports/tech_spec.md`, construct an **extremely precise** Codex Prompt including:
   - Complete directory structure (so Codex knows which files to create)
   - Specific implementation requirements for each core file (no vague descriptions)
   - Dependency version numbers (to avoid Codex using outdated APIs)
   - If the project requires API keys, explicitly specify the `.env` file format in the Prompt
2. Write the Prompt to `logs/codex_prompt_iter0.txt`.
3. Invoke Codex in the terminal:
   ```bash
   cd /workspace/project_src
   codex --approval-mode full-auto "$(cat /workspace/logs/codex_prompt_iter0.txt)"
   ```
4. Wait for Codex to complete, then check if code files have been generated under the `project_src/` directory.

**Completion criteria**: Code files exist under `project_src/`, and key files (such as `package.json` or `requirements.txt`) have been generated.

**Failure handling**: If Codex generates no files, check Codex’s error output, revise the Prompt, and retry (up to 3 times).

---

## Step 3: Install Dependencies & Initial Service Startup

**What you (Agent) need to do**:

1. Run the service script, which will automatically detect the project type and install dependencies:
   ```bash
   python3 /workspace/scripts/harness_service.py /workspace install
   ```
2. Check the installation log `logs/install.log` to confirm no errors occurred.
3. Start the local service:
   ```bash
   python3 /workspace/scripts/harness_service.py /workspace start
   ```
4. The script will automatically probe the service and output the service URL (e.g., `http://localhost:5173`).

**Completion criteria**: Terminal outputs `✅ Service is ready: http://localhost:XXXX`.

**Failure handling**:
- Dependency installation failure → Read `logs/install.log`, extract error information, construct a fix Prompt for Codex (e.g., modify version numbers in `requirements.txt`), then retry.
- Service startup failure → Read `logs/service.log`, extract Traceback or Error, proceed to Step 5 for repair.

---

## Step 4: External Verification (Your Core Work as Verifier)

**What you (Agent) need to do**:

1. Run the external verifier:
   ```bash
   python3 /workspace/scripts/harness_eval.py /workspace
   ```
2. Read the verification report `logs/eval_report.json`, **analyze each check result item by item**.
3. As the verifier, you must additionally perform the following subjective judgments (which the eval script cannot do):
   - Open a browser to visit the service URL, take screenshots or describe the page state
   - Check whether core functionalities meet the requirements described in `mission.md`
   - Judge whether the UI is reasonable (layout clarity, button clickability)
4. Combine the objective verification report and your subjective judgment to write an iteration report to `reports/iteration_N.md`:
   ```markdown
   # Iteration N Report
   ## Objective Verification Results
   [Paste key data from the eval report]
   ## Subjective Verification Results
   [Your browser observations and functional test conclusions]
   ## Issues Found
   [List all issues needing fixes or improvements, prioritized]
   ## Verification Conclusion: PASS / FAIL
   ```

**Completion criteria**: `reports/iteration_N.md` is generated and contains a clear PASS or FAIL conclusion.

---

## Step 5: Build Iteration Fix Prompt and Drive Codex Modifications

**What you (Agent) need to do**:

1. Read the issue list from `reports/iteration_N.md`.
2. Read specific error information (Traceback, Error, etc.) from `logs/service.log`.
3. Construct a **precise fix Prompt** that must include:
   - Specific error information (directly paste log content)
   - File paths that need modification
   - Expected fix direction (do not let Codex guess)
   - If it is an optimization request, describe the desired final effect
4. Write the Prompt to `logs/codex_prompt_iterN.txt`.
5. Invoke Codex to perform the fix:
   ```bash
   cd /workspace/project_src
   codex --approval-mode full-auto "$(cat /workspace/logs/codex_prompt_iterN.txt)"
   ```
6. Stop the old service, then return to Step 3 → Step 4 loop.

**Completion criteria**: Codex completes modifications and code files are updated.

---

## Step 6: Loop Control and Final Delivery

**What you (Agent) need to do**:

1. Check whether the current iteration count has reached the target specified in `mission.md` (e.g., 3 iterations).
2. If not reached, and the last iteration verification is PASS, you may end early (quality over quantity).
3. If the target iteration count is reached and the last verification is PASS, run the packaging script:
   ```bash
   python3 /workspace/scripts/harness_service.py /workspace stop
   python3 /workspace/scripts/harness_cleanup.py /workspace
   cd /workspace && zip -r deliverables/final_project.zip project_src/ reports/
   ```
4. Mark the task as complete:
   ```bash
   python3 /workspace/scripts/harness_heartbeat.py /workspace mission_complete
   ```

---

## Step Dependency Diagram

```
Step 1 (Requirement Analysis) → Step 2 (Code Generation) → Step 3 (Service Startup)
                                                  ↓
                                             Step 4 (External Verification) ← Your Subjective Judgment
                                                  ↓
                                             Step 5 (Iteration Fix)
                                                  ↓
                                    ┌─── Step 6 (Loop Control) ───┐
                                    │   [Target iterations not reached] │
                                    └────────────→ Step 3 ←─────────┘
                                         [Target reached & PASS]
                                                  ↓
                                             Package Delivery → mission_complete
```