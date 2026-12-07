# Claude Managed Agents - verified API cheatsheet

Verified 2026-09-24 against platform.claude.com/docs (Managed Agents section), the pricing page, the SDK
(`anthropic` 1.8.0, type files inspected) and Anthropic's SRE cookbook. **The API is in beta - behaviours change.**
Before relying on any detail that matters, re-check: https://platform.claude.com/docs/en/managed-agents/overview

Contents: headers · models · agent · tools · permissions · environment · files · session · events & stop reasons ·
skills · MCP & vaults · memory & dreams · outcomes · multiagent · deployments · webhooks · budgets & limits ·
pricing · data retention · gotchas

## Beta headers (SDK sets them automatically)
- Core: `managed-agents-2026-04-01` (all Managed Agents endpoints).
- Memory store calls: `agent-memory-2026-07-22`. **Never send both** on a memory-store request (400). Session
  endpoints - including attaching a store - still use `managed-agents-2026-04-01`.
- Dreams: `dreaming-2026-04-21` (research preview - request access). MCP tunnels also research preview.
- Raw HTTP: also send `anthropic-version: 2023-06-01` and `x-api-key`.

## Models (agent `model` = string, or object `{"id":..., "effort":"high", "speed":"fast", "inference_geo":"us"}`)
Claude 4.5+ supported. IDs: `claude-opus-4-7` (workshop), `claude-opus-4-8`, `claude-opus-5`, `claude-opus-5-5`,
`claude-sonnet-5`, `claude-haiku-4-5`, plus Fable/Mythos tiers. Effort: low|medium|high|xhigh|max.
`inference_geo: "us"` = 1.1x token price. A per-session `model` override replaces the whole model object (effort resets).

## Agent (reusable, versioned)
Fields: `name`*, `model`*, `system`, `tools`, `mcp_servers`, `skills`, `multiagent`, `description`, `metadata`.
- Create once, reference by ID. Every config change -> new `version`. `update(agent_id, version=N, ...)`; a stale
  version -> 409. Array fields (`tools`, `skills`, `mcp_servers`) are **replaced**, not merged. Metadata merges.
- `archive()` is irreversible: existing sessions keep running, new ones can't start.
- `system` = persona + workflow; **the task goes in `user.message`**. Session-level overrides: `agent={"type":
  "agent_with_overrides","id":..,"model":..,"system":..,"tools":..}` (replace, never merge).
- Pin a session: `agent={"type":"agent","id":..,"version":N}`; a bare ID string = latest version.
- CLI alternative: `ant apply agent.md` (YAML frontmatter + system prompt body); commit `claude-lock.json`.

## Tools
- Built-in toolset `{"type":"agent_toolset_20260401"}`: `bash read write edit glob grep web_fetch web_search`.
  Disable via `configs:[{"name":"web_fetch","enabled":false}]` or start empty with `default_config.enabled=false`.
- Tool output > 100,000 chars is written to a file; the model gets a preview + path.
- Web tools run on Anthropic's servers: restrict with per-tool `allowed_domains` **or** `blocked_domains`
  (not both; 1-64 plain hostnames; no scheme/port/wildcard/IP). Environment `networking` does NOT affect them.
- Custom tools `{"type":"custom","name","description","input_schema"}`: names unique, `[A-Za-z0-9_-]{1,128}`,
  not `bash`/`read`/..., no `mcp__` prefix; schema rejects `$ref` and top-level oneOf/anyOf/allOf; max 128 tools.
- Custom-tool loop: `agent.custom_tool_use` -> session idle with `stop_reason.type=="requires_action"`,
  `event_ids` -> you send `user.custom_tool_result {custom_tool_use_id, content:[{type:text,text}], is_error?}`.
  Resolving only some ids re-emits idle with the rest.

## Permission policies (built-in + MCP tools only; NOT custom tools)
`always_allow` (agent toolset default) | `always_ask` (MCP toolset default) | `auto` (server judges each call:
run / deny / ask). Set via `default_config.permission_policy` and per-tool `configs`.
- `always_ask` -> `agent.tool_use` with `evaluated_permission:"ask"` + idle `requires_action` -> reply
  `user.tool_confirmation {tool_use_id, result:"allow"|"deny", deny_message?}`. Session waits indefinitely.
- `auto` is **not** a human checkpoint; denied calls can't be overridden; untrusted end-user text in
  `user.message` counts as your intent - use `always_ask` on tools you wouldn't let that user run.

## Environment (the hands)
`config={"type":"cloud","networking":{...},"packages":{"pip":[],"npm":[],"apt":[],"cargo":[],"gem":[],"go":[]}}`
- networking: `unrestricted` (default) | `limited` + `allowed_hosts` (bare hostnames/`*.example.com`),
  `allow_mcp_servers`, `allow_package_managers`. **`packages` + limited networking requires
  `allow_package_managers: true`** or 400. Production: use `limited`, least privilege, audit hosts.
