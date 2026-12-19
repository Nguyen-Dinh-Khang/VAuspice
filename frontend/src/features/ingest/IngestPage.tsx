/**
 * File: IngestPage.tsx
 * Công dụng: Giao diện 2 - Nhập chi tiêu đa phương thức (Text / Audio / Image), công tắc Auto-Save & Preview.
 * Phạm vi sử dụng: Phân hệ features/ingest/ (độc lập, không import chéo UI 1/3).
 *
 * === HƯỚNG DẪN LẤY DỮ LIỆU CHUNG (xem chi tiết tại features/README.md) ===
 * - Auth / JWT: `import { useAuth } from '../../store/AuthContext';` -> `{ idToken, userEmail, refreshSession }`
 * - Global State: `import { useGlobalState } from '../../store/GlobalStateContext';`
 *   -> Đọc/ghi `globalState.autoSave` qua `setAutoSave(...)`.
 *   -> Sau khi lưu giao dịch thành công, gọi `triggerRefresh()` và `setAlertStatus(...)` (nếu có cảnh báo từ BE).
 * - Gọi API: Tạo `services/ingestService.ts` dùng `apiRequest(path, options, idToken ?? undefined)`.
 *   -> Lưu ý upload S3: `PUT` thẳng lên Presigned URL với `Content-Type`, KHÔNG gắn header `Authorization`.
 * - Types chung: `../../shared/types/finance`.
 */

import styles from './IngestPage.module.scss';

/** Màn hình nhập liệu đa phương thức qua Multi-Model AI. */
export function IngestPage() {
  return (
    <section className={styles.panel}>
      <h2 className={styles.title}>Nhập Chi tiêu Đa phương thức</h2>
      <p className={styles.subtitle}>
        Hỗ trợ nhập Text, ghi âm/upload Audio (Amazon Transcribe) và ảnh hóa đơn (Bedrock Multimodal), kèm chế độ Auto-Save.
      </p>
    </section>
  );
}
