/**
 * File: HistoryPage.tsx
 * Công dụng: Giao diện 4 - Tra cứu lịch sử giao dịch, sửa/xóa tháng hiện tại, xem chứng từ S3 & lịch sử quyết toán.
 * Phạm vi sử dụng: Phân hệ features/history/ (độc lập, không import chéo UI 1/2/3).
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
