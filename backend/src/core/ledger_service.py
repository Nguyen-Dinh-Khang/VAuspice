"""
File: ledger_service.py
Công dụng: [Người 4 - UI 2] Nghiệp vụ tạo & ghi sổ giao dịch Thu/Chi mới vào DynamoDB.
Phạm vi sử dụng: Tầng core/ (sở hữu riêng bởi Người 4, phục vụ ingest_handler.py).

================================================================================
HƯỚNG DẪN & QUY TẮC BẮT BUỘC (DÀNH CHO NGƯỜI 4 & AI ASSISTANT ĐỌC FILE NÀY)
================================================================================
1. VAI TRÒ TẦNG CORE (SỞ HỮU RIÊNG CỦA NGƯỜI 4 - UI 2 INGEST):
   - File này chuyên lo tạo giao dịch mới và đọc/ghi cài đặt auto_save của Người 4.
   - CẤM: Không import `handlers.response` (`ok`, `error`).
   - Khi dữ liệu sai (vd: `amount <= 0`, thiếu trường bắt buộc...),
     hãy `raise ValueError("...")` để `ingest_handler.py` tự trả HTTP 400.
   - Giữ nguyên chữ ký hàm `create_transaction(user_id, payload)` vì `ingest_handler.py` đang gọi sẵn.

2. CÁC REPO ĐƯỢC PHÉP GỌI (KHÔNG SỬA `storage/`):
   - `storage.dynamodb_repo`: `put_transaction`, `get_user_settings`, `update_user_settings`.
================================================================================
"""

from datetime import datetime, timezone
from typing import Any

from ulid import ULID

from storage import dynamodb_repo


# === [KHU VỰC NGƯỜI 4 - UI 2: TẠO & GHI SỔ GIAO DỊCH MỚI] ====================
def create_transaction(user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """[MẪU] Tạo và lưu 1 giao dịch mới vào bảng FinanceTransactions qua dynamodb_repo.

    Args:
        user_id: ID người dùng từ Cognito JWT.
        payload: Dữ liệu giao dịch (type, amount, category, note, date, source, media_s3_key).
    Returns:
        Dict giao dịch vừa được lưu (đã gắn tx_id ULID và timestamps).
    """
    now = datetime.now(timezone.utc).isoformat()
    raw_note = payload.get("note")
    raw_tags = payload.get("tags")
    tx_record = {
        "tx_id": str(ULID()),
        "type": str(payload.get("type", "expense")),
        "amount": int(payload.get("amount", 0)),
        "category": str(payload.get("category") or "Khác"),
        "tags": (
            [str(t).strip() for t in raw_tags if str(t).strip()]
            if isinstance(raw_tags, list)
            else None
        ),
        "note": str(raw_note) if raw_note is not None else None,
        "date": str(payload.get("date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")),
        "time": payload.get("time"),
        "source": str(payload.get("source", "text")),
        "media_s3_key": payload.get("media_s3_key"),
        "created_at": now,
        "updated_at": now,
    }
    return dynamodb_repo.put_transaction(user_id, tx_record)
# ==============================================================================


# === [KHU VỰC NGƯỜI 4 - UI 2: CÀI ĐẶT AUTO-SAVE & BỔ SUNG NGHIỆP VỤ] =======
# TODO (Người 4): Nếu cần tách logic get/update ingest settings, bổ sung tại đây.
# ==============================================================================
