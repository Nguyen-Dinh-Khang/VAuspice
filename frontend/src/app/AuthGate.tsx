/**
 * File: AuthGate.tsx
 * Công dụng: Giao diện Đăng nhập, Đăng ký, Xác thực OTP và Quên mật khẩu qua Amazon Cognito.
 * Phạm vi sử dụng: app/App.tsx (hiển thị khi người dùng chưa đăng nhập).
 */

import { FormEvent, useState } from 'react';
import {
  confirmPassword,
  confirmSignUp,
  forgotPassword,
  resendConfirmationCode,
  signIn,
  signUp,
} from '../services/authService';
import { useAuth } from '../store/AuthContext';
import styles from './AuthGate.module.scss';

type AuthMode = 'signIn' | 'signUp' | 'confirmSignUp' | 'forgotPassword';

const COGNITO_ERROR_MESSAGES: Record<string, string> = {
  NotAuthorizedException: 'Email hoặc mật khẩu không đúng.',
  UserNotFoundException: 'Tài khoản không tồn tại.',
  UsernameExistsException: 'Email này đã được đăng ký.',
  CodeMismatchException: 'Mã OTP không chính xác.',
  ExpiredCodeException: 'Mã OTP đã hết hạn. Vui lòng gửi lại mã mới.',
  InvalidPasswordException: 'Mật khẩu chưa đáp ứng yêu cầu bảo mật của hệ thống.',
  TooManyRequestsException: 'Bạn thao tác quá nhanh. Vui lòng thử lại sau ít phút.',
};

interface PasswordRule {
  id: string;
  label: string;
  test: (value: string) => boolean;
}

const PASSWORD_RULES: PasswordRule[] = [
  {
    id: 'number',
    label: 'Ít nhất 1 chữ số (0-9)',
    test: (v) => /\d/.test(v),
  },
  {
    id: 'special',
    label: 'Ít nhất 1 ký tự đặc biệt (!@#$%...)',
    test: (v) => /[^A-Za-z0-9]/.test(v),
  },
  {
    id: 'upper',
    label: 'Ít nhất 1 chữ cái in hoa (A-Z)',
    test: (v) => /[A-Z]/.test(v),
  },
  {
    id: 'lower',
    label: 'Ít nhất 1 chữ cái thường (a-z)',
    test: (v) => /[a-z]/.test(v),
  },
];

function PasswordRequirements({ value }: { value: string }) {
  return (
    <ul className={styles.passwordRules} aria-label="Yêu cầu mật khẩu">
      {PASSWORD_RULES.map((rule) => {
        const passed = rule.test(value);
        return (
          <li
            key={rule.id}
            className={`${styles.ruleItem} ${passed ? styles.rulePassed : ''}`}
          >
            <span aria-hidden="true">{passed ? '✓' : '•'}</span>
            <span>{rule.label}</span>
          </li>
        );
      })}
    </ul>
  );
}

function formatAuthError(err: unknown): string {
  if (err instanceof Error) {
    return COGNITO_ERROR_MESSAGES[err.name] ?? err.message;
  }
  return 'Đã có lỗi xảy ra. Vui lòng thử lại.';
}

/**
 * Màn hình xác thực Cognito hỗ trợ Đăng nhập, Đăng ký, OTP và Quên mật khẩu.
 */
