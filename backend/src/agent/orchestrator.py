"""
File: orchestrator.py
Công dụng: [Người 5 - UI 3] Điều phối ReAct Loop cho AI Agent (Generator, Verifier, State Manager, Terminator, Escalator).
Phạm vi sử dụng: Tầng agent/ — được gọi bởi handlers/agent_handler.py và scripts/dev_local_agent.py.
"""

from typing import Any, Callable

from agent import router
from agent.registry import ToolDefinition
from ai import agent_brain

DEFAULT_MAX_STEPS = 4


def _extract_final_text(content_blocks: list[dict[str, Any]]) -> str:
    parts = [
        str(block["text"])
        for block in content_blocks
        if isinstance(block, dict) and "text" in block
    ]
    return "\n".join(parts).strip()


def _execute_tool_with_retry(
    tool_def: ToolDefinition,
    user_id: str,
    tool_input: dict[str, Any],
) -> tuple[bool, dict[str, Any]]:
    """Thực thi tool an toàn: luôn inject user_id từ Python và retry 1 lần nếu idempotent.

    Args:
        tool_def: ToolDefinition lấy từ ToolRegistry/bộ tool đã route.
        user_id: ID người dùng từ Cognito JWT (ghi đè mọi giá trị user_id từ LLM).
        tool_input: Tham số đầu vào do LLM truyền xuống.
    Returns:
        Tuple (ok, payload_dict).
    """
    safe_args = {k: v for k, v in tool_input.items() if k != "user_id"}
    attempts = 2 if tool_def.idempotent else 1
    last_error = ""
    for _ in range(attempts):
        try:
            output = tool_def.handler(user_id=user_id, **safe_args)
            return True, output if isinstance(output, dict) else {"result": output}
        except ValueError as exc:
            # Lỗi validation từ core/ không retry vì gọi lại vẫn sai tham số.
            return False, {"error": str(exc)}
        except Exception as exc:
            last_error = str(exc)
    return False, {"error": last_error or "Tool execution failed"}


def _build_result(
    reply: str,
    blocks: list[dict[str, Any]],
    total_usage: dict[str, int],
    tools_used: list[str],
    steps: int,
    stop_reason: str,
) -> dict[str, Any]:
    return {
        "reply": reply,
        "blocks": blocks,
        "usage": total_usage,
        "tools_used": tools_used,
        "trace": {
            "steps": steps,
            "stop_reason": stop_reason,
        },
    }


def _handle_tool_uses(
    content_blocks: list[dict[str, Any]],
    tool_map: dict[str, ToolDefinition],
    user_id: str,
    tools_used: list[str],
) -> tuple[list[dict[str, Any]], str | None]:
    """Xử lý toàn bộ block toolUse trong 1 lượt phản hồi của LLM.

    Returns:
        Tuple (tool_result_blocks, blocked_tool_name).
        Nếu gặp tool có destructive=True, trả về blocked_tool_name để Escalator dừng ngay.
    """
    result_blocks: list[dict[str, Any]] = []
    for block in content_blocks:
        tool_use = block.get("toolUse") if isinstance(block, dict) else None
        if not isinstance(tool_use, dict):
            continue

        tool_use_id = str(tool_use.get("toolUseId") or "")
        tool_name = str(tool_use.get("name") or "")
        raw_input = tool_use.get("input")
        tool_input = raw_input if isinstance(raw_input, dict) else {}

        tool_def = tool_map.get(tool_name)
        if tool_def is None:
            result_blocks.append(
                {
                    "toolResult": {
                        "toolUseId": tool_use_id,
                        "status": "error",
                        "content": [{"json": {"error": f"Tool '{tool_name}' is not available"}}],
                    }
                }
            )
            continue

        if tool_def.destructive:
            return [], tool_name

        ok, payload = _execute_tool_with_retry(tool_def, user_id, tool_input)
        tools_used.append(tool_name)
        result_blocks.append(
            {
                "toolResult": {
                    "toolUseId": tool_use_id,
                    "status": "success" if ok else "error",
                    "content": [{"json": payload}],
                }
            }
        )
    return result_blocks, None


