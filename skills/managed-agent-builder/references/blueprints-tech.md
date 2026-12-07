# Blueprints: technical / engineering agents

Pattern for all of them (workshop order): read-only + mock/local data first -> real systems -> gated write actions
-> schedule/webhook trigger. Each blueprint fills `assets/templates/agent_brief.md`.

| # | Agent | Trigger | Key context | Tools | Writes? | Model start |
|---|---|---|---|---|---|---|
| 1 | Incident debugger (worked example) | alert webhook / manual | logs (file), metrics, deploys, diffs, runbooks skill | 3 custom tools + bash | no | Opus / Sonnet |
| 2 | Code reviewer | PR opened | repo mount, style guide skill, PR diff | GitHub MCP (read) + read/grep | comment only, gated | Sonnet |
| 3 | PR fixer with approval | incident agent output / ticket | repo, failing test/log, runbook | bash/edit + `request_approval` custom tool | PR after approval | Opus |
| 4 | Repo health digest | weekly cron (deployment) | repo mount, issues, dependency files | GitHub MCP (read), bash | Slack/email summary | Sonnet/Haiku |
| 5 | Dependency & security auditor | weekly cron | lockfiles, advisories | web_fetch w/ allow-list (osv.dev, github.com/advisories) | report file | Sonnet |
| 6 | Log/anomaly triager | nightly | exported logs (file) | bash (grep/awk), pip pandas | report file | Haiku -> Sonnet |
| 7 | Docs/README updater | merge to main | repo, changelog | edit + `request_approval` | PR after approval | Sonnet |
| 8 | Study/notes organiser (tech learning) | manual | your notes, docs links | read/write in outputs | notes file | Haiku/Sonnet |

## 1. Incident debugger -> see `assets/examples/sre-incident/` (runnable)
System prompt seed: role + numbered investigation workflow (confirm symptom & start time -> changes just before ->
inspect suspect diff -> cross-check logs -> rule out alternatives -> root cause + evidence + recommended actions ->
"if inconclusive, say what to check next"). Upgrades: attach a **runbook skill** and past postmortems (as mounted files),
swap mock JSON for Datadog/Prometheus, trigger from a PagerDuty webhook (one `sessions.create` + `user.message`).

## 2. Code reviewer (read-only first)
Resources: `github_repository` (fine-grained token, read scope), a `review-standards` skill (your conventions).
MCP: GitHub server, `always_ask` for anything that posts. Output: a review as a file first; add "post as PR comment"
only after you trust it. Rubric idea (Outcome): every finding cites file+line, severity, and a concrete fix.

## 3. PR fixer with a human gate  (mirrors Anthropic's SRE cookbook)
System prompt rule: "Never call `merge_pull_request` unless `request_approval` returned approved." Custom tools:
`open_pull_request(title, body, diff)`, `request_approval(summary)`, `merge_pull_request(pr_number)`. Start with mocks
(a list in memory), then replace with GitHub MCP + vault token. Approvals: terminal -> Slack buttons -> webhook
`session.requires_action`.

## 4/5/6. Scheduled agents
Use a **deployment**: agent + environment + cron + `initial_events` message ("Run the weekly repo health check
and write digest.md"). Set a per-run budget. Test with `deployments.run()`. Output to `/mnt/session/outputs/` and
notify via a webhook on `session.status_idled` (fetch session, download outputs, post to Slack/email).

## Design notes for tech agents
- Prefer the agent *investigating in the sandbox* (grep/awk over mounted logs) over stuffing logs into the prompt.
- Give tools narrow contracts and detailed descriptions; return only high-signal fields.
- Add a rubric or checklist so "done" is checkable: evidence cited, alternatives ruled out, action list present.
- Split into multiple agents only when specialisation/parallelism clearly helps (coordinator + roster, one level).
