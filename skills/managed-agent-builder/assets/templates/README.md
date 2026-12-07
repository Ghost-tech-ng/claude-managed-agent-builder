# Agent project templates

Don't use these files in place - scaffold a project (renames `*_template.py`, adds README/.gitignore):

    python scripts/scaffold_project.py ~/agents/my-agent --name my-agent

Files: `managed_agent_kit.py` (helpers - don't edit) | `tools_template.py` -> `tools.py` (custom tools + handlers) |
`main_template.py` -> `main.py` (config + CLI) | `system_prompt.md.example` -> `system_prompt.md` |
`agent_brief.md` (design doc, fill in first) | `agent.md` + `environment.yaml` (optional `ant` CLI variant).
