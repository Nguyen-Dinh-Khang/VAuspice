/**
 * File: apiClient.ts
 * Công dụng: HTTP client gọi Amazon API Gateway kèm JWT Cognito.
 * Phạm vi sử dụng: Tầng services/ (không gọi fetch trực tiếp trong .tsx).
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '';

/** Lỗi HTTP chuẩn hóa từ API Gateway kèm status code. */
export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

type UnauthorizedHandler = () => void;
let unauthorizedHandler: UnauthorizedHandler | null = null;

/**
 * Đăng ký callback xử lý khi API trả về 401 (phiên hết hạn hoặc JWT không hợp lệ).
 * @param handler Hàm callback sẽ được gọi khi gặp HTTP 401
 */
export function registerUnauthorizedHandler(handler: UnauthorizedHandler | null): void {
  unauthorizedHandler = handler;
}

/**
 * Gửi request JSON tới API Gateway kèm Bearer JWT token.
 */
export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  token?: string
): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    if (response.status === 401) {
      unauthorizedHandler?.();
    }
    const errBody = await response.json().catch(() => ({}));
    throw new ApiError(
      errBody?.error?.message ?? `HTTP ${response.status}`,
      response.status
    );
  }

  return response.json() as Promise<T>;
}
