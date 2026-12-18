"""
File: ingest_handler.py
Công dụng: [Người 4 - UI 2] Lambda entrypoint phục vụ Nhập chi tiêu đa phương thức (S3 Presign, AI Ingest, Confirm).
Phạm vi sử dụng: Nhóm API Giao diện 2 (/api/ingest/*, /api/transactions/confirm).

================================================================================
HƯỚNG DẪN & QUY TẮC BẮT BUỘC (DÀNH CHO NGƯỜI 4 & AI ASSISTANT ĐỌC FILE NÀY)
================================================================================
1. VAI TRÒ TẦNG HANDLER (CHỈ ĐIỀU PHỐI HTTP):
   - Nhận request -> Parse body bằng `parse_json_body(event)` -> Gọi `ai/` (bóc tách) hoặc `core/ledger_service.py` (lưu DB) -> Trả `ok(...)`.
   - CẤM: Không gọi trực tiếp `boto3` (Bedrock/Transcribe/DynamoDB) ngay trong file handler này.
     Mọi lời gọi AI phải đặt trong `backend/src/ai/` (`text_extractor.py`, `image_extractor.py`, `audio_transcriber.py`).

2. LUỒNG UPLOAD MEDIA CHUẨN (TRÁNH GIỚI HẠN 6MB CỦA API GATEWAY):
   - Bước 1: Frontend gọi `POST /api/ingest/presign` -> nhận `upload_url` + `s3_key`.
   - Bước 2: Frontend `PUT` file ảnh/audio thẳng lên S3 bằng `upload_url`.
   - Bước 3: Frontend gọi `POST /api/ingest` với `{input_type: "image"|"audio"|"text", content_or_s3_key, auto_save}`.
   - Bước 4: Handler gọi module AI tương ứng trong `ai/` để bóc tách thành JSON `{type, amount, category, note, date, time}`.
     Nếu `auto_save=True` -> gọi luôn `ledger_service.create_transaction(user_id, ...)`.

3. XỬ LÝ LỖI & TRẠNG THÁI:
   - Ném `ValueError("...")` nếu input không hợp lệ (hệ thống tự trả HTTP 400 VALIDATION_ERROR).
   - Giữ nguyên 2 route mẫu `POST /api/ingest/presign` và `POST /api/transactions/confirm`.
================================================================================
"""

from pathlib import Path
from typing import Any

from ulid import ULID

from core import ledger_service
from handlers.response import error, extract_user_id, logger, ok, parse_json_body
from storage import s3_media_repo


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Điều phối request API Giao diện 2.

    Args:
        event: API Gateway HTTP API event.
        context: AWS Lambda context.
    Returns:
        HTTP response dict chuẩn API Gateway (`statusCode`, `headers`, `body`).
    """
    route_key = event.get("routeKey", "")
    user_id = extract_user_id(event)
    logger.info("ingest_handler route=%s user=%s", route_key, user_id)

    try:
        # ── [MẪU 1 - Cấp Presigned URL upload thẳng lên S3] ───────────────────
        if route_key == "POST /api/ingest/presign":
            body = parse_json_body(event)
            file_name = Path(str(body.get("file_name") or "receipt.jpg")).name
            content_type = str(body.get("content_type") or "application/octet-stream")
            s3_key = f"users/{user_id}/temp/{ULID()}-{file_name}"
            upload_url = s3_media_repo.create_presigned_put(s3_key, content_type)
            return ok({"user_id": user_id, "upload_url": upload_url, "s3_key": s3_key})

        # ── [MẪU 2 - Lưu 1 giao dịch qua core/ledger_service] ──────────────────
        if route_key == "POST /api/transactions/confirm":
            body = parse_json_body(event)
            saved = ledger_service.create_transaction(user_id, body)
            return ok({"saved": True, "transaction": saved})

        # === [KHU VỰC NGƯỜI 4 - UI 2: BỔ SUNG ROUTE TẠI ĐÂY] ==================
        # TODO (Người 4 - UI 2):
        # - GET /api/ingest/settings & PATCH /api/ingest/settings (cài đặt auto_save trong profile)
        # - POST /api/ingest (gọi tầng backend/src/ai/ để bóc tách Text/Image/Audio -> trả preview hoặc auto-save)
        # ======================================================================

        return error("NOT_FOUND", f"Route chưa được triển khai hoặc không hợp lệ: {route_key}", 404)
    except ValueError as exc:
        return error("VALIDATION_ERROR", str(exc), 400)
    except Exception:
        logger.exception("Unhandled error route=%s user=%s", route_key, user_id)
        return error("INTERNAL_ERROR", "Đã xảy ra lỗi hệ thống.", 500)
