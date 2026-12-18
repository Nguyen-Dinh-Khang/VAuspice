/**
 * File: DashboardPage.tsx
 * Công dụng: Giao diện 1 - Quản lý tháng hiện tại, chi phí cố định, tiết kiệm, cảnh báo & quyết toán cuối tháng.
 * Phạm vi sử dụng: Phân hệ features/dashboard/ (độc lập, không import chéo UI 2/3/4).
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
