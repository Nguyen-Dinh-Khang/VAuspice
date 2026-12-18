"""
File: history_service.py
Công dụng: [Người 3 - UI 4] Nghiệp vụ truy vấn lịch sử, sửa/xóa giao dịch, lấy chứng từ S3 & lịch sử quyết toán.
Phạm vi sử dụng: Tầng core/ (sở hữu riêng bởi Người 3, phục vụ history_handler.py).

================================================================================
HƯỚNG DẪN & QUY TẮC BẮT BUỘC (DÀNH CHO NGƯỜI 3 & AI ASSISTANT ĐỌC FILE NÀY)
================================================================================
1. VAI TRÒ TẦNG CORE (SỞ HỮU RIÊNG CỦA NGƯỜI 3 - UI 4):
   - Người 3 tự do triển khai toàn bộ nghiệp vụ Lịch sử & Đối soát tại file này.
   - CẤM: Không import `handlers.response` (`ok`, `error`), không trả về HTTP `statusCode`.
   - Khi dữ liệu sai hoặc không tìm thấy giao dịch, hãy `raise ValueError("...")` để
     `history_handler.py` tự động bắt và trả HTTP 400.

2. CÁC REPO ĐƯỢC PHÉP GỌI (KHÔNG SỬA `storage/`):
   - `storage.dynamodb_repo`: `list_transactions_between`, `get_transaction`, `put_transaction`,
     `delete_transaction`, `list_month_records`, `get_month_record`, `upsert_month_record`.
   - `storage.s3_media_repo`: `create_presigned_get(s3_key)` để trả URL xem lại chứng từ.
================================================================================
"""

from typing import Any

from storage import dynamodb_repo, s3_media_repo

_ = s3_media_repo  # Dùng s3_media_repo.create_presigned_get(s3_key) khi làm route xem chứng từ


def list_transactions(
    user_id: str,
    start_date: str,
    end_date: str,
    tx_type: str | None = None,
    category: str | None = None,
    tag: str | None = None,
) -> list[dict[str, Any]]:
    """[MẪU] Truy vấn danh sách giao dịch trong khoảng thời gian cho màn hình Lịch sử.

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


# === [KHU VỰC NGƯỜI 3 - UI 4: TRIỂN KHAI NGHIỆP VỤ LỊCH SỬ TẠI ĐÂY] ==========
# TODO (Người 3):
# - Bổ sung lọc theo từ khóa, nguồn nhập (text/audio/image), hoặc phân trang.
# - update_transaction(user_id: str, tx_id: str, payload: dict[str, Any]) -> dict[str, Any]
# - delete_transaction(user_id: str, tx_id: str, date: str | None = None) -> dict[str, Any]
# - get_transaction_media_url(user_id: str, tx_id: str, date: str | None = None) -> dict[str, Any]
# - list_settlement_history(user_id: str, limit: int = 24) -> list[dict[str, Any]]
# ==============================================================================
