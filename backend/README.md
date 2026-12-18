# Backend Architecture — Base Skeleton & Phân chia Nhóm (`VAuspice`)

Tài liệu kiến trúc thư mục `backend/` theo mô hình **Base-First** trong [08-team-work-division.md](../docs/08-team-work-division.md) (chi tiết đầy đủ: [structure/02-backend.md](../structure/02-backend.md)):
- **Người 1 (Tech Lead):** Giữ phần **Đăng nhập (JWT)**, **Cấu hình**, và **Tầng Storage** (hàm thao tác trực tiếp DynamoDB & S3).
- **Người 2, 3, 4, 5:** Tự do triển khai logic nghiệp vụ trong phần `core/`, `handlers/`, `ai/`, `agent/` thuộc cụm của mình dựa trên các **hàm mẫu** đã dựng sẵn.

---

## TẦNG 1: MACRO VIEW (BẢN ĐỒ PHÂN QUYỀN THEO NGƯỜI)

```mermaid
flowchart TB
    APIGW["API Gateway HTTP API (Cognito JWT)"]

    subgraph P1_AUTH["Người 1 (Tech Lead) — Cửa ngõ & Kho dữ liệu"]
        RSP["handlers/response.py<br/>(extract_user_id, ok, error, parse_json_body)"]
        CFG["config.py"]
        DDB["storage/dynamodb_repo.py<br/>(Đọc/ghi trực tiếp DynamoDB)"]
        S3["storage/s3_media_repo.py<br/>(Presigned PUT/GET S3)"]
    end

    subgraph P2["Người 2 — UI 1: Dashboard"]
        DH["dashboard_handler.py"]
        AS["core/allocation_service.py (Mẫu)"]
        AE["core/alert_engine.py (Mẫu)"]
    end

    subgraph P3["Người 3 — UI 4: History"]
        HH["history_handler.py"]
        HS["core/history_service.py (Mẫu)"]
    end

    subgraph P4["Người 4 — UI 2: AI Ingest"]
        IH["ingest_handler.py (Mẫu presign & confirm)"]
        LS["core/ledger_service.py (Mẫu)"]
        AI1["ai/ (text, image, audio)"]
    end

    subgraph P5["Người 5 — UI 3: AI Agent"]
        AH["agent_handler.py (Mẫu smoke)"]
        AG["agent/ (registry.py, tools/)"]
        ANS["core/analytics_service.py (Mẫu)"]
        AI2["ai/ (embedder, agent_brain)"]
    end

    APIGW --> RSP
    RSP --> DH & HH & IH & AH
    DH --> AS & AE
    HH --> HS
    HS --> S3
    IH --> LS & AI1 & S3
    AH --> AG & AI2
    AG --> ANS
    AS & LS & HS & ANS --> DDB
```

---

## TẦNG 2: MICRO DEEP-DIVE (PHÂN CHIA FILE CHO TỪNG THÀNH VIÊN)

### 2.1. Phần Nền tảng Khóa (Người 1 — Tech Lead sở hữu)
*4 thành viên khác **chỉ gọi dùng**, không tự ý sửa các file này để tránh gãy mạch chung:*

| File | Nhiệm vụ duy nhất | Cung cấp cho cả nhóm |
| :--- | :--- | :--- |
| `src/config.py` | Đọc biến môi trường Lambda | `settings` (`ACCOUNTS_TABLE`, `TRANSACTIONS_TABLE`, `MEDIA_BUCKET`, ...) |
| `src/handlers/response.py` | Auth JWT, CORS, JSON parser & CloudWatch Log | `extract_user_id(event)`, `parse_json_body(event)`, `ok()`, `error()`, `logger` |
| `src/storage/dynamodb_repo.py` | Thao tác trực tiếp `VAuspice-FinanceAccounts-dev` & `VAuspice-FinanceTransactions-dev` (có sẵn **input validation** chặn sai format/kiểu dữ liệu và tự đổi `float` <-> `Decimal`) | `get/upsert_month_record`, `list_month_records`, `get/update_user_settings`, `get/upsert_savings_record`, `put/get/list/update/delete_transaction` |
| `src/storage/s3_media_repo.py` | Cấp URL tạm upload/xem file trên `vauspice-finance-media-dev-968267516527` | `create_presigned_put()`, `create_presigned_get()` |

