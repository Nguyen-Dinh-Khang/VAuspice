/**
 * File: App.tsx
 * Công dụng: App Shell chính chứa AuthGuard (Cognito), thanh điều hướng 4 Tab và Banner cảnh báo toàn cục.
 * Phạm vi sử dụng: Root component của ứng dụng Web (AWS Amplify Hosting).
 */

import { useState } from 'react';
import { AgentChatPage } from '../features/agent-chat/AgentChatPage';
import { DashboardPage } from '../features/dashboard/DashboardPage';
import { HistoryPage } from '../features/history/HistoryPage';
import { IngestPage } from '../features/ingest/IngestPage';
import { AuthProvider, useAuth } from '../store/AuthContext';
import { GlobalStateProvider, useGlobalState } from '../store/GlobalStateContext';
import { AuthGate } from './AuthGate';
import styles from './App.module.scss';

type ActiveTab = 'dashboard' | 'ingest' | 'agent' | 'history';

/** Khung ứng dụng chính sau khi đã xác thực Cognito. */
function AuthenticatedShell() {
  const [activeTab, setActiveTab] = useState<ActiveTab>('dashboard');
  const { globalState } = useGlobalState();
  const { userEmail, logout } = useAuth();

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
        <div className={styles.userBar}>
          {userEmail && <span className={styles.userEmail}>{userEmail}</span>}
          <button
            type="button"
            className={styles.logoutBtn}
            onClick={() => void logout()}
          >
            Đăng xuất
          </button>
        </div>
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

/** Cổng kiểm tra phiên đăng nhập trước khi vào App Shell. */
function AuthGuard() {
  const { isAuthLoading, isAuthenticated } = useAuth();

  if (isAuthLoading) {
    return (
      <div className={styles.loadingScreen} role="status">
        Đang kiểm tra phiên đăng nhập...
      </div>
    );
  }

  if (!isAuthenticated) {
    return <AuthGate />;
  }

  return (
    <GlobalStateProvider>
      <AuthenticatedShell />
    </GlobalStateProvider>
  );
}

/** Root component bọc AuthProvider toàn cục. */
export function App() {
  return (
    <AuthProvider>
      <AuthGuard />
    </AuthProvider>
  );
}
