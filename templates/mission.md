# Mission Contract | Task Contract

> This document serves as the "constitution" for the general AI-driven development Harness.  
> It defines the current project's objectives, acceptance criteria, and the authority boundaries for AI developers.

## 1. Task Name  
**Name**: `[Fill in the project name here, e.g.: AI Resource Pack One-Click Generator]`

## 2. Task Objectives  
**Objectives**:  
```
[Fill in the core objectives and main functional requirements of the project here, for example:  
Develop a full-stack web application that supports user input of topics, automatically calls large models to generate resource packs, and packages them into a ZIP file for download.]
```

## 3. Done Definition  
| No. | Completion Criteria | Verification Method | Mandatory/Optional |
|------|--------------------|---------------------|--------------------|
| 1 | Project code generation completed with no syntax errors | Static code analysis / compilation check | Mandatory |
| 2 | Local service can start successfully without errors | Check service process and startup logs | Mandatory |
| 3 | Core features accessible in browser with no console errors | Automated browser access / network request inspection | Mandatory |
| 4 | At least the specified number of iteration rounds completed | Check iteration round records | Mandatory |

## 4. Boundaries and Constraints  
**Permitted Operations**:  
- Agent: Analyze requirements, write architecture documents, write Prompts, start/stop services, check logs  
- Codex: Write, modify, refactor code based on Prompts  
- Allowed to access local services for testing  

**Prohibited Operations**:  
- Agent is prohibited from directly writing business code files  
- Codex is prohibited from modifying framework state files (e.g., heartbeat.md)  
- Executing dangerous system-level commands (e.g., rm -rf /)  

## 5. Execution Cycle  
| Parameter | Value |
|-----------|-------|
| Execution Frequency | Triggered as needed / continuous iteration |
| Iteration Round Target | `[Fill in here, e.g.: 3]` |

## 6. Deliverable Definitions  
| Deliverable | Format | Storage Location | Description |
|-------------|--------|------------------|-------------|
| Project Source Code | Code files | `/workspace/project_src/` | Complete project source code |
| Technical Specification | Markdown | `/workspace/reports/tech_spec.md` | Initial architecture design |
| Iteration Report | Markdown | `/workspace/reports/iteration_N.md` | Verification results and modification instructions for each round |
| Final Delivery Package | ZIP | `/workspace/deliverables/` | Compressed package including source code and operation instructions |