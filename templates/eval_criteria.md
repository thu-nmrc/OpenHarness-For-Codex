# Evaluation Criteria | Validation Criteria

> This document defines the objective check items of harness_eval.py, as well as the subjective verification dimensions for Agent.

## Objective Check Items (automatically executed by harness_eval.py)

| No. | Check Item | Passing Condition | Mandatory/Optional |
|------|------------|-------------------|--------------------|
| 1 | Code File Integrity | Code files exist under `project_src/` and are all non-empty | Mandatory |
| 2 | Service Availability (HTTP Probe) | HTTP response code < 500 | Mandatory |
| 3 | No Critical Errors in Logs | No Traceback / SyntaxError in `logs/service.log` | Mandatory |
| 4 | Iteration Report Exists | `reports/iteration_N.md` exists and contains PASS/FAIL conclusion | Mandatory |
| 5 | Heartbeat Health | Status is not blocked, consecutive failure count < 3 | Mandatory |

## Agent Subjective Verification Dimensions

After running harness_eval.py, the Agent also needs to make subjective judgments on the following dimensions:

| Dimension | Judgment Criteria |
|-----------|-------------------|
| Functional Completeness | Whether core functions cover all requirements in mission.md |
| UI Usability | Whether pages render properly and core interactive elements exist |
| Error Handling | Whether the application provides reasonable error prompts when inputting incorrect data |
| Code Quality | Whether there is obvious hardcoding, duplicate code, or unhandled exceptions |

## Verification Levels (Agent Comprehensive Judgment)

| Level | Condition | Agent's Next Action |
|-------|-----------|---------------------|
| A (Excellent) | All objective checks passed + no issues in subjective verification | Package for delivery if target iteration count is reached; otherwise proceed with feature enhancement iteration |
| B (Pass) | All objective checks passed + minor issues in subjective verification | Proceed to next iteration with optimization suggestions included in the prompt |
| C (Needs Fix) | Any objective check failed | Immediately enter fix iteration; prompt must include specific error logs |
| F (Deadlock) | Failed to fix the same issue 3 consecutive times | Mark as blocked, record reason in heartbeat, await manual intervention |