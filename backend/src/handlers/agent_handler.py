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

from typing import Any

import agent.tools  # noqa: F401 - Kích hoạt auto-discovery toàn bộ tool
from agent.registry import ToolRegistry
from ai import agent_brain
from handlers.response import error, extract_user_id, logger, ok, parse_json_body


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Điều phối request chat AI Agent cho Giao diện 3.

    Args:
        event: API Gateway HTTP API event.
        context: AWS Lambda context.
    Returns:
        HTTP response dict chứa reply, blocks[], executed_tools[] và alert.
    """
    route_key = event.get("routeKey", "")
    if route_key != "POST /api/agent/chat":
        return error("NOT_FOUND", f"Unsupported route: {route_key}", 404)

    user_id = extract_user_id(event)
    logger.info("agent_handler route=%s user=%s", route_key, user_id)
    try:
        body = parse_json_body(event, allow_empty=True)
    except ValueError as exc:
        return error("VALIDATION_ERROR", str(exc), 400)

    if "message" not in body:
        registered_count = len(ToolRegistry.list_tools())
        return ok({
            "user_id": user_id,
            "reply": f"Agent đã sẵn sàng với {registered_count} tool đã đăng ký.",
            "blocks": [],
            "executed_tools": [],
            "alert": {"is_over_budget": False, "message": None},
        })

    message = str(body.get("message") or "").strip()
    if not message:
        return error("VALIDATION_ERROR", "message must not be empty", 400)

    try:
        ai_result = agent_brain.ask_agent(message)
    except ValueError as exc:
        return error("VALIDATION_ERROR", str(exc), 400)
    except RuntimeError as exc:
        logger.error("agent_brain failed user=%s error=%s", user_id, exc)
        return error("AI_SERVICE_ERROR", "AI service is temporarily unavailable.", 502)

    return ok({
        "user_id": user_id,
        "reply": ai_result["reply"],
        "blocks": ai_result["blocks"],
        "executed_tools": [],
        "alert": {"is_over_budget": False, "message": None},
    })
