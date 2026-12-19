/**
 * File: authService.ts
 * Công dụng: Xác thực người dùng với Amazon Cognito (đăng ký, xác nhận OTP, đăng nhập, quên mật khẩu, lấy JWT idToken).
 * Phạm vi sử dụng: Tầng app/ (AuthGuard) và store/ (quản lý phiên đăng nhập).
 */

import {
  CognitoAuth,
  createCognitoAuth,
} from 'amazon-cognito-identity-js';

export interface AuthSessionResult {
  idToken: string;
  email: string;
}

export interface SignUpResult {
  userConfirmed: boolean;
  email: string;
}

const USER_POOL_ID = import.meta.env.VITE_COGNITO_USER_POOL_ID ?? '';
const CLIENT_ID = import.meta.env.VITE_COGNITO_CLIENT_ID ?? '';
const AWS_REGION = import.meta.env.VITE_AWS_REGION || undefined;

let cachedAuth: CognitoAuth | null = null;

/**
 * Khởi tạo singleton CognitoAuth từ biến môi trường Vite.
 * Trả về null nếu chưa cấu hình UserPoolId/ClientId để tránh crash khi boot app.
 */
function getAuthClient(): CognitoAuth | null {
  if (!USER_POOL_ID || !CLIENT_ID) {
    return null;
  }
  if (!cachedAuth) {
    cachedAuth = createCognitoAuth({
      userPoolId: USER_POOL_ID,
      clientId: CLIENT_ID,
      region: AWS_REGION,
    });
  }
  return cachedAuth;
}

function requireAuthClient(): CognitoAuth {
  const client = getAuthClient();
  if (!client) {
    throw new Error(
      'Chưa cấu hình VITE_COGNITO_USER_POOL_ID hoặc VITE_COGNITO_CLIENT_ID trong biến môi trường.'
    );
  }
  return client;
}

function normalizeEmail(email: string): string {
  return email.trim().toLowerCase();
}

/**
 * Đăng ký tài khoản Cognito mới bằng email và mật khẩu.
 * @param email Email đăng ký
 * @param password Mật khẩu đáp ứng policy của User Pool
 * @returns Trạng thái xác nhận tài khoản và email đã chuẩn hóa
 */
export async function signUp(email: string, password: string): Promise<SignUpResult> {
  const auth = requireAuthClient();
  const normalizedEmail = normalizeEmail(email);

  const result = await auth.signUp({
    username: normalizedEmail,
    password,
    options: {
      userAttributes: { email: normalizedEmail },
    },
  });

  return {
    userConfirmed: result.isSignUpComplete,
    email: normalizedEmail,
  };
}

/**
 * Xác nhận tài khoản bằng mã OTP gửi về email.
 * @param email Email đã đăng ký
 * @param code Mã OTP 6 chữ số
 */
export async function confirmSignUp(email: string, code: string): Promise<void> {
  const auth = requireAuthClient();
  await auth.confirmSignUp({
    username: normalizeEmail(email),
    confirmationCode: code.trim(),
  });
}

/**
 * Gửi lại mã OTP xác thực đăng ký về email.
 * @param email Email đã đăng ký
 */
export async function resendConfirmationCode(email: string): Promise<void> {
  const auth = requireAuthClient();
  await auth.resendSignUpCode({
    username: normalizeEmail(email),
  });
}

/**
 * Đăng nhập bằng email và mật khẩu, trả về JWT idToken và email.
 * @param email Email người dùng
 * @param password Mật khẩu
 * @returns Phiên đăng nhập chứa idToken và email
 */
export async function signIn(email: string, password: string): Promise<AuthSessionResult> {
  const auth = requireAuthClient();
  const normalizedEmail = normalizeEmail(email);

  const result = await auth.signIn({
    username: normalizedEmail,
    password,
  });

  if (!result.isSignedIn) {
    if (result.nextStep.signInStep === 'CONFIRM_SIGN_UP') {
      const err = new Error('Tài khoản chưa xác thực email. Vui lòng nhập mã OTP.');
      err.name = 'UserNotConfirmedException';
      throw err;
    }
    throw new Error(`Yêu cầu bước xác thực bổ sung: ${result.nextStep.signInStep}`);
  }

  const session = await auth.fetchAuthSession();
  const idToken = session.tokens?.idToken?.toString();
  if (!idToken) {
    throw new Error('Không lấy được idToken sau khi đăng nhập.');
  }

  return {
    idToken,
    email: normalizedEmail,
  };
}

/**
 * Đăng xuất người dùng hiện tại khỏi phiên cục bộ.
 */
export async function signOut(): Promise<void> {
  const auth = getAuthClient();
  if (auth) {
    await auth.signOut();
  }
}

/**
 * Lấy JWT idToken hợp lệ của phiên hiện tại (SDK tự động refresh nếu cần).
 * @returns Chuỗi idToken hoặc null nếu chưa đăng nhập / phiên hết hạn
 */
export async function getCurrentIdToken(): Promise<string | null> {
  const auth = getAuthClient();
  if (!auth) {
    return null;
  }

  try {
    const session = await auth.fetchAuthSession();
    return session.tokens?.idToken?.toString() ?? null;
  } catch {
    return null;
  }
}

/**
 * Lấy email (username) của người dùng đang đăng nhập.
 * @returns Email hoặc null nếu chưa đăng nhập
 */
export async function getCurrentUserEmail(): Promise<string | null> {
  const auth = getAuthClient();
  if (!auth) {
    return null;
  }

  try {
    const user = await auth.getCurrentUser();
    return user.username ?? null;
  } catch {
    return null;
  }
}

/**
 * Gửi yêu cầu đặt lại mật khẩu (Cognito gửi mã OTP về email).
 * @param email Email tài khoản
 */
export async function forgotPassword(email: string): Promise<void> {
  const auth = requireAuthClient();
  await auth.resetPassword({
    username: normalizeEmail(email),
  });
}

/**
 * Xác nhận đặt lại mật khẩu mới bằng mã OTP.
 * @param email Email tài khoản
 * @param code Mã OTP nhận được qua email
 * @param newPassword Mật khẩu mới
 */
export async function confirmPassword(
  email: string,
  code: string,
  newPassword: string
): Promise<void> {
  const auth = requireAuthClient();
  await auth.confirmResetPassword({
    username: normalizeEmail(email),
    confirmationCode: code.trim(),
    newPassword,
  });
}
