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
import re

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_MONTH_RE = re.compile(r"^\d{4}-\d{2}$")


def _validate_date(value: str, field_name: str) -> None:
    if not _DATE_RE.match(value):
        raise ValueError(f"{field_name} phải có định dạng YYYY-MM-DD")


def _validate_month(value: str, field_name: str) -> None:
    if not _MONTH_RE.match(value):
        raise ValueError(f"{field_name} phải có định dạng YYYY-MM")


def _pct_change(old_value: float, new_value: float) -> float | None:
    # Trả None khi mẫu số = 0 để tránh chia cho 0 và không đánh lừa LLM bằng 0% hay inf.
    if old_value == 0:
        return None
    return round(((new_value - old_value) / old_value) * 100, 2)


def summarize_by_category(
    user_id: str,
    start_date: str,
    end_date: str,
    tx_type: str = "expense",
) -> dict[str, Any]:
    """Tổng hợp số tiền và tỷ trọng phần trăm theo từng danh mục trong khoảng ngày.

    Args:
        user_id: ID người dùng từ Cognito.
        start_date: Ngày bắt đầu (YYYY-MM-DD).
        end_date: Ngày kết thúc (YYYY-MM-DD).
        tx_type: Loại giao dịch cần thống kê ('expense' hoặc 'income').
    Returns:
        Dict gồm start_date, end_date, tx_type, total_amount, tx_count và categories (giảm dần).
    """
    _validate_date(start_date, "start_date")
    _validate_date(end_date, "end_date")
    if tx_type not in ("expense", "income"):
        raise ValueError("tx_type chỉ chấp nhận 'expense' hoặc 'income'")

    items = list_transactions(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        tx_type=tx_type,
    )
    grouped: dict[str, dict[str, float | int]] = {}
    total_amount = 0.0
    for tx in items:
        cat = str(tx.get("category") or "other")
        amount = float(tx.get("amount") or 0)
        total_amount += amount
        bucket = grouped.setdefault(cat, {"total": 0.0, "count": 0})
        bucket["total"] = float(bucket["total"]) + amount
        bucket["count"] = int(bucket["count"]) + 1

    categories = [
        {
            "category": cat,
            "total": round(float(info["total"]), 2),
            "count": int(info["count"]),
            "percentage": round((float(info["total"]) / total_amount) * 100, 2)
            if total_amount > 0
            else 0.0,
        }
        for cat, info in grouped.items()
    ]
    categories.sort(key=lambda item: item["total"], reverse=True)

    return {
        "start_date": start_date,
        "end_date": end_date,
        "tx_type": tx_type,
        "total_amount": round(total_amount, 2),
        "tx_count": len(items),
        "categories": categories,
    }


def compare_months(user_id: str, month_a: str, month_b: str) -> dict[str, Any]:
    """So sánh tổng thu/chi giữa 2 tháng từ bản ghi tổng hợp tháng.

    Args:
        user_id: ID người dùng từ Cognito.
        month_a: Tháng gốc (YYYY-MM).
        month_b: Tháng đối chiếu (YYYY-MM).
    Returns:
        Dict gồm số liệu 2 tháng và chênh lệch tuyệt đối / phần trăm.
    """
    _validate_month(month_a, "month_a")
    _validate_month(month_b, "month_b")

    rec_a = dynamodb_repo.get_month_record(user_id, month_a) or {}
    rec_b = dynamodb_repo.get_month_record(user_id, month_b) or {}

    inc_a = float(rec_a.get("total_income") or 0)
    exp_a = float(rec_a.get("total_expense") or 0)
    inc_b = float(rec_b.get("total_income") or 0)
    exp_b = float(rec_b.get("total_expense") or 0)

    return {
        "month_a": {"month": month_a, "total_income": round(inc_a, 2), "total_expense": round(exp_a, 2)},
        "month_b": {"month": month_b, "total_income": round(inc_b, 2), "total_expense": round(exp_b, 2)},
        "diff": {
            "income_delta": round(inc_b - inc_a, 2),
            "income_pct_change": _pct_change(inc_a, inc_b),
            "expense_delta": round(exp_b - exp_a, 2),
            "expense_pct_change": _pct_change(exp_a, exp_b),
        },
    }


def get_savings_summary(user_id: str) -> dict[str, Any]:
    """Lấy bản tóm tắt mục tiêu/số dư tiết kiệm hiện tại của người dùng.

    Args:
        user_id: ID người dùng từ Cognito.
    Returns:
        Dict gồm has_record và dữ liệu savings (rỗng nếu chưa thiết lập).
    """
    record = dynamodb_repo.get_savings_record(user_id)
    if not record:
        return {"has_record": False, "savings": {}}
    return {"has_record": True, "savings": record}
# ==============================================================================
