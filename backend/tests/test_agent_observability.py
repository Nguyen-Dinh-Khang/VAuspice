"""
File: test_agent_observability.py
Công dụng: Unit test (TDD) cho structured JSON logging, trace_id và đo latency/token trong handlers/agent_handler.py.
Phạm vi sử dụng: Kiểm thử Giai đoạn 2 (Observability) bằng mock agent_brain và pytest caplog.
"""

import json
import logging
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest

from handlers import agent_handler

_REQUIRED_LOG_FIELDS = {
    "event",
    "trace_id",
    "user_id",
    "route_key",
    "status",
    "http_status",
    "error_code",
    "executed_tools",
    "step_count",
    "blocks_count",
    "message_len",
    "latency_ms",
    "input_tokens",
    "output_tokens",
    "total_tokens",
}


def _make_agent_event(
    body: dict[str, Any] | None = None,
    route_key: str = "POST /api/agent/chat",
    user_id: str = "user-obs-1",
) -> dict[str, Any]:
    return {
        "routeKey": route_key,
        "requestContext": {"authorizer": {"jwt": {"claims": {"sub": user_id}}}},
        "pathParameters": {},
        "queryStringParameters": {},
        "body": json.dumps(body) if body is not None else None,
    }


def _extract_agent_logs(caplog: pytest.LogCaptureFixture) -> list[tuple[str, dict[str, Any]]]:
    """Tách các record JSON log có event='agent_chat' từ logger vauspice."""
    logs: list[tuple[str, dict[str, Any]]] = []
    for record in caplog.records:
        if record.name != "vauspice":
            continue
        try:
            payload = json.loads(record.getMessage())
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict) and payload.get("event") == "agent_chat":
            logs.append((record.levelname, payload))
    return logs


