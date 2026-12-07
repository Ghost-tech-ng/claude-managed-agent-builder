"""main.py - project runner.   python main.py build | run "task" [--file local:mount ...] | cost <session>

Workflow (same order as the workshop):
  build  -> creates the agent + environment once, saves IDs to .agent_state.json
  run    -> uploads files, opens a session, streams the agent's work, downloads outputs, deletes the session
"""
import argparse
from pathlib import Path

import managed_agent_kit as k
import tools as my_tools

SYSTEM_PROMPT = Path("system_prompt.md").read_text()   # persona + workflow only. Keep it simple first.

CONFIG = k.AgentConfig(
    name="my-agent",
    system=SYSTEM_PROMPT,
    model="claude-opus-4-7",                 # workshop model; try claude-sonnet-5 / claude-haiku-4-5 for cheaper runs
    custom_tools=my_tools.TOOL_DEFINITIONS,
    # --- safety dials (see references/production-checklist.md) ---
    default_permission="always_allow",       # workshop default. Use "always_ask" for anything that acts on the world.
    tool_permissions={},                     # e.g. {"bash": "always_ask"}
    disabled_tools=["web_search", "web_fetch"],   # turn on deliberately, with domain allow-lists
    networking="limited",                    # "unrestricted" only for throwaway demos
    allowed_hosts=[],
    packages={},                             # e.g. {"pip": ["pandas", "matplotlib"]}
)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    r = sub.add_parser("run")
    r.add_argument("task")
    r.add_argument("--file", action="append", default=[], help="local_path:mount_path (repeatable)")
    r.add_argument("--budget", type=float, default=2.0, help="hard USD cap for this session")
    r.add_argument("--keep", action="store_true", help="do not delete the session afterwards")
    r.add_argument("--outputs", default="outputs")
    c = sub.add_parser("cost")
    c.add_argument("session")
    a = ap.parse_args()

    if a.cmd == "build":
        k.build(CONFIG)
    elif a.cmd == "cost":
        print(k.session_cost(a.session))
    elif a.cmd == "run":
        pairs = [tuple(f.split(":", 1)) for f in a.file]
        resources = k.upload_files(pairs) if pairs else None
        sid = k.new_session(resources=resources, title=a.task[:80], budget_usd=a.budget)
        result = k.run(sid, a.task, my_tools.HANDLERS)
        print(f"\n--- stopped: {result['stop']} | {k.session_cost(sid)}")
        saved = k.download_outputs(sid, a.outputs)
        if saved:
            print("outputs:", *[str(p) for p in saved], sep="\n  ")
        if not a.keep:           # data hygiene: delete once you have what you need
            k.cleanup(sid, delete=True)


if __name__ == "__main__":
    main()
