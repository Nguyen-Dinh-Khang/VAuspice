/**
 * File: AgentChatPage.tsx
 * Công dụng: Giao diện 3 - Trợ lý ảo AI Agent Read-only, render reply và UI blocks[].
 * Phạm vi sử dụng: Phân hệ features/agent-chat/ (độc lập, không import chéo UI 1/2).
 *
 * === HƯỚNG DẪN LẤY DỮ LIỆU CHUNG (xem chi tiết tại features/README.md) ===
 * - Auth / JWT: `import { useAuth } from '../../store/AuthContext';` -> `{ idToken, userEmail, refreshSession }`
 * - Global State: `import { useGlobalState } from '../../store/GlobalStateContext';` (nếu cần đọc `alertStatus`).
 * - Gọi API: Tạo `services/agentService.ts` dùng `apiRequest(path, options, idToken ?? undefined)` từ `services/apiClient.ts`.
 * - Types chung: `../../shared/types/finance` (`AgentChatResponse`, `UIBlock`, ...).
 */

import styles from './AgentChatPage.module.scss';

/** Màn hình chat AI Agent phân tích tài chính cá nhân. */
export function AgentChatPage() {
  return (
    <section className={styles.panel}>
      <h2 className={styles.title}>Trợ lý AI Agent Tài chính</h2>
      <p className={styles.subtitle}>
        Hỏi đáp ngôn ngữ tự nhiên, điều phối 25 Tool phân cấp qua S3 Vectors và hiển thị metric_cards, table, chart, alert.
      </p>
    </section>
  );
}
