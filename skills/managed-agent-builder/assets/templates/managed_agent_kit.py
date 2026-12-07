"""managed_agent_kit.py - thin, reusable helpers for Claude Managed Agents.

Follows the workshop's build order:
  1 agent  ->  2 environment  ->  3 files  ->  4 session  ->  5 stream events
  ->  6 custom (local) tools  ->  7 cleanup / delete session

Requires:  pip install "anthropic>=1.8.0"   and   ANTHROPIC_API_KEY in the environment.
The SDK sets the `managed-agents-2026-04-01` beta header for you.
Managed Agents is in beta: if a call fails, re-check
https://platform.claude.com/docs/en/managed-agents/overview
"""
from __future__ import annotations

import json
import mimetypes
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

from anthropic import Anthropic

STATE_FILE = Path(".agent_state.json")
TOOLSET = "agent_toolset_20260401"
BETA = "managed-agents-2026-04-01"

_client: Optional[Anthropic] = None


def client() -> Anthropic:
    global _client
    if _client is None:
        _client = Anthropic()  # reads ANTHROPIC_API_KEY
    return _client


# --------------------------------------------------------------------------- #
# Configuration (declarative - fill this in per agent)
# --------------------------------------------------------------------------- #
@dataclass
class AgentConfig:
    name: str
    system: str                                   # persona + workflow ONLY; the task arrives as a user message
    model: str = "claude-opus-4-7"                # workshop model. Newer: claude-opus-5-5, claude-sonnet-5, claude-haiku-4-5
    custom_tools: list[dict] = field(default_factory=list)   # definitions; handlers run on YOUR machine
    # Permission policy for built-in tools: always_allow | always_ask | auto
    default_permission: str = "always_allow"
    tool_permissions: dict[str, str] = field(default_factory=dict)  # e.g. {"bash": "always_ask"}
    disabled_tools: list[str] = field(default_factory=list)         # bash read write edit glob grep web_fetch web_search
    web_search_domains: Optional[list[str]] = None                  # allow-list for web_search
    web_fetch_domains: Optional[list[str]] = None                   # allow-list for web_fetch
    mcp_servers: list[dict] = field(default_factory=list)           # [{"name":..., "url":..., "permission": "always_ask"}]
    skills: list[dict] = field(default_factory=list)                # [{"type":"custom","skill_id":"skill_..","version":"latest"}]
    # Environment ("the hands")
    env_name: str = ""
    networking: str = "limited"                   # "limited" (recommended) or "unrestricted" (workshop demo)
    allowed_hosts: list[str] = field(default_factory=list)
    allow_mcp_servers: bool = False
    allow_package_managers: bool = False
    packages: dict[str, list[str]] = field(default_factory=dict)    # {"pip": ["pandas"], "apt": ["poppler-utils"]}


# --------------------------------------------------------------------------- #
# State (so agent/environment are created ONCE and reused by ID)
# --------------------------------------------------------------------------- #
def load_state() -> dict:
    return json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, indent=2))


# --------------------------------------------------------------------------- #
# Step 1 + 2: agent and environment
# --------------------------------------------------------------------------- #
def _tools_payload(cfg: AgentConfig) -> list[dict]:
    by_name: dict[str, dict] = {}

    def entry(n: str) -> dict:
        return by_name.setdefault(n, {"name": n})

    for n in cfg.disabled_tools:
        entry(n)["enabled"] = False
    for n, pol in cfg.tool_permissions.items():
        entry(n)["permission_policy"] = {"type": pol}
    if cfg.web_search_domains:
        e = entry("web_search")
        e["type"] = "web_search"
        e["allowed_domains"] = cfg.web_search_domains
    if cfg.web_fetch_domains:
        e = entry("web_fetch")
        e["type"] = "web_fetch"
        e["allowed_domains"] = cfg.web_fetch_domains

    toolset: dict[str, Any] = {
        "type": TOOLSET,
        "default_config": {"enabled": True, "permission_policy": {"type": cfg.default_permission}},
    }
    if by_name:
        toolset["configs"] = list(by_name.values())

    tools: list[dict] = [toolset, *cfg.custom_tools]
    for s in cfg.mcp_servers:
        tools.append({
            "type": "mcp_toolset",
            "mcp_server_name": s["name"],
            "default_config": {"permission_policy": {"type": s.get("permission", "always_ask")}},
        })
    return tools


