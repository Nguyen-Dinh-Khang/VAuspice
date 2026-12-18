/**
 * File: App.tsx
 * Công dụng: App Shell chính chứa thanh điều hướng 4 Tab và Banner cảnh báo toàn cục.
 * Phạm vi sử dụng: Root component của ứng dụng Web (AWS Amplify Hosting).
 */

import { useState } from 'react';
import { AgentChatPage } from '../features/agent-chat/AgentChatPage';
import { DashboardPage } from '../features/dashboard/DashboardPage';
import { HistoryPage } from '../features/history/HistoryPage';
import { IngestPage } from '../features/ingest/IngestPage';
import { initialGlobalState } from '../store/globalState';
import styles from './App.module.scss';

type ActiveTab = 'dashboard' | 'ingest' | 'agent' | 'history';

/** Khung ứng dụng chính điều hướng giữa 4 giao diện độc lập. */
export function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>('dashboard');
  const [globalState] = useState(initialGlobalState);

  return (
    <div className={styles.shell}>
      <header className={styles.header}>
        <h1 className={styles.brand}>Personal Finance AI</h1>
        <nav className={styles.tabs} aria-label="Điều hướng chính">
          <button
            type="button"
            className={`${styles.tabBtn} ${activeTab === 'dashboard' ? styles.tabActive : ''}`}
            onClick={() => setActiveTab('dashboard')}
          >
            1. Theo dõi Tháng
          </button>
          <button
            type="button"
            className={`${styles.tabBtn} ${activeTab === 'ingest' ? styles.tabActive : ''}`}
            onClick={() => setActiveTab('ingest')}
          >
            2. Nhập Chi tiêu
          </button>
          <button
            type="button"
            className={`${styles.tabBtn} ${activeTab === 'agent' ? styles.tabActive : ''}`}
            onClick={() => setActiveTab('agent')}
          >
            3. AI Agent
          </button>
          <button
            type="button"
            className={`${styles.tabBtn} ${activeTab === 'history' ? styles.tabActive : ''}`}
            onClick={() => setActiveTab('history')}
          >
            4. Lịch sử &amp; Đối soát
          </button>
        </nav>
      </header>

      {globalState.alertStatus.is_over_budget && globalState.alertStatus.message && (
        <div className={styles.alertBanner} role="alert">
          {globalState.alertStatus.message}
        </div>
      )}

      <main>
        {activeTab === 'dashboard' && <DashboardPage />}
        {activeTab === 'ingest' && <IngestPage />}
        {activeTab === 'agent' && <AgentChatPage />}
        {activeTab === 'history' && <HistoryPage />}
      </main>
    </div>
  );
}
