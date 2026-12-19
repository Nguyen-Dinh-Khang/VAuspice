# Hướng dẫn lấy dữ liệu dùng chung cho 4 phân hệ (`features/*`)

> Tài liệu dành cho **Người 2–5** và AI assistant khi làm việc trong `features/dashboard/`, `features/history/`, `features/ingest/`, `features/agent-chat/`. Không cần quét toàn bộ codebase.

---

## 1. Lấy JWT Token & thông tin đăng nhập (`useAuth`)

Mọi màn hình trong `features/*` đều nằm sau `AuthGuard` nên luôn có phiên đăng nhập hợp lệ.

```ts
import { useAuth } from '../../store/AuthContext';

const { idToken, userEmail, refreshSession, logout } = useAuth();
```

- `idToken: string | null` — JWT gửi lên API Gateway (`Authorization: Bearer <idToken>`).
- `userEmail: string | null` — Email người dùng đang đăng nhập.
- `refreshSession(): Promise<string | null>` — Gọi khi cần lấy token mới nhất (SDK tự refresh nếu sắp hết hạn).
- `logout(): Promise<void>` — Đăng xuất (nút đăng xuất đã có sẵn trên Header của `App.tsx`).

---

## 2. Đồng bộ trạng thái giữa 4 Tab (`useGlobalState`)

```ts
import { useGlobalState } from '../../store/GlobalStateContext';

const {
  globalState,    // { autoSave, alertStatus: { is_over_budget, message }, needsRefresh }
  setAutoSave,    // (autoSave: boolean) => void
  setAlertStatus, // (alertStatus: AlertStatus) => void -> tự hiện/ẩn Banner cảnh báo ở App.tsx
  triggerRefresh, // () => void -> báo cho Dashboard & History tải lại dữ liệu mới
  clearRefresh,   // () => void -> gọi sau khi đã tải lại dữ liệu xong
} = useGlobalState();
```

### Quy ước phối hợp giữa các phân hệ:
- **UI 2 (`ingest/`):** Sau khi lưu giao dịch thành công → gọi `triggerRefresh()`. Nếu API trả về `alertStatus` vượt ngân sách → gọi `setAlertStatus(alertStatus)`.
- **UI 1 (`dashboard/`) & UI 4 (`history/`):** Theo dõi `globalState.needsRefresh` (trong `useEffect`) → nếu `true`, gọi API tải lại dữ liệu tháng hiện tại rồi gọi `clearRefresh()`.
- **UI 1 (`dashboard/`):** Khi cập nhật ngân sách hoặc quyết toán làm thay đổi trạng thái cảnh báo → gọi `setAlertStatus(...)`.

---

## 3. Gọi API Backend (`services/<tên>Service.ts` → `apiClient.ts`)

**Cấm gọi `fetch`/`axios` trực tiếp trong `.tsx`.** Tạo file `frontend/src/services/<tên>Service.ts` riêng cho phân hệ của bạn:

```ts
import { apiRequest } from './apiClient';
import type { ... } from '../shared/types/finance';

export function fetchDashboardSummary(month: string, token: string) {
  return apiRequest<DashboardSummaryResponse>(
    `/dashboard?month=${encodeURIComponent(month)}`,
    { method: 'GET' },
    token
  );
}
```

- `apiClient.ts` tự động gắn `Content-Type: application/json` và `Authorization: Bearer <token>`.
- Nếu API trả về **HTTP `401`**, `apiClient.ts` tự động kích hoạt `logout()` và đưa người dùng về màn hình đăng nhập.
- **Upload S3 (UI 2 `ingest/`):** Khi `PUT` file lên Presigned URL S3, gọi `fetch(presignedUrl, { method: 'PUT', headers: { 'Content-Type': file.type }, body: file })` — **không** gắn header `Authorization`.

---

## 4. Type dùng chung & Ranh giới bắt buộc

- **Type dùng chung:** Import từ `../../shared/types/finance`. Chỉ **thêm** type mới nếu cần, **không sửa/xóa** type của người khác.
- **Cấm:** Import chéo giữa `dashboard/`, `history/`, `ingest/`, `agent-chat/`.
- **Styling:** Chỉ dùng `*.module.scss` (biến màu/spacing ở `../../styles/_variables.scss`), **cấm** inline `style={{...}}`.
- **Kiểm chứng:** Trước khi hoàn thành, chạy `cd frontend; npm run build` (phải sạch lỗi `tsc -b && vite build`).
