/**
 * File: GlobalStateContext.tsx
 * Công dụng: React Context Provider & hook useGlobalState đồng bộ alertStatus, autoSave, needsRefresh giữa 4 giao diện.
 * Phạm vi sử dụng: Toàn bộ Frontend (app/, features/).
 */

import {
  createContext,
  ReactNode,
  useCallback,
  useContext,
  useState,
} from 'react';
import { AlertStatus } from '../shared/types/finance';
import { GlobalAppState, initialGlobalState } from './globalState';

export interface GlobalStateContextValue {
  globalState: GlobalAppState;
  setAutoSave: (autoSave: boolean) => void;
  setAlertStatus: (alertStatus: AlertStatus) => void;
  triggerRefresh: () => void;
  clearRefresh: () => void;
}

const GlobalStateContext = createContext<GlobalStateContextValue | null>(null);

/**
 * Provider quản lý trạng thái dùng chung của ứng dụng.
 * @param children Cây component con
 */
export function GlobalStateProvider({ children }: { children: ReactNode }) {
  const [globalState, setGlobalState] = useState<GlobalAppState>(initialGlobalState);

  const setAutoSave = useCallback((autoSave: boolean) => {
    setGlobalState((prev) => ({ ...prev, autoSave }));
  }, []);

  const setAlertStatus = useCallback((alertStatus: AlertStatus) => {
    setGlobalState((prev) => ({ ...prev, alertStatus }));
  }, []);

  const triggerRefresh = useCallback(() => {
    setGlobalState((prev) => ({ ...prev, needsRefresh: true }));
  }, []);

  const clearRefresh = useCallback(() => {
    setGlobalState((prev) => ({ ...prev, needsRefresh: false }));
  }, []);

  return (
    <GlobalStateContext.Provider
      value={{
        globalState,
        setAutoSave,
        setAlertStatus,
        triggerRefresh,
        clearRefresh,
      }}
    >
      {children}
    </GlobalStateContext.Provider>
  );
}

/**
 * Hook đọc và cập nhật GlobalAppState giữa các phân hệ.
 * @returns GlobalStateContextValue
 */
export function useGlobalState(): GlobalStateContextValue {
  const ctx = useContext(GlobalStateContext);
  if (!ctx) {
    throw new Error('useGlobalState phải được sử dụng bên trong GlobalStateProvider.');
  }
  return ctx;
}
