---
name: managed-agent-builder
description: Design, build and ship agents on Claude Managed Agents (Anthropic's hosted agent runtime), following Anthropic's "Ship Your First Managed Agent" workshop - agent, environment, files, session, streaming, custom tools, cleanup - plus production hardening. Use this whenever the user wants to create an agent, automate a recurring task or workflow, delegate work to Claude that runs on its own (incident/log debugging, code review, PR fixes, scheduled digests, dissertation literature notes, reference checking, chapter feedback, data analysis), asks how Managed Agents, sessions, environments, custom tools, skills, memory or scheduled deployments work, or wants the workshop as a course. Trigger even if they just say "make an agent for X", "automate this", or "an agent that does X for me" without naming Managed Agents.
---

# Managed Agent Builder

Turns "I want to automate X" into a working, safe agent on **Claude Managed Agents**, using the approach taught in
Anthropic's workshop *Ship Your First Managed Agent*. Blueprints for both technical work and
dissertation/academic work are included.

**Stance.** Follow the workshop's philosophy and build order by default. Where the workshop is silent or the API has
moved on, use `references/api-cheatsheet.md` (verified against official docs) and say briefly what differed. The
API is **beta** - for anything load-bearing, re-check https://platform.claude.com/docs/en/managed-agents/overview.

## Read these when needed (progressive disclosure)
| File | When |
|---|---|
| `references/workshop-breakdown.md` | User wants the course/teaching version, or asks "why" behind a design choice |
| `references/api-cheatsheet.md` | Before writing any API code or answering API questions (headers, limits, pricing, gotchas) |
| `references/production-checklist.md` | Before an agent touches real data or does anything irreversible |
| `references/blueprints-tech.md` | Engineering agents (incident debugger, code review, PR fixer, scheduled digests) |
| `references/blueprints-dissertation.md` | Dissertation/academic agents (reader, synthesis, verifier, critic, analyst) - **read its ground rules first** |
| `assets/templates/` + `scripts/scaffold_project.py` | Generating a project (kit + tools + runner) |
| `assets/examples/sre-incident/` | Runnable worked example from the workshop |

## The mental model (say this in one breath when introducing it)
- **Agent** = the brain (model + system prompt + tools + skills + MCP servers). Created once, versioned, reused by ID.
- **Environment** = the hands (a container the agent acts in; networking + packages).
- **Session** = one agent instance in one environment doing one task; carries files; runs **server-side**, so nothing is
  lost if your laptop closes.
- **Events** = everything that happens (messages, tool calls); you stream them, and they're logged in the Console.
- Brain and hands are decoupled: credentials don't sit next to the sandbox the agent controls.

## Workflow

### Step 0 - Fit check (30 seconds, be honest)
Managed Agents suits work that is **repeatable, triggered/scheduled, long-running, tool-using, or needs an audit
trail**. For one-off help, ordinary chat, Claude Projects or Claude Code may be simpler and cheaper. If the task is a
one-off, say so and offer the lighter route; still build the agent if the user wants the learning or the automation.
Requirements: an Anthropic **API key** (Console) and API credits. Cost = tokens + $0.08 per running session-hour.

### Step 1 - Pick the first agent (portfolio triage)
If the user has "lots of things" to automate, list candidates and score each: **frequency x time saved x data
availability x (low) risk**. Recommend starting with a read-only, high-frequency, checkable task (e.g. reference
verification, log triage). Build one agent well before a fleet. Ask at most 2-3 focused questions; use the tappable
question UI if available; don't interrogate.

### Step 2 - Write the agent brief
Fill `assets/templates/agent_brief.md` with the user (job, trigger, "done" rubric, context the agent needs, tools,
guardrails, budget, model, test cases). This is where quality is decided: **context engineering is the main job**.
Ask: "What would an expert human open first?" -> logs, runbooks, rubric, sources, style guide -> mount those.

### Step 3 - Scaffold and build in workshop order
Run `python scripts/scaffold_project.py <dir> --name <agent-name>`, then fill in, in this order:
1. **Agent** - `system_prompt.md`: role + workflow only, **simple first**; the task arrives as a user message.
2. **Environment** - in `main.py` CONFIG: `networking="limited"` (workshop demo used unrestricted; tighten for real
   use), packages if needed (then `allow_package_managers` is implied by the kit).
3. **Files** - decide what to mount (`--file local:mount`); files land read-only at `/mnt/session/uploads/...`;
   deliverables go to `/mnt/session/outputs/`.
4. **Session** - `k.new_session(resources, budget_usd=...)`; always set a budget.
5. **Stream events** - `k.run(...)` streams text/tool calls and handles every stop reason.
6. **Local (custom) tools** - `tools.py`: detailed descriptions, narrow contracts, handlers that start as
   mock/local JSON and later call real systems. Approval-gated actions use the `request_approval` pattern.
7. **Cleanup** - download outputs, then `cleanup(delete=True)` (privacy) or archive (audit trail). Decide deliberately.

Deliver the project as files (present them), with a 4-line "how to run" (`pip install`, set `ANTHROPIC_API_KEY`
in the environment, `python main.py build`, `python main.py run "..."`). **Never ask the user to paste an API key into
chat and never write one into a file.** Don't attempt live API calls from the chat sandbox unless the user explicitly
provides a key through a safe channel; instead validate offline (compile, dry-run payloads) and say it wasn't run live.

### Step 4 - First run: read-only, small, watched
Run on a small real case with a low budget. Read the Console trace (Managed Agents -> Sessions), not just the answer.
Fix by improving **context and tool descriptions first**, prompt second. Keep the prompt simple until failures show
what to add. Test 2-3 known-good inputs.

### Step 5 - Harden (before real data or irreversible actions)
Go through `references/production-checklist.md`: allow-listed networking, `always_ask` on risky built-ins,
approval gates on custom tools, vault-stored secrets, `read_only` memory, budgets, retention choice, prompt-injection
stance. Tell the user explicitly which items are still open.

### Step 6 - Extend (only after the basics work)
Runbook/standards **skills** (`upload_skill`) -> real integrations via **MCP + vault** -> **memory store** (read_only by
default) -> **outcomes** (rubric-graded loops) -> **scheduled deployment** or **webhook** trigger -> **multiagent** only
when specialisation/parallelism clearly pays -> self-hosted sandbox when data must stay on your infrastructure.
Details and exact fields: `references/api-cheatsheet.md`.

## Principles (why, so you can apply them to cases not listed)
- **Start simple.** Long prompts encode guesses; observed failures tell you what to add.
- **Context is the product.** Same model, better files/tools/skills = far better agent. Mirror what a human expert has.
- **Read-only before write; mocks before production.** Prove the reasoning, then add hands.
- **Agents propose, humans approve** anything irreversible or externally visible.
- **Restrict the hands.** Least-privilege networking, tools, tokens; secrets in vaults, never in prompts.
- **Verify, don't trust.** Ask for evidence and what was ruled out; require "unsure -> stop and report".
- **Watch cost.** Budget every session; test cheaper models (Sonnet/Haiku) on the same cases.

## Academic and sensitive work (short version; full rules in the dissertation blueprint)
Build agents as researchers, analysts, verifiers and critics - not ghostwriters. Follow the institution's AI policy;
no invented sources (every citation traces to a mounted file or a verified record); anonymise participant data
(Managed Agents isn't ZDR/HIPAA eligible); choose archive vs delete knowing sessions are the audit trail.

## Delivering the answer
- Lead with what you built and how to run it; keep explanations short; put detail in the files.
- State what you validated (e.g. "payloads and event loop tested offline") and what you did not (live API run).
- If the user asks for "the course", give the module list from `references/workshop-breakdown.md`, then offer to
  walk the modules hands-on with the SRE example.
- Mention beta status once, and where the docs live.
