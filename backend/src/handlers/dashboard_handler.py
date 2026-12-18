"""
File: dashboard_handler.py
Công dụng: [Người 2 - UI 1] Lambda entrypoint cho nhóm API Dashboard, Ngân sách tháng, Tiết kiệm & Quyết toán.
Phạm vi sử dụng: Nhóm API Giao diện 1 (/api/months/{yearMonth}/summary, /allocation, /settle, /api/savings/*).

================================================================================
HƯỚNG DẪN & QUY TẮC BẮT BUỘC (DÀNH CHO NGƯỜI 2 & AI ASSISTANT ĐỌC FILE NÀY)
================================================================================
1. VAI TRÒ TẦNG HANDLER (CHỈ ĐIỀU PHỐI HTTP, KHÔNG CHỨA NGHIỆP VỤ):
   - File này chỉ thuộc quyền sở hữu của Người 2 (UI 1).
   - Chỉ làm đúng 4 việc:
     (1) Đọc `route_key`, `user_id`, `path_params`, `query_params`, hoặc `parse_json_body(event)`.
     (2) Gọi hàm nghiệp vụ ở tầng `core/` (`allocation_service`, `alert_engine`).
     (3) Trả kết quả qua `ok(data, status_code=200)`.
     (4) Ném `ValueError` từ `core/` sẽ tự động được bắt ở `except ValueError` để trả HTTP 400.
   - CẤM: Không viết logic tính toán tiền bạc hay gọi trực tiếp `storage.dynamodb_repo` tại đây.

2. HELPERS CÓ SẴN TỪ `handlers.response` (KHÔNG SỬA `response.py`):
   - `extract_user_id(event) -> str`: Đã gọi sẵn thành biến `user_id`.
   - `parse_json_body(event, allow_empty=False) -> dict`: Dùng cho các route POST/PUT/PATCH.
   - `ok(data, status_code=200)` và `error(code, message, status_code=400)`.
================================================================================
"""

from typing import Any

from core import alert_engine, allocation_service
from handlers.response import error, extract_user_id, logger, ok, parse_json_body


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Điều phối request API Giao diện 1 (Dashboard & Ngân sách).

    Args:
        event: API Gateway HTTP API event.
        context: AWS Lambda context.
    Returns:
        HTTP response dict chuẩn API Gateway (`statusCode`, `headers`, `body`).
    """
    route_key = event.get("routeKey", "")
    user_id = extract_user_id(event)
    path_params = event.get("pathParameters") or {}
    logger.info("dashboard_handler route=%s user=%s", route_key, user_id)

    try:
        # Mẫu chuẩn: đọc param -> gọi core -> trả ok({...})
        if route_key == "GET /api/months/{yearMonth}/summary":
            year_month = str(path_params.get("yearMonth", ""))
            month_record = allocation_service.get_or_init_month(user_id, year_month)
            alert = alert_engine.check_budget_alert(month_record)
            return ok({"user_id": user_id, **month_record, "alert": alert})

        # === [KHU VỰC NGƯỜI 2 - UI 1: THÊM ROUTE DASHBOARD TẠI ĐÂY] ============
        # TODO (Người 2 - UI 1):
        # - PUT /api/months/{yearMonth}/allocation -> body = parse_json_body(event)
        # - POST /api/months/{yearMonth}/settle -> body = parse_json_body(event)
        # - GET /api/savings/summary
        _ = parse_json_body  # Tham khảo helper này khi đọc JSON body cho PUT/POST
        # ======================================================================

        return error("NOT_FOUND", f"Route chưa được triển khai hoặc không hợp lệ: {route_key}", 404)
    except ValueError as exc:
        return error("VALIDATION_ERROR", str(exc), 400)
    except Exception:
        logger.exception("Unhandled error route=%s user=%s", route_key, user_id)
        return error("INTERNAL_ERROR", "Đã xảy ra lỗi hệ thống.", 500)
