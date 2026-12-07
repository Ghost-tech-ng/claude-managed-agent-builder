---
name: my-agent
model: claude-opus-4-7
tools:
  - type: agent_toolset_20260401
    default_config:
      permission_policy:
        type: always_allow
    configs:
      - name: web_fetch
        enabled: false
      - name: web_search
        enabled: false
---

You are <ROLE>. <WORKFLOW>. The task arrives as the user message.
