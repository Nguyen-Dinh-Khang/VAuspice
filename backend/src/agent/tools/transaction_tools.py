"""
File: transaction_tools.py
Công dụng: Nhóm Tool Tầng 1 truy vấn giao dịch thu/chi (Read-only) cho AI Agent.
Phạm vi sử dụng: Giao diện 3 (agent/tools/), chỉ gọi qua core/analytics_service.

================================================================================
HƯỚNG DẪN & QUY TẮC BẮT BUỘC (DÀNH CHO NGƯỜI 5 & AI ASSISTANT KHI VIẾT TOOL MỚI)
================================================================================
1. CƠ CHẾ AUTO-DISCOVERY (KHÔNG SỬA `tools/__init__.py` HAY `registry.py`):
   - Khi tạo nhóm tool mới, chỉ cần tạo file `backend/src/agent/tools/<nhom>_tools.py`.
   - Gắn decorator `@register_tool(name=..., description=..., schema=..., tier=...)` lên hàm.
   - `agent/tools/__init__.py` tự động nạp toàn bộ file `*_tools.py` không bắt đầu bằng `_`.
   - Sau khi thêm/sửa tool, chạy `python scripts/sync_tool_vectors.py` để cập nhật vector lên DynamoDB.

2. QUY TẮC CHỮ KÝ HÀM & JSON SCHEMA:
   - Tham số đầu tiên của hàm Tool LUÔN LÀ `user_id: str` (do Orchestrator truyền vào từ JWT),
     nhưng KHÔNG đưa `user_id` vào `schema["properties"]` (LLM không tự điền `user_id`).
   - Mô tả `description` phải rõ ràng bằng tiếng Việt/Anh tự nhiên để Titan Embeddings định tuyến đúng.
   - Đầu ra trả về `dict[str, Any]` (JSON-serializable).

3. RANH GIỚI CẤM:
   - CẤM: Các file trong `agent/tools/` KHÔNG được import chéo nhau.
   - CẤM: KHÔNG được gọi trực tiếp xuống `storage/dynamodb_repo.py` hay `storage/s3_media_repo.py`.
     Mọi thao tác dữ liệu BẮT BUỘC đi qua `core/` (`analytics_service`, `allocation_service`, `alert_engine`, ...).
================================================================================
"""

from typing import Any

from agent.registry import register_tool
from core.analytics_service import list_transactions


@register_tool(
    name="fetch_transactions",
    description="Lấy tập giao dịch thu/chi trong 1 ngày hoặc 1 khoảng thời gian kèm bộ lọc cơ bản",
    tier=1,
    schema={
        "type": "object",
        "properties": {
            "start_date": {"type": "string", "description": "YYYY-MM-DD"},
            "end_date": {"type": "string", "description": "YYYY-MM-DD"},
            "type": {"type": "string", "enum": ["expense", "income"]},
            "category": {"type": "string"},
        },
        "required": ["start_date", "end_date"],
    },
)
def fetch_transactions(
    user_id: str,
    start_date: str,
    end_date: str,
    type: str | None = None,
    category: str | None = None,
) -> dict[str, Any]:
    """Lấy tập giao dịch từ Query Service để Orchestrator lưu vào dataset_id.

    Args:
        user_id: ID người dùng.
        start_date: Ngày bắt đầu (YYYY-MM-DD).
        end_date: Ngày kết thúc (YYYY-MM-DD).
        type: Loại giao dịch ('expense' | 'income').
        category: Danh mục giao dịch.
    Returns:
        Dict chứa danh sách items và count.
    """
    items = list_transactions(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        tx_type=type,
        category=category,
    )
    return {"items": items, "count": len(items)}
