"""
File: agent_brain.py
Công dụng: Đóng gói giao tiếp Amazon Bedrock (Nova Lite) qua Converse API và ép cấu trúc JSON đầu ra.
Phạm vi sử dụng: Giao diện 3 (được gọi bởi handlers/agent_handler.py và sau này là agent/orchestrator.py).
"""

import json
import re
from typing import Any

import boto3

from config import settings

_bedrock_client: Any = None
_ALLOWED_BLOCK_TYPES = frozenset({"metric_cards", "table", "chart", "alert"})

SYSTEM_PROMPT = """Bạn là trợ lý tài chính cá nhân thông minh của ứng dụng VAuspice.

[Vai trò & Phong cách]
- Trả lời bằng tiếng Việt tự nhiên, ngắn gọn, rõ ràng và hữu ích.
- Đơn vị tiền tệ mặc định là VND; múi giờ mặc định là Asia/Ho_Chi_Minh (UTC+7).

[Ràng buộc bắt buộc]
- Tuyệt đối KHÔNG bịa đặt số liệu giao dịch, số dư hoặc ngân sách.
- Khi có công cụ (tools) phù hợp để tra cứu số liệu cá nhân, hãy gọi công cụ trước khi trả lời; nếu không có công cụ phù hợp hoặc chưa có dữ liệu thực tế, hãy nói rõ là hiện chưa tra cứu được dữ liệu của người dùng và đưa ra gợi ý phù hợp.

[Định dạng đầu ra]
Chỉ trả về duy nhất một JSON object hợp lệ (không thêm văn bản giải thích ngoài JSON) theo cấu trúc:
{
  "reply": "Câu trả lời tiếng Việt cho người dùng",
  "blocks": []
}

Trong đó `blocks` là danh sách (có thể rỗng) các phần tử thuộc 4 loại:
- {"type": "metric_cards", "items": [{"label": "...", "value": 0, "unit": "VND"}]}
- {"type": "table", "title": "...", "columns": ["..."], "rows": [["..."]]}
- {"type": "chart", "chart_type": "pie|bar|line", "title": "...", "data": [{"label": "...", "value": 0}]}
- {"type": "alert", "message": "..."}
"""


def _get_bedrock_client() -> Any:
    """Khởi tạo hoặc tái sử dụng boto3 bedrock-runtime client cho Lambda warm start."""
    global _bedrock_client
    if _bedrock_client is None:
        _bedrock_client = boto3.client("bedrock-runtime")
    return _bedrock_client


def _strip_code_fence(text: str) -> str:
    """Loại bỏ markdown code fence ```json ... ``` nếu model bọc quanh JSON."""
    cleaned = text.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else cleaned


def _parse_agent_response(raw_text: str) -> dict[str, Any]:
    """Chuyển chuỗi phản hồi từ LLM thành dict chuẩn gồm reply và blocks.

    Args:
        raw_text: Chuỗi văn bản thô trả về từ Bedrock Converse API.
    Returns:
        Dict có 2 khóa `reply` (str) và `blocks` (list).
    """
    cleaned = _strip_code_fence(raw_text)
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        return {"reply": raw_text.strip(), "blocks": []}

    if not isinstance(parsed, dict):
        return {"reply": raw_text.strip(), "blocks": []}

    reply = str(parsed.get("reply") or raw_text).strip()
    raw_blocks = parsed.get("blocks")
    blocks: list[dict[str, Any]] = []
    if isinstance(raw_blocks, list):
        for item in raw_blocks:
            if isinstance(item, dict) and item.get("type") in _ALLOWED_BLOCK_TYPES:
                blocks.append(item)

    return {"reply": reply, "blocks": blocks}


def _extract_text_from_converse(response: dict[str, Any]) -> str:
    """Lấy phần text đầu tiên từ cấu trúc output của Bedrock Converse API."""
    contents = response.get("output", {}).get("message", {}).get("content", [])
    parts = [str(part["text"]) for part in contents if isinstance(part, dict) and "text" in part]
    return "\n".join(parts).strip()


