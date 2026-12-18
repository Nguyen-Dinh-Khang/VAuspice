"""
File: ai/__init__.py
Công dụng: [Người 4 - UI 2 & Người 5 - UI 3] Thư mục chứa tầng gọi AWS Managed AI (Bedrock, Transcribe, Titan Embeddings).
Phạm vi sử dụng:
- Người 4 (UI 2): text_extractor.py, image_extractor.py, audio_transcriber.py
- Người 5 (UI 3): embedder.py, agent_brain.py

================================================================================
HƯỚNG DẪN & QUY TẮC BẮT BUỘC (DÀNH CHO NGƯỜI 4, NGƯỜI 5 & AI ASSISTANT)
================================================================================
1. VAI TRÒ TẦNG AI (CHỈ GỌI SDK AI, KHÔNG CHỨA NGHIỆP VỤ SỔ SÁCH):
   - Mỗi file trong `backend/src/ai/` chỉ bọc lời gọi tới 1 dịch vụ AI của AWS
     (Bedrock Runtime hoặc Transcribe) và trả về dữ liệu Python thuần (`dict`, `str`, `list[float]`).
   - CẤM: Không import `handlers.response`, không ghi trực tiếp vào `storage.dynamodb_repo`.

2. QUY CHUẨN KẾT NỐI AWS TRÊN LAMBDA:
   - Đọc Model ID từ `config.settings` (`settings.text_model_id`, `settings.image_model_id`,
     `settings.embed_model_id`, `settings.agent_model_id`) — không hardcode model ID.
   - Khởi tạo `boto3.client(...)` ở mức module để tận dụng Lambda warm start.
   - Luôn có `try/except` rõ ràng hoặc ném `ValueError` nếu dữ liệu đầu vào rỗng/sai định dạng.

3. PHÂN CHIA FILE TRONG THƯ MỤC NÀY (TRÁNH XUNG ĐỘT GIT):
   - Người 4 tạo các file: `text_extractor.py`, `image_extractor.py`, `audio_transcriber.py`.
   - Người 5 tạo các file: `embedder.py`, `agent_brain.py`.
================================================================================
"""
