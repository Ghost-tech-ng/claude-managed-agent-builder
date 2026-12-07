# Production checklist (run through this before an agent touches real data or does anything irreversible)

The workshop teaches the happy path. This is the "what would a careful engineer check" list.
Tell the user which items are unmet; don't silently skip them.

## A. Scope & data
- [ ] One-sentence job + explicit "never do" list in the system prompt.
- [ ] Data classification: does any input contain personal data, participant data, unpublished research, credentials,
      client/employer confidential material? If yes: get permission/approval first, minimise, anonymise.
- [ ] Remember: Managed Agents is **not ZDR/HIPAA-eligible**; sessions and files persist server-side until deleted.
- [ ] Decide retention: download outputs -> then `delete` (privacy) or `archive` (audit trail). Choose deliberately.

## B. The hands (environment & permissions)
- [ ] `networking: limited` with the smallest `allowed_hosts` list (package managers/MCP only if needed).
- [ ] Web search/fetch off unless needed; if on, `allowed_domains` (this is separate from environment networking).
- [ ] Built-in tools: disable what isn't needed; `always_ask` on `bash`/`write`/`edit` for anything that touches
      real systems; never rely on `auto` as a human checkpoint.
- [ ] Custom tools: your handlers validate inputs (allow-lists, size caps, path checks), are least-privilege, and
      enforce approval for irreversible actions (`request_approval` pattern). Permission policies don't cover them.
- [ ] Any GitHub/API token is fine-grained, minimum scope, short-lived, stored in a **vault** or env var - never in
      the system prompt, agent definition, repo, or chat.
- [ ] Mounted repos/skills are trusted (a mounted repo's `.claude/skills` becomes agent instructions).
- [ ] Prompt-injection stance: anything fetched from the web, files, or tool results is *data*. Never give one agent
      both untrusted input and unsupervised write/exfiltration ability. Memory stores: `read_only` unless writes needed.

## C. Cost & reliability
- [ ] `budget_usd` on every session (kit default in `main_template.py` = $2). Handle `budget_reached`.
- [ ] Handle every stop reason: `end_turn`, `requires_action`, `retries_exhausted`, `budget_reached`, `terminated`.
- [ ] Reuse the agent + environment by ID; pin agent version in sessions; roll out new versions deliberately.
- [ ] Model choice tested on 3+ realistic cases (cheaper model good enough?). Cache-friendly stable system prompt.
- [ ] Rate limits: 300 create / 1,200 read per minute per org - batch/queue if fanning out.
- [ ] Stream drop plan: reopen the stream, then `events.list` to catch up; never assume deltas were complete.
- [ ] Webhooks: verify signature, dedupe on `event.id`, fetch the object, reconcile by listing (not a durable log).
- [ ] Schedules: UTC or avoid 1-3 AM local (DST); missed runs aren't backfilled; add a per-run budget.

## D. Quality
- [ ] 2-3 known-good test inputs; rerun after every prompt/tool change. Read the Console trace, not just the answer.
- [ ] Write the success rubric; optionally use it as an **Outcome** so a separate grader loops until it passes.
- [ ] Ask the agent to state evidence and what it ruled out; require "unsure -> stop and report".
- [ ] Human reviews anything consequential. Agents propose; people approve merges, sends, submissions.

## E. Observability & operations
- [ ] Give sessions descriptive `title` + `metadata` (ticket id, user id) so Console search works.
- [ ] Check Console -> Managed Agents -> Sessions (transcript, tools, cost, threads).
- [ ] Log `list_cost` per session; alert on unusual spend.
- [ ] Keep `claude-lock.json` / `.agent_state.json` under version control (not secrets).
- [ ] Rotate credentials; subscribe to vault webhooks (`vault_credential.refresh_failed`).
- [ ] Beta drift: re-read the docs' changelog before upgrading SDK versions.
