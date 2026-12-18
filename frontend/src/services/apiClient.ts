/**
 * File: apiClient.ts
 * Công dụng: HTTP client gọi Amazon API Gateway kèm JWT Cognito.
 * Phạm vi sử dụng: Tầng services/ (không gọi fetch trực tiếp trong .tsx).
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '';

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
    const errBody = await response.json().catch(() => ({}));
    throw new Error(errBody?.error?.message ?? `HTTP ${response.status}`);
  }

  return response.json() as Promise<T>;
}
