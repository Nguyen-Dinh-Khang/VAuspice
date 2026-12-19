/**
 * File: AuthContext.tsx
 * Công dụng: Quản lý trạng thái xác thực Cognito toàn cục (isAuthLoading, isAuthenticated, userEmail, idToken) và tự động đăng xuất khi gặp 401.
 * Phạm vi sử dụng: app/ (AuthGuard) và các phân hệ cần lấy token hoặc thông tin phiên.
 */

import {
  createContext,
  ReactNode,
  useCallback,
  useContext,
  useEffect,
  useState,
} from 'react';
import { registerUnauthorizedHandler } from '../services/apiClient';
import {
  AuthSessionResult,
  getCurrentIdToken,
  getCurrentUserEmail,
  signOut,
} from '../services/authService';

export interface AuthContextValue {
  isAuthLoading: boolean;
  isAuthenticated: boolean;
  userEmail: string | null;
  idToken: string | null;
  applySession: (session: AuthSessionResult) => void;
  refreshSession: () => Promise<string | null>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

/**
 * Provider bọc ngoài ứng dụng để đồng bộ phiên đăng nhập Cognito.
 * @param children Cây component con
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [isAuthLoading, setIsAuthLoading] = useState(true);
  const [idToken, setIdToken] = useState<string | null>(null);
  const [userEmail, setUserEmail] = useState<string | null>(null);

  const applySession = useCallback((session: AuthSessionResult) => {
    setIdToken(session.idToken);
    setUserEmail(session.email);
  }, []);

  const refreshSession = useCallback(async (): Promise<string | null> => {
    const token = await getCurrentIdToken();
    if (!token) {
      setIdToken(null);
      setUserEmail(null);
      return null;
    }
    const email = await getCurrentUserEmail();
    setIdToken(token);
    setUserEmail(email);
    return token;
  }, []);

  const logout = useCallback(async () => {
    await signOut();
    setIdToken(null);
    setUserEmail(null);
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        await refreshSession();
      } finally {
        if (active) {
          setIsAuthLoading(false);
        }
      }
    })();

    return () => {
      active = false;
    };
  }, [refreshSession]);

  useEffect(() => {
    registerUnauthorizedHandler(() => {
      void logout();
    });
    return () => {
      registerUnauthorizedHandler(null);
    };
  }, [logout]);

  return (
    <AuthContext.Provider
      value={{
        isAuthLoading,
        isAuthenticated: Boolean(idToken),
        userEmail,
        idToken,
        applySession,
        refreshSession,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

/**
 * Hook truy cập trạng thái xác thực Cognito từ các component con.
 * @returns AuthContextValue
 */
export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth phải được sử dụng bên trong AuthProvider.');
  }
  return ctx;
}
