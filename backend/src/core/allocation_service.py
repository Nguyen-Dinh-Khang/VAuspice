"""
File: allocation_service.py
Công dụng: [Người 2 - UI 1] Khung mẫu quản lý chu kỳ tháng, phân bổ cố định, tiết kiệm & quyết toán.
Phạm vi sử dụng: Tầng core/ (Người 2 tự do triển khai nghiệp vụ Dashboard tại đây).

================================================================================
HƯỚNG DẪN & QUY TẮC BẮT BUỘC (DÀNH CHO NGƯỜI 2 & AI ASSISTANT ĐỌC FILE NÀY)
================================================================================
1. VAI TRÒ TẦNG CORE (NGHIỆP VỤ THUẦN PYTHON):
   - Chỉ chứa logic tính toán và gọi `storage.dynamodb_repo` để đọc/ghi dữ liệu.
   - CẤM: Không import `handlers.response` (`ok`, `error`), không trả về HTTP `statusCode`.
   - Khi dữ liệu đầu vào sai (vd: `year_month` sai định dạng, tháng đã quyết toán `settled`...),
     hãy `raise ValueError("Thông báo lỗi rõ ràng")` để `dashboard_handler` tự bắt và trả HTTP 400.

2. QUY CHUẨN VIẾT HÀM:
   - Stateless: không lưu biến toàn cục thay đổi được (mutable global state).
   - Mỗi hàm làm 1 nhiệm vụ, có type hints và docstring (`Args`, `Returns`).
   - Giữ nguyên tên & chữ ký hàm mẫu `get_or_init_month(user_id, year_month)`.

3. CẤU TRÚC BẢN GHI THÁNG CHUẨN (`MONTH#<YYYY-MM>`):
   - Xem dict trả về trong hàm `get_or_init_month` bên dưới làm chuẩn schema.
   - Các hàm `dynamodb_repo` có thể dùng: `get_month_record`, `upsert_month_record`, `list_month_records`.
================================================================================
"""

from datetime import datetime, timezone
from typing import Any

from storage import dynamodb_repo


def get_or_init_month(user_id: str, year_month: str) -> dict[str, Any]:
    """[MẪU] Lấy bản ghi tháng từ DynamoDB; nếu chưa có thì trả về khung mặc định.

    Args:
        user_id: ID người dùng từ Cognito JWT.
        year_month: Chuỗi tháng dạng YYYY-MM.
    Returns:
        Dict bản ghi chu kỳ tháng.
    """
    existing = dynamodb_repo.get_month_record(user_id, year_month)
    if existing:
        return existing

    return {
        "year_month": year_month,
        "total_income": 0,
        "rollover_income": 0,
        "fixed_expenses": [],
        "savings_plan": {"short_term_target": 0, "long_term_target": 0},
        "overflow_priority": ["short_term", "long_term"],
        "total_expense": 0,
        "tx_count": 0,
        "settlement_status": "open",
        "surplus_allocation": None,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


# === [KHU VỰC NGƯỜI 2 - UI 1: BỔ SUNG HÀM NGHIỆP VỤ TẠI ĐÂY] ================
# TODO (Người 2): Tự triển khai các hàm nghiệp vụ UI 1 bên dưới theo mẫu chuẩn:
# - update_allocation(user_id: str, year_month: str, payload: dict[str, Any]) -> dict[str, Any]
# - get_savings_summary(user_id: str) -> dict[str, Any]
# - settle_month(user_id: str, year_month: str, destinations: dict[str, Any]) -> dict[str, Any]
# - list_settlement_history(user_id: str, limit: int = 12) -> list[dict[str, Any]]
# ==============================================================================
