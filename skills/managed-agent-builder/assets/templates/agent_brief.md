# Agent brief  (fill this in BEFORE writing code - 5 minutes here saves hours later)

## 1. Job
- One-sentence job description (verb + object + who it's for):
- Trigger: manual / webhook (alert, email, form) / schedule (cron) / another agent
- Frequency & current time cost (per run, per week):

## 2. What "done" looks like
- Deliverable (report.md, table, PR, message, dataset...) and where it goes (`/mnt/session/outputs/`, Slack, GitHub):
- Success rubric - 3-8 checkable criteria (reuse as an Outcome rubric later):

## 3. Context the agent needs  (context engineering = where most of your time goes)
- What would a human doing this open first? (logs, metrics, runbooks, past reports, the rubric, style guide, sources)
- Mount as files? Clone a repo? Live via a tool/MCP? Remember across runs (memory store)?
- Sensitive data in there? (personal data, unpublished research, credentials) -> see checklist

## 4. Hands (actions)
- Read-only tools first:
- Write / external actions (later, and gated): 
- Human approval required for:

## 5. Environment
- Packages needed (pip/npm/apt):
- Network: which hosts must it reach? (default: none beyond package managers)
- Web search/fetch needed? Allowed domains:

## 6. Guardrails
- Budget per session (USD):
- Things it must never do:
- What it should do when unsure (ask / stop and report):

## 7. Model
- Model + why (Opus for hard reasoning, Sonnet for most work, Haiku for cheap high-volume):

## 8. Test plan
- 2-3 realistic inputs with known-good answers:
