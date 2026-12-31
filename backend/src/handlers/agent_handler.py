"""
File: agent_handler.py
Công dụng: [Người 5 - UI 3] Lambda entrypoint phục vụ Giao diện 3 (Chat AI Agent & Semantic Tool Routing).
Phạm vi sử dụng: Nhóm API Giao diện 3 (POST /api/agent/chat).

================================================================================
HƯỚNG DẪN & QUY TẮC BẮT BUỘC (DÀNH CHO NGƯỜI 5 & AI ASSISTANT ĐỌC FILE NÀY)
================================================================================
1. VAI TRÒ TẦNG HANDLER (CHỈ ĐIỀU PHỐI HTTP):
   - File này chỉ nhận `POST /api/agent/chat`, lấy `user_id` từ JWT, đọc `message` (và `session_id` nếu có)
     từ `parse_json_body(event)`, rồi chuyển xuống `agent/orchestrator.py` xử lý.
   - CẤM: Không viết vòng lặp gọi Bedrock LLM hay `if/elif` map tên tool tại đây.
   - BẮT BUỘC GIỮ: Dòng `import agent.tools` ở đầu file để kích hoạt auto-discovery toàn bộ `@register_tool`.

2. LUỒNG XỬ LÝ MỤC TIÊU (TRIỂN KHAI TRONG `agent/` & `ai/`):
   - `ai/embedder.py` (Titan Embeddings v2) -> vector hóa câu hỏi người dùng.
   - `agent/router.py` -> truy vấn bảng DynamoDB `FinanceToolVectors` lấy Top-K Tool liên quan nhất.
   - `ai/agent_brain.py` (Bedrock Nova Lite) -> suy luận & chọn Tool Call.
   - `agent/orchestrator.py` -> thực thi `ToolRegistry.get(tool_name).handler(user_id=user_id, **args)`
     và tổng hợp câu trả lời cuối.

3. FORMAT JSON PHẢN HỒI CHUẨN CHO FRONTEND UI 3:
   - `ok({"user_id": user_id, "reply": str, "blocks": list, "executed_tools": list, "alert": dict})`
================================================================================
"""

import json
import time
import uuid
from typing import Any

import agent.tools  # noqa: F401 - Kích hoạt auto-discovery toàn bộ tool
from agent import orchestrator
from agent.registry import ToolRegistry
from handlers.response import error, extract_user_id, logger, ok, parse_json_body


def _get_trace_id(context: Any) -> str:
    """Lấy aws_request_id từ Lambda context hoặc sinh UUID dự phòng khi chạy local/test."""
    request_id = getattr(context, "aws_request_id", None)
    if request_id and str(request_id).strip():
        return str(request_id).strip()
    return str(uuid.uuid4())


