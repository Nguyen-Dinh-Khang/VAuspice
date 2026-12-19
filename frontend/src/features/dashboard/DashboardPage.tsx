/**
 * File: DashboardPage.tsx
 * Công dụng: Giao diện 1 - Quản lý tháng hiện tại, chi phí cố định, tiết kiệm, cảnh báo & quyết toán cuối tháng.
 * Phạm vi sử dụng: Phân hệ features/dashboard/ (độc lập, không import chéo UI 2/3/4).
 *
 * === HƯỚNG DẪN LẤY DỮ LIỆU CHUNG (xem chi tiết tại features/README.md) ===
 * - Auth / JWT: `import { useAuth } from '../../store/AuthContext';` -> `{ idToken, userEmail, refreshSession }`
 * - Global State: `import { useGlobalState } from '../../store/GlobalStateContext';`
 *   -> Theo dõi `globalState.needsRefresh` để reload khi UI 2 thêm giao dịch, xong gọi `clearRefresh()`.
 *   -> Cập nhật `setAlertStatus(...)` để bật/tắt Banner cảnh báo ở App.tsx.
 * - Gọi API: Tạo `services/dashboardService.ts` dùng `apiRequest(path, options, idToken ?? undefined)` từ `services/apiClient.ts`.
 * - Types chung: `../../shared/types/finance`.
 */

import styles from './DashboardPage.module.scss';

/** Màn hình tổng quan tài chính theo tháng. */
export function DashboardPage() {
  return (
    <section className={styles.panel}>
      <h2 className={styles.title}>Theo dõi &amp; Quản lý Tháng</h2>
      <p className={styles.subtitle}>
        Quản lý thu nhập, chi phí cố định, quỹ tiết kiệm Ngắn/Dài hạn, thứ tự ưu tiên trừ bù và quyết toán cuối tháng.
      </p>
    </section>
  );
}