def ask_agent(message: str) -> dict[str, Any]:
    """Gửi câu hỏi 1 lượt tới Amazon Bedrock (Nova Lite) và trả về JSON có cấu trúc.

    Args:
        message: Nội dung câu hỏi từ người dùng (không được rỗng).
    Returns:
        Dict gồm `reply`, `blocks` và `usage` (`input_tokens`, `output_tokens`).
    Raises:
        ValueError: Nếu `message` rỗng.
        RuntimeError: Nếu gọi Bedrock thất bại hoặc model trả về rỗng.
    """
    clean_message = (message or "").strip()
    if not clean_message:
        raise ValueError("message is required")

    client = _get_bedrock_client()
    try:
        response = client.converse(
            modelId=settings.agent_model_id,
            system=[{"text": SYSTEM_PROMPT}],
            messages=[{"role": "user", "content": [{"text": clean_message}]}],
            inferenceConfig={"temperature": 0.2, "maxTokens": 1024},
        )
    except Exception as exc:
        raise RuntimeError(f"Bedrock converse failed: {exc}") from exc

    raw_text = _extract_text_from_converse(response)
    if not raw_text:
        raise RuntimeError("Bedrock returned empty response")

    structured = _parse_agent_response(raw_text)
    usage = response.get("usage") or {}
    return {
        "reply": structured["reply"],
        "blocks": structured["blocks"],
        "usage": {
            "input_tokens": int(usage.get("inputTokens", 0)),
            "output_tokens": int(usage.get("outputTokens", 0)),
        },
    }


def build_tool_config(tools: list[Any]) -> dict[str, Any] | None:
    """Chuyển danh sách ToolDefinition sang định dạng toolConfig của Bedrock Converse API.

    Args:
        tools: Danh sách ToolDefinition (có name, description, schema).
    Returns:
        Dict toolConfig hợp lệ, hoặc None nếu danh sách rỗng.
    """
    if not tools:
        return None
    return {
        "tools": [
            {
                "toolSpec": {
                    "name": tool.name,
                    "description": tool.description,
                    "inputSchema": {"json": tool.schema},
                }
            }
            for tool in tools
        ]
    }


def converse_step(
    messages: list[dict[str, Any]],
    *,
    tool_config: dict[str, Any] | None = None,
    system_prompt: str = SYSTEM_PROMPT,
    temperature: float = 0.2,
    max_tokens: int = 1024,
) -> dict[str, Any]:
    """Thực hiện 1 lượt gọi Bedrock Converse API cho vòng lặp multi-turn của Orchestrator.

    Args:
        messages: Lịch sử messages theo chuẩn Bedrock Converse (user / assistant / toolResult).
        tool_config: Cấu hình tool từ build_tool_config (tùy chọn).
        system_prompt: System prompt sử dụng cho lượt gọi.
        temperature: Độ sáng tạo của model.
        max_tokens: Giới hạn token đầu ra.
    Returns:
        Dict gồm stop_reason, content_blocks, output_message, và usage.
    Raises:
        RuntimeError: Nếu gọi Bedrock thất bại.
    """
    client = _get_bedrock_client()
    kwargs: dict[str, Any] = {
        "modelId": settings.agent_model_id,
        "system": [{"text": system_prompt}],
        "messages": messages,
        "inferenceConfig": {"temperature": temperature, "maxTokens": max_tokens},
    }
    if tool_config:
        kwargs["toolConfig"] = tool_config

    try:
        response = client.converse(**kwargs)
    except Exception as exc:
        raise RuntimeError(f"Bedrock converse failed: {exc}") from exc

    output_message = response.get("output", {}).get("message", {}) or {}
    content_blocks = output_message.get("content", [])
    usage = response.get("usage") or {}
    return {
        "stop_reason": str(response.get("stopReason") or "end_turn"),
        "content_blocks": content_blocks if isinstance(content_blocks, list) else [],
        "output_message": output_message,
        "usage": {
            "input_tokens": int(usage.get("inputTokens", 0)),
            "output_tokens": int(usage.get("outputTokens", 0)),
        },
    }
