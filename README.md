# VAuspice — Personal Finance Multi-Model AI Agent

> **Trạng thái:** Đang phát triển (Work in Progress).

**VAuspice** là ứng dụng quản lý tài chính cá nhân tích hợp AI Agent đa mô hình trên nền tảng AWS Serverless. Hệ thống hỗ trợ theo dõi thu/chi, thiết lập ngân sách, nhập liệu đa phương thức (văn bản, hình ảnh hóa đơn, giọng nói) và trò chuyện phân tích tài chính với AI Agent.

---

## Kiến trúc tổng quan

* **Frontend:** React 18 + TypeScript + Vite + SCSS Modules (AWS Amplify Hosting)
* **Backend:** Python 3.12 trên AWS Lambda (4 handler độc lập theo từng giao diện)
* **Database & Storage:** Amazon DynamoDB (Single-table design) + Amazon S3
* **AI & Media:** Amazon Bedrock (Nova Micro/Lite, Titan Text Embeddings v2) + Amazon Transcribe

---

## Cấu trúc thư mục

```text
.
├── backend/
│   ├── src/
│   │   ├── handlers/    # AWS Lambda entrypoints (dashboard, ingest, agent, history)
│   │   ├── core/        # Logic nghiệp vụ tài chính & phân tích
│   │   ├── ai/          # Giao tiếp Amazon Bedrock & Transcribe
│   │   ├── agent/       # Tool Registry, Semantic Router & Orchestrator
│   │   └── storage/     # Truy xuất DynamoDB & S3
│   └── tests/           # Unit tests (pytest, mock AWS services)
└── frontend/
    └── src/
        ├── features/    # 4 phân hệ độc lập: dashboard, ingest, agent-chat, history
        ├── services/    # Giao tiếp API Backend
        ├── store/       # Quản lý trạng thái ứng dụng
        ├── components/  # UI components dùng chung
        └── shared/      # Types & utilities dùng chung
```

---

## Kiểm thử & Chạy cục bộ

### Backend (Unit Tests)
```powershell
backend\.venv\Scripts\python.exe -m pytest backend\tests -v
```

### Frontend (Build & Typecheck)
```powershell
cd frontend
npm run build
```

---

## Ghi chú
* Các biến môi trường và thông tin cấu hình AWS được quản lý riêng qua `.env` (không commit lên repository).
* Hạ tầng AWS (Cognito, API Gateway, Lambda, DynamoDB, S3, Bedrock) được cấu hình thủ công theo từng môi trường.
