# Anti-Patterns | Agent Must Avoid These Anti-Patterns

## 1. Agent Writing Business Code by Itself

**Wrong**: Agent directly creates or modifies `.py`, `.tsx`, and other business files inside `project_src/`.  
**Right**: Agent only writes `.md` documentation and `logs/codex_prompt_*.txt`; business code is written by Codex.  
**Reason**: The value of Agent lies in judgment and requirement understanding, not typing. Writing code by itself bypasses Codex’s capabilities and breaks the "AI controlling AI" closed loop.

## 2. Declaring "Done" Without Running External Validation

**Wrong**: After Codex generates code, Agent glances at it and marks it done without running tests.  
**Right**: Must run `harness_service.py start` + `harness_eval.py`, and rely on the evaluation report’s grade.  
**Reason**: Code that looks fine does not guarantee it runs correctly. External validation is the only objective standard.

## 3. Hiding Error Logs and Not Feeding Them to Codex

**Wrong**: Service startup fails, but Agent only tells Codex "there is an error, please fix it" without providing specific error logs.  
**Right**: Must extract detailed Traceback/Error from `logs/service.log` and include it in the next prompt.  
**Reason**: Without specific error information, Codex can only guess and is unlikely to fix correctly, wasting iteration rounds.

## 4. Ignoring Heartbeat and Restarting from Scratch Every Time

**Wrong**: Every time Agent is triggered, it restarts from Step 1 regardless of previous progress.  
**Right**: On each start, run `harness_boot.py` to read `heartbeat.md` and continue from the breakpoint.  
**Reason**: Not reading heartbeat causes redundant work and may lead Codex to overwrite already written code.

## 5. Infinite Retry of the Same Prompt

**Wrong**: The same Codex prompt fails, and Agent resends it unchanged repeatedly in a loop.  
**Right**: Before each retry, analyze the failure reason and modify the prompt strategy (e.g., change dependency versions, switch implementation methods).  
**Reason**: The same input produces the same output. After 3 consecutive failures, the framework automatically marks it as blocked.

## 6. Modifying mission.md

**Wrong**: Agent modifies the acceptance criteria in `mission.md` during execution, lowering the requirements.  
**Right**: `mission.md` is the user-defined "constitution"; Agent only reads it and does not write.  
**Reason**: Changing acceptance criteria is equivalent to lowering standards, violating the design principle of "external validation."

## 7. Validating Immediately Before Service Is Ready

**Wrong**: Running `harness_eval.py` immediately after `harness_service.py start` returns, before the service is fully started.  
**Right**: `harness_service.py` includes built-in health check polling (up to 30 seconds) to confirm readiness before validation.  
**Reason**: Premature validation causes false failure reports and wastes iteration rounds.

## 8. Entering Next Round Without Writing Iteration Report

**Wrong**: Agent fixes code but does not generate `iteration_N.md`, and proceeds directly to the next round.  
**Right**: After each validation, Agent must write an iteration report with a PASS/FAIL conclusion on the last line.  
**Reason**: The iteration report is an important input for the next prompt. Without it, Codex does not know what was done in the previous round.