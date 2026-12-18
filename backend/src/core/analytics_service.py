"""
File: analytics_service.py
Công dụng: [Người 5 - UI 3] Nghiệp vụ truy vấn & thống kê read-only phục vụ các Tool của AI Agent.
Phạm vi sử dụng: Tầng core/ (sở hữu riêng bởi Người 5, phục vụ agent/tools/).

================================================================================
HƯỚNG DẪN & QUY TẮC BẮT BUỘC (DÀNH CHO NGƯỜI 5 & AI ASSISTANT ĐỌC FILE NÀY)
================================================================================
1. VAI TRÒ TẦNG CORE (SỞ HỮU RIÊNG CỦA NGƯỜI 5 - UI 3 AGENT):
   - Toàn bộ truy vấn DB cho AI Agent Tools đi qua file này (không gọi thẳng `storage/` từ `agent/tools/`).
   - CẤM: Không import `handlers.response` (`ok`, `error`); không chỉnh sửa dữ liệu DB nếu tool chỉ đọc.
   - BẢO TOÀN INTERFACE: Giữ nguyên chữ ký `list_transactions(user_id, start_date, end_date, tx_type, category, tag)`
     vì `agent/tools/transaction_tools.py` đang gọi theo đúng chữ ký này.

2. CÁC REPO ĐƯỢC PHÉP GỌI (KHÔNG SỬA `storage/`):
   - `storage.dynamodb_repo`: `list_transactions_between`, `get_month_record`, `list_month_records`, `get_savings_record`.
================================================================================
"""

from typing import Any

from storage import dynamodb_repo


def list_transactions(
    user_id: str,
    start_date: str,
    end_date: str,
    tx_type: str | None = None,
    category: str | None = None,
    tag: str | None = None,
) -> list[dict[str, Any]]:
    """[MẪU] Truy vấn danh sách giao dịch trong khoảng thời gian cho Agent Tool.

    Args:
        user_id: ID người dùng từ Cognito.
        start_date: Ngày bắt đầu (YYYY-MM-DD).
        end_date: Ngày kết thúc (YYYY-MM-DD).
        tx_type: Lọc 'expense' hoặc 'income' (tùy chọn).
        category: Lọc theo danh mục chính (tùy chọn).
        tag: Lọc theo nhãn phụ trong tags (tùy chọn).
    Returns:
        Danh sách giao dịch dạng dict.
    """
    items = dynamodb_repo.list_transactions_between(user_id, start_date, end_date)
    return [
        tx
        for tx in items
        if (not tx_type or tx.get("type") == tx_type)
        and (not category or tx.get("category") == category)
        and (not tag or tag in (tx.get("tags") or []))
    ]


# === [KHU VỰC NGƯỜI 5 - UI 3: HÀM TRUY VẤN & THỐNG KÊ CHO AGENT TOOLS] ========
# TODO (Người 5): Bổ sung các hàm tổng hợp read-only cho Agent (vd: summarize_by_category, compare_months).
# ==============================================================================
