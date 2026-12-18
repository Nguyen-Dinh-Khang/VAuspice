/**
 * File: finance.ts
 * Công dụng: Định nghĩa các kiểu dữ liệu TypeScript dùng chung cho API và 3 Giao diện.
 * Phạm vi sử dụng: Toàn bộ Frontend (services/, store/, features/).
 */

export type InputSource = 'text' | 'audio' | 'image';
export type TransactionType = 'expense' | 'income';

export interface AlertStatus {
  is_over_budget: boolean;
  message: string | null;
}

export interface TransactionItem {
  tx_id?: string;
  type: TransactionType;
  amount: number;
  category: string;
  tags?: string[] | null;
  note: string | null;
  date: string;
  time: string | null;
  source: InputSource;
}

export type UIBlock =
  | {
      type: 'metric_cards';
      items: Array<{ label: string; value: number; unit: string }>;
    }
  | {
      type: 'table';
      title: string;
      columns: string[];
      rows: Array<Array<string | number>>;
    }
  | {
      type: 'chart';
      chart_type: 'pie' | 'bar' | 'line';
      title: string;
      data: Array<{ label: string; value: number; percent?: number }>;
    }
  | {
      type: 'alert';
      message: string;
    };

export interface AgentChatResponse {
  reply: string;
  blocks: UIBlock[];
  executed_tools: string[];
  alert?: AlertStatus;
}
