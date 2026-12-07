"""tools.py - custom ("local") tools.

The agent decides WHEN to call these; your code decides WHAT happens. That split is the point:
credentials and side-effects stay on your side, and you can put a human in the loop.

Rules of thumb (from Anthropic's tool docs):
  * Descriptions matter most: 3-4 sentences - what it does, when to use it, when NOT to, what each param means.
  * Prefer FEWER, richer tools (one tool with an `action` param) over many tiny ones.
  * Namespace names (`db_query`, `metrics_get`). Return only high-signal fields - bloated results waste context.
  * Permission policies do NOT apply to custom tools - approval logic is YOUR responsibility (see request_approval).
"""
from __future__ import annotations

from typing import Any

from managed_agent_kit import ask_human

# ---- 1. Definitions (sent to Claude when you build the agent) -------------------------------------
TOOL_DEFINITIONS: list[dict] = [
    {
        "type": "custom",
        "name": "example_lookup",
        "description": (
            "Look up a record by id in <YOUR SYSTEM>. Use this when you need the current state of an "
            "item before deciding what to do. Do not use it to search - it only accepts exact ids. "
            "Returns JSON with the fields status, owner and updated_at."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"id": {"type": "string", "description": "Exact record id, e.g. 'INC-1042'"}},
            "required": ["id"],
        },
    },
    {
        # A human-in-the-loop gate. Tell the agent in the system prompt: "never take <action> unless
        # request_approval returned 'approved'".
        "type": "custom",
        "name": "request_approval",
        "description": (
            "Ask the human operator to approve a proposed action BEFORE you take it. Use this before any "
            "irreversible or externally visible step (merging, sending, deleting, publishing). Provide a "
            "short summary of what you will do and why. Returns 'approved' or 'rejected: <reason>'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"summary": {"type": "string", "description": "What you propose to do, and why."}},
            "required": ["summary"],
        },
    },
]


# ---- 2. Handlers (run on YOUR machine; return str or JSON-serialisable) ---------------------------
def example_lookup(args: dict) -> Any:
    # Start with a local/mock source (a JSON file), then swap in the real system (API, DB, Datadog...).
    return {"status": "open", "owner": "unassigned", "updated_at": "2026-01-01T00:00:00Z"}


def request_approval(args: dict) -> str:
    ans = ask_human(args["summary"], "approve / reject <reason>")
    return "approved" if ans in ("a", "approve", "approved", "y", "yes") else f"rejected: {ans or 'no reason given'}"


HANDLERS = {
    "example_lookup": example_lookup,
    "request_approval": request_approval,
}
