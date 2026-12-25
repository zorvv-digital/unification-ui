export type SignUp = { name: string; email: string; password: string };
export type LogIn = { email: string; password: string };

/**
 * Everything the login screens need. The screens don't know which login is behind it.
 * Failed calls throw an `ApiError` whose `message` is shown to the person.
 */
export interface LoginService {
  /** The token for the backend; `null` = not logged in. */
  getAccessToken(): Promise<string | null>;
  signUp(input: SignUp): Promise<void>;
  logIn(input: LogIn): Promise<void>;
  /** Leaves the page and comes back to `returnTo`, for example `/invite/abc`. */
  continueWithGoogle(returnTo: string): Promise<void>;
  /** Succeeds for an unknown email too, so nobody can find out who has an account. */
  sendResetEmail(email: string): Promise<void>;
  /** On `/reset-password`, opened from the email. */
  setNewPassword(password: string): Promise<void>;
  resendVerification(): Promise<void>;
  /** Ends the login on this device only. */
  logOut(): Promise<void>;
}
