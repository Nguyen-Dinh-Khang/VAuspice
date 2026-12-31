"""
File: test_agent_brain.py
Công dụng: Unit test (TDD) cho ai/agent_brain.py và luồng chat 1 lượt trong handlers/agent_handler.py.
Phạm vi sử dụng: Kiểm thử Giai đoạn 1 (Model API, System Prompt & Structured Output) bằng mock Bedrock.
"""

import json
from typing import Any

import pytest

from handlers import agent_handler


def _make_agent_event(
    body: dict[str, Any] | None = None,
    route_key: str = "POST /api/agent/chat",
    user_id: str = "user-test-1",
) -> dict[str, Any]:
    return {
        "routeKey": route_key,
        "requestContext": {"authorizer": {"jwt": {"claims": {"sub": user_id}}}},
        "pathParameters": {},
        "queryStringParameters": {},
        "body": json.dumps(body) if body is not None else None,
    }


class _FakeBedrockClient:
    """Mock boto3 bedrock-runtime client cho unit test."""

    def __init__(self, response_text: str | None = None, error: Exception | None = None) -> None:
        self.response_text = response_text
        self.error = error
        self.last_kwargs: dict[str, Any] = {}

    def converse(self, **kwargs: Any) -> dict[str, Any]:
        self.last_kwargs = kwargs
        if self.error is not None:
            raise self.error
        return {
            "output": {
                "message": {
                    "role": "assistant",
                    "content": [{"text": self.response_text or ""}],
                }
            },
            "usage": {"inputTokens": 120, "outputTokens": 45},
        }


def test_ask_agent_parses_structured_json(monkeypatch: pytest.MonkeyPatch) -> None:
    from ai import agent_brain

    payload = {
        "reply": "Hiện tại mình chưa có dữ liệu giao dịch của bạn để thống kê.",
        "blocks": [{"type": "alert", "message": "Chưa kết nối công cụ tra cứu dữ liệu."}],
    }
    fake_client = _FakeBedrockClient(response_text=json.dumps(payload, ensure_ascii=False))
    monkeypatch.setattr(agent_brain, "_get_bedrock_client", lambda: fake_client)

    result = agent_brain.ask_agent("Tháng này tôi tiêu hết bao nhiêu?")

    assert result["reply"] == payload["reply"]
    assert result["blocks"] == payload["blocks"]
    assert result["usage"] == {"input_tokens": 120, "output_tokens": 45}
    assert "VND" in fake_client.last_kwargs["system"][0]["text"]
    assert fake_client.last_kwargs["messages"][0]["content"][0]["text"] == "Tháng này tôi tiêu hết bao nhiêu?"


def test_ask_agent_strips_markdown_json_fence(monkeypatch: pytest.MonkeyPatch) -> None:
    from ai import agent_brain

    fenced = '```json\n{"reply": "Xin chào!", "blocks": []}\n```'
    fake_client = _FakeBedrockClient(response_text=fenced)
    monkeypatch.setattr(agent_brain, "_get_bedrock_client", lambda: fake_client)

    result = agent_brain.ask_agent("Chào bạn")

    assert result["reply"] == "Xin chào!"
    assert result["blocks"] == []


def test_ask_agent_falls_back_on_plain_text(monkeypatch: pytest.MonkeyPatch) -> None:
    from ai import agent_brain

    fake_client = _FakeBedrockClient(response_text="Tôi là trợ lý tài chính VAuspice.")
    monkeypatch.setattr(agent_brain, "_get_bedrock_client", lambda: fake_client)

    result = agent_brain.ask_agent("Bạn là ai?")

    assert result["reply"] == "Tôi là trợ lý tài chính VAuspice."
    assert result["blocks"] == []


def test_ask_agent_rejects_empty_message() -> None:
    from ai import agent_brain

    with pytest.raises(ValueError):
        agent_brain.ask_agent("   ")


