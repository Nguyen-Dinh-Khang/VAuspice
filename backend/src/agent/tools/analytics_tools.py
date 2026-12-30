"""
File: analytics_tools.py
Công dụng: Nhóm Tool thống kê & phân tích tài chính (Read-only) cho AI Agent.
Phạm vi sử dụng: Giao diện 3 (agent/tools/), chỉ gọi qua core.analytics_service.
"""

from typing import Any

from agent.registry import register_tool
from core.analytics_service import (
    compare_months as compare_months_service,
    get_savings_summary as get_savings_summary_service,
    summarize_by_category as summarize_by_category_service,
)


@register_tool(
    name="summarize_by_category",
    description=(
        "Tổng hợp tổng tiền, số lần và tỷ trọng phần trăm theo từng danh mục "
        "(ăn uống, đi lại, mua sắm, hóa đơn, lương...) trong một khoảng ngày. "
        "Dùng khi người dùng hỏi tiêu nhiều nhất vào khoản nào, cơ cấu chi tiêu, "
        "hoặc tổng tiền theo danh mục. Không dùng khi cần xem từng giao dịch lẻ."
    ),
    tier=2,
    schema={
        "type": "object",
        "properties": {
            "start_date": {"type": "string", "description": "Ngày bắt đầu (YYYY-MM-DD)"},
            "end_date": {"type": "string", "description": "Ngày kết thúc (YYYY-MM-DD)"},
            "tx_type": {
                "type": "string",
                "enum": ["expense", "income"],
                "description": "Loại giao dịch: 'expense' (chi tiêu) hoặc 'income' (thu nhập)",
            },
        },
        "required": ["start_date", "end_date"],
    },
)
def summarize_by_category_tool(
    user_id: str,
    start_date: str,
    end_date: str,
    tx_type: str = "expense",
) -> dict[str, Any]:
    """Bọc core.analytics_service.summarize_by_category cho AI Agent.

    Args:
        user_id: ID người dùng từ Cognito JWT (inject bởi Orchestrator).
        start_date: Ngày bắt đầu (YYYY-MM-DD).
        end_date: Ngày kết thúc (YYYY-MM-DD).
        tx_type: Loại giao dịch ('expense' | 'income').
    Returns:
        Dict tổng hợp theo danh mục.
    """
    return summarize_by_category_service(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        tx_type=tx_type,
    )


@register_tool(
    name="compare_months",
    description=(
        "So sánh tổng thu nhập và tổng chi tiêu giữa hai tháng bất kỳ "
        "(chênh lệch số tiền và phần trăm tăng/giảm). "
        "Dùng khi người dùng hỏi tháng này tiêu nhiều hơn hay ít hơn tháng trước, "
        "hoặc so sánh biến động thu chi giữa 2 tháng."
    ),
    tier=2,
    schema={
        "type": "object",
        "properties": {
            "month_a": {"type": "string", "description": "Tháng gốc (YYYY-MM)"},
            "month_b": {"type": "string", "description": "Tháng đối chiếu (YYYY-MM)"},
        },
        "required": ["month_a", "month_b"],
    },
)
def compare_months_tool(
    user_id: str,
    month_a: str,
    month_b: str,
) -> dict[str, Any]:
    """Bọc core.analytics_service.compare_months cho AI Agent.

    Args:
        user_id: ID người dùng từ Cognito JWT (inject bởi Orchestrator).
        month_a: Tháng gốc (YYYY-MM).
        month_b: Tháng đối chiếu (YYYY-MM).
    Returns:
        Dict số liệu 2 tháng và chênh lệch.
    """
    return compare_months_service(
        user_id=user_id,
        month_a=month_a,
        month_b=month_b,
    )


@register_tool(
    name="get_savings_summary",
    description=(
        "Xem tóm tắt số dư và mục tiêu tiết kiệm hiện tại của người dùng "
        "(quỹ dự phòng, tiền tích lũy, đã để dành được bao nhiêu). "
        "Dùng khi người dùng hỏi về tiến độ tiết kiệm. Không dùng để xem chi tiêu hằng ngày."
    ),
    tier=1,
    schema={
        "type": "object",
        "properties": {},
    },
)
def get_savings_summary_tool(user_id: str) -> dict[str, Any]:
    """Bọc core.analytics_service.get_savings_summary cho AI Agent.

    Args:
        user_id: ID người dùng từ Cognito JWT (inject bởi Orchestrator).
    Returns:
        Dict tóm tắt mục tiêu/số dư tiết kiệm.
    """
    return get_savings_summary_service(user_id=user_id)
