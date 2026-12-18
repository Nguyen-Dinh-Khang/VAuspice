/**
 * File: globalState.ts
 * Công dụng: Global State Sync (alertStatus, autoSave, needsRefresh) đồng bộ giữa 3 Giao diện.
 * Phạm vi sử dụng: Toàn bộ Frontend (app/, features/).
 */

import { AlertStatus } from '../shared/types/finance';

export interface GlobalAppState {
  autoSave: boolean;
  alertStatus: AlertStatus;
  needsRefresh: boolean;
}

export const initialGlobalState: GlobalAppState = {
  autoSave: false,
  alertStatus: {
    is_over_budget: false,
    message: null,
  },
  needsRefresh: false,
};
