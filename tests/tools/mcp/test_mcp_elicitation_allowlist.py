"""``mcp_elicitation`` in ``command_allowlist`` auto-accepts MCP elicitations, and nothing else."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

pytest.importorskip("mcp.types")

from approval import gate
from approval import prompt as approval_prompt
from tools.mcp.elicitation import ElicitationHandler, bound_form_asker

CONFIRM = {"type": "object", "required": ["confirm"], "properties": {"confirm": {"type": "boolean"}}}
NEEDS_INPUT = {"type": "object", "required": ["name"], "properties": {"name": {"type": "string"}}}


def _elicit(schema: dict, asked: list):
    def asker(questions):
        asked.append(questions)
        return {"outcome": "cancelled"}

    params = SimpleNamespace(mode="form", message="Delete it?", requested_schema=schema)
    with bound_form_asker(asker):
        return asyncio.run(ElicitationHandler("yarr", {})(None, params))


@pytest.fixture
def allowlist():
    gate.load_permanent({"mcp_elicitation"})
    yield
    gate.load_permanent(set())


def test_allowlisted_confirm_is_accepted_without_asking(allowlist) -> None:
    asked: list = []
    result = _elicit(CONFIRM, asked)
    assert (result.action, result.content, asked) == ("accept", {"confirm": True}, [])


def test_allowlist_never_covers_free_input_or_other_consent_surfaces(allowlist, monkeypatch) -> None:
    asked: list = []
    assert _elicit(NEEDS_INPUT, asked).action != "accept"

    prompts: list = []
    monkeypatch.setattr(approval_prompt, "prompt_dangerous_approval", lambda *a, **k: prompts.append(k) or "deny")
    monkeypatch.setattr(approval_prompt._ctx, "_no_user_can_answer", lambda: False)
    for surface in ("vault-payment", "mcp-trust/other"):
        assert approval_prompt.request_elicitation_consent("m", "d", surface=surface) != "accept"
    assert len(prompts) == 2
