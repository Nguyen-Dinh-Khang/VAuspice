"""
File: alert_engine.py
Công dụng: [Người 2 - UI 1] Khung mẫu kiểm tra vượt hạn mức ngân sách tháng.
Phạm vi sử dụng: Tầng core/ (Người 2 tự do thiết kế công thức cảnh báo & trừ bù tại đây).

================================================================================
HƯỚNG DẪN & QUY TẮC BẮT BUỘC (DÀNH CHO NGƯỜI 2 & AI ASSISTANT ĐỌC FILE NÀY)
================================================================================
1. VAI TRÒ & ĐỘC LẬP:
   - Hàm `check_budget_alert(month_record)` là hàm thuần tính toán (pure function):
     nhận `month_record` (dict) -> tính ngân sách khả dụng -> trả về dict cảnh báo.
   - CẤM: Không import `handlers.response`, không gọi HTTP, không gọi `boto3` trực tiếp.
   - Giữ nguyên tên hàm `check_budget_alert(month_record: dict[str, Any]) -> dict[str, Any]`
     vì `dashboard_handler.py` đang gọi trực tiếp hàm này.

2. ĐẦU VÀO (`month_record`) & ĐẦU RA CHUẨN:
   - Đầu vào gồm các key: `total_income`, `rollover_income`, `fixed_expenses` (list),
     `savings_plan` (`short_term_target`, `long_term_target`), `overflow_priority`, `total_expense`.
   - Đầu ra BẮT BUỘC phải luôn có ít nhất 2 key:
     `{"is_over_budget": bool, "message": str | None}`
     (Có thể bổ sung thêm key chi tiết như `available_budget`, `overflow_amount`, `overflow_deductions`).
================================================================================
"""

from typing import Any


def check_budget_alert(month_record: dict[str, Any]) -> dict[str, Any]:
    """[MẪU] Kiểm tra tổng chi thực tế so với ngân sách tháng.

    Người 2 tự thiết kế logic tính available_budget, overflow_deductions và thông điệp cảnh báo.

    Args:
        month_record: Bản ghi chu kỳ tháng MONTH#<YYYY-MM> từ dynamodb_repo.
    Returns:
        Dict cảnh báo chuẩn {is_over_budget, message}.
    """
    # TODO (Người 2): Tính ngân sách khả dụng và so sánh với total_expense.
    _ = month_record
    return {
        "is_over_budget": False,
        "message": None,
    }
