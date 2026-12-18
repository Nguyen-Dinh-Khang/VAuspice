"""
File: history_handler.py
Công dụng: [Người 3 - UI 4] Lambda entrypoint cho nhóm API Lịch sử giao dịch, Chứng từ S3 & Đối soát.
Phạm vi sử dụng: Nhóm API Giao diện 4 (/api/transactions*, /api/months/history).

================================================================================
HƯỚNG DẪN & QUY TẮC BẮT BUỘC (DÀNH CHO NGƯỜI 3 & AI ASSISTANT ĐỌC FILE NÀY)
================================================================================
1. VAI TRÒ TẦNG HANDLER (CHỈ ĐIỀU PHỐI HTTP, KHÔNG CHỨA NGHIỆP VỤ):
   - File này chỉ thuộc quyền sở hữu của Người 3 (UI 4).
   - Chỉ làm đúng 4 việc:
     (1) Đọc `route_key`, `user_id`, `path_params`, `query_params`, hoặc `parse_json_body(event)`.
     (2) Gọi hàm nghiệp vụ ở tầng `core/history_service.py`.
     (3) Trả kết quả qua `ok(data, status_code=200)`.
     (4) Ném `ValueError` từ `core/` sẽ tự động được bắt ở `except ValueError` để trả HTTP 400.
   - CẤM: Không viết logic tính toán tiền bạc hay gọi trực tiếp `storage.dynamodb_repo` tại đây.

2. HELPERS CÓ SẴN TỪ `handlers.response` (KHÔNG SỬA `response.py`):
   - `extract_user_id(event) -> str`: Đã gọi sẵn thành biến `user_id`.
   - `parse_json_body(event, allow_empty=False) -> dict`: Dùng cho các route PUT/POST.
   - `ok(data, status_code=200)` và `error(code, message, status_code=400)`.
================================================================================
"""

from typing import Any

from core import history_service
from handlers.response import error, extract_user_id, logger, ok, parse_json_body


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Điều phối request API Giao diện 4 (Lịch sử & Đối soát).

    Args:
        event: API Gateway HTTP API event.
        context: AWS Lambda context.
    Returns:
        HTTP response dict chuẩn API Gateway (`statusCode`, `headers`, `body`).
    """
    route_key = event.get("routeKey", "")
    user_id = extract_user_id(event)
    path_params = event.get("pathParameters") or {}
    query_params = event.get("queryStringParameters") or {}
    logger.info("history_handler route=%s user=%s", route_key, user_id)

    try:
        # Mẫu chuẩn: đọc query_params -> gọi core.history_service -> trả ok({...})
        if route_key == "GET /api/transactions":
            start_date = str(query_params.get("start_date") or "2026-01-01")
            end_date = str(query_params.get("end_date") or "2026-12-31")
            items = history_service.list_transactions(user_id, start_date, end_date)
            return ok({"user_id": user_id, "items": items})

        # === [KHU VỰC NGƯỜI 3 - UI 4: THÊM ROUTE HISTORY TẠI ĐÂY] ==============
        # TODO (Người 3 - UI 4):
        # - PUT /api/transactions/{id} -> body = parse_json_body(event) -> gọi history_service
        # - DELETE /api/transactions/{id} -> gọi history_service
        # - GET /api/transactions/{id}/media -> gọi history_service
        # - GET /api/months/history -> gọi history_service
        _ = path_params
        _ = parse_json_body  # Tham khảo helper này khi đọc JSON body cho PUT
        # ======================================================================

        return error("NOT_FOUND", f"Route chưa được triển khai hoặc không hợp lệ: {route_key}", 404)
    except ValueError as exc:
        return error("VALIDATION_ERROR", str(exc), 400)
    except Exception:
        logger.exception("Unhandled error route=%s user=%s", route_key, user_id)
        return error("INTERNAL_ERROR", "Đã xảy ra lỗi hệ thống.", 500)
