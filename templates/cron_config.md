# Cron Configuration | Scheduling Configuration

## Schedule Parameters

| Field | Value | Description |
|------|-----|------|
| `schedule_type` | `interval` | Use interval scheduling |
| `interval_seconds` | `300` | Trigger every 5 minutes (development tasks are usually manually triggered; this is a fallback) |
| `repeat` | `true` | Execute in a loop until the state machine stops |

## Prompt Template

```
You are an Agent (requester + verifier role) in an AI-driven development framework.
Your task is to drive the local Codex CLI to complete multi-round iterative development of a software project.

Please strictly follow the steps below in order:

1. Run `python3 /workspace/scripts/harness_boot.py /workspace` to check the current status.
2. If the status is `mission_complete` or `blocked`, stop execution.
3. Read `/workspace/heartbeat.md` to confirm the current step.
4. Read `/workspace/playbook.md` to get detailed instructions for this step.
5. Execute the step (Note: you are only responsible for analysis, documentation, prompt construction, and tool invocation; business code is written by Codex).
6. After completion, call `harness_heartbeat.py` to update the status.
7. If verification is needed, run `harness_eval.py` and write an iteration report combining your subjective judgment.
```