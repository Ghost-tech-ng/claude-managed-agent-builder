#!/usr/bin/env python3
"""Create a new Managed Agents project folder from the skill's templates.

    python scripts/scaffold_project.py <target_dir> [--name my-agent]

Creates: managed_agent_kit.py, tools.py, main.py, system_prompt.md, agent_brief.md, requirements.txt,
.env.example, agent.md + environment.yaml (CLI variant), README.md, .gitignore
"""
import argparse
import shutil
from pathlib import Path

T = Path(__file__).resolve().parent.parent / "assets" / "templates"

ap = argparse.ArgumentParser()
ap.add_argument("target")
ap.add_argument("--name", default="my-agent")
a = ap.parse_args()

dst = Path(a.target)
if dst.exists() and any(dst.iterdir()):
    raise SystemExit(f"{dst} exists and is not empty - choose a new folder")
dst.mkdir(parents=True, exist_ok=True)

mapping = {
    "managed_agent_kit.py": "managed_agent_kit.py",
    "tools_template.py": "tools.py",
    "main_template.py": "main.py",
    "system_prompt.md.example": "system_prompt.md",
    "agent_brief.md": "agent_brief.md",
    "requirements.txt": "requirements.txt",
    ".env.example": ".env.example",
    "agent.md": "agent.md",
    "environment.yaml": "environment.yaml",
}
for src, out in mapping.items():
    shutil.copy(T / src, dst / out)

main = (dst / "main.py").read_text().replace('name="my-agent"', f'name="{a.name}"')
(dst / "main.py").write_text(main)
(dst / "README.md").write_text(f"""# {a.name}

    pip install -r requirements.txt
    export ANTHROPIC_API_KEY=...        # never paste keys into chat or commit them
    # 1) fill in agent_brief.md   2) edit system_prompt.md   3) write tools in tools.py
    python main.py build                # once: creates the agent + environment (IDs saved to .agent_state.json)
    python main.py run "your task" --file ./data/input.txt:/input.txt --budget 2

Every run: uploads files -> session -> streams the agent's work -> downloads outputs -> deletes the session.
Use --keep to keep the session for inspection in the Console (Managed Agents -> Sessions).
""")
(dst / ".gitignore").write_text(".env\n.agent_state.json\noutputs/\n__pycache__/\n")
print(f"Project created at {dst.resolve()}")
print("Next: fill in agent_brief.md, edit system_prompt.md + tools.py, then `python main.py build`.")
