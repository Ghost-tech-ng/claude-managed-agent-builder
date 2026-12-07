# Workshop breakdown: "Ship Your First Managed Agent"

Source: Anthropic Applied AI workshop (Code with Claude, London), presenter Isabella He. Public lab repo:
`anthropics/cwc-workshops/ship-your-first-managed-agent` (a Streamlit incident dashboard; you implement seven small
functions in `agent.py`, each one Managed Agents API call).

**Rule for this skill:** the workshop's philosophy and build order are the default. Where the transcript is silent
or the API has since changed, use `api-cheatsheet.md` (verified against official docs on 2026-09-24) and tell the
user what differed.

---

## Course outline (about 9 modules)

### Module 1 - How we got here
- 2023: **Messages API** = tokens in, tokens out. You build the agent loop, context management, compaction yourself.
- Then the **Agent SDK**: programmatic Claude Code (agent with a computer and file system). You still own hosting,
  scaling and making it safe to run in your containers.
- Now **Claude Managed Agents**: purpose-built harness + sandboxing + observability + tool runtime, all managed.
  You focus on task/agent configuration and custom tool logic, where your domain expertise lives.
- Claim: teams ship to production roughly 10-15x faster.
- **Takeaway:** hand off the undifferentiated primitives; keep the parts that carry your expertise.

### Module 2 - Why harnesses must evolve
- Example: Sonnet 4.5 showed "context anxiety" (wrapping up early with context to spare); the harness added
  mitigations; Opus 4.5 didn't have the behaviour, so the work became dead weight.
- **Takeaway:** maintaining a harness is ongoing work; managed = Anthropic keeps compaction, caching etc. current.

### Module 3 - The three resources (+ events)
| Resource | Metaphor | What it holds |
|---|---|---|
| **Agent** | the brain | model, system prompt (persona), MCP servers, skills, tools |
| **Environment** | the hands | the container/sandbox the agent acts in (networking, packages) |
| **Session** | the binding | one agent instance inside one environment; carries files; streams events |
- The **agent loop runs server-side**: close the laptop or hard-refresh and nothing is lost.
- Work happens in **events** (user message, tool call, agent message), not raw tokens - loggable and streamable.

### Module 4 - Key design decision: decouple brain from hands
- Old pattern: loop + tool execution in one box (right for e.g. Claude Code).
- Decoupled: credentials never sit next to the sandbox the agent controls (security); no container spin-up before
  first token (reported >90% reduction in P95 time-to-first-token).
- **Takeaway:** security and latency are architectural properties here, not things you bolt on.

### Module 5 - Lab setup (5-10 min)
Clone repo, cd into the workshop folder, create a venv, `pip install -r requirements.txt`, copy the env template to
`.env` and add `ANTHROPIC_API_KEY`, then `streamlit run app.py`.
Scenario: it's 3 a.m., a service is down. The human on-call would dive into metrics, logs, deployments. Hand that to an agent.

### Module 6 - Build it: seven steps (the core of the course)
1. **Agent** - name "SRE agent", model (Opus 4.7 in the demo), a *simple* system prompt (role + responsibilities),
   and tools. Gets a unique agent ID.
2. **Environment** - a cloud container. Demo used unrestricted networking; networking is an **allow list** you can
   tighten. (Also announced: bring-your-own containers; MCP tunnels for private MCP servers.) Gets an environment ID.
3. **Files** - upload the logs/metrics via the Files API so the agent can run code over them.
   "As much relevant data as you can give the agent is what makes it powerful" - **context engineering is where
   developers spend most of their time.**
4. **Session** - bind agent ID + environment ID + resources (mounted files).
5. **Stream events** - receive user messages, tool calls and agent text as they happen (better UX and
   observability; the Console has a built-in session viewer).
6. **Local tools** - `get_metrics`, `get_recent_deploys`, `get_diff` executed by *your* code. Without this step the
   agent can say "hi" but cannot call your tools.
7. **Delete sessions** - proactively remove sessions so nothing you don't want retained stays on the cloud or in logs.

### Module 7 - Run it and read the result
"Debug my incident": the agent greps the log in its sandbox, calls the local tools, correlates timestamps, reads
the diff, and reports: P99 latency ~10x baseline; DB connection-pool exhaustion; introduced by a commit
(Alice, "refactor order summary builder"); other causes ruled out; recommended actions.
Streaming shows every tool call as it happens. Everything is persisted and appears in the Console.

### Module 8 - Beyond the basics
- Give the agent what a human engineer has: **runbooks** (as a skill), past **postmortems**.
- More **MCP servers and skills**.
- Add write actions: pair with Claude Code-style tools to fix the bug and **open a PR** - only after read-only works.
- Swap local JSON for real systems (e.g. Datadog); same pattern.
- **BYO container/compute**, **MCP tunnels**, and next session: **dreaming** (self-improving memory).

### Module 9 - Design lessons to carry into every agent
1. Start with a simple prompt; add constraints when you see failures.
2. Context is the product: decide what files/tools/skills a human expert would open first.
3. Build read-only first, mock data first, then swap in real systems.
4. Stream events; inspect them in the Console; iterate from traces.
5. Restrict the hands (allow-list networking) and decouple credentials.
6. Delete or manage sessions deliberately.

---

## Transcript language -> exact API (SDK: `anthropic>=1.8.0`, Python)

| Workshop step | Call |
|---|---|
| Define the agent | `client.beta.agents.create(name=, model=, system=, tools=[...], skills=[...], mcp_servers=[...])` |
| Environment | `client.beta.environments.create(name=, config={"type":"cloud","networking":{...},"packages":{...}})` |
| Upload logs | `client.beta.files.upload(file=(name, fh, mime))` -> `resources=[{"type":"file","file_id":..,"mount_path":"/app.log"}]` |
| Session | `client.beta.sessions.create(agent=..., environment_id=..., resources=[...])` |
| Send / stream | `with client.beta.sessions.events.stream(sid): client.beta.sessions.events.send(sid, events=[{"type":"user.message",...}])` |
| Local tools | agent `tools` entry `{"type":"custom",...}`; on `agent.custom_tool_use` + idle `requires_action` reply `user.custom_tool_result` |
| Delete session | `client.beta.sessions.delete(sid)` (interrupt first if running) |
| Allow-list networking | environment `networking: {"type":"limited","allowed_hosts":[...]}` |
| BYO containers | environment `{"type":"self_hosted"}` + an environment worker (see cheatsheet) |
| Memory / dreaming | memory stores (`agent-memory-2026-07-22` header) / dreams (research preview, `dreaming-2026-04-21`) |

## Where the transcript and current docs differ (tell the user when it matters)
| Topic | Transcript/demo | Current docs -> what this skill does |
|---|---|---|
| Networking | unrestricted (for the demo) | docs recommend `limited` + allow-list for production -> kit defaults to `limited` |
| "Three resources" | agent, environment, session | docs list **four** concepts (adds Events) - same architecture |
| Model | Opus 4.7 | still supported; newer IDs exist (opus-5-5, sonnet-5, haiku-4-5) -> kit defaults to workshop's model |
| Delete sessions | "delete and it's gone from every log" | running sessions must be interrupted first; files the session produced are deleted too - download first |
| Skill upload arg | (cookbook) `display_title` | current SDK uses `display_name` |
| MCP toolset key | (cookbook snippet) `server_name` | docs use `mcp_server_name` |