export function AuthGate() {
  const { applySession } = useAuth();
  const [mode, setMode] = useState<AuthMode>('signIn');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPwd, setConfirmPwd] = useState('');
  const [otpCode, setOtpCode] = useState('');
  const [resetStepRequested, setResetStepRequested] = useState(false);

  const [isLoading, setIsLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);

  const switchMode = (nextMode: AuthMode, keepInfo = false) => {
    setMode(nextMode);
    setErrorMsg(null);
    if (!keepInfo) {
      setInfoMsg(null);
    }
    setOtpCode('');
    setResetStepRequested(false);
  };

  const handleSignIn = async (e: FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setInfoMsg(null);
    setIsLoading(true);
    try {
      const session = await signIn(email, password);
      applySession(session);
    } catch (err) {
      if (err instanceof Error && err.name === 'UserNotConfirmedException') {
        setInfoMsg('Tài khoản chưa xác thực email. Vui lòng nhập mã OTP.');
        setMode('confirmSignUp');
      } else {
        setErrorMsg(formatAuthError(err));
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleSignUp = async (e: FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setInfoMsg(null);

    if (password !== confirmPwd) {
      setErrorMsg('Mật khẩu nhập lại không khớp.');
      return;
    }

    setIsLoading(true);
    try {
      const res = await signUp(email, password);
      setEmail(res.email);
      if (res.userConfirmed) {
        setInfoMsg('Đăng ký thành công. Bạn có thể đăng nhập ngay.');
        switchMode('signIn', true);
      } else {
        setInfoMsg('Đã gửi mã OTP về email của bạn. Vui lòng kiểm tra hộp thư.');
        switchMode('confirmSignUp', true);
      }
    } catch (err) {
      setErrorMsg(formatAuthError(err));
    } finally {
      setIsLoading(false);
    }
  };

  const handleConfirmSignUp = async (e: FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setInfoMsg(null);
    setIsLoading(true);
    try {
      await confirmSignUp(email, otpCode);
      setInfoMsg('Xác thực tài khoản thành công. Vui lòng đăng nhập.');
      switchMode('signIn', true);
    } catch (err) {
      setErrorMsg(formatAuthError(err));
    } finally {
      setIsLoading(false);
    }
  };

  const handleResendOtp = async () => {
    setErrorMsg(null);
    setInfoMsg(null);
    setIsLoading(true);
    try {
      await resendConfirmationCode(email);
      setInfoMsg('Đã gửi lại mã OTP mới về email của bạn.');
    } catch (err) {
      setErrorMsg(formatAuthError(err));
    } finally {
      setIsLoading(false);
    }
  };

  const handleForgotPassword = async (e: FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setInfoMsg(null);
    setIsLoading(true);
    try {
      if (!resetStepRequested) {
        await forgotPassword(email);
        setResetStepRequested(true);
        setInfoMsg('Đã gửi mã OTP đặt lại mật khẩu về email.');
      } else {
        await confirmPassword(email, otpCode, password);
        setInfoMsg('Đổi mật khẩu thành công. Vui lòng đăng nhập.');
        switchMode('signIn', true);
      }
    } catch (err) {
      setErrorMsg(formatAuthError(err));
    } finally {
      setIsLoading(false);
    }
  };

  const titles: Record<AuthMode, { title: string; subtitle: string }> = {
    signIn: {
      title: 'Đăng nhập VAuspice',
      subtitle: 'Quản lý tài chính cá nhân với AI Agent',
    },
    signUp: {
      title: 'Tạo tài khoản mới',
      subtitle: 'Đăng ký bằng email để bắt đầu sử dụng',
    },
    confirmSignUp: {
      title: 'Xác thực Email',
      subtitle: 'Nhập mã OTP đã gửi tới email của bạn',
    },
    forgotPassword: {
      title: 'Khôi phục mật khẩu',
      subtitle: 'Nhận mã OTP qua email để đặt lại mật khẩu mới',
    },
  };

  return (
    <div className={styles.wrapper}>
      <section className={styles.card} aria-label="Xác thực tài khoản">
        <h1 className={styles.title}>{titles[mode].title}</h1>
        <p className={styles.subtitle}>{titles[mode].subtitle}</p>

        {errorMsg && (
          <div className={styles.errorBox} role="alert">
            {errorMsg}
          </div>
        )}
        {infoMsg && (
          <div className={styles.infoBox} role="status">
            {infoMsg}
          </div>
        )}

        {mode === 'signIn' && (
          <form className={styles.form} onSubmit={handleSignIn}>
            <label className={styles.field}>
              <span className={styles.label}>Email</span>
              <input
                className={styles.input}
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </label>
            <label className={styles.field}>
              <span className={styles.label}>Mật khẩu</span>
              <input
                className={styles.input}
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </label>
            <button className={styles.primaryBtn} type="submit" disabled={isLoading}>
              {isLoading ? 'Đang đăng nhập...' : 'Đăng nhập'}
            </button>
          </form>
        )}

        {mode === 'signUp' && (
          <form className={styles.form} onSubmit={handleSignUp}>
            <label className={styles.field}>
              <span className={styles.label}>Email</span>
              <input
                className={styles.input}
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </label>
            <label className={styles.field}>
              <span className={styles.label}>Mật khẩu</span>
              <input
                className={styles.input}
                type="password"
                required
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              <PasswordRequirements value={password} />
            </label>
            <label className={styles.field}>
              <span className={styles.label}>Nhập lại mật khẩu</span>
              <input
                className={styles.input}
                type="password"
                required
                autoComplete="new-password"
                value={confirmPwd}
                onChange={(e) => setConfirmPwd(e.target.value)}
              />
            </label>
            <button className={styles.primaryBtn} type="submit" disabled={isLoading}>
              {isLoading ? 'Đang đăng ký...' : 'Đăng ký'}
            </button>
          </form>
        )}

        {mode === 'confirmSignUp' && (
          <form className={styles.form} onSubmit={handleConfirmSignUp}>
            <label className={styles.field}>
              <span className={styles.label}>Email</span>
              <input
                className={styles.input}
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>
            <label className={styles.field}>
              <span className={styles.label}>Mã OTP</span>
              <input
                className={styles.input}
                type="text"
                inputMode="numeric"
                required
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value)}
                placeholder="123456"
              />
            </label>
            <button className={styles.primaryBtn} type="submit" disabled={isLoading}>
              {isLoading ? 'Đang xác thực...' : 'Xác nhận OTP'}
            </button>
            <button
              className={styles.secondaryBtn}
              type="button"
              disabled={isLoading || !email.trim()}
              onClick={handleResendOtp}
            >
              Gửi lại mã OTP
            </button>
          </form>
        )}

        {mode === 'forgotPassword' && (
          <form className={styles.form} onSubmit={handleForgotPassword}>
            <label className={styles.field}>
              <span className={styles.label}>Email</span>
              <input
                className={styles.input}
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                disabled={resetStepRequested}
              />
            </label>
            {resetStepRequested && (
              <>
                <label className={styles.field}>
                  <span className={styles.label}>Mã OTP</span>
                  <input
                    className={styles.input}
                    type="text"
                    inputMode="numeric"
                    required
                    value={otpCode}
                    onChange={(e) => setOtpCode(e.target.value)}
                  />
                </label>
                <label className={styles.field}>
                  <span className={styles.label}>Mật khẩu mới</span>
                  <input
                    className={styles.input}
                    type="password"
                    required
                    autoComplete="new-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                  />
                  <PasswordRequirements value={password} />
                </label>
              </>
            )}
            <button className={styles.primaryBtn} type="submit" disabled={isLoading}>
              {isLoading
                ? 'Đang xử lý...'
                : resetStepRequested
                  ? 'Đặt lại mật khẩu'
                  : 'Gửi mã OTP'}
            </button>
          </form>
        )}

        <div className={styles.links}>
          {mode === 'signIn' ? (
            <>
              <button
                type="button"
                className={styles.linkBtn}
                onClick={() => switchMode('signUp')}
              >
                Chưa có tài khoản? Đăng ký
              </button>
              <button
                type="button"
                className={styles.linkBtn}
                onClick={() => switchMode('forgotPassword')}
              >
                Quên mật khẩu?
              </button>
            </>
          ) : (
            <button
              type="button"
              className={styles.linkBtn}
              onClick={() => switchMode('signIn')}
            >
              Quay lại đăng nhập
            </button>
          )}
        </div>
      </section>
    </div>
  );
}
