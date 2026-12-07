"""End-to-end SRE demo, workshop-style.   python make_data.py && python run_example.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "templates"))   # use the shared kit
import managed_agent_kit as k          # noqa: E402
import sre_tools                       # noqa: E402

HERE = Path(__file__).parent
k.STATE_FILE = HERE / ".agent_state.json"

CONFIG = k.AgentConfig(
    name="sre-agent",
    system=(HERE / "system_prompt.md").read_text(),
    model="claude-opus-4-7",                      # as in the workshop
    custom_tools=sre_tools.TOOL_DEFINITIONS,
    disabled_tools=["web_search", "web_fetch"],   # read-only investigation; no internet needed
    networking="limited",                         # workshop demo used unrestricted; the agent only needs its own files
)

if __name__ == "__main__":
    if not (HERE / "example_data" / "app.log").exists():
        import make_data  # noqa: F401
    k.build(CONFIG)
    resources = k.upload_files([(HERE / "example_data" / "app.log", "/app.log")])
    sid = k.new_session(resources=resources, title="Incident: p99 latency 10x baseline", budget_usd=2.0)
    res = k.run(sid, "Debug my incident for me: p99 latency on orders-api is about 10x baseline.", sre_tools.HANDLERS)
    print(f"\n--- stopped: {res['stop']} | {k.session_cost(sid)}")
    print("Open the session in the Console (Managed Agents -> Sessions) to see every event.")
    k.cleanup(sid, delete=True)   # workshop step 7: proactive deletion