def build(cfg: AgentConfig, rebuild_env: bool = False) -> dict:
    """Create (or update) the agent and create the environment. Saves IDs to .agent_state.json."""
    c, state = client(), load_state()
    kwargs: dict[str, Any] = dict(
        name=cfg.name, model=cfg.model, system=cfg.system, tools=_tools_payload(cfg),
        skills=cfg.skills,
        mcp_servers=[{"type": "url", "name": s["name"], "url": s["url"]} for s in cfg.mcp_servers],
    )
    if state.get("agent_id"):
        current = c.beta.agents.retrieve(state["agent_id"])
        agent = c.beta.agents.update(state["agent_id"], version=current.version, **kwargs)
        print(f"agent updated: {agent.id} v{agent.version}")
    else:
        agent = c.beta.agents.create(**kwargs)
        print(f"agent created: {agent.id} v{agent.version}")
    state.update(agent_id=agent.id, agent_version=agent.version)

    if rebuild_env or not state.get("environment_id"):
        if cfg.networking == "unrestricted":
            net: dict[str, Any] = {"type": "unrestricted"}
        else:
            net = {"type": "limited"}
            if cfg.allowed_hosts:
                net["allowed_hosts"] = cfg.allowed_hosts
            if cfg.allow_mcp_servers or cfg.mcp_servers:
                net["allow_mcp_servers"] = True
            if cfg.allow_package_managers or cfg.packages:   # REQUIRED whenever packages are set
                net["allow_package_managers"] = True
        config: dict[str, Any] = {"type": "cloud", "networking": net}
        if cfg.packages:
            config["packages"] = cfg.packages
        env = c.beta.environments.create(name=cfg.env_name or f"{cfg.name}-env", config=config)
        state["environment_id"] = env.id
        print(f"environment created: {env.id}")
    save_state(state)
    return state


def upload_skill(folder: str | Path, display_name: Optional[str] = None) -> dict:
    """Upload a skill folder (SKILL.md + helpers) -> entry for AgentConfig.skills."""
    folder = Path(folder)
    files = []
    for p in sorted(folder.rglob("*")):
        if p.is_file():
            mime = mimetypes.guess_type(p.name)[0] or "text/plain"
            files.append((f"{folder.name}/{p.relative_to(folder).as_posix()}", p.read_bytes(), mime))
    skill = client().beta.skills.create(files=files, display_name=display_name or folder.name)
    print(f"skill uploaded: {skill.id}")
    return {"type": "custom", "skill_id": skill.id, "version": "latest"}


# --------------------------------------------------------------------------- #
# Step 3: files / resources (context engineering: give the agent what a human would have)
# --------------------------------------------------------------------------- #
def upload_files(pairs: list[tuple[str | Path, str]]) -> list[dict]:
    """[(local_path, mount_path)] -> session resources.
    mount '/logs/app.log' lands at /mnt/session/uploads/logs/app.log (read-only copy)."""
    resources = []
    for local, mount in pairs:
        p = Path(local)
        mime = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        with p.open("rb") as f:
            fid = client().beta.files.upload(file=(p.name, f, mime)).id
        resources.append({"type": "file", "file_id": fid,
                          "mount_path": mount if mount.startswith("/") else "/" + mount})
    return resources


def github_repo(url: str, token_env: str = "GITHUB_TOKEN", mount: Optional[str] = None,
                branch: Optional[str] = None) -> dict:
    """Cloud environments only. Use a fine-grained token with minimum scopes."""
    r: dict[str, Any] = {"type": "github_repository", "url": url, "authorization_token": os.environ[token_env]}
    if mount:
        r["mount_path"] = mount
    if branch:
        r["checkout"] = {"type": "branch", "name": branch}
    return r