- One fresh Linux container per session even when sharing an environment. Environments are **not versioned**.
- `type: self_hosted`: tool execution on your infra via a worker (`ant beta:worker poll`, or SDK
  `EnvironmentWorker`). Skills/memory/file staging differ: **no `file`/`github_repository` resources** (400) - pass
  refs in session `metadata` and stage yourself; memory stores need the SDK worker; `environment_variable`
  vault credentials unsupported there. Tool I/O still flows to Anthropic's control plane. Guides exist for
  E2B, Modal, Daytona, Cloudflare, Vercel, Fly, AWS Lambda MicroVMs, GKE.

## Files (context)
- `client.beta.files.upload(file=(name, fh, mime))` -> resource `{"type":"file","file_id","mount_path":"/x.csv"}`.
- Lands read-only at `/mnt/session/uploads/<mount_path>` (absolute paths; dirs auto-created); max 500 files/session.
- Agent writes deliverables to `/mnt/session/outputs/`; fetch with
  `client.beta.files.list(scope_id=session_id, betas=[BETA])` then `client.files.download(id)`. Outputs can appear
  a few seconds after idle - retry. Add/remove files mid-session via `sessions.resources.add/delete`.
- `github_repository` resource (cloud only): `{"url","authorization_token","mount_path?","checkout?"}`; repo
  `.claude/skills/<name>/SKILL.md` (one level deep) is auto-discovered - **the repo becomes part of your trust boundary**.

## Session
- `sessions.create(agent=, environment_id=, resources=, vault_ids=, budget=, metadata=, title=, initial_events=)`.
  Creating alone starts no work; send `user.message` (or seed `initial_events`, max 50, user.message /
  user.define_outcome only).
- Statuses: `idle` | `running` | `rescheduling` (auto-retry) | `terminated`. Finishing work = `idle`, not terminated.
- Update mid-session (idle only): `tools` and `mcp_servers` only. Resume any idle session by sending a
  `user.message`; history persists until deleted; **sandbox state kept 30 days** from creation.
- `user.interrupt` stops work (then send a new message to redirect). Delete/archive require idle.
- Delete removes record, events, sandbox and session-produced files. Memory stores, vaults, skills, environments,
  agents are separate and unaffected.

## Events & stop reasons
Types: `user.message|interrupt|custom_tool_result|tool_confirmation|define_outcome|tool_result(self-hosted)`;
`system.message` (only some models - Fable/Mythos/Opus 4.8+); `agent.message|thinking|tool_use|tool_result|
mcp_tool_use|custom_tool_use|thread_message_*`; `session.status_running|idle|terminated|error|usage|
thread_*`; `span.model_request_start|end`, `span.outcome_evaluation_*`.
- `session.status_idle.stop_reason.type`: `end_turn` | `requires_action` | `retries_exhausted` | `budget_reached`.
- Stream: open `events.stream` FIRST, then send. Optional `event_deltas[]=agent.message` for live text previews
  (best-effort; the buffered `agent.message` is the record). On disconnect: reopen stream and `events.list`.
- `session.error` carries MCP failures (`mcp_connection_failed_error`, `mcp_authentication_failed_error`) - the
  session still runs without those tools.

## Skills
`skills=[{"type":"anthropic","skill_id":"xlsx"}, {"type":"custom","skill_id":"skill_..","version":"latest"}]`
Pre-built: pptx xlsx docx pdf. Custom: `client.beta.skills.create(files=[(path, bytes, mime)], display_name=)`
(folder with SKILL.md). <= 500 skills/session; more skills = slower sandbox start. Skills need the `read` tool.

## MCP & vaults
- Agent declares `mcp_servers=[{"type":"url","name","url"}]` (no secrets) **and** a matching
  `{"type":"mcp_toolset","mcp_server_name":name}` in `tools` (both required; <= 20 servers).
- Secrets live in a **vault**: `vaults.create(display_name=, metadata=)`, `vaults.credentials.create(vault_id=, auth=
  {"type":"mcp_oauth"|"static_bearer", "mcp_server_url":..})` or `environment_variable` (opaque placeholder swapped
  at egress - agent never sees the value; not on self-hosted). Pass `vault_ids=[...]` at session creation; matched
  by URL. <= 20 credentials/vault. Session start doesn't validate MCP connectivity.
- Servers must speak streamable HTTP (SSE fallback works). Private servers: MCP tunnels (research preview) or wrap
  as custom tools on a self-hosted worker.

## Memory & dreams
- Memory store = workspace-scoped set of small text docs (<=100 kB each, <=10,000/store), mounted at
  `/mnt/memory/<slug>/`; attach at session creation only (<=8 per session, `access: read_write|read_only`).
