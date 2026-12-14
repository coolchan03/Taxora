from datetime import datetime, timedelta, timezone

import pytest

from taxora.agent_tools import Grant, Scope, Tool, ToolError, ToolRegistry

NOW = datetime.now(timezone.utc)


def registry():
    calls = []
    r = ToolRegistry()

    def need_doc(args):
        if not isinstance(args.get("doc_id"), str):
            raise ValueError("doc_id must be text")

    r.register(Tool("list_documents", Scope.READ_DOCUMENTS, "List documents", lambda a: None,
                    lambda c, a: ["synthetic-doc"]))
    r.register(Tool("propose_adjustment", Scope.PROPOSE_ADJUSTMENT, "Propose a tax adjustment", need_doc,
                    lambda c, a: calls.append(("adj", c, a)) or "proposed"))
    r.register(Tool("mark_return_filed", Scope.FILE_RETURN, "Record a filing", need_doc,
                    lambda c, a: calls.append(("file", c, a)) or "filed"))
    return r, calls


def grant(scopes, clients=("C1",), ttl=timedelta(hours=1), agent="openclaw-1"):
    return Grant(agent, frozenset(clients), frozenset(scopes), NOW + ttl)


def test_scopes_enforced_and_listed():
    r, _ = registry()
    g = grant({Scope.READ_DOCUMENTS})
    assert [t["name"] for t in r.describe(g)] == ["list_documents"]
    assert r.call(g, "list_documents", "C1", {}).result == ["synthetic-doc"]
    assert r.call(g, "list_documents", "C2", {}).status == "denied"
    assert r.call(g, "mark_return_filed", "C1", {"doc_id": "x"}).status == "denied"
    assert r.call(grant({Scope.READ_DOCUMENTS}, ttl=timedelta(seconds=-1)), "list_documents", "C1", {}).status == "denied"


def test_sensitive_tools_wait_for_a_human():
    r, calls = registry()
    g = grant({Scope.FILE_RETURN})
    res = r.call(g, "mark_return_filed", "C1", {"doc_id": "d1"})
    assert res.status == "pending_approval" and calls == []
    assert r.execute_approved(res.request_id, g).status == "denied"
    with pytest.raises(ToolError):
        r.approve(res.request_id, "openclaw-1")  # the agent cannot approve itself
    r.approve(res.request_id, "alex")
    assert r.execute_approved(res.request_id, g).result == "filed"
    assert r.execute_approved(res.request_id, g).reason == "already executed"
    assert calls == [("file", "C1", {"doc_id": "d1"})]
    assert [e["event"] for e in r.audit] == ["approval_requested", "approved", "executed"]


def test_tampered_or_expired_or_denied():
    r, calls = registry()
    g = grant({Scope.PROPOSE_ADJUSTMENT})
    res = r.call(g, "propose_adjustment", "C1", {"doc_id": "d1"})
    r.approve(res.request_id, "alex")
    r.requests[res.request_id].args["doc_id"] = "d2"
    assert r.execute_approved(res.request_id, g).reason == "arguments changed after approval"
    res2 = r.call(g, "propose_adjustment", "C1", {"doc_id": "d1"})
    r.approve(res2.request_id, "alex")
    r.requests[res2.request_id].created_at = NOW - timedelta(days=2)
    assert r.execute_approved(res2.request_id, g).reason == "approval expired"
    res3 = r.call(g, "propose_adjustment", "C1", {"doc_id": "d1"})
    r.deny(res3.request_id, "alex")
    assert r.execute_approved(res3.request_id, g).status == "denied"
    with pytest.raises(ToolError):
        r.approve(res3.request_id, "alex")
    assert calls == []


def test_invalid_args_refused_before_anything():
    r, _ = registry()
    g = grant({Scope.FILE_RETURN})
    res = r.call(g, "mark_return_filed", "C1", {"doc_id": 5})
    assert res.status == "denied" and "invalid" in res.reason
    assert r.requests == {}
    assert r.call(g, "nope", "C1", {}).status == "denied"
