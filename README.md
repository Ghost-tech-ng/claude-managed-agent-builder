# Managed Agent Builder

A Claude skill, packaged as a Claude plugin, that turns "I want to automate X" into a working agent on
[Claude Managed Agents](https://platform.claude.com/docs/en/managed-agents/overview), Anthropic's hosted agent runtime.

It follows the build order from Anthropic's *Ship Your First Managed Agent* workshop (agent, environment, files,
session, streaming, custom tools, cleanup) and adds the parts a real deployment needs: a fit check before building,
budgets, least-privilege networking, approval gates for irreversible actions, and a production checklist.

## What's inside

```
.claude-plugin/plugin.json          plugin manifest
skills/managed-agent-builder/
  SKILL.md                          the workflow Claude follows: fit check -> brief -> build -> test -> harden
  references/
    api-cheatsheet.md               headers, limits, pricing and gotchas for the beta API
    workshop-breakdown.md           the workshop as a step-by-step course
    production-checklist.md         what to check before an agent touches real data
    blueprints-tech.md              incident debugger, code review, PR fixer, scheduled digests
    blueprints-dissertation.md      research reader, synthesis, verifier and critic agents
  assets/templates/                 reusable kit: managed_agent_kit.py, tools and runner templates, environment.yaml
  assets/examples/sre-incident/     worked example: an SRE agent that investigates a latency incident
  scripts/scaffold_project.py       generates a new agent project from the templates
```

## Design choices

- **Brain and hands are separate.** The agent definition (model, prompt, tools) is created once and reused by ID;
  each task runs in its own session inside an environment, so credentials never sit in the sandbox the agent controls.
- **Custom tools stay on your side.** The kit streams session events, runs custom tool calls locally through a
  handler map and sends results back, so private systems are never exposed to the runtime directly.
- **Cost and blast radius are bounded.** Every session gets a budget, networking defaults to `limited`, unused
  built-in tools are disabled, and sessions are cleaned up (archived or deleted) when the task ends.
- **Agents verify, they don't invent.** The academic blueprints treat agents as readers, verifiers and critics, never
  as ghostwriters, and forbid introducing sources the user didn't supply.

## Worked example: SRE incident agent

The example mounts a mock application log, gives the agent custom tools for metrics, deploy history and diffs, and asks
it to find why p99 latency on an orders API jumped tenfold. The expected finding is database connection-pool
exhaustion from a deploy that replaced a batched query with an N+1 loop; CPU and memory are red herrings the agent
has to rule out.

```bash
pip install anthropic
export ANTHROPIC_API_KEY=...        # never commit keys
cd skills/managed-agent-builder/assets/examples/sre-incident
python make_data.py                 # generates the mock logs, metrics, deploys and diffs
python run_example.py               # builds the agent and environment, then streams the investigation
```

Managed Agents is in beta and needs API access to it; check the official docs if an API call has changed.

## Using it as a skill

- **Claude Code / claude.ai:** install the folder as a plugin, or copy `skills/managed-agent-builder` into your
  skills directory. Then ask for something like "make an agent that triages our nightly test failures".
- **New project from the templates:** `python skills/managed-agent-builder/scripts/scaffold_project.py ./my-agent --name my-agent`

## Licence

MIT
