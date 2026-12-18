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
    from ai import agent_brain

    monkeypatch.setattr(
        agent_brain,
        "ask_agent",
        lambda msg: {
            "reply": f"Đã nhận: {msg}",
            "blocks": [{"type": "metric_cards", "items": [{"label": "Ngân sách", "value": 0, "unit": "VND"}]}],
            "usage": {"input_tokens": 10, "output_tokens": 5},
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
    from ai import agent_brain

    def _boom(_msg: str) -> dict[str, Any]:
        raise RuntimeError("Bedrock unavailable")

    monkeypatch.setattr(agent_brain, "ask_agent", _boom)

    resp = agent_handler.lambda_handler(
        _make_agent_event(body={"message": "Xin chào"}),
        None,
    )
    assert resp["statusCode"] == 502
    assert json.loads(resp["body"])["error"]["code"] == "AI_SERVICE_ERROR"