def test_agent_handler_logs_structured_json_on_success(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    from agent import orchestrator

    monkeypatch.setattr(
        orchestrator,
        "run_agent",
        lambda user_id, message: {
            "reply": "Bạn đã chi 2.000.000 VND.",
            "blocks": [{"type": "alert", "message": "Gần chạm ngân sách"}],
            "usage": {"input_tokens": 120, "output_tokens": 45},
            "tools_used": ["summarize_by_category"],
            "trace": {"steps": 2, "stop_reason": "end_turn"},
        },
    )
    fake_context = SimpleNamespace(aws_request_id="aws-req-xyz-123")
    message = "Tháng này tôi tiêu bao nhiêu?"

    with caplog.at_level(logging.INFO, logger="vauspice"):
        resp = agent_handler.lambda_handler(_make_agent_event(body={"message": message}), fake_context)

    assert resp["statusCode"] == 200
    logs = _extract_agent_logs(caplog)
    assert len(logs) == 1
    level, payload = logs[0]
    assert level == "INFO"
    assert _REQUIRED_LOG_FIELDS.issubset(payload.keys())
    assert payload["trace_id"] == "aws-req-xyz-123"
    assert payload["user_id"] == "user-obs-1"
    assert payload["route_key"] == "POST /api/agent/chat"
    assert payload["status"] == "ok"
    assert payload["http_status"] == 200
    assert payload["error_code"] is None
    assert payload["executed_tools"] == ["summarize_by_category"]
    assert payload["step_count"] == 2
    assert payload["blocks_count"] == 1
    assert payload["message_len"] == len(message)
    assert payload["latency_ms"] >= 0
    assert payload["input_tokens"] == 120
    assert payload["output_tokens"] == 45
    assert payload["total_tokens"] == 165


def test_agent_handler_generates_uuid_trace_id_when_context_missing(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    from agent import orchestrator

    monkeypatch.setattr(
        orchestrator,
        "run_agent",
        lambda user_id, message: {
            "reply": "OK",
            "blocks": [],
            "usage": {"input_tokens": 10, "output_tokens": 5},
            "tools_used": [],
            "trace": {"steps": 1, "stop_reason": "end_turn"},
        },
    )

    with caplog.at_level(logging.INFO, logger="vauspice"):
        resp = agent_handler.lambda_handler(_make_agent_event(body={"message": "Chào"}), None)

    assert resp["statusCode"] == 200
    logs = _extract_agent_logs(caplog)
    assert len(logs) == 1
    trace_id = logs[0][1]["trace_id"]
    UUID(trace_id)  # Raise ValueError nếu không phải UUID hợp lệ


def test_agent_handler_logs_validation_error_400(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger="vauspice"):
        resp = agent_handler.lambda_handler(_make_agent_event(body={"message": "   "}), None)

    assert resp["statusCode"] == 400
    logs = _extract_agent_logs(caplog)
    assert len(logs) == 1
    level, payload = logs[0]
    assert level == "WARNING"
    assert payload["status"] == "error"
    assert payload["http_status"] == 400
    assert payload["error_code"] == "VALIDATION_ERROR"
    assert payload["step_count"] == 0
    assert payload["total_tokens"] == 0
    assert payload["latency_ms"] >= 0


def test_agent_handler_logs_bedrock_error_502(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    from agent import orchestrator

    def _boom(user_id: str, message: str) -> dict[str, Any]:
        raise RuntimeError("Bedrock throttled")

    monkeypatch.setattr(orchestrator, "run_agent", _boom)

    with caplog.at_level(logging.INFO, logger="vauspice"):
        resp = agent_handler.lambda_handler(_make_agent_event(body={"message": "Kiểm tra"}), None)

    assert resp["statusCode"] == 502
    logs = _extract_agent_logs(caplog)
    assert len(logs) == 1
    level, payload = logs[0]
    assert level == "ERROR"
    assert payload["status"] == "error"
    assert payload["http_status"] == 502
    assert payload["error_code"] == "AI_SERVICE_ERROR"
    assert payload["step_count"] == 1
    assert payload["latency_ms"] >= 0


def test_agent_handler_logs_health_check_without_message(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger="vauspice"):
        resp = agent_handler.lambda_handler(_make_agent_event(body={}), None)

    assert resp["statusCode"] == 200
    logs = _extract_agent_logs(caplog)
    assert len(logs) == 1
    level, payload = logs[0]
    assert level == "INFO"
    assert payload["status"] == "ok"
    assert payload["http_status"] == 200
    assert payload["step_count"] == 0
    assert payload["message_len"] == 0


def test_agent_handler_does_not_log_sensitive_message_or_reply(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    from agent import orchestrator

    secret_message = "Số tài khoản 99887766 lương 50 triệu"
    secret_reply = "Dữ liệu mật của bạn đã được xử lý 99887766"
    monkeypatch.setattr(
        orchestrator,
        "run_agent",
        lambda user_id, message: {
            "reply": secret_reply,
            "blocks": [],
            "usage": {"input_tokens": 20, "output_tokens": 10},
            "tools_used": [],
            "trace": {"steps": 1, "stop_reason": "end_turn"},
        },
    )

    with caplog.at_level(logging.INFO, logger="vauspice"):
        resp = agent_handler.lambda_handler(_make_agent_event(body={"message": secret_message}), None)

    assert resp["statusCode"] == 200
    raw_logs = "\n".join(record.getMessage() for record in caplog.records)
    assert secret_message not in raw_logs
    assert secret_reply not in raw_logs


def test_agent_handler_logs_unexpected_error_500_without_stack_trace(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    from agent import orchestrator

    def _boom(user_id: str, message: str) -> dict[str, Any]:
        raise KeyError("secret_internal_db_field")

    monkeypatch.setattr(orchestrator, "run_agent", _boom)

    with caplog.at_level(logging.INFO, logger="vauspice"):
        resp = agent_handler.lambda_handler(_make_agent_event(body={"message": "Kiểm tra"}), None)

    assert resp["statusCode"] == 500
    body = json.loads(resp["body"])
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "secret_internal_db_field" not in resp["body"]
    logs = _extract_agent_logs(caplog)
    assert len(logs) == 1
    assert logs[0][0] == "ERROR"
    assert logs[0][1]["http_status"] == 500
    assert logs[0][1]["error_code"] == "INTERNAL_ERROR"
