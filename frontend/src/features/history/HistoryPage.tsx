/**
 * File: HistoryPage.tsx
 * Công dụng: Giao diện 4 - Tra cứu lịch sử giao dịch, sửa/xóa tháng hiện tại, xem chứng từ S3 & lịch sử quyết toán.
 * Phạm vi sử dụng: Phân hệ features/history/ (độc lập, không import chéo UI 1/2/3).
 *
 * === HƯỚNG DẪN LẤY DỮ LIỆU CHUNG (xem chi tiết tại features/README.md) ===
 * - Auth / JWT: `import { useAuth } from '../../store/AuthContext';` -> `{ idToken, userEmail, refreshSession }`
 * - Global State: `import { useGlobalState } from '../../store/GlobalStateContext';`
 *   -> Theo dõi `globalState.needsRefresh` để reload danh sách khi UI 2 thêm giao dịch, xong gọi `clearRefresh()`.
 *   -> Khi sửa/xóa giao dịch làm thay đổi tổng tháng, gọi `triggerRefresh()` / `setAlertStatus(...)`.
 * - Gọi API: Tạo `services/historyService.ts` dùng `apiRequest(path, options, idToken ?? undefined)` từ `services/apiClient.ts`.
 * - Types chung: `../../shared/types/finance`.
 */

import styles from './HistoryPage.module.scss';

/** Màn hình tra cứu lịch sử giao dịch và đối soát chứng từ. */
export function HistoryPage() {
  return (
    <section className={styles.panel}>
      <h2 className={styles.title}>Tra cứu Lịch sử &amp; Đối soát</h2>
      <p className={styles.subtitle}>
        Lọc thu/chi theo ngày/tháng/năm hoặc từ khóa, xem lại ảnh hóa đơn/audio gốc từ S3 và lịch sử quyết toán các tháng.
      </p>
    </section>
  );
}