def test_agent_handler_single_turn_success(monkeypatch: pytest.MonkeyPatch) -> None:
    from agent import orchestrator

    monkeypatch.setattr(
        orchestrator,
        "run_agent",
        lambda user_id, message: {
            "reply": f"Đã nhận: {message}",
            "blocks": [{"type": "metric_cards", "items": [{"label": "Ngân sách", "value": 0, "unit": "VND"}]}],
            "usage": {"input_tokens": 10, "output_tokens": 5},
            "tools_used": [],
            "trace": {"steps": 1, "stop_reason": "end_turn"},
        },
    )

    resp = agent_handler.lambda_handler(
        _make_agent_event(body={"message": "Kiểm tra giúp tôi"}),
        None,
    )
    assert resp["statusCode"] == 200
    data = json.loads(resp["body"])
    assert data["user_id"] == "user-test-1"
    assert data["reply"] == "Đã nhận: Kiểm tra giúp tôi"
    assert len(data["blocks"]) == 1
    assert data["executed_tools"] == []


def test_agent_handler_empty_message_returns_400() -> None:
    resp = agent_handler.lambda_handler(
        _make_agent_event(body={"message": "   "}),
        None,
    )
    assert resp["statusCode"] == 400
    assert json.loads(resp["body"])["error"]["code"] == "VALIDATION_ERROR"


def test_agent_handler_bedrock_error_returns_502(monkeypatch: pytest.MonkeyPatch) -> None:
    from agent import orchestrator

    def _boom(user_id: str, message: str) -> dict[str, Any]:
        raise RuntimeError("Bedrock unavailable")

    monkeypatch.setattr(orchestrator, "run_agent", _boom)

    resp = agent_handler.lambda_handler(
        _make_agent_event(body={"message": "Xin chào"}),
        None,
    )
    assert resp["statusCode"] == 502
    assert json.loads(resp["body"])["error"]["code"] == "AI_SERVICE_ERROR"


def test_build_tool_config_formats_bedrock_spec() -> None:
    from agent.registry import ToolDefinition
    from ai import agent_brain

    tool = ToolDefinition(
        name="compare_months",
        description="So sánh 2 tháng",
        schema={
            "type": "object",
            "properties": {"month_a": {"type": "string"}, "month_b": {"type": "string"}},
            "required": ["month_a", "month_b"],
        },
        tier=2,
        module="agent.tools.analytics_tools",
        handler=lambda user_id, month_a, month_b: {},
    )

    config = agent_brain.build_tool_config([tool])

    assert config == {
        "tools": [
            {
                "toolSpec": {
                    "name": "compare_months",
                    "description": "So sánh 2 tháng",
                    "inputSchema": {"json": tool.schema},
                }
            }
        ]
    }


def test_build_tool_config_empty_returns_none() -> None:
    from ai import agent_brain

    assert agent_brain.build_tool_config([]) is None


def test_converse_step_returns_tool_use_stop_reason(monkeypatch: pytest.MonkeyPatch) -> None:
    from ai import agent_brain

    class _ToolUseClient:
        def __init__(self) -> None:
            self.last_kwargs: dict[str, Any] = {}

        def converse(self, **kwargs: Any) -> dict[str, Any]:
            self.last_kwargs = kwargs
            return {
                "stopReason": "tool_use",
                "output": {
                    "message": {
                        "role": "assistant",
                        "content": [
                            {"text": "Để mình kiểm tra dữ liệu."},
                            {
                                "toolUse": {
                                    "toolUseId": "tu-1",
                                    "name": "get_savings_summary",
                                    "input": {},
                                }
                            },
                        ],
                    }
                },
                "usage": {"inputTokens": 90, "outputTokens": 30},
            }

    fake_client = _ToolUseClient()
    monkeypatch.setattr(agent_brain, "_get_bedrock_client", lambda: fake_client)

    tool_config = {"tools": [{"toolSpec": {"name": "get_savings_summary", "description": "x", "inputSchema": {"json": {"type": "object", "properties": {}}}}}]}
    result = agent_brain.converse_step(
        messages=[{"role": "user", "content": [{"text": "Tôi tiết kiệm được bao nhiêu?"}]}],
        tool_config=tool_config,
    )

    assert result["stop_reason"] == "tool_use"
    assert result["usage"] == {"input_tokens": 90, "output_tokens": 30}
    assert result["output_message"]["role"] == "assistant"
    assert result["content_blocks"][1]["toolUse"]["name"] == "get_savings_summary"
    assert fake_client.last_kwargs["toolConfig"] == tool_config