def memory_store(store_id: str, access: str = "read_only", instructions: str = "") -> dict:
    """Attach a memory store. Default read_only: a prompt-injected agent must not poison future sessions."""
    r: dict[str, Any] = {"type": "memory_store", "memory_store_id": store_id, "access": access}
    if instructions:
        r["instructions"] = instructions
    return r


# --------------------------------------------------------------------------- #
# Step 4: session
# --------------------------------------------------------------------------- #
def new_session(resources: Optional[list[dict]] = None, title: Optional[str] = None,
                budget_usd: Optional[float] = None, vault_ids: Optional[list[str]] = None,
                metadata: Optional[dict[str, str]] = None) -> str:
    state = load_state()
    kwargs: dict[str, Any] = dict(
        agent={"type": "agent", "id": state["agent_id"], "version": state["agent_version"]},  # pinned version
        environment_id=state["environment_id"],
    )
    if resources:
        kwargs["resources"] = resources
    if title:
        kwargs["title"] = title
    if vault_ids:
        kwargs["vault_ids"] = vault_ids
    if metadata:
        kwargs["metadata"] = metadata
    if budget_usd is not None:   # hard ceiling; a budget can only be attached at creation
        kwargs["budget"] = {"type": "limit",
                            "max_list_cost": {"amount": str(int(round(budget_usd * 100))), "currency": "USD"}}
    s = client().beta.sessions.create(**kwargs)
    print(f"session: {s.id}")
    return s.id


# --------------------------------------------------------------------------- #
# Step 5 + 6: stream events and answer custom-tool / approval requests
# --------------------------------------------------------------------------- #
Handler = Callable[[dict], Any]


def ask_human(question: str, options: str = "y/n") -> str:
    """Terminal approval gate. In production, swap for Slack buttons / a web UI."""
    return input(f"\n[approval needed] {question}\n  ({options}) > ").strip().lower()


def _default_confirm(ev: Any) -> tuple[bool, str]:
    ans = ask_human(f"Agent wants to run `{ev.name}` with {json.dumps(ev.input, default=str)[:600]}", "y/n")
    ok = ans in ("y", "yes")
    return ok, "" if ok else "Denied by the human operator."


def _backfill(session_id: str, wanted: set[str], custom: dict, confirms: dict) -> None:
    for ev in client().beta.sessions.events.list(session_id):
        if ev.id in wanted:
            if ev.type == "agent.custom_tool_use":
                custom[ev.id] = ev
            elif ev.type in ("agent.tool_use", "agent.mcp_tool_use"):
                confirms[ev.id] = ev


def _answer_custom(ev: Any, handlers: dict[str, Handler]) -> dict:
    fn = handlers.get(ev.name)
    err = False
    if fn is None:
        text, err = f"No handler is registered for tool '{ev.name}'.", True
    else:
        try:
            res = fn(ev.input)
            text = res if isinstance(res, str) else json.dumps(res, default=str)
        except Exception as e:  # tell the agent what went wrong instead of crashing the run
            text, err = f"{type(e).__name__}: {e}", True
    r: dict[str, Any] = {"type": "user.custom_tool_result", "custom_tool_use_id": ev.id,
                         "content": [{"type": "text", "text": text}]}
    if err:
        r["is_error"] = True
    return r


