"""Permission-scoped tools for AI agents (OpenClaw over MCP), with human approval.

This is the policy core that an MCP server adapter (the MCP Python SDK,
pending its license review) will expose. It enforces:

* **Scopes** — a grant lists the scopes an agent session holds, per client;
  a tool outside the grant is refused.
* **Human approval** — sensitive tools never run on the agent's word. The
  call becomes an :class:`ApprovalRequest` bound to a hash of its exact
  arguments; a named human approves it, and only then can it run, once.
* **Deterministic validation** — each tool validates its arguments before
  anything runs, approved or not.
* **Audit** — every call, refusal, approval and execution is logged.
"""

from __future__ import annotations

import hashlib
import json
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Callable, Mapping

__all__ = ["Scope", "Tool", "Grant", "ApprovalRequest", "ToolRegistry", "ToolError", "CallResult"]


class ToolError(PermissionError):
    pass


class Scope(str, Enum):
    READ_CLIENT = "read:client"
    READ_DOCUMENTS = "read:documents"
    PROPOSE_EXTRACTION = "propose:extraction"
    PROPOSE_ADJUSTMENT = "propose:adjustment"
    PREPARE_RETURN = "prepare:return"
    FILE_RETURN = "file:return"


# Scopes whose tools always need a human's approval, whatever the tool says.
ALWAYS_APPROVE = {Scope.FILE_RETURN, Scope.PROPOSE_ADJUSTMENT}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _args_hash(tool: str, client_id: str, args: Mapping[str, Any]) -> str:
    blob = json.dumps({"tool": tool, "client": client_id, "args": args}, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()


@dataclass(frozen=True)
class Tool:
    name: str
    scope: Scope
    description: str
    validate: Callable[[Mapping[str, Any]], None]
    run: Callable[[str, Mapping[str, Any]], Any]
    needs_approval: bool = False

    @property
    def sensitive(self) -> bool:
        return self.needs_approval or self.scope in ALWAYS_APPROVE


@dataclass(frozen=True)
class Grant:
    agent_id: str
    client_ids: frozenset[str]
    scopes: frozenset[Scope]
    expires_at: datetime

    def allows(self, client_id: str, scope: Scope) -> bool:
        return client_id in self.client_ids and scope in self.scopes and _now() < self.expires_at


@dataclass
class ApprovalRequest:
    request_id: str
    tool: str
    client_id: str
    agent_id: str
    args: dict
    args_hash: str
    created_at: datetime
    approved_by: str | None = None
    denied_by: str | None = None
    executed: bool = False

    @property
    def pending(self) -> bool:
        return not (self.approved_by or self.denied_by)


@dataclass
class CallResult:
    status: str  # "ok" | "pending_approval" | "denied"
    result: Any = None
    request_id: str | None = None
    reason: str = ""


@dataclass
class ToolRegistry:
    tools: dict[str, Tool] = field(default_factory=dict)
    requests: dict[str, ApprovalRequest] = field(default_factory=dict)
    audit: list[dict] = field(default_factory=list)
    approval_ttl: timedelta = timedelta(hours=24)

    def register(self, tool: Tool) -> None:
        if tool.name in self.tools:
            raise ToolError(f"tool {tool.name} already registered")
        self.tools[tool.name] = tool

    def _log(self, event: str, **data: Any) -> None:
        self.audit.append({"at": _now().isoformat(), "event": event, **data})

    def describe(self, grant: Grant) -> list[dict]:
        """What an agent with this grant may see (the MCP tool list)."""
        return [{"name": t.name, "description": t.description, "scope": t.scope.value, "needs_approval": t.sensitive}
                for t in sorted(self.tools.values(), key=lambda t: t.name) if t.scope in grant.scopes]

    def call(self, grant: Grant, tool_name: str, client_id: str, args: Mapping[str, Any]) -> CallResult:
        tool = self.tools.get(tool_name)
        if tool is None:
            self._log("refused", agent=grant.agent_id, tool=tool_name, reason="unknown tool")
            return CallResult("denied", reason="unknown tool")
        if not grant.allows(client_id, tool.scope):
            self._log("refused", agent=grant.agent_id, tool=tool_name, client=client_id, reason="outside grant")
            return CallResult("denied", reason="outside the agent's grant")
        try:
            tool.validate(args)
        except (ValueError, TypeError, KeyError) as exc:
            self._log("refused", agent=grant.agent_id, tool=tool_name, client=client_id, reason=f"invalid: {exc}")
            return CallResult("denied", reason=f"invalid arguments: {exc}")
        if tool.sensitive:
            req = ApprovalRequest(secrets.token_hex(8), tool_name, client_id, grant.agent_id, dict(args),
                                  _args_hash(tool_name, client_id, args), _now())
            self.requests[req.request_id] = req
            self._log("approval_requested", agent=grant.agent_id, tool=tool_name, client=client_id, request=req.request_id)
            return CallResult("pending_approval", request_id=req.request_id)
        result = tool.run(client_id, args)
        self._log("executed", agent=grant.agent_id, tool=tool_name, client=client_id)
        return CallResult("ok", result)

    def approve(self, request_id: str, human: str) -> None:
        req = self.requests[request_id]
        if not human or not human.strip() or human == req.agent_id:
            raise ToolError("approval must come from a named human, not the agent")
        if not req.pending:
            raise ToolError("request already decided")
        req.approved_by = human
        self._log("approved", request=request_id, by=human)

    def deny(self, request_id: str, human: str) -> None:
        req = self.requests[request_id]
        if not req.pending:
            raise ToolError("request already decided")
        req.denied_by = human
        self._log("denied", request=request_id, by=human)

    def execute_approved(self, request_id: str, grant: Grant) -> CallResult:
        req = self.requests[request_id]
        tool = self.tools[req.tool]
        if req.approved_by is None:
            return CallResult("denied", request_id=request_id, reason="not approved")
        if req.executed:
            return CallResult("denied", request_id=request_id, reason="already executed")
        if _now() - req.created_at > self.approval_ttl:
            return CallResult("denied", request_id=request_id, reason="approval expired")
        if grant.agent_id != req.agent_id or not grant.allows(req.client_id, tool.scope):
            return CallResult("denied", request_id=request_id, reason="grant no longer covers this call")
        if _args_hash(req.tool, req.client_id, req.args) != req.args_hash:
            return CallResult("denied", request_id=request_id, reason="arguments changed after approval")
        tool.validate(req.args)
        req.executed = True
        result = tool.run(req.client_id, req.args)
        self._log("executed", agent=req.agent_id, tool=req.tool, client=req.client_id, request=request_id,
                  approved_by=req.approved_by)
        return CallResult("ok", result, request_id)
