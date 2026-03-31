# Architecture | Framework Architecture Description

## Role Division (The Most Important Design Decision)

This framework splits the AI development process into **two clearly defined roles**:

| Role | Executor | Responsibilities | Prohibited Actions |
|------|----------|------------------|-------------------|
| **Requester + Verifier** | Agent | Read requirements, design solutions, write documentation, construct Prompts, start/stop services, check logs, evaluate quality, drive iterations | Directly write business code |
| **Executor (Hands)** | Codex CLI | Write code, modify code, refactor code based on Prompts | Modify framework state files (heartbeat.md, etc.) |

This division is the core of the entire framework. The value of the Agent lies in **judgment**, not typing speed.

---

## Six Components Mapping (Principles of Harness Engineering)

| Harness Engineering Load-Bearing Component | Framework Implementation |
|--------------------------------------------|--------------------------|
| Machine-verifiable completion contract | `mission.md` contract table + `eval_criteria.md` |
| Maintainable knowledge as system of record | `playbook.md` (execution knowledge) + `progress.md` (historical knowledge) |
| Provide Agent with senses and limbs | `harness_service.py` (start/stop services) + `harness_eval.py` (HTTP health check) |
| Solve long-term memory loss | `heartbeat.md` (current state) + `progress.md` (historical trajectory) |
| External verification as feedback loop | Independent verification by `harness_eval.py`, results fed back to Agent then to Codex |
| Sandbox constraints and entropy control | Boundary constraints in `mission.md` + `harness_cleanup.py` |

---

## State Machine

```
idle
 ↓ (Agent starts execution)
running (Step 1: Requirement analysis → write tech_spec.md)
 ↓
running (Step 2: Construct Prompt → invoke Codex to generate code)
 ↓
running (Step 3: harness_service.py install + start)  ←──────────┐
 ↓                                                                │
running (Step 4: harness_eval.py → Agent subjective judgment → write report)    │
 ↓                                                                │
running (Step 5: Construct repair Prompt → invoke Codex to fix)               │
 ↓                                                                │
completed ──→ [iteration < target] ──────────────────────────────────────┘
 ↓ [iteration = target and PASS]
mission_complete → package delivery

Any step fails 3 times consecutively → blocked (awaiting manual intervention)
```

---

## File Responsibilities

| File | Written By | Read By | Responsibility |
|------|------------|---------|----------------|
| `mission.md` | User | Agent | Project goals and acceptance criteria (read-only) |
| `playbook.md` | Framework template | Agent | Execution step definitions |
| `heartbeat.md` | `harness_heartbeat.py` | Agent | Cross-session state recovery |
| `progress.md` | `harness_heartbeat.py` | User/Agent | Historical execution records |
| `eval_criteria.md` | Framework template | Agent + `harness_eval.py` | Verification criteria definitions |
| `reports/tech_spec.md` | **Agent** | Agent (referenced when constructing Prompts) | Technical solution document |
| `reports/iteration_N.md` | **Agent** | Agent (referenced for next round Prompt) | Iteration report per round |
| `logs/eval_report.json` | `harness_eval.py` | Agent | Structured verification results |
| `logs/service.log` | `harness_service.py` | Agent (extract errors to feed Codex) | Service runtime logs |
| `logs/codex_prompt_iterN.txt` | **Agent** | Codex CLI | Prompt used for each Codex execution |
| `.harness_service.json` | `harness_service.py` | `harness_eval.py` | Service status (PID/port) |
| `project_src/` | **Codex CLI** | `harness_service.py` | Project source code |

---

## Codex Invocation Convention

Agent calls the local Codex CLI via terminal:
```bash
cd /workspace/project_src
codex --approval-mode full-auto "$(cat /workspace/logs/codex_prompt_iterN.txt)"
```
- `--approval-mode full-auto`: allows Codex to automatically perform all file operations without manual confirmation
- Working directory is set to `project_src/` so Codex operates within the project directory
- Each invocation’s Prompt is saved in `logs/codex_prompt_iterN.txt` for traceability