- **Default to `read_only` for anything not needing writes** - prompt injection could otherwise poison memory.
- Every write = immutable version (30-day retention; redact for compliance). Prefer many small focused files.
- Dreams (research preview): reads a store + up to 100 sessions, writes a *new* reorganised store; input untouched.

## Outcomes (rubric-graded iteration)
`user.define_outcome {description, rubric:{type:text|file}, max_iterations (default 3, max 20)}`. A separate grader
context scores against a markdown rubric; results: satisfied | needs_revision | max_iterations_reached | failed |
interrupted. One outcome at a time; chain sequentially. Grader runs without web tools.

## Multiagent
Coordinator declares `multiagent:{"type":"coordinator","agents":[{"type":"agent","id":..,"version":..},
{"type":"self"},{"type":"advisor","model":..}]}`. One level of delegation; <=20 roster agents; <=25 concurrent
threads. Shared sandbox + vault credentials; context, tools and MCP servers are per-agent. Roster is pinned at
coordinator create/update. Blog guidance: use multiagent only when parallelism/specialisation clearly pays.

## Scheduled deployments & webhooks
- Deployment = agent + environment + `schedule{type:cron, expression, timezone}` + initial event (`user.message` /
  `user.define_outcome`). <=1,000/org; jitter up to 15% (max 9 min); **DST: wall-clock matching - avoid 1-3 AM local
  or use UTC**; missed runs aren't backfilled. Per-run `budget` supported. `deployments.run()` = manual test run.
- Webhooks (Console -> Manage -> Webhooks; HTTPS:443; `whsec_` signing secret; verify with
  `client.beta.webhooks.unwrap`). Payload has type + id only - **fetch the object**. Up to 3 attempts, ordering not
  guaranteed, **not a durable log** (reconcile by listing). Types include `session.status_run_started`,
  `session.status_idled`, `session.requires_action` (present in SDK), `session.budget_reached`,
  `session.outcome_evaluation_ended`, vault/deployment events. Dedupe on `event.id`.

## Budgets, limits, rate limits
- Session `budget={"type":"limit","max_list_cost":{"amount":"2500","currency":"USD"}}` (amount = cents, string).
  Attach only at creation; pauses with `budget_reached` (last request may overshoot slightly); raise/remove via
  `sessions.update` to resume.
- Rate limits per org: create endpoints 300/min, read endpoints 1,200/min (plus normal usage-tier limits).
- Session `usage` (tokens, `list_cost`, `active_seconds`) and `session.usage` event track spend.

## Pricing (official page, 2026-09-24)
Tokens at normal model rates + **$0.08 per session-hour, only while status is `running`** (idle/rescheduling/
terminated free). Web search $10 / 1,000; web fetch no extra fee. **No Batch API discount.** Fast mode and US-only
inference multipliers apply when configured. Per MTok in/out: Opus 5.5 $4/$20 · Sonnet 5 $2/$10 · Haiku 4.5 $1/$5 ·
Opus 4.7 $5/$25 · Fable 5.1 $10/$50. Prompt cache reads ~10% of input price. Worked example: 1 h Opus session with
50k in / 15k out = $0.705. Cheaper models often suffice - test on your own cases.

## Data retention & compliance
Managed Agents is **not eligible for Zero Data Retention or HIPAA BAA**. Sessions are stateful and stored
server-side until you delete them. Self-hosted sandboxes keep execution local but tool inputs/outputs still reach
Anthropic. Available on Claude Platform on AWS with feature differences.

## Gotchas that bite first-timers
1. `packages` set but `allow_package_managers` missing on limited networking -> 400.
2. MCP server declared without matching `mcp_toolset` (or vice versa) -> 400.
3. Memory store call with both beta headers -> 400.
4. Forgetting to answer `requires_action` -> session sits idle forever (custom tools AND `always_ask` confirmations).
5. Creating a new agent every run instead of reusing the ID/version (rate limits, clutter).
6. Deleting a session before downloading `/mnt/session/outputs/` files.
7. Relying on environment networking to restrict web_search/web_fetch (it doesn't).
8. Webhook receivers that trust order or delivery - fetch the object and reconcile.
9. `unrestricted` networking + broad tokens in production.
10. Assuming a fresh session remembers anything: context is per-session unless you add memory.

## Sources
overview · quickstart · agent-setup · tools · permission-policies · environments · sessions · session-operations ·
events-and-streaming · files · skills · mcp-connector · vaults · memory · dreams · define-outcomes ·
multiagent-orchestration · scheduled-deployments · webhooks · self-hosted-sandboxes · reference — all under
`https://platform.claude.com/docs/en/managed-agents/`. Pricing: `.../about-claude/pricing`. Cookbook:
`https://platform.claude.com/cookbook/managed-agents-sre-incident-responder`. Architecture post:
`https://www.anthropic.com/engineering/managed-agents`.