def run_agent(
    user_id: str,
    message: str,
    *,
    tools: list[ToolDefinition] | None = None,
    max_steps: int = DEFAULT_MAX_STEPS,
    converse_fn: Callable[..., dict[str, Any]] | None = None,
    route_fn: Callable[[str], list[ToolDefinition]] | None = None,
) -> dict[str, Any]:
    """Chạy vòng lặp ReAct cho 1 yêu cầu người dùng với giới hạn bước và kiểm tra an toàn.

    Args:
        user_id: ID người dùng từ Cognito JWT (không được rỗng).
        message: Nội dung câu hỏi từ người dùng (không được rỗng).
        tools: Danh sách ToolDefinition truyền trực tiếp (bỏ qua Router khi test).
        max_steps: Số vòng lặp tối đa (Terminator).
        converse_fn: Hàm gọi LLM tùy chọn (dùng mock trong unit test).
        route_fn: Hàm định tuyến tool tùy chọn (dùng mock trong unit test).
    Returns:
        Dict gồm reply, blocks, usage, tools_used, và trace (steps, stop_reason).
    """
    clean_message = (message or "").strip()
    if not clean_message:
        raise ValueError("message is required")

    selected_tools = (
        tools
        if tools is not None
        else (route_fn(clean_message) if route_fn is not None else router.route_tools(clean_message))
    )
    tool_map = {tool.name: tool for tool in selected_tools}
    tool_config = agent_brain.build_tool_config(selected_tools)
    converse = converse_fn if converse_fn is not None else agent_brain.converse_step

    # State Manager: khởi tạo lịch sử working memory, thống kê token & tool đã gọi.
    messages: list[dict[str, Any]] = [{"role": "user", "content": [{"text": clean_message}]}]
    total_usage = {"input_tokens": 0, "output_tokens": 0}
    tools_used: list[str] = []

    for step in range(1, max_steps + 1):
        # Generator: gọi LLM cho bước hiện tại.
        response = converse(messages=messages, tool_config=tool_config)
        usage = response.get("usage") or {}
        total_usage["input_tokens"] += int(usage.get("input_tokens", 0))
        total_usage["output_tokens"] += int(usage.get("output_tokens", 0))

        output_message = response.get("output_message") or {}
        content_blocks = response.get("content_blocks") or []
        stop_reason = str(response.get("stop_reason") or "end_turn")

        if stop_reason == "tool_use":
            messages.append(output_message)
            result_blocks, blocked_tool = _handle_tool_uses(
                content_blocks=content_blocks,
                tool_map=tool_map,
                user_id=user_id,
                tools_used=tools_used,
            )
            if blocked_tool is not None:
                # Escalator: chặn tool destructive và yêu cầu xác nhận từ người dùng.
                return _build_result(
                    reply=(
                        f"Hành động '{blocked_tool}' có thể thay đổi hoặc xóa dữ liệu. "
                        "Vui lòng xác nhận trước khi mình thực hiện."
                    ),
                    blocks=[{"type": "alert", "message": f"Cần xác nhận trước khi chạy {blocked_tool}."}],
                    total_usage=total_usage,
                    tools_used=tools_used,
                    steps=step,
                    stop_reason="confirmation_required",
                )
            messages.append({"role": "user", "content": result_blocks})
            continue

        # Verifier (Lớp 1 — tất định): chuẩn hóa JSON { reply, blocks }.
        raw_text = _extract_final_text(content_blocks)
        structured = agent_brain._parse_agent_response(raw_text)
        return _build_result(
            reply=structured["reply"],
            blocks=structured["blocks"],
            total_usage=total_usage,
            tools_used=tools_used,
            steps=step,
            stop_reason=stop_reason,
        )

    # Terminator & Escalator: chạm trần max_steps.
    return _build_result(
        reply=(
            "Mình chưa thể hoàn tất yêu cầu trong số bước xử lý cho phép. "
            "Bạn vui lòng diễn đạt cụ thể hơn (vd: nêu rõ tháng hoặc danh mục cần xem)."
        ),
        blocks=[{"type": "alert", "message": "Đã đạt giới hạn bước xử lý (max_steps)."}],
        total_usage=total_usage,
        tools_used=tools_used,
        steps=max_steps,
        stop_reason="max_steps",
    )
