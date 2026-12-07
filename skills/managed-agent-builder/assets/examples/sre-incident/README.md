# Worked example: SRE incident-response agent (from the workshop)

    pip install anthropic && export ANTHROPIC_API_KEY=...
    python make_data.py        # creates mock logs/metrics/deploys/diffs
    python run_example.py      # builds agent+env, mounts the log, streams the investigation

Expected finding: DB connection-pool exhaustion caused by deploy `e4f5a6b` (alice - "Refactor order summary
builder"), which replaced one batched query with an N+1 loop. CPU and memory are red herrings the agent should rule out.

Next steps (workshop "beyond the basics"): swap mock tools for Datadog, attach a runbook skill, add a
request_approval gate, then let it open a PR via the GitHub MCP server.
