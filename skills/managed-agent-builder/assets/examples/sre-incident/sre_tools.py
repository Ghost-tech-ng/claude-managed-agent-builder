"""Local tools for the SRE agent. These read mock JSON; in production swap the bodies for Datadog/Prometheus/GitHub calls."""
import json
from pathlib import Path

DATA = Path(__file__).parent / "example_data"

TOOL_DEFINITIONS = [
    {
        "type": "custom", "name": "get_metrics",
        "description": (
            "Fetch a per-minute time series for one service metric between 01:30 and 03:00 UTC on the incident day. "
            "Use it to see WHEN a metric changed and how far it moved from baseline, then correlate with deploy times. "
            "Available metrics: p99_latency_ms, error_rate_pct, db_pool_in_use (max 50), cpu_pct, memory_pct. "
            "Returns a JSON list of {t, v}; use `every_n` to thin it out."),
        "input_schema": {"type": "object", "properties": {
            "metric": {"type": "string", "description": "One of the available metric names"},
            "every_n": {"type": "integer", "description": "Return every Nth minute (default 5)"}},
            "required": ["metric"]},
    },
    {
        "type": "custom", "name": "get_recent_deploys",
        "description": (
            "List recent deployments (sha, time, author, message, service), newest last. Use it to find changes "
            "that landed shortly before symptoms began. Does not show code; use get_diff for that."),
        "input_schema": {"type": "object", "properties": {"limit": {"type": "integer", "description": "Max deploys (default 10)"}}},
    },
    {
        "type": "custom", "name": "get_diff",
        "description": "Return the unified diff for one deployment by its sha. Use after get_recent_deploys identifies a suspect.",
        "input_schema": {"type": "object", "properties": {"sha": {"type": "string", "description": "Deploy sha, e.g. e4f5a6b"}}, "required": ["sha"]},
    },
]


def get_metrics(a):
    series = json.loads((DATA / "metrics.json").read_text()).get(a["metric"])
    if series is None:
        return f"Unknown metric. Available: {list(json.loads((DATA / 'metrics.json').read_text()))}"
    return series[:: int(a.get("every_n", 5))]


def get_recent_deploys(a):
    return json.loads((DATA / "deploys.json").read_text())[-int(a.get("limit", 10)):]


def get_diff(a):
    p = DATA / "diffs" / f"{Path(a['sha']).name}.diff"
    return p.read_text() if p.exists() else f"No diff found for {a['sha']}"


HANDLERS = {"get_metrics": get_metrics, "get_recent_deploys": get_recent_deploys, "get_diff": get_diff}