def _log_agent_event(
    *,
    trace_id: str,
    user_id: str,
    route_key: str,
    http_status: int,
    started_at: float,
    error_code: str | None = None,
    executed_tools: list[str] | None = None,
    step_count: int = 0,
    blocks_count: int = 0,
    message_len: int = 0,
    input_tokens: int = 0,
    output_tokens: int = 0,
) -> None:
    """Ghi 1 dòng structured JSON log phục vụ CloudWatch Logs Insights.

    Không ghi nội dung thô `message`/`reply` để tránh lộ dữ liệu tài chính nhạy cảm (PII).
    """
    latency_ms = round((time.perf_counter() - started_at) * 1000, 2)
    payload = {
        "event": "agent_chat",
        "trace_id": trace_id,
        "user_id": user_id,
        "route_key": route_key,
        "status": "ok" if http_status < 400 else "error",
        "http_status": http_status,
        "error_code": error_code,
        "executed_tools": executed_tools if executed_tools is not None else [],
        "step_count": step_count,
        "blocks_count": blocks_count,
        "message_len": message_len,
        "latency_ms": latency_ms,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
    }
    serialized = json.dumps(payload, ensure_ascii=False)
    if http_status >= 500:
        logger.error(serialized)
    elif http_status >= 400:
        logger.warning(serialized)
    else:
        logger.info(serialized)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Điều phối request chat AI Agent cho Giao diện 3.

    Args:
        event: API Gateway HTTP API event.
        context: AWS Lambda context.
    Returns:
        HTTP response dict chứa reply, blocks[], executed_tools[] và alert.
    """
    # Dùng perf_counter (monotonic clock) để latency_ms không bị lệch khi server đồng bộ giờ NTP.
    started_at = time.perf_counter()
    trace_id = _get_trace_id(context)
    route_key = event.get("routeKey", "")
    user_id = extract_user_id(event)

    if route_key != "POST /api/agent/chat":
        _log_agent_event(
            trace_id=trace_id,
            user_id=user_id,
            route_key=route_key,
            http_status=404,
            started_at=started_at,
            error_code="NOT_FOUND",
        )
        return error("NOT_FOUND", f"Unsupported route: {route_key}", 404)

    try:
        body = parse_json_body(event, allow_empty=True)
    except ValueError as exc:
        _log_agent_event(
            trace_id=trace_id,
            user_id=user_id,
            route_key=route_key,
            http_status=400,
            started_at=started_at,
            error_code="VALIDATION_ERROR",
        )
        return error("VALIDATION_ERROR", str(exc), 400)

    if "message" not in body:
        registered_count = len(ToolRegistry.list_tools())
        _log_agent_event(
            trace_id=trace_id,
            user_id=user_id,
            route_key=route_key,
            http_status=200,
            started_at=started_at,
        )
        return ok({
            "user_id": user_id,
            "reply": f"Agent đã sẵn sàng với {registered_count} tool đã đăng ký.",
            "blocks": [],
            "executed_tools": [],
            "alert": {"is_over_budget": False, "message": None},
        })

    message = str(body.get("message") or "").strip()
    message_len = len(message)
    if not message:
        _log_agent_event(
            trace_id=trace_id,
            user_id=user_id,
            route_key=route_key,
            http_status=400,
            started_at=started_at,
            error_code="VALIDATION_ERROR",
            message_len=message_len,
        )
        return error("VALIDATION_ERROR", "message must not be empty", 400)

    try:
        ai_result = orchestrator.run_agent(user_id=user_id, message=message)
    except ValueError as exc:
        _log_agent_event(
            trace_id=trace_id,
            user_id=user_id,
            route_key=route_key,
            http_status=400,
            started_at=started_at,
            error_code="VALIDATION_ERROR",
            step_count=1,
            message_len=message_len,
        )
        return error("VALIDATION_ERROR", str(exc), 400)
    except RuntimeError:
        _log_agent_event(
            trace_id=trace_id,
            user_id=user_id,
            route_key=route_key,
            http_status=502,
            started_at=started_at,
            error_code="AI_SERVICE_ERROR",
            step_count=1,
            message_len=message_len,
        )
        return error("AI_SERVICE_ERROR", "AI service is temporarily unavailable.", 502)
    except Exception:
        # Chốt chặn cuối cùng: không để lộ stack trace ra response khi gặp lỗi ngoài dự kiến.
        _log_agent_event(
            trace_id=trace_id,
            user_id=user_id,
            route_key=route_key,
            http_status=500,
            started_at=started_at,
            error_code="INTERNAL_ERROR",
            step_count=1,
            message_len=message_len,
        )
        return error("INTERNAL_ERROR", "An unexpected error occurred.", 500)

    usage = ai_result.get("usage") or {}
    blocks = ai_result["blocks"]
    executed_tools = ai_result.get("tools_used") or []
    trace = ai_result.get("trace") or {}
    step_count = int(trace.get("steps", 1))
    _log_agent_event(
        trace_id=trace_id,
        user_id=user_id,
        route_key=route_key,
        http_status=200,
        started_at=started_at,
        executed_tools=executed_tools,
        step_count=step_count,
        blocks_count=len(blocks),
        message_len=message_len,
        input_tokens=int(usage.get("input_tokens", 0)),
        output_tokens=int(usage.get("output_tokens", 0)),
    )
    return ok({
        "user_id": user_id,
        "reply": ai_result["reply"],
        "blocks": blocks,
        "executed_tools": executed_tools,
        "alert": {"is_over_budget": False, "message": None},
    })