### 2.2. Phần Tự do Nghiệp vụ (Người 2, 3, 4, 5 — Có sẵn code mẫu)

| Thành viên | Cụm sở hữu | File đang có (Chỉ giữ hàm mẫu + TODO) | Việc tự do triển khai |
| :--- | :--- | :--- | :--- |
| **Người 2** | **UI 1: Dashboard** | `handlers/dashboard_handler.py`, `core/allocation_service.py` (`get_or_init_month`), `core/alert_engine.py` (`check_budget_alert`) | Tự code phân bổ cố định, tiết kiệm, cảnh báo vượt mức, trừ bù ưu tiên và quyết toán cuối tháng. |
| **Người 3** | **UI 4: History** | `handlers/history_handler.py`, `core/history_service.py` (`list_transactions`) | Tự code bộ lọc tìm kiếm, sửa/xóa giao dịch, khóa tháng `settled`, lấy link xem chứng từ S3 và lịch sử quyết toán. |
| **Người 4** | **UI 2: Ingest AI** | `handlers/ingest_handler.py` (mẫu `POST /api/ingest/presign` & `POST /api/transactions/confirm`), `core/ledger_service.py` (`create_transaction`), `src/ai/__init__.py` | Tự code `ai/text_extractor.py`, `image_extractor.py`, `audio_transcriber.py`, cài đặt `auto_save` và nối vào `POST /api/ingest`. |
| **Người 5** | **UI 3: AI Agent** | `handlers/agent_handler.py`, `core/analytics_service.py`, `agent/tools/transaction_tools.py` (mẫu `fetch_transactions`), `src/ai/__init__.py` | Tự code `ai/embedder.py`, `agent_brain.py`, `agent/router.py`, `agent/orchestrator.py` và mở rộng các tool phân tích trong `agent/tools/`. |

---

## 3. Ranh giới Kỹ thuật Bắt buộc (Tránh xung đột giữa 4 bạn)

1. **Không gọi `boto3` trực tiếp trong `core/` hoặc `handlers/`:** Mọi thao tác đọc/ghi DynamoDB & S3 phải đi qua `storage/dynamodb_repo.py` và `storage/s3_media_repo.py` (Bedrock/Transcribe đặt trong `ai/`).
2. **Không cho `agent/tools/` chạm trực tiếp `storage/`:** Tool của Người 5 chỉ được đọc dữ liệu qua `core/analytics_service.py` (hoặc `core/`).
3. **Mọi dữ liệu trả về qua `response.ok()` / `response.error()`:** Giữ nguyên format lỗi `{ "error": { "code", "message" } }` để Frontend xử lý thống nhất.
4. **Ràng buộc Validation ở `storage/dynamodb_repo.py`:** Tầng storage đã tự kiểm tra đầu vào bằng Python thuần (ném `ValueError` để handler trả HTTP 400). Khi gọi các hàm ghi/truy vấn, bắt buộc truyền đúng:
   - `user_id`, `tx_id`: chuỗi không rỗng.
   - `year_month`: định dạng `YYYY-MM`; `date` / `start_date` / `end_date`: ngày hợp lệ `YYYY-MM-DD` (`start_date <= end_date`).
   - `put_transaction` / `update_transaction`: bắt buộc có `tx_id`, `date`, `type` (`'expense'` | `'income'`), `amount > 0` (`int`/`float`, không nhận `str`/`bool`), `category` không rỗng.
   - `upsert_savings_record`: bắt buộc có `short_term_balance`, `long_term_balance` (`>= 0`).
   - `upsert_month_record`: các trường số (`total_income`, `rollover_income`, `total_expense`, `tx_count`) nếu truyền phải `>= 0`; `settlement_status` chỉ nhận `'open'` hoặc `'settled'`.

---

## 4. Chạy Kiểm thử Cục bộ (`pytest`)

Từ thư mục gốc `workshop/`:
```powershell
backend\.venv\Scripts\python.exe -m pytest backend\tests -v
```
*(Đã có sẵn [conftest.py](tests/conftest.py) mock sẵn `dynamodb_repo` và `s3_media_repo` trong RAM để các thành viên viết thêm test cho phần của mình mà không cần kết nối AWS thật.)*
