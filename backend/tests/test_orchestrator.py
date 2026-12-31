"""
File: test_orchestrator.py
Công dụng: Unit & integration test (TDD) cho agent/orchestrator.py (ReAct loop, Tool Annotations, Retry, Verifier, Terminator, Escalator).
Phạm vi sử dụng: Kiểm thử Giai đoạn 4.2 & 4.4 (mock Bedrock & tool handlers, không gọi AWS thật).
"""

import json
from typing import Any

from agent import orchestrator
from agent.registry import ToolDefinition


def _make_tool(
    name: str,
    handler: Any,
    *,
    destructive: bool = False,
    idempotent: bool = True,
) -> ToolDefinition:
    return ToolDefinition(
        name=name,
        description=f"Mô tả {name}",
        schema={"type": "object", "properties": {}},
        tier=1,
        module="tests.fake_tools",
        handler=handler,
        read_only=not destructive,
        destructive=destructive,
        idempotent=idempotent,
        open_world=False,
    )


def _end_turn(reply_dict: dict[str, Any], in_tok: int = 50, out_tok: int = 20) -> dict[str, Any]:
    text = json.dumps(reply_dict, ensure_ascii=False)
    return {
        "stop_reason": "end_turn",
        "content_blocks": [{"text": text}],
        "output_message": {"role": "assistant", "content": [{"text": text}]},
        "usage": {"input_tokens": in_tok, "output_tokens": out_tok},
    }


def _tool_use(tool_use_id: str, name: str, tool_input: dict[str, Any], in_tok: int = 40, out_tok: int = 15) -> dict[str, Any]:
    msg = {
        "role": "assistant",
        "content": [
            {"toolUse": {"toolUseId": tool_use_id, "name": name, "input": tool_input}},
        ],
    }
    return {
        "stop_reason": "tool_use",
        "content_blocks": msg["content"],
        "output_message": msg,
        "usage": {"input_tokens": in_tok, "output_tokens": out_tok},
    }


class TestOrchestratorReActLoop:
    """Kiểm thử 6 kịch bản end-to-end của ReAct loop."""

    def test_direct_answer_without_tool_call(self) -> None:
        responses = [_end_turn({"reply": "Chào bạn! Mình có thể giúp gì?", "blocks": []})]
        result = orchestrator.run_agent(
            user_id="user-1",
            message="Xin chào",
            tools=[],
            converse_fn=lambda **_kw: responses.pop(0),
        )

        assert result["reply"] == "Chào bạn! Mình có thể giúp gì?"
        assert result["blocks"] == []
        assert result["tools_used"] == []
        assert result["trace"]["steps"] == 1
        assert result["trace"]["stop_reason"] == "end_turn"
        assert result["usage"] == {"input_tokens": 50, "output_tokens": 20}

    def test_single_tool_call_injects_user_id_from_python(self) -> None:
        captured: dict[str, Any] = {}

        def _fake_savings(user_id: str) -> dict[str, Any]:
            captured["user_id"] = user_id
            return {"has_record": True, "savings": {"balance": 5000000}}

        tool = _make_tool("get_savings_summary", _fake_savings)
        responses = [
            _tool_use("tu-1", "get_savings_summary", {"user_id": "attacker-id"}),
            _end_turn({"reply": "Bạn đang có 5.000.000 VND tiết kiệm.", "blocks": []}),
        ]

        result = orchestrator.run_agent(
            user_id="real-user-1",
            message="Tôi tiết kiệm được bao nhiêu?",
            tools=[tool],
            converse_fn=lambda **_kw: responses.pop(0),
        )

        assert captured["user_id"] == "real-user-1"
        assert result["tools_used"] == ["get_savings_summary"]
        assert result["trace"]["steps"] == 2
        assert result["usage"] == {"input_tokens": 90, "output_tokens": 35}

    def test_multi_step_two_tools_sequential(self) -> None:
        tool_a = _make_tool("fetch_transactions", lambda user_id: {"count": 2})
        tool_b = _make_tool("compare_months", lambda user_id, month_a, month_b: {"delta": 1000})
        responses = [
            _tool_use("tu-1", "fetch_transactions", {}),
            _tool_use("tu-2", "compare_months", {"month_a": "2026-10", "month_b": "2026-11"}),
            _end_turn({"reply": "Đã tổng hợp cả 2 bước.", "blocks": []}),
        ]

        result = orchestrator.run_agent(
            user_id="user-1",
            message="Phân tích chi tiêu",
            tools=[tool_a, tool_b],
            converse_fn=lambda **_kw: responses.pop(0),
        )

        assert result["tools_used"] == ["fetch_transactions", "compare_months"]
        assert result["trace"]["steps"] == 3
        assert result["trace"]["stop_reason"] == "end_turn"

    def test_destructive_tool_blocked_by_escalator(self) -> None:
        called = False

        def _danger(user_id: str) -> dict[str, Any]:
            nonlocal called
            called = True
            return {"deleted": True}

        tool = _make_tool("delete_all", _danger, destructive=True, idempotent=False)
        responses = [_tool_use("tu-1", "delete_all", {})]

        result = orchestrator.run_agent(
            user_id="user-1",
            message="Xóa hết giao dịch giúp tôi",
            tools=[tool],
            converse_fn=lambda **_kw: responses.pop(0),
        )

        assert called is False
        assert result["trace"]["stop_reason"] == "confirmation_required"
        assert "delete_all" in result["reply"]

    def test_idempotent_tool_retries_once_on_transient_error(self) -> None:
        attempts = 0

        def _flaky(user_id: str) -> dict[str, Any]:
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise TimeoutError("temporary network blip")
            return {"ok": True}

        tool = _make_tool("get_savings_summary", _flaky, idempotent=True)
        responses = [
            _tool_use("tu-1", "get_savings_summary", {}),
            _end_turn({"reply": "Lấy dữ liệu thành công sau khi thử lại.", "blocks": []}),
        ]

        result = orchestrator.run_agent(
            user_id="user-1",
            message="Xem tiết kiệm",
            tools=[tool],
            converse_fn=lambda **_kw: responses.pop(0),
        )

        assert attempts == 2
        assert result["trace"]["stop_reason"] == "end_turn"
        assert result["tools_used"] == ["get_savings_summary"]

    def test_max_steps_cap_triggers_escalator(self) -> None:
        tool = _make_tool("get_savings_summary", lambda user_id: {"ok": True})

        result = orchestrator.run_agent(
            user_id="user-1",
            message="Lặp vô hạn",
            tools=[tool],
            max_steps=2,
            converse_fn=lambda **_kw: _tool_use("tu-loop", "get_savings_summary", {}),
        )

        assert result["trace"]["steps"] == 2
        assert result["trace"]["stop_reason"] == "max_steps"
        assert "chưa thể hoàn tất" in result["reply"].lower()