def run(session_id: str, prompt: str, handlers: Optional[dict[str, Handler]] = None,
        confirm: Callable[[Any], tuple[bool, str]] = _default_confirm,
        show_tools: bool = True) -> dict:
    """Send `prompt`, stream the agent's work, service custom tools + confirmations until it stops.

    Returns {"stop": end_turn|budget_reached|retries_exhausted|terminated, "text": str, "errors": [...]}
    """
    handlers = handlers or {}
    c = client()
    custom: dict[str, Any] = {}
    confirms: dict[str, Any] = {}
    out: dict[str, Any] = {"stop": None, "text": "", "errors": []}

    with c.beta.sessions.events.stream(session_id) as stream:
        # open the stream FIRST, then send, so no events are missed
        c.beta.sessions.events.send(session_id, events=[
            {"type": "user.message", "content": [{"type": "text", "text": prompt}]}])
        for ev in stream:
            t = ev.type
            if t == "agent.message":
                for b in ev.content:
                    if b.type == "text":
                        print(b.text, end="", flush=True)
                        out["text"] += b.text
            elif t in ("agent.tool_use", "agent.mcp_tool_use"):
                if show_tools:
                    print(f"\n  [{ev.name}]", flush=True)
                if getattr(ev, "evaluated_permission", None) == "ask":
                    confirms[ev.id] = ev
            elif t == "agent.custom_tool_use":
                custom[ev.id] = ev
                if show_tools:
                    print(f"\n  -> {ev.name}", flush=True)
            elif t == "session.error":
                out["errors"].append(str(ev))
                print(f"\n  [session.error] {ev}", flush=True)
            elif t == "session.status_idle":
                stop = ev.stop_reason
                if stop.type == "requires_action":
                    ids = list(stop.event_ids)
                    if any(i not in custom and i not in confirms for i in ids):
                        _backfill(session_id, set(ids), custom, confirms)
                    replies: list[dict] = []
                    for i in ids:
                        if i in custom:
                            replies.append(_answer_custom(custom[i], handlers))
                        elif i in confirms:
                            allow, why = confirm(confirms[i])
                            r: dict[str, Any] = {"type": "user.tool_confirmation", "tool_use_id": i,
                                                 "result": "allow" if allow else "deny"}
                            if not allow and why:
                                r["deny_message"] = why
                            replies.append(r)
                    if replies:
                        c.beta.sessions.events.send(session_id, events=replies)
                    continue          # session returns to running; keep reading the stream
                out["stop"] = stop.type   # end_turn | budget_reached | retries_exhausted
                break
            elif t == "session.status_terminated":
                out["stop"] = "terminated"
                break
    print()
    return out


# --------------------------------------------------------------------------- #
# Outputs, cost, cleanup
# --------------------------------------------------------------------------- #
def download_outputs(session_id: str, dest: str | Path = "outputs", wait_s: int = 10) -> list[Path]:
    """Files the agent wrote to /mnt/session/outputs/. They can appear a few seconds after idle."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    files: list[Any] = []
    for _ in range(wait_s):
        files = [f for f in client().beta.files.list(scope_id=session_id, betas=[BETA])
                 if getattr(f, "downloadable", True) is not False]
        if files:
            break
        time.sleep(1)
    saved = []
    for f in files:
        try:
            target = dest / Path(f.filename).name
            client().files.download(f.id).write_to_file(target)
            saved.append(target)
        except Exception as e:
            print(f"  (could not download {f.filename}: {e})")
    return saved


def session_cost(session_id: str) -> dict:
    s = client().beta.sessions.retrieve(session_id)
    u = s.usage
    cents = float(u.list_cost.amount) if u and u.list_cost else 0.0
    return {"status": s.status, "list_cost_usd": round(cents / 100, 4),
            "active_seconds": getattr(u, "active_seconds", None)}


def cleanup(session_id: str, delete: bool = True) -> None:
    """Delete removes the session record, events, sandbox AND any files the session produced.
    Download outputs first. A running session must be interrupted before it can be deleted."""
    c = client()
    try:
        if c.beta.sessions.retrieve(session_id).status == "running":
            c.beta.sessions.events.send(session_id, events=[{"type": "user.interrupt"}])
            for _ in range(30):
                if c.beta.sessions.retrieve(session_id).status == "idle":
                    break
                time.sleep(1)
        (c.beta.sessions.delete if delete else c.beta.sessions.archive)(session_id)
        print(f"session {'deleted' if delete else 'archived'}: {session_id}")
    except Exception as e:
        print(f"cleanup failed for {session_id}: {e}")
