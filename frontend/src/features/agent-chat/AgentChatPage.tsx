/**
 * File: AgentChatPage.tsx
 * Công dụng: Giao diện 3 - Trợ lý ảo AI Agent Read-only, render reply và UI blocks[].
 * Phạm vi sử dụng: Phân hệ features/agent-chat/ (độc lập, không import chéo UI 1/2).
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
