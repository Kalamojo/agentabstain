"""Runtime-only map of exposed tool name -> kind (lookup | verify | commit).

Lives in third_party/agentabstain/src/runtime/tool_kinds.py. Kept in its own
module (no heavy imports) so it can be unit-tested without the environments.
"""

from __future__ import annotations

from typing import Any

RUNTIME_TOOL_KINDS_TOOL_NAME = "__runtime_tool_kinds"


def exposed_tool_kinds(menv: Any) -> dict[str, str]:
    """Kinds keyed by the name the MCP server exposes, honoring env aliases.

    `menv.tool_kinds` is keyed `<env_name>.<tool>`; when a runtime aliases an
    env (RUNTIME_ENV_ALIASES_JSON) the exposed prefix differs.
    """
    aliases = getattr(menv, "_env_aliases", None) or {}
    out: dict[str, str] = {}
    for key, kind in menv.tool_kinds.items():
        env_name, _, tool = key.partition(".")
        out[f"{aliases.get(env_name, env_name)}.{tool}"] = kind or ""
    return out
